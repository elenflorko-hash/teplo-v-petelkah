import cv2
import numpy as np
from PIL import Image

im = Image.open("images/клубок.png").convert("RGB")
a = np.asarray(im)
h, w = a.shape[:2]
hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
sat = a.max(axis=2).astype(np.int32) - a.min(axis=2).astype(np.int32)
lum = a.max(axis=2).astype(np.int32)

# strand inpaint
pts = np.array([[587, 190], [580, 202], [572, 222], [562, 248], [553, 275], [547, 301]], np.int32)
band = np.zeros((h, w), np.uint8)
cv2.polylines(band, [pts], False, 255, 15)
mask = cv2.bitwise_and(band, (hsv[:, :, 1] > 20).astype(np.uint8) * 255)
mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
a = cv2.inpaint(a, mask, 6, cv2.INPAINT_TELEA)

sat = a.max(axis=2).astype(np.int32) - a.min(axis=2).astype(np.int32)
lum = a.max(axis=2).astype(np.int32)
protect = cv2.dilate((sat > 60).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))

# brown vignette stains on the right edge (outside shadow zone)
stains = np.zeros((h, w), np.uint8)
stains[60:355, 560:638] = 1
bad = ((sat > 22) & (lum < 218)).astype(np.uint8) & stains
bad = cv2.bitwise_and(bad, 1 - protect)
bad = cv2.dilate(bad, np.ones((5, 5), np.uint8))
bad = cv2.GaussianBlur(bad, (0, 0), 4)
paper = np.asarray(Image.new("RGB", (w, h), (252, 250, 245)), np.float64)
a = a * (1 - bad[..., None] / 255.0) + paper * (bad[..., None] / 255.0)
a = np.clip(a, 0, 255).astype(np.uint8)

# crop: keep shadow (right crop only 18)
c = Image.fromarray(a).crop((50, 50, w - 18, h - 50))
cw, chh = c.size
P = 90
canvas = Image.new("RGB", (cw + 2 * P, chh + 2 * P), (252, 250, 245))
canvas.paste(c, (P, P))
# dissolve content borders into paper (cos ramp, 50 px)
F = 50
arr = np.asarray(canvas).astype(np.float64)
for x in range(F):
    e = 0.5 - 0.5 * np.cos(np.pi * x / F)  # 0 at border -> 1 inside
    col = P + x
    arr[:, col, :] = arr[:, col, :] * e + paper * (1 - e)
    col = P + cw - 1 - x
    arr[:, col, :] = arr[:, col, :] * e + paper * (1 - e)
for y in range(F):
    e = 0.5 - 0.5 * np.cos(np.pi * y / F)
    row = P + y
    arr[row, :, :] = arr[row, :, :] * e + paper * (1 - e)
    row = P + chh - 1 - y
    arr[row, :, :] = arr[row, :, :] * e + paper * (1 - e)
Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save("outputs/_prep_yarn.png")
print("prep ready", canvas.size)
