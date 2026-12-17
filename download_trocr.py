#!/usr/bin/env python
"""Download the TrOCR handwriting model, showing progress but never a token."""

import time
from huggingface_hub import hf_hub_download, snapshot_download

REPO = "microsoft/trocr-base-handwritten"
start = time.time()

# Small file first to gauge connectivity
try:
    cfg = hf_hub_download(REPO, "config.json")
    print(f"config.json downloaded in {time.time() - start:.1f}s")
except Exception as e:
    print(f"Connectivity check failed: {type(e).__name__}: {str(e)[:150]}")
    raise SystemExit(1)

# Full snapshot (weights + tokenizer + processor)
print("Downloading model snapshot (this can take a while on slow networks)...")
try:
    path = snapshot_download(REPO, max_workers=2)
    print(f"Snapshot downloaded in {time.time() - start:.1f}s")
    print(f"Local path: {path}")
    import os
    total = sum(
        os.path.getsize(os.path.join(dp, f))
        for dp, _, files in os.walk(path) for f in files
    )
    print(f"Total size: {total / 1e6:.0f} MB")
except Exception as e:
    print(f"Snapshot download failed: {type(e).__name__}: {str(e)[:200]}")
    raise SystemExit(1)
