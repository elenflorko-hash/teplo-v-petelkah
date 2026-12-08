import cv2
import numpy as np
from PIL import Image

SRC = "images/клубок 4.png"
OUT = "images/hero-yarn.png"
H = 606
PAD = 26


def main():
    img = Image.open(SRC).convert("RGB")
    img = img.resize((round(img.width * H / img.height), H), Image.LANCZOS)
    a = np.asarray(img)
    sat = a.max(axis=2).astype(np.int32) - a.min(axis=2).astype(np.int32)

    hi = (sat > 55).astype(np.uint8)
    hi = cv2.morphologyEx(hi, cv2.MORPH_CLOSE,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (11, 11)))
    bridge = cv2.morphologyEx(hi, cv2.MORPH_CLOSE,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (45, 45)))

    contours, _ = cv2.findContours(bridge, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    solid = np.zeros_like(bridge)
    cv2.drawContours(solid, [c for c in contours if cv2.contourArea(c) > 30], -1, 1, -1)
    holes = 1 - solid
    h, w = solid.shape
    mask = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(holes, mask, (0, 0), 0)
    solid |= holes

    solid = cv2.erode(solid, np.ones((3, 3), np.uint8))
    alpha = cv2.GaussianBlur(solid * 255, (0, 0), 2.0)

    out = Image.fromarray(np.dstack([a, alpha]).astype(np.uint8), "RGBA")
    ys, xs = np.where(alpha > 8)
    box = (max(xs.min() - PAD, 0), max(ys.min() - PAD, 0),
           min(xs.max() + PAD + 1, out.width), min(ys.max() + PAD + 1, out.height))
    out = out.crop(box)
    out.save(OUT, optimize=True)

    prev = Image.new("RGB", out.size, (250, 246, 242))
    prev.paste(out, (0, 0), out)
    prev.save("outputs/_preview_v6.png")
    print(f"saved {OUT}: {out.width}x{out.height}")


main()
