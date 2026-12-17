import os
import subprocess
import sys

print("=== PROVIDED INPUTS ===")
for p in [
    r"C:\Users\srira\Downloads\Question.pdf",
    r"C:\Users\srira\Downloads\answerkey.txt",
    r"C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten\data",
]:
    exists = os.path.exists(p)
    size = os.path.getsize(p) if exists and os.path.isfile(p) else "-"
    print(f"  {p}: exists={exists} size={size}")

if os.path.isfile(r"C:\Users\srira\Downloads\answerkey.txt"):
    print()
    print("=== answerkey.txt (first 8 lines) ===")
    with open(r"C:\Users\srira\Downloads\answerkey.txt", encoding="utf-8", errors="replace") as f:
        for i, line in enumerate(f):
            if i >= 8:
                break
            print("  " + line.rstrip())

print()
print("=== BROWSER AUTOMATION AVAILABILITY ===")
for name in ["playwright", "selenium", "pyppeteer"]:
    try:
        mod = __import__(name)
        print(f"  python {name}: INSTALLED")
    except ImportError:
        print(f"  python {name}: not installed")

for cmd in [["npx", "--version"], ["node", "--version"]]:
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        print(f"  {cmd[0]}: {r.stdout.strip() or r.stderr.strip()}")
    except Exception as e:
        print(f"  {cmd[0]}: unavailable ({type(e).__name__})")
