#!/usr/bin/env python3
"""
English lettering for the pictures (after Oh My Goddess PS2's tools/pics.py).

script/pictures.json: {"ET_S/ET2S003": {"boxes": [[x0, y0, x1, y1, "English", style?, align?], ...],
                                        "erase": "flat"|"inpaint"|"none", ...}, ...}
  Coordinates are in the member's ATLAS (tools/pics.py atlas: its 256-px strips side by side, work/atlas/).
  Each box is first erased - "flat": filled with the most common colour on the box's border (default);
  "inpaint": filled smoothly from the border inward (gradients, pictures); "none": kept - then the English is
  lettered in it, centred (or "l"/"r"), in Bahnschrift: the widest of Bold / Bold SemiCondensed / Bold
  Condensed that fits, as large as fits. A box may also carry its own options as an 8th item (a dict:
  erase, bg (erase colour [r,g,b,a]), from ([x, y]: copy the box from there first, e.g. the art behind a button), clip ([x0,y0,x1,y1]: only
  that part is changed - for a button cut in two pieces), size, pad, valign "t", fill/edge/shadow colours ...). Lines are split with "\\n"; "{#rrggbb}word{#}" colours a word.
  On import the new pixels take the nearest colours of the picture's own palette (tools/pics.py from_atlas),
  everything else stays byte-identical.

  python -X utf8 tools/picedit.py preview [KEY ...]   -> work/pics_preview/KEY.png (before above after)
  python -X utf8 tools/picedit.py render              -> work/pics_en/<ARCHIVE>/<MEMBER>.png (used by build)
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
TABLE = os.path.join(REPO, "script", "pictures.json")
ATLAS = os.path.join(REPO, "work", "atlas")
OUT = os.path.join(REPO, "work", "pics_en")
FONT = "C:/Windows/Fonts/bahnschrift.ttf"
WIDTHS = [b"Bold", b"Bold SemiCondensed", b"Bold Condensed"]
STYLES = {
    # plain white text with a thin dark edge (help texts on black panels)
    "white": dict(fill=(255, 255, 255, 255), edge=(0, 0, 0, 255), shadow=(0, 0, 0, 0), edgew=1),
    # black text on light grey dialog boxes (memory card)
    "dialog": dict(fill=(16, 16, 16, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    "yellow": dict(fill=(255, 200, 0, 255), edge=(0, 0, 0, 255), shadow=(0, 0, 0, 0), edgew=1),
    # yellow window titles on the brown title bars
    "title": dict(fill=(234, 199, 66, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    # greyed-out button text
    "grey": dict(fill=(148, 148, 148, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    # copyright line on the title screen
    "copy": dict(fill=(248, 248, 248, 255), edge=(16, 16, 16, 255), shadow=(0, 0, 0, 0), edgew=1,
                 font="C:/Windows/Fonts/arialbd.ttf"),
    # blue buttons of the lesson menu (white letters, lighter blue shadow)
    "blue": dict(fill=(248, 248, 248, 255), edge=(0, 0, 0, 0), shadow=(40, 168, 248, 255), edgew=1, soff=1),
    "blue_hi": dict(fill=(248, 248, 248, 255), edge=(0, 0, 0, 0), shadow=(144, 216, 240, 255), edgew=1, soff=1),
    # yellow Back buttons
    "back": dict(fill=(16, 16, 16, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    "back_dim": dict(fill=(96, 96, 16, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    # blue result buttons (white letters, dark blue edge)
    "btn_blue": dict(fill=(248, 248, 248, 255), edge=(24, 56, 128, 255), shadow=(0, 0, 0, 0), edgew=1),
    # "LEFT n" question counters (yellow, dark red edge)
    "counter": dict(fill=(248, 224, 112, 255), edge=(104, 16, 16, 255), shadow=(0, 0, 0, 0), edgew=1),
    # Lesson 3 big orange captions (brown edge)
    "caption": dict(fill=(248, 152, 16, 255), edge=(160, 80, 48, 255), shadow=(0, 0, 0, 0), edgew=2),
    # dark slate letters on Lesson 4's glass counter
    "slate": dict(fill=(72, 80, 104, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    # Lesson 6 MAGI headings (yellow)
    "magi": dict(fill=(248, 184, 16, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    # Lesson 6 MAGI vote labels
    "vote_y": dict(fill=(247, 247, 16, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    "vote_g": dict(fill=(40, 191, 96, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    "vote_r": dict(fill=(247, 40, 15, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    # Key Score tabs: inactive (dark on brown) / active and buttons (black on yellow)
    "tab_dim": dict(fill=(40, 32, 24, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    # light Key Score tab buttons (brown letters)
    "tab_brown": dict(fill=(200, 120, 56, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    # OPTION screen buttons
    "opt_y1": dict(fill=(192, 152, 24, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    "opt_y2": dict(fill=(208, 120, 64, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    "opt_cyan": dict(fill=(248, 248, 248, 255), edge=(16, 144, 240, 255), shadow=(0, 0, 0, 0), edgew=1),
    "btn_dkblue": dict(fill=(16, 48, 232, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    "pagebtn": dict(fill=(136, 192, 224, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    # big lesson captions (letters coloured one by one with {#rrggbb} runs, no edge)
    "plain": dict(fill=(248, 248, 248, 255), edge=(0, 0, 0, 0), shadow=(0, 0, 0, 0), edgew=1),
    # red / pink "Menu" buttons (white letters, dark red edge)
    "menubtn": dict(fill=(248, 248, 248, 255), edge=(183, 56, 56, 255), shadow=(0, 0, 0, 0), edgew=1),
    # title menu buttons: normal / pointer over / pressed / unavailable
    "menu": dict(fill=(248, 160, 24, 255), edge=(16, 16, 16, 255), shadow=(31, 48, 151, 255), edgew=1, soff=2),
    "menu_hi": dict(fill=(247, 247, 16, 255), edge=(16, 16, 16, 255), shadow=(31, 48, 151, 255), edgew=1, soff=2),
    "menu_press": dict(fill=(247, 247, 16, 255), edge=(16, 247, 248, 255), shadow=(16, 247, 248, 255), edgew=1,
                       soff=2),
    "menu_grey": dict(fill=(152, 152, 166, 255), edge=(16, 16, 16, 255), shadow=(0, 0, 0, 255), edgew=1, soff=2),
    "button": dict(fill=(255, 255, 255, 255), edge=(20, 20, 60, 255), shadow=(0, 0, 0, 160), edgew=1),
}
S = 4   # drawn 4x larger, then reduced (smooth edges)


def font(var, size):
    if isinstance(var, str):
        return ImageFont.truetype(var, size)
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_name(var)
    return f


_D = ImageDraw.Draw(Image.new("L", (1, 1)))


def lead(f):
    return int(f.size * 0.18)


def bbox(f, text):
    if "\n" in text:
        return _D.multiline_textbbox((0, 0), text, font=f, align="center", spacing=lead(f))
    return f.getbbox(text)


def fit_font(text, w, h, top=None, widths=None):
    for size in range(min(int(h * 1.05), top or 10 ** 6), 5, -1):
        for var in widths or WIDTHS:
            f = font(var, size)
            x0, y0, x1, y1 = bbox(f, text)
            if x1 - x0 <= w and y1 - y0 <= h:
                return f
    return font(WIDTHS[-1], 6)


COLOR = re.compile(r"\{#([0-9a-fA-F]{6})?\}")


def colour_runs(text):
    """'{#ffa000}LESSON{#} button' -> plain text, [(line, start, end, (r, g, b)), ...] of coloured parts."""
    plain, runs, cur, start = "", [], None, 0
    pos = 0
    for m in COLOR.finditer(text):
        plain += text[pos:m.start()]
        pos = m.end()
        if cur:
            runs.append((start, len(plain), cur))
        cur = tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4)) if m.group(1) else None
        start = len(plain)
    plain += text[pos:]
    if cur:
        runs.append((start, len(plain), cur))
    return plain, runs


def lettering(w, h, text, st, align="c", vpad=1, size=None, pad=1, valign="c"):
    text, runs = colour_runs(text)
    W, H = w * S, h * S
    pad = pad * S
    widths = [st["font"]] if "font" in st else st.get("widths")
    f = fit_font(text, W - 2 * pad, H - 2 * vpad * S, size and size * S, widths)
    x0, y0, x1, y1 = bbox(f, text)
    ox = {"c": (W - (x1 - x0)) // 2 - x0, "l": pad - x0, "r": W - pad - x1}[align]
    oy = (H - (y1 - y0)) // 2 - y0 if valign == "c" else vpad * S - y0
    mask = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(mask)
    al = {"c": "center", "l": "left", "r": "right"}[align]
    if "\n" in text:
        dr.multiline_text((ox, oy), text, font=f, fill=255, align=al, spacing=lead(f))
    else:
        dr.text((ox, oy), text, font=f, fill=255)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ew = st.get("edgew", 1)
    edge = mask.filter(ImageFilter.MaxFilter(2 * S * ew + 1))
    if st["shadow"][3]:
        sh = Image.new("RGBA", (W, H), st["shadow"][:3] + (255,))
        sh.putalpha(edge.point(lambda v: v * st["shadow"][3] // 255))
        o = S * st.get("soff", 1)
        big = edge.filter(ImageFilter.MaxFilter(2 * S + 1)) if st.get("soff", 1) > 1 else edge
        sh.putalpha(big.point(lambda v: v * st["shadow"][3] // 255))
        out.alpha_composite(sh, (o, o))
    if st["edge"][3]:
        e = Image.new("RGBA", (W, H), st["edge"][:3] + (255,))
        e.putalpha(edge.point(lambda v: v * st["edge"][3] // 255))
        out.alpha_composite(e)
    fi = Image.new("RGBA", (W, H), tuple(st["fill"][:3]) + (255,))
    fi.putalpha(mask.point(lambda v: v * st["fill"][3] // 255))
    out.alpha_composite(fi)
    # coloured words: the same letters again, in their colour (positions as Pillow's multiline layout)
    if runs:
        lines = text.split("\n")
        pitch = f.getbbox("A")[3] + lead(f)
        maxw = max(f.getlength(ln) for ln in lines)
        starts, n = [], 0
        for ln in lines:
            starts.append(n)
            n += len(ln) + 1
        for a, b, col in runs:
            for i, ln in enumerate(lines):
                s0, s1 = max(a, starts[i]), min(b, starts[i] + len(ln))
                if s0 >= s1:
                    continue
                lw = f.getlength(ln)
                lx = ox + {"c": (maxw - lw) / 2, "l": 0, "r": maxw - lw}[align] if len(lines) > 1 else ox
                x = lx + f.getlength(ln[:s0 - starts[i]])
                m = Image.new("L", (W, H), 0)
                ImageDraw.Draw(m).text((x, oy + i * pitch), ln[s0 - starts[i]:s1 - starts[i]], font=f, fill=255)
                m = Image.fromarray(np.minimum(np.array(m), np.array(mask)))
                c = Image.new("RGBA", (W, H), col + (255,))
                c.putalpha(m)
                out.alpha_composite(c)
    return out.resize((w, h), Image.LANCZOS)


def erase(arr, x0, y0, x1, y1, mode, bg=None, src=None):
    if src is not None:                       # copy a clean area of the same atlas (e.g. the art behind a button)
        arr[y0:y1, x0:x1] = arr[src[1]:src[1] + y1 - y0, src[0]:src[0] + x1 - x0]
        return
    if bg is not None:
        arr[y0:y1, x0:x1] = bg
        return
    reg = arr[y0:y1, x0:x1].astype(float)
    border = np.concatenate([reg[0], reg[-1], reg[:, 0], reg[:, -1]])
    if mode in ("dark", "light"):
        # only the lettering: pixels clearly darker than the surface around them are refilled from their
        # non-letter neighbours, so shaded backgrounds (glass, gradients) keep their shading
        h, w = reg.shape[:2]
        lum = reg[:, :, :3].mean(2)
        ref = np.median(lum)
        bad = (lum < ref - 25) if mode == "dark" else (lum > ref + 25)
        for _ in range(2):                    # anti-aliased fringe
            g = bad.copy()
            g[1:] |= bad[:-1]; g[:-1] |= bad[1:]; g[:, 1:] |= bad[:, :-1]; g[:, :-1] |= bad[:, 1:]
            bad = g
        img = reg.copy()
        known = ~bad
        while not known.all():
            acc = np.zeros_like(img)
            n = np.zeros((h, w))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                k = np.zeros((h, w), bool)
                sh = np.zeros_like(img)
                ys = slice(max(dy, 0), h + min(dy, 0)); yd = slice(max(-dy, 0), h + min(-dy, 0))
                xs = slice(max(dx, 0), w + min(dx, 0)); xd = slice(max(-dx, 0), w + min(-dx, 0))
                k[ys, xs] = known[yd, xd]
                sh[ys, xs] = img[yd, xd]
                acc += sh * k[:, :, None]
                n += k
            new = (~known) & (n > 0)
            img[new] = acc[new] / n[new][:, None]
            known = known | new
        arr[y0:y1, x0:x1] = img.round().astype(arr.dtype)
        return
    if mode == "flat":
        vals, cnt = np.unique(border.astype(int), axis=0, return_counts=True)
        arr[y0:y1, x0:x1] = vals[cnt.argmax()]
    elif mode == "inpaint":
        h, w = reg.shape[:2]
        known = np.zeros((h, w), bool)
        known[0], known[-1], known[:, 0], known[:, -1] = True, True, True, True
        lum = reg[:, :, :3].mean(2)
        known &= (lum > 60) & (lum < 225)          # lettering (outline / fill) on the edge is not background
        img = reg.copy()
        img[~known] = 0
        for _ in range(max(h, w) * 2):
            acc = np.zeros_like(img)
            n = np.zeros((h, w))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                acc += np.roll(img, (dy, dx), (0, 1)) * np.roll(known, (dy, dx), (0, 1))[:, :, None]
                n += np.roll(known, (dy, dx), (0, 1))
            upd = ~known & (n > 0)
            if not upd.any():
                break
            img[upd] = acc[upd] / n[upd][:, None]
            known |= upd
        arr[y0:y1, x0:x1] = img.round().astype(arr.dtype)


def table():
    return json.load(open(TABLE, encoding="utf-8")) if os.path.exists(TABLE) else {}


def make(key, spec):
    """-> (original atlas, new atlas) as RGBA images."""
    old = Image.open(os.path.join(ATLAS, key + ".png")).convert("RGBA")
    arr = np.array(old).astype(np.int32)
    for box in spec["boxes"]:
        x0, y0, x1, y1, text = box[:5]
        clip = (box[7] if len(box) > 7 else {}).get("clip")
        if clip:                       # letter the whole box, but change only the clip area
            keep = arr.copy()
        style = box[5] if len(box) > 5 and box[5] else spec.get("style", "white")
        align = box[6] if len(box) > 6 and box[6] else "c"
        opt = dict(spec)
        opt.update(box[7] if len(box) > 7 else {})
        erase(arr, x0, y0, x1, y1, opt.get("erase", "flat"), opt.get("bg"), opt.get("from"))
        if not text:
            continue
        st = dict(STYLES[style])
        for k in ("fill", "edge", "shadow", "edgew", "font", "widths", "soff"):
            if k in opt:
                st[k] = tuple(opt[k]) if isinstance(opt[k], list) else opt[k]
        base = Image.fromarray(arr[y0:y1, x0:x1].astype(np.uint8), "RGBA")
        base.alpha_composite(lettering(x1 - x0, y1 - y0, text, st, align, opt.get("vpad", 1), opt.get("size"), opt.get("pad", 1),
                                      opt.get("valign", "c")))
        arr[y0:y1, x0:x1] = np.array(base)
        if clip:
            cx0, cy0, cx1, cy1 = clip
            inside = arr[cy0:cy1, cx0:cx1].copy()
            arr[:] = keep
            arr[cy0:cy1, cx0:cx1] = inside
    return old, Image.fromarray(arr.astype(np.uint8), "RGBA")


def preview(keys):
    out = os.path.join(REPO, "work", "pics_preview")
    for key, spec in table().items():
        if key.startswith("_") or (keys and key not in keys):
            continue
        old, new = make(key, spec)
        w, h = old.size
        crop = spec.get("crop")  # only part of a big atlas
        if crop:
            old, new = old.crop(crop), new.crop(crop)
            w, h = old.size
        sheet = Image.new("RGBA", (w, h * 2 + 4), (60, 0, 60, 255))
        for i, im in enumerate((old, new)):
            bgim = Image.new("RGBA", im.size, (60, 0, 60, 255))
            bgim.alpha_composite(im)
            sheet.paste(bgim, (0, i * (h + 4)))
        p = os.path.join(out, key.replace("/", "_") + ".png")
        os.makedirs(out, exist_ok=True)
        sheet.convert("RGB").save(p)
        print(p)


def render():
    n = 0
    for key, spec in table().items():
        if key.startswith("_"):
            continue
        _old, new = make(key, spec)
        p = os.path.join(OUT, key + ".png")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        new.save(p)
        n += 1
    print(f"rendered {n} atlases -> {OUT}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "preview":
        preview(a[1:])
    elif a == ["render"]:
        render()
    else:
        print(__doc__)
