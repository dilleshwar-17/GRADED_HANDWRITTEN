import os

root = r"C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten"

print("Top-level structure:")
for item in sorted(os.listdir(root)):
    item_path = os.path.join(root, item)
    if os.path.isdir(item_path):
        print(f"\n{item}/")
        subitems = sorted(os.listdir(item_path))
        for si in subitems[:15]:
            subpath = os.path.join(item_path, si)
            if os.path.isfile(subpath):
                size = os.path.getsize(subpath)
                print(f"  {si} ({size} bytes)")
            elif os.path.isdir(subpath):
                print(f"  {si}/")
        if len(subitems) > 15:
            print(f"  ... ({len(subitems) - 15} more items)")