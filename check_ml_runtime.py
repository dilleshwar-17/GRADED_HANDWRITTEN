#!/usr/bin/env python
"""Check available ML runtimes and OCR/HTR packages."""

packages = [
    "torch", "transformers", "onnxruntime", "easyocr", "paddleocr",
    "rapidocr_onnxruntime", "rapidocr", "doctr", "surya", "tr_ocr",
    "keras_ocr", "tensorflow", "numpy", "cv2", "huggingface_hub",
]

print("Package availability:")
for name in packages:
    try:
        module = __import__(name)
        version = getattr(module, "__version__", "unknown")
        print(f"  {name:22s}: INSTALLED {version}")
    except Exception:
        print(f"  {name:22s}: not installed")

import os
print()
print("Hugging Face token configured:", bool(os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")))
