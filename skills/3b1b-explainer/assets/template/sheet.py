"""usage: python sheet.py <mp4> <out.png> t1 t2 ... (2열 콘택트시트)"""
import sys, subprocess, tempfile, os
from PIL import Image, ImageDraw
mp4, out, ts = sys.argv[1], sys.argv[2], sys.argv[3:]
ims = []
for t in ts:
    p = tempfile.mktemp(suffix=".png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", t, "-i", mp4, "-frames:v", "1", p], check=True)
    im = Image.open(p).convert("RGB"); ImageDraw.Draw(im).text((8, 8), f"t={t}", fill=(255, 80, 80)); ims.append(im); os.remove(p)
w, h = ims[0].size
cols = 2; rows = (len(ims) + 1) // 2
sheet = Image.new("RGB", (w * cols, h * rows))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % cols) * w, (i // cols) * h))
sheet.save(out)
