#!/usr/bin/env python3
"""
Speech balloons drawn into lesson pictures (vertical Japanese in tall white balloons). For each balloon the
inside is found from the picture itself: everything in its box that is not reachable from the transparent
outside, shrunk by a few pixels so the outline stays untouched. That inside is painted white and the English
is lettered over it (short stacked lines, black), clipped to it.

  BALLOONS = {"ARCH/MEMBER": [(box x0, y0, x1, y1), (text rect x0, y0, x1, y1), "English\\nlines", size]}
  render()  -> work/pics_en/<ARCH>/<MEMBER>.png (build.py; a picedit entry for the same picture would be
               overwritten, so balloons start from picedit's output when there is one)
  python -X utf8 tools/balloons.py [MEMBER]   -> render + work/pics_preview/<MEMBER>_balloons.png
"""
import os
import sys
from collections import deque

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import picedit  # noqa: E402

INK = dict(fill=(16, 16, 16, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1)
WHITE = (248, 248, 248, 255)
SHRINK = 3

BALLOONS = {
    # Lesson 2, Misato's reactions
    "ET_M/ET2M004": [
        ((630, 0, 745, 195), (655, 40, 720, 160), "All\nright!", 17),
        ((0, 233, 135, 452), (16, 250, 84, 430), "Okay,\nlet's\ngive it\nour all!", 16),
        ((135, 233, 232, 385), (176, 250, 222, 365), "Oh\nno...", 15),
        ((232, 233, 410, 470), (280, 290, 352, 420), "Argh!\nWhy?!", 17),
        ((410, 233, 560, 452), (452, 250, 526, 430), "This\nfeels\nkinda\nbad...", 16),
        ((535, 233, 655, 420), (582, 250, 638, 400), "Mmm,\nthis\nfeels\ngreat!", 15),
        ((650, 233, 745, 390), (692, 250, 735, 372), "Piece\nof\ncake!", 14),
    ],
    # Lesson 3, Misato and Gendo
    "ET_M/ET3M006": [
        ((628, 0, 745, 258), (646, 40, 704, 215), "Nice\none,\nAsuka!", 17),
        ((0, 236, 104, 460), (22, 262, 90, 430), "Okay,\nlet's\ngive it\nour all!", 16),
        ((104, 236, 190, 430), (116, 262, 176, 400), "You\ndid\nit!", 17),
        ((190, 236, 304, 425), (206, 258, 290, 395), "Thanks,\nRei.", 17),
        ((304, 236, 420, 460), (320, 262, 404, 430), "Stay\ncalm,\nRei.", 17),
        ((420, 236, 534, 425), (440, 258, 522, 395), "Look\naround\nyou\nmore.", 16),
        ((580, 250, 700, 420), (598, 282, 680, 395), "Don't\nyou\nwant to\ndo this?", 15),
    ],
    # Lesson 6, Ritsuko / Maya (MAGI)
    "ET_M/ET6M005": [
        ((440, 0, 528, 196), (454, 30, 514, 170), "Good\nwork.", 17),
        ((533, 0, 700, 182), (556, 28, 684, 160), "Heh,\nthanks.\nThat's a\nbig help.", 18),
        ((485, 170, 576, 336), (504, 200, 560, 310), "What a\ncome-\nback!", 14),
        ((575, 160, 668, 308), (594, 190, 652, 284), "How\nannoy-\ning.", 14),
        ((468, 334, 562, 472), (488, 362, 546, 446), "How\npath-\netic.", 14),
        ((588, 348, 655, 448), (598, 368, 646, 432), "Absurd.", 13),
        ((222, 238, 440, 480), (272, 280, 410, 428), "Melchior\nhas been\nreprogrammed\nby the Angel!", 17),
    ],
    # Lesson 4, Asuka (one balloon per picture)
    "ET_M/ET4M008": [((500, 38, 702, 372), (546, 92, 692, 292), "Come on,\nbring\nit on!", 27)],
    "ET_M/ET4M009": [((500, 30, 680, 305), (520, 70, 664, 270), "Well,\nthat's how\nit's done.", 25)],
    "ET_M/ET4M010": [((560, 0, 768, 420), (636, 70, 762, 320),
                      "{#e81818}Idiot!{#}\nWhat\nare you\ndoing?!", 27)],
}


def outside_mask(alpha):
    """Transparent pixels connected to the picture border or to any transparent pixel (4-neighbour fill
    from every transparent pixel on the border, then from every remaining transparent pixel too: all
    transparent areas count as outside)."""
    return alpha == 0


def component(mask, seed):
    h, w = mask.shape
    keep = np.zeros_like(mask)
    q = deque([seed])
    keep[seed] = True
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not keep[ny, nx]:
                keep[ny, nx] = True
                q.append((ny, nx))
    return keep


def inside(arr, box, seed):
    x0, y0, x1, y1 = box
    sub = arr[y0:y1, x0:x1]
    out = sub[..., 3] == 0
    h, w = out.shape
    # region not reachable from the box border through transparent pixels = balloon body (+ outline)
    seen = np.zeros_like(out)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if out[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if out[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and out[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    body = component(~seen, (seed[1] - y0, seed[0] - x0))
    for _ in range(SHRINK):
        b = body.copy()
        b[1:, :] &= body[:-1, :]
        b[:-1, :] &= body[1:, :]
        b[:, 1:] &= body[:, :-1]
        b[:, :-1] &= body[:, 1:]
        body = b
    # keep only the white balloon: the biggest part (drops pieces of neighbouring art inside the box)
    return body


def render_one(key, img):
    arr = np.array(img.convert("RGBA"))
    for box, trect, text, size in BALLOONS[key]:
        x0, y0, x1, y1 = box
        tx0, ty0, tx1, ty1 = trect
        body = inside(arr, box, ((tx0 + tx1) // 2, (ty0 + ty1) // 2))
        arr[y0:y1, x0:x1][body] = WHITE
        let = np.array(picedit.lettering(tx1 - tx0, ty1 - ty0, text, INK, "c", vpad=0, size=size, pad=0))
        a = let[..., 3:4].astype(float) / 255
        clip = body[ty0 - y0:ty1 - y0, tx0 - x0:tx1 - x0, None]
        a = a * clip
        reg = arr[ty0:ty1, tx0:tx1, :3].astype(float)
        arr[ty0:ty1, tx0:tx1, :3] = (reg * (1 - a) + let[..., :3] * a).astype(np.uint8)
    return Image.fromarray(arr)


def src_for(key):
    edited = os.path.join(REPO, "work", "pics_en", key + ".png")
    return os.path.join(REPO, "work", "atlas", key + ".png"), edited


def render(keys=None):
    for key in BALLOONS:
        if keys and not any(k in key for k in keys):
            continue
        src, out = src_for(key)
        img = render_one(key, Image.open(src))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img.save(out)


if __name__ == "__main__":
    render(sys.argv[1:])
    for key in BALLOONS:
        if len(sys.argv) > 1 and not any(k in key for k in sys.argv[1:]):
            continue
        a = Image.open(src_for(key)[0]).convert("RGBA")
        b = Image.open(src_for(key)[1]).convert("RGBA")
        s = Image.new("RGBA", (a.width, a.height * 2), (70, 0, 70, 255))
        s.alpha_composite(a, (0, 0))
        s.alpha_composite(b, (0, a.height))
        p = os.path.join(REPO, "work", "pics_preview", key.split("/")[1] + "_balloons.png")
        s.save(p)
        print(p)
