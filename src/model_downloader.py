"""
On-demand, SHA-256 and file-size verified model hosting & local cache resolver for AgriScan AI.

Supports local-first execution (using existing .keras weights untouched) and private or public
cloud hosting (Hugging Face Hub / GitHub Releases / custom HTTPS CDN) configured entirely
via environment variables or Streamlit secrets without hardcoded credentials.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import tomllib
from pathlib import Path
from typing import Any

import requests

import config

MODEL_HOSTING_MANIFEST_PATH: Path = config.BASE_DIR / "utils" / "data" / "model_hosting_manifest.json"


class ModelDownloadError(RuntimeError):
    """Raised when downloading, authenticating, or verifying a hosted Keras model fails."""


def load_hosting_manifest(manifest_path: Path | None = None) -> dict[str, Any]:
    """Load the versioned five-crop model hosting manifest."""
    path = manifest_path or MODEL_HOSTING_MANIFEST_PATH
    if not path.exists():
        raise FileNotFoundError(f"Model hosting manifest not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def get_hosting_entry(crop_name: str, manifest_path: Path | None = None) -> dict[str, Any] | None:
    """Case-insensitive lookup for one crop's hosting metadata."""
    models = load_hosting_manifest(manifest_path).get("models", {})
    query = crop_name.strip().lower()
    for name, entry in models.items():
        if name.lower() == query:
            return dict(entry)
    return None


def get_hosting_entry_by_path(model_path: Path, manifest_path: Path | None = None) -> dict[str, Any] | None:
    """Match a target filesystem path against a registered crop model in the manifest."""
    try:
        target_rel = model_path.resolve().relative_to(config.BASE_DIR.resolve()).as_posix()
    except ValueError:
        target_rel = model_path.as_posix()

    models = load_hosting_manifest(manifest_path).get("models", {})
    for entry in models.values():
        if entry.get("local_path") == target_rel:
            return dict(entry)
        expected_abs = (config.BASE_DIR / entry["local_path"]).resolve()
        if model_path.resolve() == expected_abs:
            return dict(entry)
    return None


