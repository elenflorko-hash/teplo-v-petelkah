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
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    grad = cv2.morphologyEx(g, cv2.MORPH_GRADIENT,
                            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    texture = (grad > 6)
    fg = (texture | (sat > 55)).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))

    contours, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    solid = np.zeros_like(fg)
    cv2.drawContours(solid, [c for c in contours if cv2.contourArea(c) > 60], -1, 1, -1)
    solid |= (sat > 55).astype(np.uint8)

    holes = 1 - solid
    h, w = solid.shape
    mask = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(holes, mask, (0, 0), 0)
    solid |= holes

    solid = cv2.morphologyEx(solid, cv2.MORPH_OPEN,
                             cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)))
    alpha = cv2.GaussianBlur(solid * 255, (0, 0), 1.6)

    out = Image.fromarray(np.dstack([a, alpha]).astype(np.uint8), "RGBA")
    ys, xs = np.where(alpha > 8)
    box = (max(xs.min() - PAD, 0), max(ys.min() - PAD, 0),
           min(xs.max() + PAD + 1, out.width), min(ys.max() + PAD + 1, out.height))
    out = out.crop(box)
    out.save(OUT, optimize=True)

    prev = Image.new("RGB", out.size, (250, 246, 242))
    prev.paste(out, (0, 0), out)
    prev.save("outputs/_preview_v7.png")
    prev.crop((280, 40, 526, 300)).resize((492, 520), Image.NEAREST).save("outputs/_bite_zoom_v7.png")
    print(f"saved {OUT}: {out.width}x{out.height}")


main()
