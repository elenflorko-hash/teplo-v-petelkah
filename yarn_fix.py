import math

import numpy as np
from PIL import Image, ImageFilter

SRC = "images/клубок 4.png"
OUT = "images/hero-yarn.png"
FRAME = (247, 239, 231)
BUMP = (6, -4, -12)
CH = 606
CW = round(CH * 4 / 3)
FEATHER_SIDE = 36
TOP_BAND = 56
BOTTOM_BAND = 64


def clean_background(photo):
    a = np.asarray(photo, dtype=np.float64)
    h, w = a.shape[:2]

    big_blur = np.asarray(
        photo.filter(ImageFilter.GaussianBlur(50)), dtype=np.float64
    )
    diff = np.abs(a - big_blur).max(axis=2)

    sat = a.max(axis=2) - a.min(axis=2)
    m_diff = np.clip((diff - 14) / 18, 0, 1)
    m_sat = np.clip((sat - 12) / 18, 0, 1)
    m = np.maximum(m_diff, m_sat)
    mask = Image.frombytes("L", (w, h), (m * 255).astype(np.uint8))
    mask = mask.filter(ImageFilter.GaussianBlur(6))
    m = np.asarray(mask, dtype=np.float64)[..., None] / 255.0

    bump = np.sin(math.pi * np.arange(h) / (h - 1))[:, None]
    bump_rgb = np.asarray(BUMP, dtype=np.float64)
    t = np.asarray(FRAME, dtype=np.float64)[None, None, :] + bump_rgb[None, None, :] * bump[:, None, :]
    out = a * m + t * (1.0 - m)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def smooth_edge_colors(photo, side):
    x0 = 10 if side == "left" else photo.width - 30
    strip = photo.crop((x0, 0, x0 + 20, photo.height))
    strip = strip.resize((1, photo.height), Image.BILINEAR)
    strip = strip.resize((1, photo.height // 12), Image.BILINEAR)
    strip = strip.filter(ImageFilter.GaussianBlur(3))
    strip = strip.resize((1, photo.height), Image.BILINEAR)
    return [strip.getpixel((0, y)) for y in range(photo.height)]


def build_side_band(band_w, cols, left, x0, anchor, span):
    data = bytearray()
    for y in range(CH):
        c = cols[y]
        for i in range(band_w):
            x = x0 + i
            if left:
                t = min(1.0, (x + 1) / (anchor + 1))
            else:
                t = min(1.0, (CW - x) / (span + 1))
            e = 0.5 + 0.5 * math.cos(math.pi * t)
            data += bytes(
                round(c[k] + (FRAME[k] - c[k]) * e) for k in range(3)
            )
    return Image.frombytes("RGB", (band_w, CH), bytes(data))


def main():
    img = Image.open(SRC).convert("RGB")
    sw = round(img.width * CH / img.height)
    photo = clean_background(img.resize((sw, CH), Image.LANCZOS))
    offx = (CW - sw) // 2

    bg = Image.new("RGB", (CW, CH), FRAME)
    ext = FEATHER_SIDE + 8
    bg.paste(build_side_band(offx + ext, smooth_edge_colors(photo, "left"), True,
                             0, offx, 0), (0, 0))
    right_w = CW - offx - sw
    bg.paste(build_side_band(right_w + ext, smooth_edge_colors(photo, "right"), False,
                             offx + sw - ext, 0, right_w), (offx + sw - ext, 0))

    alpha = bytearray([255] * (sw * CH))
    for y in range(CH):
        row = y * sw
        for x in range(FEATHER_SIDE):
            t = (x + 1) / (FEATHER_SIDE + 1)
            a = round(255 * (0.5 - 0.5 * math.cos(math.pi * t)))
            alpha[row + x] = a
            alpha[row + sw - 1 - x] = a
    photo_alpha = Image.frombytes("L", (sw, CH), bytes(alpha))
    canvas = bg.copy()
    canvas.paste(photo, (offx, 0), photo_alpha)

    v_alpha = bytearray(CW * CH)
    for y in range(CH):
        if y < TOP_BAND:
            t = (y + 1) / (TOP_BAND + 1)
            a = round(255 * (0.5 + 0.5 * math.cos(math.pi * t)))
            v_alpha[y * CW:(y + 1) * CW] = bytes([a] * CW)
        elif y >= CH - BOTTOM_BAND:
            t = (CH - y) / (BOTTOM_BAND + 1)
            a = round(255 * (0.5 + 0.5 * math.cos(math.pi * t)))
            v_alpha[y * CW:(y + 1) * CW] = bytes([a] * CW)
    dissolve = Image.frombytes("L", (CW, CH), bytes(v_alpha))
    canvas = Image.composite(Image.new("RGB", (CW, CH), FRAME), canvas, dissolve)

    canvas.save(OUT, optimize=True)
    print(f"saved {OUT}: {canvas.width}x{canvas.height}")
    for name, xy in {"TL": (0, 0), "TR": (CW - 1, 0), "BL": (0, CH - 1), "BR": (CW - 1, CH - 1)}.items():
        print(name, "#%02X%02X%02X" % canvas.getpixel(xy))


if __name__ == "__main__":
    main()
