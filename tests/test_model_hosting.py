"""Tests for private Hugging Face model hosting, auth, size & SHA-256 checks, and caching."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import pytest
import requests
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import config
from src.model_downloader import (
    MODEL_HOSTING_MANIFEST_PATH,
    ModelDownloadError,
    compute_file_sha256,
    ensure_crop_model_available,
    get_hosting_runtime_config,
    get_model_cache_dir,
    has_remote_model_source,
    is_pinned_commit_revision,
    load_hosting_manifest,
    resolve_model_download_url,
    resolve_model_path_for_load,
    verify_model_checksum,
)
from src.model_utils import ModelNotFoundError, load_trained_model
from src.predict import CropDiseasePredictor
from utils.crop_registry import get_crop_entry, get_crop_hosting_info, get_trained_crops

EXPECTED_REPO_ID = "pdhar8089/agriscan-ai-models"
EXPECTED_PINNED_REV = "414ab8242498f90b62d6ad1c79cffe2b188f9370"

EXPECTED_CLASS_COUNTS = {
    "Tomato": 10,
    "Potato": 3,
    "Chilli": 6,
    "Rice": 4,
    "Cotton": 7,
}


def test_hosting_manifest_matches_all_five_local_models() -> None:
    """Private HF manifest metadata and all five local models match sizes, filenames, and SHA-256s."""
    manifest = load_hosting_manifest()
    assert manifest.get("recommended_host") == "huggingface_hub"
    assert manifest.get("recommended_repo_id") == EXPECTED_REPO_ID
    assert manifest.get("repo_visibility") == "private"
    assert manifest.get("pinned_revision") == EXPECTED_PINNED_REV
    assert manifest.get("auth_token_env_var") == "HF_TOKEN"
    assert manifest.get("requires_auth_for_remote") is True

    models = manifest.get("models", {})
    assert set(models.keys()) == set(EXPECTED_CLASS_COUNTS.keys())

    for crop_name, expected_classes in EXPECTED_CLASS_COUNTS.items():
        entry = models[crop_name]
        model_path = config.BASE_DIR / entry["local_path"]
        assert model_path.exists(), f"Missing local model for {crop_name}: {model_path}"
        assert model_path.stat().st_size == entry["file_size_bytes"]
        assert entry["num_classes"] == expected_classes
        assert verify_model_checksum(
            model_path,
            entry["sha256"],
            expected_size_bytes=entry["file_size_bytes"],
        ) is True

        combined = get_crop_hosting_info(crop_name)
        assert combined is not None
        assert combined["is_active_for_inference"] is True
        assert combined["repo_id"] == EXPECTED_REPO_ID
        assert combined["repo_visibility"] == "private"
        assert combined["pinned_revision"] == EXPECTED_PINNED_REV
        assert combined["remote_filename"] == entry["remote_filename"]


def test_no_hardcoded_credentials_in_manifest_or_downloader() -> None:
    """Manifest and downloader must not embed live tokens, passwords, or service keys."""
    manifest_text = MODEL_HOSTING_MANIFEST_PATH.read_text(encoding="utf-8")
    downloader_text = (PROJECT_ROOT / "src" / "model_downloader.py").read_text(encoding="utf-8")
    for text in (manifest_text, downloader_text):
        assert not re.search(r"hf_[A-Za-z0-9]{10,}", text)
        assert not re.search(r"sb_secret_[A-Za-z0-9_-]{8,}", text)
        assert "service_role" not in text


def _isolate_runtime_secrets(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Ensure mocked tests never read real `.streamlit/secrets.toml` or `st.secrets`."""
    monkeypatch.setattr(st, "secrets", {})
    monkeypatch.setattr("src.model_downloader._get_secrets_file", lambda: tmp_path / "nonexistent_secrets.toml")


@pytest.mark.parametrize("crop_name,expected_count", list(EXPECTED_CLASS_COUNTS.items()))
def test_all_five_local_models_load_with_exact_class_mappings(crop_name: str, expected_count: int) -> None:
    """Each of the five active crops loads locally and preserves its exact class count."""
    assert crop_name in get_trained_crops()
    entry = get_crop_entry(crop_name)
    assert entry is not None

    predictor = CropDiseasePredictor(
        model_path=config.BASE_DIR / entry["model_path"],
        class_indices_path=config.BASE_DIR / entry["class_indices_path"],
        crop_name=crop_name,
    )
    predictor.load()
    assert predictor._model is not None
    assert predictor._class_meta is not None
    assert len(predictor._class_meta["index_to_class"]) == expected_count
    assert predictor._model.output_shape[-1] == expected_count


