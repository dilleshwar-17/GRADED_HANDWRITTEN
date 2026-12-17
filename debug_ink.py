from PIL import Image, ImageDraw, ImageFont
import numpy as np

img = Image.new("RGB", (600, 200), color="white")
draw = ImageDraw.Draw(img)
draw.text((20, 60), "The answer is B", fill="black")
arr = np.array(img.convert("L"))
ink = (arr < 160).astype(np.uint8)
print("ink ratio with default font:", ink.mean())
rows = ink.sum(axis=1)
print("max row ink:", rows.max())

# with truetype
try:
    font = ImageFont.truetype("arial.ttf", 40)
    img2 = Image.new("RGB", (600, 200), color="white")
    ImageDraw.Draw(img2).text((20, 60), "The answer is B", fill="black", font=font)
    ink2 = (np.array(img2.convert("L")) < 160).astype(np.uint8)
    print("ink ratio with arial 40:", ink2.mean())
except Exception as e:
    print("arial unavailable:", e)