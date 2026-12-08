import sys

import numpy as np
from PIL import Image

sys.path.insert(0, ".")
import yarn_fix

SRC = "outputs/_clubok_tight.png"
OUT = "images/hero-yarn.png"
CH = 606


def main():
    yarn_fix.FRAME = (245, 236, 228)
    img = Image.open(SRC).convert("RGB")
    photo = img.resize((CH, CH), Image.LANCZOS)
    photo = yarn_fix.clean_background(photo)

    alpha, solid = yarn_fix.subject_alpha(photo)
    a = np.asarray(photo, dtype=np.float64)
    m = alpha[..., None] / 255.0

    t = yarn_fix.target_gradient(CH)
    ys, xs = np.where(solid)
    bx0, bx1 = xs.min(), xs.max()
    by0, by1 = ys.min(), ys.max()
    bw, bh = bx1 - bx0, by1 - by0

    shadow = np.zeros((CH, CH), np.uint8)
    cv2 = yarn_fix.cv2
    cv2.ellipse(shadow, (int((bx0 + bx1) / 2), int(by1 - bh * 0.03)),
                (int(bw * 0.62), max(18, int(bh * 0.06))), 0, 0, 360, 255, -1)
    shade = cv2.GaussianBlur(shadow, (0, 0), 22)[..., None] / 255.0 * yarn_fix.SHADE
    tone = np.asarray(yarn_fix.SHADOW_TONE, dtype=np.float64)[None, None, :]
    bg = t * (1.0 - shade) + t * tone * shade

    clean = np.clip(a * m + bg * (1.0 - m), 0, 255).astype(np.uint8)
    out = Image.fromarray(clean)
    out.save(OUT, optimize=True)
    print(f"saved {OUT}: {out.width}x{out.height}")
    for name, xy in {"TL": (2, 2), "TR": (CH - 3, 2), "BL": (2, CH - 3), "BR": (CH - 3, CH - 3)}.items():
        print(name, "#%02X%02X%02X" % out.getpixel(xy))


main()
