import math

import cv2
import numpy as np
from PIL import Image, ImageFilter

SRC = "images/клубок 4.png"
OUT = "images/hero-yarn.png"
FRAME = (247, 239, 231)
BUMP = (6, -4, -12)
CH = 606
CW = round(CH * 4 / 3)
CIRCLE_MARGIN = 62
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
    ys, xs = np.where(solid)
    r_max = np.hypot(xs - sw / 2, ys - CH / 2).max()
    s = min(1.0, (CH / 2 - CIRCLE_MARGIN) / r_max)
    pw, ph = round(sw * s), round(CH * s)
    if s < 1.0:
        photo = photo.resize((pw, ph), Image.LANCZOS)
        alpha, solid = subject_alpha(photo)
        ys, xs = np.where(solid)

    a = np.asarray(photo, dtype=np.float64)
    m = alpha[..., None] / 255.0

    t = target_gradient(ph)
    bx0, bx1 = xs.min(), xs.max()
    by1 = ys.max()
    bw, bh = bx1 - bx0, ys.max() - ys.min()

    shadow = np.zeros((ph, pw), np.uint8)
    cv2.ellipse(shadow, (int((bx0 + bx1) / 2), int(by1 - bh * 0.03)),
                (int(bw * 0.62), max(18, int(bh * 0.06))), 0, 0, 360, 255, -1)
    sigma = max(1, round(22 * s))
    shade = cv2.GaussianBlur(shadow, (0, 0), sigma)[..., None] / 255.0 * SHADE
    tone = np.asarray(SHADOW_TONE, dtype=np.float64)[None, None, :]
    bg = t * (1.0 - shade) + t * tone * shade

    clean = np.clip(a * m + bg * (1.0 - m), 0, 255).astype(np.uint8)
    photo = Image.fromarray(clean)
    offx, offy = (CW - pw) // 2, (CH - ph) // 2

    t_full = target_gradient(CH)
    canvas_np = np.repeat(t_full, CW, axis=1)

    for x_start, x_end, left in ((0, offx, True), (offx + pw, CW, False)):
        span = x_end - x_start
        if span <= 1:
            continue
        x = np.arange(x_start, x_end)
        if left:
            e = 0.5 - 0.5 * np.cos(np.pi * (x + 1) / span)
        else:
            e = 0.5 + 0.5 * np.cos(np.pi * (x - x_start) / span)
        canvas_np[:, x_start:x_end, :] = (
            np.asarray(FRAME)[None, None, :] * (1 - e)[None, :, None]
            + t_full * e[None, :, None]
        )

    canvas = Image.fromarray(np.rint(np.clip(canvas_np, 0, 255)).astype(np.uint8))
    canvas.paste(photo, (offx, offy))

    canvas.save(OUT, optimize=True)
    print(f"saved {OUT}: {canvas.width}x{canvas.height}, scale={s:.3f}")
    rr = np.hypot(xs + offx - CW / 2, ys + offy - CH / 2).max()
    print(f"subject max radius from center: {rr:.1f} (circle fits at {CH / 2:.0f})")
    for name, xy in {"TL": (0, 0), "TR": (CW - 1, 0), "BL": (0, CH - 1), "BR": (CW - 1, CH - 1)}.items():
        print(name, "#%02X%02X%02X" % canvas.getpixel(xy))


if __name__ == "__main__":
    main()
