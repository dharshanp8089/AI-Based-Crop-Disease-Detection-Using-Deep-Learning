"""
Image Quality Validation Module for AgriScan AI.

Checks uploaded or dataset leaf images for:
- Format validity and Pillow decodability (corrupt / unreadable file rejection)
- Minimum image dimensions
- Blank / flat-color image detection (low pixel standard deviation)
- Underexposure / overexposure brightness warnings
- Motion / focus blur detection via OpenCV Laplacian variance
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

import config

DEFAULT_MIN_WIDTH: int = 64
DEFAULT_MIN_HEIGHT: int = 64
DEFAULT_MIN_CONTRAST_STD: float = 8.0
DEFAULT_BLUR_LAPLACIAN_THRESHOLD: float = 35.0
DEFAULT_MIN_BRIGHTNESS: float = 20.0
DEFAULT_MAX_BRIGHTNESS: float = 240.0


@dataclass
class ImageQualityReport:
    """Structured quality assessment result for a candidate leaf image."""

    is_valid: bool
    is_corrupt: bool = False
    is_blank: bool = False
    is_blurry: bool = False
    width: int = 0
    height: int = 0
    brightness_mean: float = 0.0
    contrast_std: float = 0.0
    blur_score: float = 0.0
    issues: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def assess_image_quality(
    image_source: Path | str | Image.Image | Any,
    *,
    min_width: int = DEFAULT_MIN_WIDTH,
    min_height: int = DEFAULT_MIN_HEIGHT,
    min_contrast_std: float = DEFAULT_MIN_CONTRAST_STD,
    blur_threshold: float = DEFAULT_BLUR_LAPLACIAN_THRESHOLD,
    min_brightness: float = DEFAULT_MIN_BRIGHTNESS,
    max_brightness: float = DEFAULT_MAX_BRIGHTNESS,
) -> ImageQualityReport:
    """
    Validate an image source for corruption, unsupported extension, blank frames,
    extreme exposure, and severe blur.
    """
    if isinstance(image_source, (str, Path)):
        path_obj = Path(image_source)
        if not path_obj.exists():
            return ImageQualityReport(
                is_valid=False,
                is_corrupt=True,
                issues=[f"File does not exist: {path_obj}"],
            )
        if path_obj.suffix.lower() not in config.VALID_IMAGE_EXTENSIONS:
            return ImageQualityReport(
                is_valid=False,
                is_corrupt=True,
                issues=[
                    f"Unsupported image format '{path_obj.suffix}'. "
                    f"Supported: {', '.join(config.VALID_IMAGE_EXTENSIONS)}"
                ],
            )

    try:
        if isinstance(image_source, Image.Image):
            rgb_img = ImageOps.exif_transpose(image_source).convert("RGB")
        else:
            with Image.open(image_source) as probe:
                probe.verify()
            if hasattr(image_source, "seek"):
                image_source.seek(0)
            opened = Image.open(image_source)
            rgb_img = ImageOps.exif_transpose(opened).convert("RGB")
            rgb_img.load()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        return ImageQualityReport(
            is_valid=False,
            is_corrupt=True,
            issues=[f"Corrupted or unreadable image file: {exc}"],
        )

    width, height = rgb_img.size
    issues: list[str] = []
    warnings: list[str] = []

    if width < min_width or height < min_height:
        issues.append(
            f"Image resolution ({width}x{height}) is too small; minimum is {min_width}x{min_height}px."
        )

    arr = np.asarray(rgb_img, dtype=np.uint8)
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)

    brightness_mean = float(np.mean(gray))
    contrast_std = float(np.std(gray))
    blur_score = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    is_blank = contrast_std < min_contrast_std
    if is_blank:
        issues.append(
            f"Blank or uniform image detected (pixel std={contrast_std:.2f} < {min_contrast_std})."
        )

    is_blurry = blur_score < blur_threshold
    if is_blurry:
        warnings.append(
            f"Image may be blurry (sharpness score={blur_score:.1f} < {blur_threshold:.1f}). "
            "For better accuracy, capture a sharp close-up of a single leaf."
        )

    if brightness_mean < min_brightness:
        warnings.append("Image appears very dark; natural daylight improves screening reliability.")
    elif brightness_mean > max_brightness:
        warnings.append("Image appears overexposed/washed out; avoid harsh flash glare.")

    return ImageQualityReport(
        is_valid=(len(issues) == 0),
        is_corrupt=False,
        is_blank=is_blank,
        is_blurry=is_blurry,
        width=width,
        height=height,
        brightness_mean=round(brightness_mean, 2),
        contrast_std=round(contrast_std, 2),
        blur_score=round(blur_score, 2),
        issues=issues,
        warnings=warnings,
    )
