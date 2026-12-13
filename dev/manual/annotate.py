# WebSnex — annotazioni delle immagini del manuale: cornice, numero e freccia su ogni controllo indicato.
"""python annotate.py <cartella con le .png grezze e i .json> <cartella di destinazione>"""
from __future__ import annotations

import json
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

RED = (255, 64, 64)
WHITE = (255, 255, 255)
R = 15                       # raggio del numero
GAP = 38                     # distanza del numero dalla cornice
FONT = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 17)


def overlap(a, b) -> float:
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0


def _inside(p, b) -> bool:
    return b[0] < p[0] < b[2] and b[1] < p[1] < b[3]


def place(box, size, taken, others, arrows):
    """Posizione del numero attorno alla cornice: fuori dalle altre cornici e dai numeri già messi, con una
    freccia che non attraversa altri controlli segnati. Se non c'è spazio, il numero va sull'angolo."""
    x0, y0, x1, y1 = box
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    W, H = size
    cands = []
    for d in (GAP, GAP + 26, GAP + 52):
        cands += [("l", x0 - d, cy), ("t", x0 + min(30, (x1 - x0) / 2), y0 - d), ("r", x1 + d, cy),
                  ("b", x0 + min(30, (x1 - x0) / 2), y1 + d), ("tl", x0 - d * 0.75, y0 - d * 0.75),
                  ("tr", x1 + d * 0.75, y0 - d * 0.75), ("bl", x0 - d * 0.75, y1 + d * 0.75),
                  ("br", x1 + d * 0.75, y1 + d * 0.75)]
    corner = [("c", x0 + R - 2, y0 + R - 2), ("c", x1 - R + 2, y0 + R - 2)]
    best, best_score = None, None
    for i, (side, x, y) in enumerate(cands + corner):
        c = (x - R, y - R, x + R, y + R)
        score = i * 2.0 + (400 if side == "c" else 0)
        if c[0] < 2 or c[1] < 2 or c[2] > W - 2 or c[3] > H - 2:
            score += 100000
        score += sum(overlap(c, (t[0] - 6, t[1] - 6, t[2] + 6, t[3] + 6)) for t in taken) * 50
        score += sum(overlap(c, o) for o in others) * 30
        if side != "c":
            ex, ey = edge_point(box, x, y)
            for k in range(1, 10):
                p = (x + (ex - x) * k / 10, y + (ey - y) * k / 10)
                score += sum(600 for o in others if _inside(p, o))
                score += sum(600 for a in arrows if _near_segment(p, a))
        if best_score is None or score < best_score:
            best, best_score = (x, y, side), score
    return best


def _near_segment(p, seg, tol=6) -> bool:
    (ax, ay), (bx, by) = seg
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    if L == 0:
        return False
    t = max(0, min(1, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L))
    qx, qy = ax + t * dx, ay + t * dy
    return (p[0] - qx) ** 2 + (p[1] - qy) ** 2 < tol * tol


def edge_point(box, x, y):
    """Punto della cornice verso cui punta la freccia."""
    x0, y0, x1, y1 = box
    px, py = min(max(x, x0), x1), min(max(y, y0), y1)
    if x0 < x < x1 and y0 < y < y1:
        return x0, (y0 + y1) / 2
    return px, py


def arrow(d, a, b):
    d.line([a, b], fill=RED, width=3)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    L = 11
    p1 = (b[0] - L * math.cos(ang - 0.45), b[1] - L * math.sin(ang - 0.45))
    p2 = (b[0] - L * math.cos(ang + 0.45), b[1] - L * math.sin(ang + 0.45))
    d.polygon([b, p1, p2], fill=RED)


def annotate(src_png: str, meta: dict, dst_png: str) -> None:
    im = Image.open(src_png).convert("RGB")
    marks = meta.get("marks", [])
    if not marks:
        im.save(dst_png, optimize=True)
        return
    pad = 46
    big = Image.new("RGB", (im.width + 2 * pad, im.height + 2 * pad), (14, 17, 22))
    big.paste(im, (pad, pad))
    d = ImageDraw.Draw(big)
    boxes = [[b + pad for b in m["box"]] for m in marks]
    taken, arrows = [], []
    for m, box in zip(marks, boxes):
        box = [box[0] - 3, box[1] - 3, box[2] + 3, box[3] + 3]
        d.rounded_rectangle(box, radius=5, outline=RED, width=3)
    for m, box in zip(marks, boxes):
        box = [box[0] - 3, box[1] - 3, box[2] + 3, box[3] + 3]
        others = [[b[0] - 3, b[1] - 3, b[2] + 3, b[3] + 3] for b in boxes if b is not m and b != box[:0]]
        others = [o for o, b in zip(others, boxes) if b is not None and [b[0] - 3, b[1] - 3, b[2] + 3, b[3] + 3] != box]
        x, y, side = place(box, big.size, taken, others, arrows)
        if side != "c":
            ex, ey = edge_point(box, x, y)
            dist = math.hypot(ex - x, ey - y)
            if dist > R + 4:
                sx, sy = x + (ex - x) * R / dist, y + (ey - y) * R / dist
                arrow(d, (sx, sy), (ex, ey))
                arrows.append(((sx, sy), (ex, ey)))
        d.ellipse((x - R, y - R, x + R, y + R), fill=RED, outline=WHITE, width=2)
        t = str(m["n"])
        tw = d.textlength(t, font=FONT)
        d.text((x - tw / 2, y - 12), t, font=FONT, fill=WHITE)
        taken.append((x - R, y - R, x + R, y + R))
    big.save(dst_png, optimize=True)


def main(src: str, dst: str) -> None:
    os.makedirs(dst, exist_ok=True)
    for name in sorted(os.listdir(src)):
        if not name.endswith(".png"):
            continue
        meta_path = os.path.join(src, name[:-4] + ".json")
        meta = json.load(open(meta_path, encoding="utf-8")) if os.path.isfile(meta_path) else {}
        annotate(os.path.join(src, name), meta, os.path.join(dst, name))
        print(name, len(meta.get("marks", [])))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
