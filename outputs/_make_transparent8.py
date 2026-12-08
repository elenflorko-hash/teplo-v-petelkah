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

    fg = ((grad > 25) | (sat > 70)).astype(np.uint8)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE,
                          cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))

    contours, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    solid = np.zeros_like(fg)
    cv2.drawContours(solid, [c for c in contours if cv2.contourArea(c) > 200], -1, 1, -1)

    holes = 1 - solid
    h, w = solid.shape
    mask = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(holes, mask, (0, 0), 0)
    solid |= holes

    flat = ((grad < 10) & (sat < 50)).astype(np.uint8)
    flat = cv2.dilate(flat, np.ones((3, 3), np.uint8))
    border_flat = flat.copy()
    mask2 = np.zeros((h + 2, w + 2), np.uint8)
    for seed in [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]:
        if border_flat[seed[1], seed[0]]:
            cv2.floodFill(border_flat, mask2, seed, 0)
    solid &= 1 - (flat - border_flat)

    n, lab = cv2.connectedComponents(solid)
    big = 1 if n < 2 else max(range(1, n), key=lambda i: (lab == i).sum())
    big_mask = (lab == big).astype(np.uint8)
    rest = solid & 1 - big_mask
    solid = big_mask | rest

    strand = ((sat > 70) | (grad > 25)).astype(np.uint8)
    strand = cv2.morphologyEx(strand, cv2.MORPH_CLOSE,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    strand = cv2.morphologyEx(strand, cv2.MORPH_OPEN,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    Y0, Y1 = 400, 445
    wgt = np.clip((np.arange(solid.shape[0])[:, None] - Y0) / (Y1 - Y0), 0, 1)
    solid = solid * (1 - wgt) + strand * wgt

    solid_bin = (solid > 0.5).astype(np.uint8)
    n2, lab2, stats2, cents2 = cv2.connectedComponentsWithStats(solid_bin)
    for i in range(1, n2):
        if stats2[i, cv2.CC_STAT_AREA] < 400 and cents2[i][1] > 440:
            solid[lab2 == i] = 0

    alpha = solid * 255
    alpha[alpha < 80] = 0
    alpha = cv2.GaussianBlur(alpha, (0, 0), 1.3)

    out = Image.fromarray(np.dstack([a, alpha]).astype(np.uint8), "RGBA")
    ys, xs = np.where(alpha > 8)
    box = (max(xs.min() - PAD, 0), max(ys.min() - PAD, 0),
           min(xs.max() + PAD + 1, out.width), min(ys.max() + PAD + 1, out.height))
    out = out.crop(box)
    out.save(OUT, optimize=True)

    for name, col in [("A", (242, 234, 225)), ("B", (250, 246, 242))]:
        prev = Image.new("RGB", out.size, col)
        prev.paste(out, (0, 0), out)
        prev.save(f"outputs/_preview_v8_{name}.png")
    print(f"saved {OUT}: {out.width}x{out.height}")


main()
