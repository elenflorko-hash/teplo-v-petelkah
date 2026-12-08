import math

import numpy as np
from PIL import Image

SRC = "outputs/_clubok_tight.png"
OUT = "outputs/_clubok_tight2.png"
CH = 606


def main():
    img = Image.open(SRC).convert("RGB")
    photo = img.resize((CH, CH), Image.LANCZOS)
    a = np.asarray(photo)
    sat = a.max(2).astype(int) - a.min(2)
    ys, xs = np.where(sat > 50)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    rs = max(math.hypot(x - cx, y - cy) for x, y in zip(xs[::7], ys[::7]))
    k = (CH / 2 - 22) / rs
    nw = round(CH * k)
    res = photo.resize((nw, nw), Image.LANCZOS)
    canvas = Image.new("RGB", (CH, CH))
    canvas.paste(res, ((CH - nw) // 2, (CH - nw) // 2))
    canvas.save(OUT)
    print(f"scale={k:.3f} subject_r={rs:.0f} -> {k * rs:.0f}")


main()
