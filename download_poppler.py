#!/usr/bin/env python
"""Download and install poppler Windows system library."""

import urllib.request
import zipfile
import os
import sys

POPPLER_URLS = [
    'https://github.com/oschwartz106/POPPLER-windows/releases/download/24.08.0/poppler-24.08.0-windows-x86_64.zip',
    'https://github.com/oschwartz106/POPPLER-windows/releases/download/23.08.0/poppler-23.08.0-windows-x86_64.zip',
    'https://github.com/oschwartz106/POPPLER-windows/releases/download/22.12.0/poppler-22.12.0-windows-x86_64.zip',
]

EXTRACT_DIR = r'C:\Program Files\poppler'
ZIP_PATH = r'C:\poppler-windows.zip'


def main():
    print("=" * 60)
    print("Poppler System Library Installation")
    print("=" * 60)
    print()

    # Try each URL
    download_success = False
    for url in POPPLER_URLS:
        print(f"Trying: {url}")
        try:
            urllib.request.urlretrieve(url, ZIP_PATH)
            print(f"  Download succeeded!")
            download_success = True
            break
        except Exception as e:
            print(f"  Failed: {e}")

    if not download_success:
        print()
        print("Could not download poppler from any URL.")
        print()
        print("MANUAL INSTALLATION REQUIRED:")
        print("1. Go to: https://github.com/oschwartz106/POPPLER-windows/releases")
        print("2. Download: poppler-24.08.0-windows-x86_64.zip (or latest)")
        print("3. Extract to: C:\\Program Files\\poppler\\poppler\\bin\\")
        print("4. Add to system PATH: C:\\Program Files\\poppler\\poppler\\bin\\")
        print("5. Restart any IDE/console after PATH change")
        print("6. Verify: pdftoppm --version")
        sys.exit(1)

    # Extract
    os.makedirs(EXTRACT_DIR, exist_ok=True)
    print(f"\nExtracting to {EXTRACT_DIR}...")
    try:
        with zipfile.ZipFile(ZIP_PATH, 'r') as zf:
            zf.extractall(EXTRACT_DIR)
        print("  Extraction succeeded!")
    except Exception as e:
        print(f"  Extraction failed: {e}")
        sys.exit(1)

    # Clean up zip
    try:
        os.remove(ZIP_PATH)
    except:
        pass

    # Verify
    print("\nVerifying poppler installation...")
    try:
        import subprocess
        result = subprocess.run(['pdftoppm', '--version'], capture_output=True, text=True, timeout=10)
        print(f"  pdftoppm --version output: {result.stdout[:100]}")
        print(f"  Exit code: {result.returncode}")
        if result.returncode == 0:
            print()
            print("✓ Poppler successfully installed and verified!")
        else:
            print("  ⚠ Poppler installed but version check failed")
    except Exception as e:
        print(f"  Verification failed: {e}")
        print("  Poppler may need PATH to be configured")
        print("  Run: setx PATH \"%PATH%;C:\\Program Files\\poppler\\poppler\\bin\"")


if __name__ == "__main__":
    main()