def compute_file_sha256(file_path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute lowercase hexadecimal SHA-256 checksum of a file."""
    hasher = hashlib.sha256()
    with file_path.open("rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            hasher.update(chunk)
    return hasher.hexdigest().lower()


def verify_model_checksum(
    file_path: Path,
    expected_sha256: str | None,
    expected_size_bytes: int | None = None,
) -> bool:
    """Verify a model file exists, is non-empty, and matches expected byte size and SHA-256."""
    if not file_path.exists() or not file_path.is_file():
        return False
    size = file_path.stat().st_size
    if size == 0:
        return False
    if expected_size_bytes is not None and size != int(expected_size_bytes):
        return False
    if not expected_sha256:
        return True
    return compute_file_sha256(file_path) == expected_sha256.strip().lower()


def _get_secrets_file() -> Path:
    return config.BASE_DIR / ".streamlit" / "secrets.toml"


def _read_runtime_setting(key: str, default: str = "") -> str:
    """
    Read configuration cleanly from environment variables, Streamlit secrets, or
    `.streamlit/secrets.toml` fallback without ever logging or printing secret values.
    """
    env_val = os.getenv(key, "").strip()
    if env_val:
        return env_val

    try:
        import streamlit as st

        if key in st.secrets:
            val = str(st.secrets[key]).strip()
            if val:
                return val
    except Exception:
        pass

    secrets_file = _get_secrets_file()
    if secrets_file.exists():
        try:
            parsed = tomllib.loads(secrets_file.read_text(encoding="utf-8"))
            if key in parsed and parsed[key] is not None:
                toml_val = str(parsed[key]).strip()
                if toml_val:
                    return toml_val
        except Exception:
            pass

    return default.strip()


def get_model_cache_dir(cache_dir: Path | None = None) -> Path:
    """Return writable local cache directory for downloaded cloud model weights."""
    if cache_dir is not None:
        resolved = Path(cache_dir)
    else:
        custom = _read_runtime_setting("AGRISCAN_MODEL_CACHE_DIR")
        resolved = Path(custom) if custom else (Path.home() / ".cache" / "agriscan_ai" / "models")
    try:
        resolved.mkdir(parents=True, exist_ok=True)
        return resolved
    except OSError:
        fallback = config.MODELS_DIR / ".cache"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


def is_pinned_commit_revision(revision: str | None) -> bool:
    """Return True only when revision is an immutable 40-character hexadecimal Git commit SHA."""
    if not revision:
        return False
    return bool(re.fullmatch(r"[0-9a-fA-F]{40}", revision.strip()))


def _resolve_hf_repo_and_revision(manifest: dict[str, Any]) -> tuple[str, str]:
    hf_repo = _read_runtime_setting("HF_MODEL_REPO_ID") or str(manifest.get("recommended_repo_id", "")).strip()
    default_rev = str(manifest.get("pinned_revision", "")).strip() or "main"
    revision = _read_runtime_setting("HF_MODEL_REVISION") or default_rev
    return hf_repo, revision


def _requires_hf_auth(url: str, manifest: dict[str, Any]) -> bool:
    if "huggingface.co" not in url.lower():
        return False
    visibility = str(manifest.get("repo_visibility", "")).strip().lower()
    return visibility == "private" or bool(manifest.get("requires_auth_for_remote", False))


def resolve_model_download_url(
    crop_name: str,
    manifest_entry: dict[str, Any] | None = None,
    manifest_path: Path | None = None,
) -> str | None:
    """
    Resolve remote HTTPS download URL from runtime secrets, environment variables, or manifest.
    Priority:
      1. AGRISCAN_MODEL_URL_<CROP>
      2. AGRISCAN_MODEL_BASE_URL + /<remote_filename>
      3. HF_MODEL_REPO_ID (or manifest recommended_repo_id) + pinned revision
      4. Optional explicit 'download_url' on manifest entry
    """
    manifest = load_hosting_manifest(manifest_path)
    entry = manifest_entry
    if entry is None:
        query = crop_name.strip().lower()
        for name, item in manifest.get("models", {}).items():
            if name.lower() == query:
                entry = dict(item)
                break
    if not entry:
        return None

    remote_filename = str(entry.get("remote_filename", "")).strip()
    if not remote_filename:
        return None

    per_crop_key = f"AGRISCAN_MODEL_URL_{crop_name.strip().upper()}"
    direct_url = _read_runtime_setting(per_crop_key)
    if direct_url:
        return direct_url

    base_url = _read_runtime_setting("AGRISCAN_MODEL_BASE_URL")
    if base_url:
        return f"{base_url.rstrip('/')}/{remote_filename}"

    hf_repo, revision = _resolve_hf_repo_and_revision(manifest)
    if hf_repo:
        return f"https://huggingface.co/{hf_repo.strip('/')}/resolve/{revision}/{remote_filename}"

    manifest_url = str(entry.get("download_url", "")).strip()
    return manifest_url or None


def has_remote_model_source(crop_name: str, manifest_path: Path | None = None) -> bool:
    """
    Return True if a usable remote hosting URL is configured for the crop.
    For private Hugging Face repositories, HF_TOKEN must also be configured.
    """
    url = resolve_model_download_url(crop_name, manifest_path=manifest_path)
    if not url:
        return False
    manifest = load_hosting_manifest(manifest_path)
    if _requires_hf_auth(url, manifest) and not _read_runtime_setting("HF_TOKEN"):
        return False
    return True


def get_hosting_runtime_config(manifest_path: Path | None = None) -> dict[str, Any]:
    """Return non-secret hosting runtime configuration status (never exposes tokens)."""
    manifest: dict[str, Any] = {}
    try:
        manifest = load_hosting_manifest(manifest_path)
    except Exception:
        pass
    hf_repo, revision = _resolve_hf_repo_and_revision(manifest)
    cache_dir_override = _read_runtime_setting("AGRISCAN_MODEL_CACHE_DIR")
    base_url = _read_runtime_setting("AGRISCAN_MODEL_BASE_URL")
    return {
        "hf_model_repo_id": hf_repo or None,
        "hf_model_revision": revision or None,
        "repo_visibility": manifest.get("repo_visibility", "public"),
        "is_pinned_revision": is_pinned_commit_revision(revision),
        "cache_dir_override": cache_dir_override or None,
        "base_url_configured": bool(base_url),
        "hf_token_configured": bool(_read_runtime_setting("HF_TOKEN")),
    }


def _stream_verified_download(
    url: str,
    target_path: Path,
    expected_sha256: str | None,
    *,
    expected_size_bytes: int | None = None,
    requires_auth: bool = False,
) -> Path:
    """Download model file to temporary .part path, verify size & SHA-256, and atomically move into cache."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target_path.with_suffix(target_path.suffix + ".part")
    tmp_path.unlink(missing_ok=True)

    headers: dict[str, str] = {}
    is_hf_url = "huggingface.co" in url.lower()
    hf_token = _read_runtime_setting("HF_TOKEN")

    if is_hf_url and requires_auth and not hf_token:
        raise ModelDownloadError(
            "Authentication token HF_TOKEN is required to download models from the private "
            "Hugging Face repository. Set HF_TOKEN in environment variables or .streamlit/secrets.toml."
        )

    if hf_token and is_hf_url:
        headers["Authorization"] = f"Bearer {hf_token}"

    try:
        with requests.get(url, headers=headers, stream=True, timeout=(15, 120), allow_redirects=True) as resp:
            if resp.status_code in (401, 403):
                raise ModelDownloadError(
                    f"Authentication failed (HTTP {resp.status_code}) while accessing private Hugging Face "
                    f"model '{target_path.name}'. Verify HF_TOKEN has read access to the repository."
                )
            if resp.status_code == 404 and is_hf_url:
                raise ModelDownloadError(
                    f"Model file '{target_path.name}' was not found (HTTP 404) at the configured repository/revision, "
                    "or HF_TOKEN lacks permission for this private repository."
                )
            resp.raise_for_status()

            content_len = resp.headers.get("Content-Length") if hasattr(resp, "headers") else None
            if expected_size_bytes is not None and content_len is not None:
                try:
                    if int(content_len) != int(expected_size_bytes):
                        raise ModelDownloadError(
                            f"Remote Content-Length mismatch for '{target_path.name}' "
                            f"(expected {expected_size_bytes} bytes, got {content_len})."
                        )
                except ValueError:
                    pass

            with tmp_path.open("wb") as f:
                for chunk in resp.iter_content(chunk_size=1024 * 512):
                    if chunk:
                        f.write(chunk)
                f.flush()
    except ModelDownloadError:
        tmp_path.unlink(missing_ok=True)
        raise
    except requests.RequestException as exc:
        tmp_path.unlink(missing_ok=True)
        err_text = str(exc)
        if hf_token and hf_token in err_text:
            err_text = err_text.replace(hf_token, "[REDACTED]")
        raise ModelDownloadError(f"Failed to download model '{target_path.name}': {err_text}") from exc

    if expected_size_bytes is not None:
        actual_size = tmp_path.stat().st_size if tmp_path.exists() else 0
        if actual_size != int(expected_size_bytes):
            tmp_path.unlink(missing_ok=True)
            raise ModelDownloadError(
                f"File size verification failed for '{target_path.name}' "
                f"(expected {expected_size_bytes} bytes, got {actual_size})."
            )

    if not verify_model_checksum(tmp_path, expected_sha256, expected_size_bytes=expected_size_bytes):
        actual = compute_file_sha256(tmp_path) if tmp_path.exists() else "missing"
        tmp_path.unlink(missing_ok=True)
        raise ModelDownloadError(
            f"SHA-256 verification failed for '{target_path.name}' "
            f"(expected {expected_sha256}, got {actual})."
        )

    tmp_path.replace(target_path)
    return target_path


def ensure_crop_model_available(
    crop_name: str,
    *,
    cache_dir: Path | None = None,
    manifest_path: Path | None = None,
    force_download: bool = False,
) -> Path:
    """
    Ensure the selected crop's .keras model file is available locally with verified size and SHA-256.

    - Never overwrites a valid local model in models/.
    - Never re-downloads a valid cached copy.
    - Downloads only the requested crop model when missing locally and a remote URL is configured.
    - Validates HF_TOKEN before hitting private Hugging Face URLs.
    """
    manifest = load_hosting_manifest(manifest_path)
    query = crop_name.strip().lower()
    entry: dict[str, Any] | None = None
    for name, item in manifest.get("models", {}).items():
        if name.lower() == query:
            entry = dict(item)
            break

    if entry is None:
        raise FileNotFoundError(f"Crop '{crop_name}' is not registered in {MODEL_HOSTING_MANIFEST_PATH}.")

    expected_sha = entry.get("sha256")
    raw_size = entry.get("file_size_bytes")
    expected_size = int(raw_size) if raw_size is not None else None
    local_path = config.BASE_DIR / entry["local_path"]

    # 1. Preserve valid existing local model file without network calls or overwrites
    if not force_download and local_path.exists():
        if verify_model_checksum(local_path, expected_sha, expected_size_bytes=expected_size):
            return local_path
        raise ModelDownloadError(
            f"Existing local model '{local_path}' failed size or SHA-256 integrity verification."
        )

    # 2. Reuse verified cached file if present
    resolved_cache_dir = get_model_cache_dir(cache_dir)
    versioned_cache_path = resolved_cache_dir / str(entry.get("model_version", "v1")) / str(entry["remote_filename"])
    if not force_download and versioned_cache_path.exists():
        if verify_model_checksum(versioned_cache_path, expected_sha, expected_size_bytes=expected_size):
            return versioned_cache_path
        versioned_cache_path.unlink(missing_ok=True)

    # 3. Attempt remote download if configured
    download_url = resolve_model_download_url(crop_name, manifest_entry=entry, manifest_path=manifest_path)
    if not download_url:
        raise FileNotFoundError(
            f"Model file for '{crop_name}' is not present at '{local_path}' and no cloud hosting URL "
            "is configured (set HF_MODEL_REPO_ID or AGRISCAN_MODEL_BASE_URL)."
        )

    return _stream_verified_download(
        download_url,
        versioned_cache_path,
        expected_sha,
        expected_size_bytes=expected_size,
        requires_auth=_requires_hf_auth(download_url, manifest),
    )


def resolve_model_path_for_load(
    model_path: Path,
    *,
    crop_name: str | None = None,
    cache_dir: Path | None = None,
    manifest_path: Path | None = None,
) -> Path | None:
    """
    Resolve a usable verified .keras path for `load_trained_model()`, returning None if missing
    and unconfigured so callers preserve `ModelNotFoundError` semantics.
    """
    entry = get_hosting_entry(crop_name, manifest_path) if crop_name else get_hosting_entry_by_path(model_path, manifest_path)

    if model_path.exists():
        if entry:
            raw_size = entry.get("file_size_bytes")
            expected_size = int(raw_size) if raw_size is not None else None
            if not verify_model_checksum(model_path, entry.get("sha256"), expected_size_bytes=expected_size):
                raise ModelDownloadError(
                    f"Model file '{model_path}' failed size or SHA-256 checksum verification."
                )
        return model_path

    if entry is None:
        return None

    try:
        return ensure_crop_model_available(
            entry["crop_name"],
            cache_dir=cache_dir,
            manifest_path=manifest_path,
        )
    except FileNotFoundError:
        return None
