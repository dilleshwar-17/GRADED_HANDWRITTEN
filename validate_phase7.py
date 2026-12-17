"""Phase 7 validation script"""
from pathlib import Path
import json

print("=== FINAL VALIDATION ===")
print()

# Phase 6
manifest = json.loads((Path("evaluation/conditions_manifest.json").read_text()))
print("=== Phase 6: Image Condition Generation ===")
hdr_ok = "✅" if manifest['hash_dirs'] == 50 else "❌"
print(f"Hash dirs: {manifest['hash_dirs']} (target: 50) {hdr_ok}")
stud_ok = "✅" if manifest['students_covered'] == 50 else "❌"
print(f"Students covered: {manifest['students_covered']} (target: 50) {stud_ok}")
cond_ok = "✅" if manifest['condition_variants_generated'] == 250 else "❌"
print(f"Condition variants: {manifest['condition_variants_generated']} (target: 250) {cond_ok}")
pre_ok = "✅" if manifest['preprocessed_outputs_generated'] == 176 else "❌"
print(f"Preprocessed outputs: {manifest['preprocessed_outputs_generated']} (target: 176) {pre_ok}")
mapped_ok = "✅" if len(manifest['hash_to_student']) == 50 else "❌"
print(f"All 50 students mapped: {len(manifest['hash_to_student'])} {mapped_ok}")
pages_ok = "✅" if all(v == 1 for v in manifest['per_student_pages'].values()) else "❌"
print(f"All per-student pages = 1: {all(v == 1 for v in manifest['per_student_pages'].values())} {pages_ok}")
print()

# Phase 7
cond_dir = Path("evaluation/images/conditions")
pre_dir = Path("evaluation/images/preprocessed")
render_dir = Path("evaluation/rendered_pages")

cond_pngs = list(cond_dir.rglob("*.png"))
pre_pngs = list(pre_dir.rglob("*.png"))
render_pngs = list(render_dir.rglob("*.png"))

print("=== Phase 7: Preprocessing Pipeline ===")
cond_count_ok = "✅" if len(cond_pngs) >= 250 else "❌"
print(f"Condition PNGs on disk: {len(cond_pngs)} (expected 250) {cond_count_ok}")
pre_count_ok = "✅" if len(pre_pngs) >= 176 else "❌"
print(f"Preprocessed PNGs on disk: {len(pre_pngs)} (expected 176) {pre_count_ok}")
render_ok = "✅" if len(render_pngs) >= 200 else "❌"
print(f"Rendered pages: {len(render_pngs)} (expected 200) {render_ok}")

# Check all 5 conditions present
cond_names = set()
for f in cond_pngs:
    parts = f.parts
    for i, p in enumerate(parts):
        if p == "conditions" and i + 1 < len(parts):
            cond_names.add(parts[i + 1])
expected = {"dark", "skewed", "blurred", "noisy", "combined"}
cond_names_ok = "✅" if cond_names == expected else "❌"
print(f"Conditions on disk: {sorted(cond_names)} {cond_names_ok}")

print()
print("=== ALL VALIDATIONS COMPLETE ===")