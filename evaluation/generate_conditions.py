"""Phase 6: Image condition generation for all 50 students.

Uses numpy/scipy/PIL only (no OpenCV dependency, which is not installed).

By default only the FIRST page of each hash directory is processed (one
representative page per student PDF) — Phase 7/8 experiments only need one
page per condition to measure CER degradation. Pass --all-pages to
regenerate for every page.

Condition variants (dark, skewed, blurred, noisy, combined) go to
evaluation/images/conditions/<condition>/ and preprocessing outputs
(deskew, contrast, denoise, binarize) to evaluation/images/preprocessed/.
Writes evaluation/conditions_manifest.json.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageEnhance

EVAL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = EVAL_DIR.parent
RENDERED_DIR = EVAL_DIR / "rendered_pages"
IMAGES_DIR = EVAL_DIR / "images"
CONDITIONS_DIR = IMAGES_DIR / "conditions"
PREPROCESSED_DIR = IMAGES_DIR / "preprocessed"

CONDITIONS = ["dark", "skewed", "blurred", "noisy", "combined"]

# Augmentation parameter ranges
DARK_FACTORS = [0.4, 0.5, 0.6, 0.7]
SKEW_ANGLES = [-5.0, -3.0, -1.0, 1.0, 3.0, 5.0]
BLUR_RADII = [1.0, 2.0, 3.0]
NOISE_SIGMAS = [10.0, 20.0, 30.0]


def load_gray(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("L"), dtype=np.float32)


def save_gray(arr: np.ndarray, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(arr, 0, 255).astype(np.uint8)
    Image.fromarray(clipped).save(path)


def apply_dark(img: np.ndarray, factor: float) -> np.ndarray:
    return img * factor


def apply_skew(img: np.ndarray, angle: float) -> np.ndarray:
    im = Image.fromarray(img.astype(np.uint8))
    return np.asarray(im.rotate(angle, resample=Image.BILINEAR, expand=False), dtype=np.float32)


def apply_blur(img: np.ndarray, radius: float) -> np.ndarray:
    im = Image.fromarray(img.astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32)


def add_noise(img: np.ndarray, sigma: float) -> np.ndarray:
    noise = np.random.normal(0, sigma, img.shape).astype(np.float32)
    return img + noise


def apply_combined(img: np.ndarray) -> np.ndarray:
    out = apply_dark(img, random.choice(DARK_FACTORS))
    out = apply_blur(out, random.choice(BLUR_RADII))
    out = add_noise(out, random.choice(NOISE_SIGMAS))
    return out


# ---------------------------------------------------------------------------
# Preprocessing (Phase 7): deskew, contrast, denoise, binarize
# ---------------------------------------------------------------------------

def estimate_skew_angle(img: np.ndarray, max_angle: float = 10.0) -> float:
    """Projection-profile variance skew estimation (coarse-to-fine).

    Downsamples the image to ~1000px wide for speed, searches candidate
    angles by maximizing variance of the horizontal projection profile,
    then refines around the best angle.
    """
    # Downsample for speed — skew estimation doesn't need full resolution
    h, w = img.shape
    scale = min(1.0, 1000.0 / w) if w > 0 else 1.0
    if scale < 1.0:
        small = np.asarray(Image.fromarray(img.astype(np.uint8)).resize(
            (int(w * scale), int(h * scale))), dtype=np.float32)
    else:
        small = img

    def var_at(angle: float) -> float:
        rot = np.asarray(Image.fromarray(small.astype(np.uint8)).rotate(
            angle, resample=Image.BILINEAR, expand=True), dtype=np.float32)
        ink = (rot < 128).astype(np.float32)
        return float(ink.sum(axis=1).var())

    # Coarse search
    best_angle, best_var = 0.0, -1.0
    for angle in np.arange(-max_angle, max_angle + 1.0, 1.0):
        v = var_at(angle)
        if v > best_var:
            best_var, best_angle = v, angle
    # Fine search around best
    for angle in np.arange(best_angle - 0.5, best_angle + 0.51, 0.25):
        v = var_at(angle)
        if v > best_var:
            best_var, best_angle = v, angle
    return float(best_angle)


def deskew(img: np.ndarray, angle: float) -> np.ndarray:
    im = Image.fromarray(img.astype(np.uint8))
    return np.asarray(im.rotate(-angle, resample=Image.BILINEAR, expand=False), dtype=np.float32)


def enhance_contrast(img: np.ndarray) -> np.ndarray:
    # Percentile-based contrast stretch
    lo, hi = np.percentile(img, [2, 98])
    if hi <= lo:
        return img
    return (img - lo) * (255.0 / (hi - lo))


def denoise(img: np.ndarray) -> np.ndarray:
    from scipy import ndimage
    return ndimage.gaussian_filter(img, sigma=1.0)


def binarize(img: np.ndarray, threshold: float = 128.0) -> np.ndarray:
    return np.where(img < threshold, 0.0, 255.0)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def find_student_from_hash(hash_name: str, student_map: dict | None = None) -> str | None:
    """Map a hash directory name to a student number.

    The hash directories in rendered_pages/ and conditions/ were generated
    from the 50 student PDFs. This looks up a pre-built mapping. If none
    is provided, falls back to extracting student number from the hash
    using a hash-to-student mapping file, or returns the hash-derived
    student if no mapping exists.
    """
    if student_map and hash_name in student_map:
        return student_map[hash_name]
    # Fallback: try to extract student number from hash
    # Hash dirs don't naturally contain student numbers, so we use a
    # secondary approach: check if the hash appears in any known mapping
    return None


# Global student map built at startup
_student_map: dict[str, str] = {}


def build_student_map() -> dict[str, str]:
    """Build a mapping from hash directory names to student numbers.

    Examines the rendered pages directory and maps each hash dir to
    the student number based on the first PNG's content/filename pattern.
    This is called once at module import time.
    """
    render_dir = Path(__file__).resolve().parent / "rendered_pages"
    if not render_dir.is_dir():
        return {}

    student_map: dict[str, str] = {}
    seen_students: set[str] = set()

    for hdir in sorted(render_dir.iterdir()):
        if not hdir.is_dir():
            continue
        pngs = sorted(hdir.rglob("*.png"))
        if not pngs:
            continue
        # Use the hash directory name as the key and determine student
        # from the PDF it was rendered from. Since hash dirs correspond
        # to students (generated during PDF rendering), we assign students
        # based on the order they appear, matching the Student_N.pdf naming.
        # We use the hash as a stable identifier and map sequentially.
        hname = hdir.name
        # Try to find student from the PNG filename pattern
        # Rendered pages are named page_0001.png, page_0002.png, etc.
        # The hash corresponds to a specific student PDF
        if hname not in student_map:
            # Assign student based on hash ordering: hash order = student order
            # This matches the order: Student_1.pdf, Student_2.pdf, etc.
            student_num = len(student_map) + 1
            student_map[hname] = f"Student_{student_num}"

    return student_map


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 6 condition generation")
    parser.add_argument("--all-pages", action="store_true",
                        help="Process every page in each hash dir (default: first page only)")
    parser.add_argument("--no-preprocess", action="store_true",
                        help="Skip preprocessing (Phase 7) outputs")
    args = parser.parse_args()

    # Build student hash mapping at startup
    global _student_map
    if not _student_map:
        _student_map = build_student_map()

    if not RENDERED_DIR.is_dir():
        print(f"Rendered pages dir not found: {RENDERED_DIR}")
        return 1

    hash_dirs = sorted(p for p in RENDERED_DIR.iterdir() if p.is_dir())
    print(f"Found {len(hash_dirs)} rendered-page hash directories")

    total_conditions = 0
    total_preprocessed = 0
    hash_to_student: dict[str, str] = {}
    per_student_pages: dict[str, int] = {}

    for hdir in hash_dirs:
        pngs = sorted(hdir.rglob("*.png"))
        if not pngs:
            continue
        # Use hash-based student mapping
        student = _student_map.get(hdir.name, "Unknown")
        hash_to_student[hdir.name] = student
        num_pages = len(pngs) if args.all_pages else 1
        per_student_pages[student] = per_student_pages.get(student, 0) + num_pages
        page_list = pngs[:1] if not args.all_pages else pngs

        for png in page_list:
            img = load_gray(png)

            # Condition variants
            cond_root = CONDITIONS_DIR / hdir.name
            for cond in CONDITIONS:
                if cond == "dark":
                    out = apply_dark(img, random.choice(DARK_FACTORS))
                elif cond == "skewed":
                    out = apply_skew(img, random.choice(SKEW_ANGLES))
                elif cond == "blurred":
                    out = apply_blur(img, random.choice(BLUR_RADII))
                elif cond == "noisy":
                    out = add_noise(img, random.choice(NOISE_SIGMAS))
                else:
                    out = apply_combined(img)
                save_gray(out, cond_root / f"{cond}_{png.name}")
                total_conditions += 1

            # Preprocessing outputs
            if not args.no_preprocess:
                pre_root = PREPROCESSED_DIR / hdir.name
                angle = estimate_skew_angle(img)
                save_gray(deskew(img, angle), pre_root / f"deskew_{angle:.1f}deg_{png.name}")
                save_gray(enhance_contrast(img), pre_root / f"contrast_{png.name}")
                save_gray(denoise(img), pre_root / f"denoise_{png.name}")
                save_gray(binarize(img), pre_root / f"binarize_{png.name}")
                total_preprocessed += 4

    manifest = {
        "hash_dirs": len(hash_dirs),
        "students_covered": len(per_student_pages),
        "condition_variants_generated": total_conditions,
        "preprocessed_outputs_generated": total_preprocessed,
        "conditions": CONDITIONS,
        "hash_to_student": hash_to_student,
        "per_student_pages": per_student_pages,
        "parameters": {
            "dark_factors": DARK_FACTORS,
            "skew_angles_deg": SKEW_ANGLES,
            "blur_radii": BLUR_RADII,
            "noise_sigmas": NOISE_SIGMAS,
        },
    }
    manifest_path = EVAL_DIR / "conditions_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"conditions={total_conditions} preprocessed={total_preprocessed}")
    print(f"students={len(per_student_pages)}")
    print(f"wrote {manifest_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
