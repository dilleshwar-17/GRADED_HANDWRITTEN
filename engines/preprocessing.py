"""Image preprocessing utilities (skew estimation, deskewing, enhancement).

All functions are pure with respect to their inputs: they return new images
and never modify the source file on disk.
"""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageFilter, ImageOps


def estimate_skew_angle(
    image: Image.Image, limit: float = 15.0, step: float = 0.5
) -> float:
    """Estimate document skew in degrees using projection-profile variance.

    For correctly oriented text the horizontal row-darkness histogram has
    sharp peaks (one per text line) => high variance. Rotating away from the
    true angle blurs those peaks. The angle maximising variance is the skew.

    Positive angle = the page should be rotated counter-clockwise to correct.
    """
    gray = image.convert("L")

    # Downscale for speed (accuracy is preserved at ~1000 px)
    w, h = gray.size
    if max(w, h) > 1000:
        scale = 1000.0 / max(w, h)
        gray = gray.resize((max(1, int(w * scale)), max(1, int(h * scale))))

    arr = np.array(gray)
    binary = (arr < 160).astype(np.uint8) * 255

    # Too little ink to estimate anything meaningful (blank page) - do not
    # rotate, a blank page has no orientation signal.
    ink_ratio = (binary > 0).mean()
    if ink_ratio < 0.002:
        return 0.0

    best_angle, best_score = 0.0, -1.0
    angle = -limit
    while angle <= limit:
        rotated = np.array(
            Image.fromarray(binary).rotate(angle, expand=False, fillcolor=0)
        )
        projection = rotated.sum(axis=1).astype(np.float64)
        score = projection.var()
        if score > best_score:
            best_score, best_angle = score, angle
        angle += step
    return best_angle


def deskew(image: Image.Image, min_angle: float = 0.6) -> tuple[Image.Image, float]:
    """Deskew an image. Returns (possibly new image, applied angle).

    If the estimated skew is below ``min_angle`` the original is returned
    unchanged with angle 0.0.
    """
    angle = estimate_skew_angle(image)
    if abs(angle) < min_angle:
        return image, 0.0
    return (
        image.rotate(angle, expand=True, fillcolor="white", resample=Image.BICUBIC),
        angle,
    )


def enhance_contrast(image: Image.Image) -> Image.Image:
    """Grayscale + autocontrast, safe for photos of paper."""
    return ImageOps.autocontrast(image.convert("L"), cutoff=1)


def denoise(image: Image.Image) -> Image.Image:
    """Median filter - removes salt-and-pepper noise without smearing text."""
    return image.filter(ImageFilter.MedianFilter(size=3))


def binarize(image: Image.Image, threshold: int = 128) -> Image.Image:
    """Simple binary threshold."""
    return image.convert("L").point(lambda p: 255 if p > threshold else 0)


def preprocess_profile(image: Image.Image, profile: str = "combined") -> Image.Image:
    """Apply a named preprocessing profile.

    Profiles: original, basic, denoise, threshold, combined
    """
    if profile == "original":
        return image
    if profile == "basic":
        return enhance_contrast(image)
    if profile == "denoise":
        return denoise(image.convert("L"))
    if profile == "threshold":
        return binarize(image)
    if profile == "combined":
        return binarize(denoise(enhance_contrast(image)))
    raise ValueError(f"Unknown preprocessing profile: {profile}")
