#!/usr/bin/env python3
"""
English title logo (user, 2026-12-21: "redraw both"): タイピング -> TYPING and 計画 -> PROJECT on the
Typing E Keikaku logo (ET_S member ET2S004, atlas work/atlas/ET_S/ET2S004.png), in the logo's own style;
the Evangelion series logo (on ET2S002) is kept.

  TYPING : slanted, cyan-blue gradient, white outline, black drop shadow (like the katakana). The katakana
           overlapped the top-left of the big E; that part of the E (yellow rim + blue fill, slope 1 px per
           row) is redrawn first, then TYPING goes over it as the katakana did.
  PROJECT: upright, blue-to-white gradient, white outline (like the kanji), on the dark panel (kanji area
           refilled from its border).

  python tools/titlelogo.py            -> script/pics/ET_S/ET2S004.png (used by tools/build.py)
  python tools/titlelogo.py preview    -> also work/pics_preview/titlelogo.png (before | after, 2x)
"""
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import picedit  # noqa: E402

SRC = os.path.join(REPO, "work", "atlas", "ET_S", "ET2S004.png")
DST = os.path.join(REPO, "script", "pics", "ET_S", "ET2S004.png")
S = 4  # supersampling

YELLOW = (240, 200, 16)
WHITE = (248, 248, 248)
SHADOW = (16, 16, 16)


def text_mask(text, var, cap, shear=0.0, track=0, xscale=1.0):
    """Hard-edged-ready coverage mask (float 0..1, supersampled S x) of `text`, cap height `cap` px."""
    size = int(cap * S / 0.70)
    f = picedit.font(var, size)
    x0, y0, x1, y1 = f.getbbox(text)
    w = x1 - x0 + track * S * (len(text) - 1) + 8 * S
    h = y1 - y0 + 8 * S
    im = Image.new("L", (w + int(h * shear) + 8 * S, h), 0)
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    x = 4 * S + int(h * shear)
    for ch in text:
        d.text((x - x0, 4 * S - y0), ch, font=f, fill=255)
        x += f.getlength(ch) + track * S
    if shear:
        im = im.transform(im.size, Image.AFFINE, (1, shear, -h * shear, 0, 1, 0), Image.BICUBIC)
    x0, y0, x1, y1 = im.getbbox()
    im = im.crop((x0, y0, x1, y1))
    if xscale != 1.0:
        im = im.resize((int(im.width * xscale), im.height), Image.LANCZOS)
    x0, y0, x1, y1 = 0, 0, im.width, im.height
    pad = 5 * S                               # room for the outline grown around it
    return im.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad))


def down(mask_ss):
    """Supersampled L mask -> coverage at 1x (float array)."""
    w, h = mask_ss.size
    w2, h2 = (w + S - 1) // S, (h + S - 1) // S
    big = Image.new("L", (w2 * S, h2 * S), 0)
    big.paste(mask_ss, (0, 0))
    return np.asarray(big.resize((w2, h2), Image.BOX), dtype=float) / 255.0


def grow(mask_ss, px):
    return mask_ss.filter(ImageFilter.MaxFilter(2 * px * S + 1))


def put(arr, cov, colour, x, y, thr=0.5):
    """Paint `colour` where coverage >= thr (hard edges: the logo has no partial alpha)."""
    if x < 0:
        cov, x = cov[:, -x:], 0
    if y < 0:
        cov, y = cov[-y:], 0
    h, w = cov.shape
    sub = arr[y:y + h, x:x + w]
    m = cov[:sub.shape[0], :sub.shape[1]] >= thr
    sub[m, :3] = colour
    sub[m, 3] = 255


def put_grad(arr, cov, top, bot, x, y, y_top, y_bot, thr=0.5):
    h, w = cov.shape
    sub = arr[y:y + h, x:x + w]
    m = cov[:sub.shape[0], :sub.shape[1]] >= thr
    ys = np.arange(sub.shape[0])[:, None] + y
    t = np.clip((ys - y_top) / max(1, y_bot - y_top), 0, 1)
    col = np.array(top, float)[None, None] * (1 - t[..., None]) + np.array(bot, float)[None, None] * t[..., None]
    col = np.broadcast_to(col, sub.shape[:2] + (3,))
    sub[m, :3] = col[m].round()
    sub[m, 3] = 255


