import math
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter

SRC = sys.argv[1] if len(sys.argv) > 1 else "images/клубок 4.png"
OUT = "images/hero-yarn.png"
FRAME = (247, 239, 231)
BUMP = (6, -4, -12)
CH = 606
CW = round(CH * 4 / 3)
FEATHER_SIDE = 36
BOTTOM_BAND = 36
SHADE = 0.30
SHADOW_TONE = (0.86, 0.80, 0.74)


def target_gradient(h):
    bump = np.sin(math.pi * np.arange(h) / (h - 1))[:, None]
    bump_rgb = np.asarray(BUMP, dtype=np.float64)
    return (np.asarray(FRAME, dtype=np.float64)[None, None, :]
            + bump_rgb[None, None, :] * bump[:, None, :])


def clean_background(photo):
    a = np.asarray(photo, dtype=np.float64)
    h, w = a.shape[:2]

    big_blur = np.asarray(
        photo.filter(ImageFilter.GaussianBlur(50)), dtype=np.float64
    )
    diff = np.abs(a - big_blur).max(axis=2)
    sat = a.max(axis=2) - a.min(axis=2)
    m = np.maximum(np.clip((diff - 14) / 18, 0, 1),
                   np.clip((sat - 12) / 18, 0, 1))
    mask = Image.frombytes("L", (w, h), (m * 255).astype(np.uint8))
    mask = mask.filter(ImageFilter.GaussianBlur(6))
    m = np.asarray(mask, dtype=np.float64)[..., None] / 255.0

    t = target_gradient(h)
    out = a * m + t * (1.0 - m)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def subject_alpha(photo):
    a = np.asarray(photo)
    h, w = a.shape[:2]
    sat = a.max(axis=2).astype(np.int32) - a.min(axis=2).astype(np.int32)

    ys, xs = np.where(sat > 50)
    x0, x1 = max(xs.min() - 20, 0), min(xs.max() + 20, w - 1)
    y0, y1 = max(ys.min() - 20, 0), min(ys.max() + 20, h - 1)

    mask = np.zeros((h, w), np.uint8)
    bgd = np.zeros((1, 13 * 5), np.float64)
    fgd = np.zeros((1, 13 * 5), np.float64)
    cv2.grabCut(a, mask, (x0, y0, x1 - x0, y1 - y0), bgd, fgd, 4,
                cv2.GC_INIT_WITH_RECT)
    fg = ((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)).astype(np.uint8)

    rescue = (sat > 60).astype(np.uint8)
    rescue = cv2.morphologyEx(rescue, cv2.MORPH_CLOSE,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    fg = fg | rescue

    contours, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL,
                                   cv2.CHAIN_APPROX_SIMPLE)
    solid = np.zeros((h, w), np.uint8)
    cv2.drawContours(solid, [c for c in contours
                             if cv2.contourArea(c) > 15], -1, 1, -1)
    solid = cv2.erode(solid, np.ones((3, 3), np.uint8))
    alpha = cv2.GaussianBlur(solid * 255, (0, 0), 2.2)
    return alpha, solid


def main():
    img = Image.open(SRC).convert("RGB")
    sw = round(img.width * CH / img.height)
    photo = img.resize((sw, CH), Image.LANCZOS)
    photo = clean_background(photo)

    alpha, solid = subject_alpha(photo)
    a = np.asarray(photo, dtype=np.float64)
    m = alpha[..., None] / 255.0

    t = target_gradient(CH)
    ys, xs = np.where(solid)
    bx0, bx1 = xs.min(), xs.max()
    by0, by1 = ys.min(), ys.max()
    bw, bh = bx1 - bx0, by1 - by0

    shadow = np.zeros((CH, sw), np.uint8)
    cv2.ellipse(shadow, (int((bx0 + bx1) / 2), int(by1 - bh * 0.03)),
                (int(bw * 0.62), max(18, int(bh * 0.06))), 0, 0, 360, 255, -1)
    shade = cv2.GaussianBlur(shadow, (0, 0), 22)[..., None] / 255.0 * SHADE
    tone = np.asarray(SHADOW_TONE, dtype=np.float64)[None, None, :]
    bg = t * (1.0 - shade) + t * tone * shade

    clean = np.clip(a * m + bg * (1.0 - m), 0, 255).astype(np.uint8)
    photo = Image.fromarray(clean)
    offx = (CW - sw) // 2

    grad = np.clip(t, 0, 255).astype(np.uint8)
    row = grad[:, 0, :]
    grad_canvas = Image.fromarray(np.dstack([np.tile(row[:, c], (CW, 1)).T for c in range(3)]))
    bg_canvas = grad_canvas.copy()
    ext = FEATHER_SIDE + 8
    bg_canvas.paste(build_side_band(offx + ext, smooth_edge_colors(photo, "left"),
                                    True, 0, offx, 0, t[:, 0, :]), (0, 0))
    right_w = CW - offx - sw
    bg_canvas.paste(build_side_band(right_w + ext, smooth_edge_colors(photo, "right"),
                                    False, offx + sw - ext, 0, right_w, t[:, 0, :]),
                    (offx + sw - ext, 0))
    canvas = bg_canvas.copy()
    canvas.paste(photo, (offx, 0))

    v_alpha = bytearray(CW * CH)
    for y in range(CH):
        if y >= CH - BOTTOM_BAND:
            bt = (CH - y) / (BOTTOM_BAND + 1)
            av = round(255 * (0.5 + 0.5 * math.cos(math.pi * bt)))
            v_alpha[y * CW:(y + 1) * CW] = bytes([av] * CW)
    dissolve = Image.frombytes("L", (CW, CH), bytes(v_alpha))
    canvas = Image.composite(grad_canvas, canvas, dissolve)

    canvas.save(OUT, optimize=True)
    print(f"saved {OUT}: {canvas.width}x{canvas.height}")
    for name, xy in {"TL": (0, 0), "TR": (CW - 1, 0), "BL": (0, CH - 1), "BR": (CW - 1, CH - 1)}.items():
        print(name, "#%02X%02X%02X" % canvas.getpixel(xy))


def smooth_edge_colors(photo, side):
    x0 = 10 if side == "left" else photo.width - 30
    strip = photo.crop((x0, 0, x0 + 20, photo.height))
    strip = strip.resize((1, photo.height), Image.BILINEAR)
    strip = strip.resize((1, photo.height // 12), Image.BILINEAR)
    strip = strip.filter(ImageFilter.GaussianBlur(3))
    strip = strip.resize((1, photo.height), Image.BILINEAR)
    return [strip.getpixel((0, y)) for y in range(photo.height)]


def build_side_band(band_w, cols, left, x0, anchor, span, frame):
    data = bytearray()
    for y in range(CH):
        c = cols[y]
        f = frame[y]
        for i in range(band_w):
            x = x0 + i
            if left:
                tt = min(1.0, (x + 1) / (anchor + 1))
            else:
                tt = min(1.0, (CW - x) / (span + 1))
            e = 0.5 + 0.5 * math.cos(math.pi * tt)
            data += bytes(
                round(c[k] + (f[k] - c[k]) * e) for k in range(3)
            )
    return Image.frombytes("RGB", (band_w, CH), bytes(data))


if __name__ == "__main__":
    main()