def _isolate_runtime_secrets(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Ensure mocked tests never read real `.streamlit/secrets.toml` or `st.secrets`."""
    monkeypatch.setattr(st, "secrets", {})
    monkeypatch.setattr("src.model_downloader._get_secrets_file", lambda: tmp_path / "nonexistent_secrets.toml")


@pytest.mark.parametrize("crop_name", list(EXPECTED_CLASS_COUNTS.keys()))
def test_local_existing_model_never_triggers_download(
    crop_name: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When valid local weights exist in models/, requests.get is never called even without HF_TOKEN."""
    def _fail_if_called(*args, **kwargs):
        raise AssertionError("requests.get should not be called when valid local model exists")

    monkeypatch.setattr("src.model_downloader.requests.get", _fail_if_called)
    monkeypatch.delenv("HF_TOKEN", raising=False)

    manifest = load_hosting_manifest()
    expected_local = config.BASE_DIR / manifest["models"][crop_name]["local_path"]
    resolved = ensure_crop_model_available(crop_name)
    assert resolved == expected_local


def _write_temp_private_manifest(
    tmp_path: Path,
    payloads: dict[str, bytes] | None = None,
    *,
    include_private_repo: bool = True,
) -> tuple[Path, dict[str, str]]:
    if payloads is None:
        payloads = {
            "Tomato": b"tomato-weights-bytes",
            "Potato": b"potato-weights-bytes",
            "Chilli": b"chilli-weights-bytes",
            "Rice": b"rice-weights-bytes",
            "Cotton": b"cotton-weights-bytes",
        }
    filenames = {
        "Tomato": ("tomato-mnv2-v1.0.0", "crop_disease_mobilenetv2.keras"),
        "Potato": ("potato-mnv2-v1.0.0", "potato_mobilenetv2.keras"),
        "Chilli": ("chilli-mnv2-v1.0.0", "chilli_mobilenetv2.keras"),
        "Rice": ("rice-mnv2-v1.0.0", "rice_mobilenetv2.keras"),
        "Cotton": ("cotton-mnv2-v1.0.0", "cotton_mobilenetv2.keras"),
    }

    shas: dict[str, str] = {}
    models_dict: dict[str, dict] = {}
    for crop, data in payloads.items():
        version, remote_fn = filenames[crop]
        sha = hashlib.sha256(data).hexdigest()
        shas[crop] = sha
        models_dict[crop] = {
            "crop_name": crop,
            "model_version": version,
            "local_path": f"nonexistent_dir_for_test/{remote_fn}",
            "remote_filename": remote_fn,
            "file_size_bytes": len(data),
            "sha256": sha,
        }

    manifest_obj: dict = {
        "schema_version": "1.0.0",
        "models": models_dict,
    }
    if include_private_repo:
        manifest_obj.update(
            {
                "recommended_host": "huggingface_hub",
                "recommended_repo_id": EXPECTED_REPO_ID,
                "repo_visibility": "private",
                "pinned_revision": EXPECTED_PINNED_REV,
                "auth_token_env_var": "HF_TOKEN",
                "requires_auth_for_remote": True,
            }
        )

    manifest_file = tmp_path / "manifest.json"
    manifest_file.write_text(json.dumps(manifest_obj), encoding="utf-8")
    return manifest_file, shas


class _FakeStreamResponse:
    def __init__(self, content: bytes, status_code: int = 200, *, headers: dict[str, str] | None = None) -> None:
        self._content = content
        self.status_code = status_code
        self.headers = headers if headers is not None else {"Content-Length": str(len(content))}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")

    def iter_content(self, chunk_size: int = 8192):
        for idx in range(0, len(self._content), chunk_size):
            yield self._content[idx : idx + chunk_size]


def _isolate_runtime_secrets(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Ensure mocked tests never read real `.streamlit/secrets.toml` or `st.secrets`."""
    monkeypatch.setattr(st, "secrets", {})
    monkeypatch.setattr("src.model_downloader._get_secrets_file", lambda: tmp_path / "nonexistent_secrets.toml")


@pytest.mark.parametrize(
    "crop_name,remote_fn",
    [
        ("Tomato", "crop_disease_mobilenetv2.keras"),
        ("Potato", "potato_mobilenetv2.keras"),
        ("Chilli", "chilli_mobilenetv2.keras"),
        ("Rice", "rice_mobilenetv2.keras"),
        ("Cotton", "cotton_mobilenetv2.keras"),
    ],
)
def test_private_hf_download_auth_and_cache_reuse_all_five_crops(
    crop_name: str,
    remote_fn: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Private downloads send Bearer HF_TOKEN to pinned revision URL, verify SHA-256/size, and reuse cache."""
    _isolate_runtime_secrets(monkeypatch, tmp_path)
    payload = f"private-weights-for-{crop_name}".encode("utf-8")
    manifest_file, shas = _write_temp_private_manifest(tmp_path, {crop_name: payload})
    cache_dir = tmp_path / "cache"
    test_token = "hf_test_private_read_token_123456"

    monkeypatch.setenv("HF_TOKEN", test_token)
    monkeypatch.delenv("HF_MODEL_REPO_ID", raising=False)
    monkeypatch.delenv("HF_MODEL_REVISION", raising=False)
    monkeypatch.delenv("AGRISCAN_MODEL_BASE_URL", raising=False)

    calls: list[tuple[str, dict]] = []

    def _fake_get(url: str, headers=None, **kwargs):
        calls.append((url, dict(headers or {})))
        return _FakeStreamResponse(payload, status_code=200)

    monkeypatch.setattr("src.model_downloader.requests.get", _fake_get)

    assert has_remote_model_source(crop_name, manifest_path=manifest_file) is True
    first_path = ensure_crop_model_available(crop_name, cache_dir=cache_dir, manifest_path=manifest_file)

    expected_url = f"https://huggingface.co/{EXPECTED_REPO_ID}/resolve/{EXPECTED_PINNED_REV}/{remote_fn}"
    assert calls == [(expected_url, {"Authorization": f"Bearer {test_token}"})]
    assert first_path.exists()
    assert first_path.stat().st_size == len(payload)
    assert compute_file_sha256(first_path) == shas[crop_name]

    # Second call reuses verified cache cleanly without network requests
    second_path = ensure_crop_model_available(crop_name, cache_dir=cache_dir, manifest_path=manifest_file)
    assert second_path == first_path
    assert len(calls) == 1


def test_missing_hf_token_rejected_before_private_request(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Missing HF_TOKEN fails immediately with ModelDownloadError before calling requests.get."""
    _isolate_runtime_secrets(monkeypatch, tmp_path)
    manifest_file, _ = _write_temp_private_manifest(tmp_path)
    cache_dir = tmp_path / "cache"
    monkeypatch.delenv("HF_TOKEN", raising=False)
    monkeypatch.delenv("AGRISCAN_MODEL_BASE_URL", raising=False)

    def _fail_if_network_called(*args, **kwargs):
        raise AssertionError("requests.get must not run when HF_TOKEN is missing for private repo")

    monkeypatch.setattr("src.model_downloader.requests.get", _fail_if_network_called)

    assert has_remote_model_source("Potato", manifest_path=manifest_file) is False
    with pytest.raises(ModelDownloadError, match="HF_TOKEN"):
        ensure_crop_model_available("Potato", cache_dir=cache_dir, manifest_path=manifest_file)


def _isolate_runtime_secrets(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Ensure mocked tests never read real `.streamlit/secrets.toml` or `st.secrets`."""
    monkeypatch.setattr(st, "secrets", {})
    monkeypatch.setattr("src.model_downloader._get_secrets_file", lambda: tmp_path / "nonexistent_secrets.toml")


@pytest.mark.parametrize("status_code", [401, 403])
def test_rejected_token_http_auth_failure_does_not_leak_token(
    status_code: int, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """HTTP 401/403 errors raise actionable ModelDownloadError and never expose HF_TOKEN."""
    _isolate_runtime_secrets(monkeypatch, tmp_path)
    manifest_file, _ = _write_temp_private_manifest(tmp_path)
    cache_dir = tmp_path / "cache"
    secret_tok = "hf_super_secret_token_never_expose_999"
    monkeypatch.setenv("HF_TOKEN", secret_tok)
    monkeypatch.delenv("AGRISCAN_MODEL_BASE_URL", raising=False)

    def _fake_rejected_get(url: str, **kwargs):
        return _FakeStreamResponse(b"Unauthorized", status_code=status_code)

    monkeypatch.setattr("src.model_downloader.requests.get", _fake_rejected_get)

    with pytest.raises(ModelDownloadError, match=f"HTTP {status_code}") as exc_info:
        ensure_crop_model_available("Cotton", cache_dir=cache_dir, manifest_path=manifest_file)

    assert secret_tok not in str(exc_info.value)
    target = cache_dir / "cotton-mnv2-v1.0.0" / "cotton_mobilenetv2.keras"
    assert not target.exists()
    assert not target.with_suffix(".keras.part").exists()


def test_file_size_mismatch_and_corrupt_checksum_clean_partial_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Both file-size mismatches and SHA-256 mismatches fail safely and remove .part files."""
    _isolate_runtime_secrets(monkeypatch, tmp_path)
    manifest_file, _ = _write_temp_private_manifest(tmp_path, {"Potato": b"expected-20-bytes-xx"})
    cache_dir = tmp_path / "cache"
    monkeypatch.setenv("HF_TOKEN", "hf_test_token_12345")
    monkeypatch.delenv("AGRISCAN_MODEL_BASE_URL", raising=False)

    # 1a. Remote Content-Length mismatch
    monkeypatch.setattr(
        "src.model_downloader.requests.get",
        lambda url, **kw: _FakeStreamResponse(b"short", status_code=200, headers={"Content-Length": "5"}),
    )
    with pytest.raises(ModelDownloadError, match="Remote Content-Length mismatch"):
        ensure_crop_model_available("Potato", cache_dir=cache_dir, manifest_path=manifest_file)

    target = cache_dir / "potato-mnv2-v1.0.0" / "potato_mobilenetv2.keras"
    assert not target.exists()
    assert not target.with_suffix(".keras.part").exists()

    # 1b. File size mismatch after stream (when Content-Length header is omitted)
    monkeypatch.setattr(
        "src.model_downloader.requests.get",
        lambda url, **kw: _FakeStreamResponse(b"short", status_code=200, headers={}),
    )
    with pytest.raises(ModelDownloadError, match="File size verification failed"):
        ensure_crop_model_available("Potato", cache_dir=cache_dir, manifest_path=manifest_file)

    assert not target.exists()
    assert not target.with_suffix(".keras.part").exists()

    # 2. Same length, wrong bytes -> SHA-256 mismatch
    monkeypatch.setattr(
        "src.model_downloader.requests.get",
        lambda url, **kw: _FakeStreamResponse(b"tampered-20-bytes-yy", status_code=200),
    )
    with pytest.raises(ModelDownloadError, match="SHA-256 verification failed"):
        ensure_crop_model_available("Potato", cache_dir=cache_dir, manifest_path=manifest_file)

    assert not target.exists()
    assert not target.with_suffix(".keras.part").exists()


def test_network_failure_raises_model_download_error_without_leaking_token(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Connection/HTTP errors during private download raise ModelDownloadError and scrub tokens."""
    _isolate_runtime_secrets(monkeypatch, tmp_path)
    manifest_file, _ = _write_temp_private_manifest(tmp_path)
    cache_dir = tmp_path / "cache"
    secret_tok = "hf_connection_secret_token_777"
    monkeypatch.setenv("HF_TOKEN", secret_tok)
    monkeypatch.delenv("AGRISCAN_MODEL_BASE_URL", raising=False)

    def _fake_network_error(url: str, **kwargs):
        raise requests.ConnectionError(f"Simulated timeout with {secret_tok}")

    monkeypatch.setattr("src.model_downloader.requests.get", _fake_network_error)

    with pytest.raises(ModelDownloadError, match="Failed to download model") as exc_info:
        ensure_crop_model_available("Potato", cache_dir=cache_dir, manifest_path=manifest_file)
    assert secret_tok not in str(exc_info.value)


def test_missing_model_without_remote_url_preserves_model_not_found_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Missing model without remote configuration preserves ModelNotFoundError."""
    _isolate_runtime_secrets(monkeypatch, tmp_path)
    monkeypatch.delenv("HF_MODEL_REPO_ID", raising=False)
    monkeypatch.delenv("AGRISCAN_MODEL_BASE_URL", raising=False)
    monkeypatch.delenv("HF_TOKEN", raising=False)
    manifest_file, _ = _write_temp_private_manifest(tmp_path, include_private_repo=False)

    assert has_remote_model_source("Potato", manifest_path=manifest_file) is False
    assert resolve_model_download_url("Potato", manifest_path=manifest_file) is None

    missing_path = tmp_path / "missing_potato.keras"
    assert (
        resolve_model_path_for_load(
            missing_path,
            crop_name="Potato",
            cache_dir=tmp_path / "cache",
            manifest_path=manifest_file,
        )
        is None
    )
    with pytest.raises(ModelNotFoundError):
        load_trained_model(missing_path)


def test_pinned_immutable_revision_validation_and_runtime_config(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Downloader supports pinned 40-char HF commit SHAs and AGRISCAN_MODEL_CACHE_DIR cleanly."""
    _isolate_runtime_secrets(monkeypatch, tmp_path)
    assert is_pinned_commit_revision(EXPECTED_PINNED_REV) is True
    assert is_pinned_commit_revision("main") is False
    assert is_pinned_commit_revision("") is False

    custom_cache = tmp_path / "custom_hf_cache"
    monkeypatch.setenv("HF_MODEL_REPO_ID", EXPECTED_REPO_ID)
    monkeypatch.setenv("HF_MODEL_REVISION", EXPECTED_PINNED_REV)
    monkeypatch.setenv("AGRISCAN_MODEL_CACHE_DIR", str(custom_cache))
    monkeypatch.delenv("AGRISCAN_MODEL_BASE_URL", raising=False)
    monkeypatch.setenv("HF_TOKEN", "hf_dummy_test_value_never_exposed")

    cfg = get_hosting_runtime_config()
    assert cfg["hf_model_repo_id"] == EXPECTED_REPO_ID
    assert cfg["hf_model_revision"] == EXPECTED_PINNED_REV
    assert cfg["repo_visibility"] == "private"
    assert cfg["is_pinned_revision"] is True
    assert cfg["cache_dir_override"] == str(custom_cache)
    assert cfg["hf_token_configured"] is True
    assert "hf_dummy" not in json.dumps(cfg)

    resolved_cache = get_model_cache_dir()
    assert resolved_cache == custom_cache
    assert resolved_cache.exists()

    url = resolve_model_download_url("Cotton")
    assert url == f"https://huggingface.co/{EXPECTED_REPO_ID}/resolve/{EXPECTED_PINNED_REV}/cotton_mobilenetv2.keras"


def test_pre_upload_stage_files_exist_and_are_credential_free() -> None:
    """Staged HF repo README and secrets template exist and contain zero live credentials."""
    hf_readme = PROJECT_ROOT / "docs" / "deployment" / "hf_repo" / "README.md"
    secrets_example = PROJECT_ROOT / ".streamlit" / "secrets.toml.example"
    assert hf_readme.exists()
    assert secrets_example.exists()

    readme_text = hf_readme.read_text(encoding="utf-8")
    manifest = load_hosting_manifest()
    for entry in manifest["models"].values():
        assert entry["remote_filename"] in readme_text
        assert entry["sha256"] in readme_text
        assert entry["model_version"] in readme_text

    secrets_text = secrets_example.read_text(encoding="utf-8")
    for required_key in ("HF_MODEL_REPO_ID", "HF_MODEL_REVISION", "HF_TOKEN", "AGRISCAN_MODEL_CACHE_DIR"):
        assert required_key in secrets_text
    assert EXPECTED_REPO_ID in secrets_text
    assert EXPECTED_PINNED_REV in secrets_text
    assert not re.search(r"hf_[A-Za-z0-9]{10,}", readme_text + secrets_text)
    assert not re.search(r"sb_secret_[A-Za-z0-9_-]{8,}", secrets_text)
    assert not re.search(r"eyJ[A-Za-z0-9_-]{10,}", secrets_text)