def redraw_e_corner(arr, orig):
    """The katakana covered the E's top-left (rows 78-99, x up to ~222). Rebuild it: left rim
    x = 229 - y .. +10 and top rim rows 78-86 yellow; the fill blue copied down the column from row 100
    (the first row the katakana did not touch). The katakana's shadow left of the rim (to row 110) goes."""
    for y in range(78, 111):
        xl = 229 - y
        arr[y, :xl] = 0
        if y >= 100:
            continue
        for x in range(xl, 223):
            if x < xl + 11 or y <= 86:
                arr[y, x] = YELLOW + (255,)
            else:
                arr[y, x] = orig[100, x]


def fill_panel(arr, x0, y0, x1, y1):
    """Refill the kanji area of the dark panel from its border (smooth diffusion)."""
    reg = arr[y0:y1, x0:x1].astype(float)
    h, w = reg.shape[:2]
    known = np.zeros((h, w), bool)
    known[0], known[-1], known[:, 0], known[:, -1] = True, True, True, True
    lum = reg[..., :3].mean(2)
    known &= lum < 150                        # the kanji's white outline on the edge is not panel
    img = reg.copy()
    img[~known] = 0
    while not known.all():
        acc = np.zeros_like(img)
        n = np.zeros((h, w))
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            k = np.roll(known, (dy, dx), (0, 1))
            acc += np.roll(img, (dy, dx), (0, 1)) * k[..., None]
            n += k
        upd = ~known & (n > 0)
        img[upd] = acc[upd] / n[upd][:, None]
        known |= upd
    img[..., 3] = 255
    arr[y0:y1, x0:x1] = img.round().astype(arr.dtype)


def build():
    orig = np.array(Image.open(SRC).convert("RGBA"))
    arr = orig.copy()

    # --- TYPING ---------------------------------------------------------------------------------------
    arr[0:78, 0:262] = 0                      # the katakana (nothing else lives above the E)
    arr[78:100, 0:100] = 0
    redraw_e_corner(arr, orig)
    m = text_mask("TYPING", "C:/Windows/Fonts/ariblk.ttf", cap=70, shear=0.45, track=1)
    room = (240 + 10) * S                     # x 11..251 plus the mask's padding
    if m.width > room:
        m = m.resize((room, int(m.height * room / m.width)), Image.LANCZOS)
    tall = (66 + 10) * S                      # letters ~66 px tall, like the katakana (stretched, not wider)
    if m.height < tall:
        m = m.resize((m.width, tall), Image.LANCZOS)
    edge = grow(m, 3)
    cov_f, cov_e = down(m), down(edge)
    h, w = cov_e.shape
    x, y = 6 + (250 - w) // 2, max(0, 98 - h)
    put(arr, cov_e, SHADOW, x - 5, y + 6)     # drop shadow (down-left, like the katakana)
    put(arr, cov_e, WHITE, x, y)
    put_grad(arr, cov_f, (16, 144, 216), (16, 100, 184), x, y, y + 6, y + h - 6)

    # --- PROJECT --------------------------------------------------------------------------------------
    fill_panel(arr, 203, 192, 349, 267)
    m = text_mask("PROJECT", b"Bold Condensed", cap=55, track=1, xscale=0.58)
    edge = grow(m, 3)
    cov_f, cov_e = down(m), down(edge)
    h, w = cov_e.shape
    if w - 4 > 142:
        raise SystemExit(f"PROJECT is {w - 4} px wide with its outline, room for 142")
    x, y = 205 + (142 - w) // 2, 195 + (70 - h) // 2
    put(arr, cov_e, WHITE, x, y)
    put_grad(arr, cov_f, (40, 96, 168), (240, 240, 248), x, y, y + 4, y + h - 4)

    os.makedirs(os.path.dirname(DST), exist_ok=True)
    out = Image.fromarray(arr, "RGBA")
    out.save(DST)
    print("wrote", DST)
    return Image.fromarray(orig, "RGBA"), out


def main(argv):
    before, after = build()
    if argv and argv[0] == "preview":
        box = (0, 0, 380, 300)
        W, H = box[2] * 2, box[3] * 2
        P = Image.new("RGBA", (W * 2 + 8, H), (90, 40, 90, 255))
        for i, im in enumerate((before, after)):
            bg = Image.new("RGBA", im.size, (120, 60, 120, 255))
            bg.alpha_composite(im)
            P.paste(bg.crop(box).resize((W, H), Image.NEAREST), (i * (W + 8), 0))
        p = os.path.join(REPO, "work", "pics_preview", "titlelogo.png")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        P.save(p)
        print("preview", p)


if __name__ == "__main__":
    main(sys.argv[1:])
