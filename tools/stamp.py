#!/usr/bin/env python3
"""
Lesson 6 results: the red 不合格 ("failed") seal stamp (ET_M/ET6M006, transparent around it) is replaced by
a new one - red frame and FAILED in stacked capitals, tilted like the original. Runs after picedit (which
letters the certificate in the same picture) and works on its output.

  render()  -> updates work/pics_en/ET_M/ET6M006.png
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
KEY = "ET_M/ET6M006"
AREA = (0, 486, 143, 680)          # the stamp only (FAULT starts at x 145)
RED = (240, 40, 56, 255)
TILT = 16                          # degrees, counter-clockwise, as the original
FONT = "C:/Windows/Fonts/bahnschrift.ttf"


def stamp(w, h):
    S = 4
    big = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    fw, fh = 64 * S, 172 * S
    x0, y0 = (w * S - fw) // 2, (h * S - fh) // 2
    d.rectangle((x0, y0, x0 + fw, y0 + fh), outline=RED, width=5 * S)
    f = ImageFont.truetype(FONT, 27 * S)
    try:
        f.set_variation_by_name(b"Bold")
    except Exception:
        pass
    letters = "FAILED"
    pitch = (fh - 16 * S) / len(letters)
    for i, ch in enumerate(letters):
        bx = d.textbbox((0, 0), ch, font=f)
        cx = x0 + fw / 2 - (bx[0] + bx[2]) / 2
        cy = y0 + 8 * S + pitch * i + pitch / 2 - (bx[1] + bx[3]) / 2
        d.text((cx, cy), ch, font=f, fill=RED)
    big = big.rotate(TILT, resample=Image.BICUBIC)
    return big.resize((w, h), Image.LANCZOS)


def render():
    p = os.path.join(REPO, "work", "pics_en", KEY + ".png")
    if not os.path.exists(p):
        p_src = os.path.join(REPO, "work", "atlas", KEY + ".png")
        img = Image.open(p_src).convert("RGBA")
    else:
        img = Image.open(p).convert("RGBA")
    arr = np.array(img)
    x0, y0, x1, y1 = AREA
    arr[y0:y1, x0:x1] = 0
    img = Image.fromarray(arr)
    img.alpha_composite(stamp(x1 - x0, y1 - y0), (x0, y0))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p)

    marks()


# OPTION sound screen: 無 (off) / 有 (on) marks -> a cross and a tick (ET_S/ET5S001)
MARKS_KEY = "ET_S/ET5S001"
MARK_OFF = (492, 2, 516, 21)
MARK_ON = (525, 2, 548, 21)
MARK_INK = (248, 184, 16, 255)


def marks():
    p = os.path.join(REPO, "work", "pics_en", MARKS_KEY + ".png")
    if not os.path.exists(p):
        p = os.path.join(REPO, "work", "atlas", MARKS_KEY + ".png")
    img = Image.open(p).convert("RGBA")
    S = 4
    for box, kind in ((MARK_OFF, "x"), (MARK_ON, "v")):
        x0, y0, x1, y1 = box
        w, h = x1 - x0, y1 - y0
        big = Image.new("RGBA", (w * S, h * S), (16, 16, 16, 255))
        d = ImageDraw.Draw(big)
        lw = 3 * S
        if kind == "x":
            m = 5 * S
            d.line([(m, m), (w * S - m, h * S - m)], fill=MARK_INK, width=lw)
            d.line([(w * S - m, m), (m, h * S - m)], fill=MARK_INK, width=lw)
        else:
            d.line([(4 * S, 10 * S), (9 * S, 15 * S), (19 * S, 4 * S)], fill=MARK_INK, width=lw, joint="curve")
        img.paste(big.resize((w, h), Image.LANCZOS), (x0, y0))
    out = os.path.join(REPO, "work", "pics_en", MARKS_KEY + ".png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    img.save(out)


if __name__ == "__main__":
    render()
