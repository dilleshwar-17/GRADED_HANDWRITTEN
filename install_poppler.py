#!/usr/bin/env python
"""Install poppler Windows system library for PDF rendering."""

import subprocess, os, sys, urllib.request, zipfile

def main():
    print("Starting poppler installation process...")
    
    # Download poppler
    url = 'https://github.com/oschwartz106/POPPLER-windows/releases/download/24.08.0/poppler-24.08.0-windows-x86_64.zip'
    zip_path = r'C:\poppler-windows.zip'
    
    print(f"Downloading poppler from {url}...")
    try:
        urllib.request.urlretrieve(url, zip_path)
        print("Download complete.")
    except Exception as e:
        print(f"Download failed: {e}")
        sys.exit(1)
    
    # Extract
    extract_dir = r'C:\Program Files\poppler'
    os.makedirs(extract_dir, exist_ok=True)
    
    print(f"Extracting to {extract_dir}...")
    try:
        with zipfile.ZipFile(zip_path, 'r') as zf:
            zf.extractall(extract_dir)
        print("Extraction complete.")
    except Exception as e:
        print(f"Extraction failed: {e}")
        sys.exit(1)
    
    # Verify
    print("Verifying poppler installation...")
    try:
        result = subprocess.run(['pdftoppm', '--version'], capture_output=True, text=True, timeout=10)
        print(f"pdftoppm --version: {result.stdout[:100]}")
        print(f"Exit code: {result.returncode}")
        if result.returncode == 0:
            print("✓ Poppler successfully installed!")
        else:
            print("✗ Poppler installation may have issues.")
    except Exception as e:
        print(f"Verification failed: {e}")
        print("Poppler folder contents (first 5):")
        for f in os.listdir(r'C:\Program Files\poppler')[:5]:
            print(f"  {f}")

if __name__ == "__main__":
    main()