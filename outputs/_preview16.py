import cv2
import numpy as np

img = cv2.imread("images/hero-yarn.png", cv2.IMREAD_UNCHANGED)
h, w = img.shape[:2]
circle = (245, 236, 228)


def over(fg, bg_color):
    a = fg[:, :, 3:4].astype(np.float32) / 255.0
    b = np.full((fg.shape[0], fg.shape[1], 3), bg_color, np.float32)
    return (fg[:, :, :3] * a + b * (1 - a)).astype(np.uint8)


def zoom(name, x, y, s, scale=4):
    crop = over(img, circle)[y:y + s, x:x + s]
    crop = cv2.resize(crop, (s * scale, s * scale), cv2.INTER_NEAREST)
    cv2.imwrite(f"outputs/_v16_zoom_{name}.png", crop)


zoom("left", 60, 200, 160)
zoom("top", 200, 40, 160)
zoom("right", 380, 200, 160)
zoom("bottom", 120, 400, 200)

for tag, px in (("x1", 600), ("x2", 270)):
    canvas = np.full((px + 60, px + 60, 3), 255, np.uint8)
    d = px
    cv2.circle(canvas, ((px + 60) // 2, (px + 60) // 2), d // 2, circle, -1)
    iv = int(d * 0.9)
    resized = cv2.resize(img, (iv, iv), cv2.INTER_AREA)
    cx, cy = (px + 60) // 2, (px + 60) // 2
    x0, y0 = cx - iv // 2, cy - iv // 2
    region = canvas[y0:y0 + iv, x0:x0 + iv]
    a = resized[:, :, 3:4].astype(np.float32) / 255.0
    canvas[y0:y0 + iv, x0:x0 + iv] = (resized[:, :, :3] * a + region * (1 - a)).astype(np.uint8)
    cv2.imwrite(f"outputs/_v16_site_{tag}.png", canvas)

print("done")
