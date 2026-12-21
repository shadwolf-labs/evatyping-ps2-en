#!/usr/bin/env python3
"""
Pictures whose text is put together on screen from cut-out pieces (info pages, lecture pages, step cards).
The piece rectangles are a table in the program (u16 x, y, w, h in atlas coordinates); the layout records
after it (piece, x, y, 0) place the pieces on screen and are NOT changed. Each English piece is lettered,
all pieces are packed into a fresh picture, and the rectangle table is rewritten to match - so an English
piece may be wider than the Japanese one (up to its MAXW, the room on screen).

  render()          -> work/pics_en/<ARCH>/<MEMBER>.png for every picture below (build.py uses them)
  patch_rects(elf)  -> program bytes with the new rectangles
  python -X utf8 tools/pieces.py [MEMBER]   render + work/pics_preview/<MEMBER>_pieces.png (indexed sheet)

Piece values: None = keep the original art; "text" (\\n = new line, left aligned); (left, right, width) =
two columns. Options per picture: size (font px for 24-px rows; taller pieces scale), maxw {piece: px}.
"""
import os
import struct
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import picedit  # noqa: E402

BG = (16, 16, 16, 255)

PICTURES = {
    # Lesson 1 menu: overview page and the Level 1/2/3 step pages (seen in game 2026-12-21)
    "ET_S/ET8S002": dict(table=0x1C0340, n=23, size=20, default_maxw=320,
                         maxw={1: 288, 3: 336, 4: 336, 11: 232, 16: 256, 20: 256}, pieces={
        0: None,
        1: "Typing Basics",
        2: None,
        3: "Learn the right posture for typing",
        4: "and the home position",
        5: None,
        6: ("Finger by finger", "4 steps", 304),
        7: None,
        8: ("Letters and numbers", "3 steps", 304),
        9: None,
        10: ("Sentences", "3 steps", 304),
        11: "LEVEL 1   Finger practice",
        12: "Index fingers",
        13: "Index and middle fingers",
        14: "Index, middle and ring fingers",
        15: "All fingers",
        16: "LEVEL 2   Letters and numbers",
        17: "The alphabet",
        18: "Numbers and symbols",
        19: "Steps 1 and 2 together",
        20: "LEVEL 3   Sentences",
        21: "Short sentences",
        22: "More sentences",
    }),
    # Lesson 1 lecture pages (pieces 0-34) and the step cards before each step (35-58)
    "ET_M/ET1M002": dict(table=0x1C19F0, n=59, size=20, default_maxw=400,
                         maxw={5: 192, 12: 300, 14: 300, 17: 300, 19: 300}, pieces={
        0: None, 1: None,
        2: "Touch typing basics",
        3: "\u2022 Good posture",
        4: "\u2022 The home position",
        5: "matter most",
        6: "Good typing posture",
        7: "\u2022 Elbows at a right angle, forearms level\n   from elbow to wrist, back straight.",
        8: "\u2022 Palms must not touch the desk\n   or the keyboard.",
        9: "\u2022 Never look at the keyboard.",
        10: "Home position",
        11: "\u2022 Left hand",
        12: None,
        13: "\u2022 Right hand",
        14: None,
        15: "Index finger keys",
        16: "\u2022 Left index finger",
        17: None,
        18: "\u2022 Right index finger",
        19: None,
        20: "Middle finger keys",
        21: "\u2022 Left middle finger",
        22: None,
        23: "\u2022 Right middle finger",
        24: None,
        25: "Ring finger keys",
        26: "\u2022 Left ring finger",
        27: None,
        28: "\u2022 Right ring finger",
        29: None,
        30: "Little finger keys",
        31: "\u2022 Left little finger",
        32: None,
        33: "\u2022 Right little finger",
        34: None,
        35: None, 36: None, 37: None, 38: None, 39: None, 40: None,
        41: "Index finger practice",
        42: "Index fingers\n   home keys ... F, J",
        43: "Index finger keys\n   ... 4RFV5TGB, 6YHN7UJM",
        44: "Index and middle finger practice",
        45: "Middle fingers\n   home keys ... D, K",
        46: "Middle finger keys\n   ... 3EDC, 8IK,",
        47: "Index, middle",
        48: "and ring finger practice",
        49: "Ring fingers\n   home keys ... S, L",
        50: "Ring finger keys\n   ... 2WSX, 9OL.",
        51: "All fingers practice",
        52: "Little fingers\n   home keys ... A, ;",
        53: "Little finger keys\n   ... 1QAZ, 0P;/-:",
        54: "The alphabet",
        55: "Numbers and symbols",
        56: "Steps 1 and 2 together",
        57: "Short sentences",
        58: "More sentences",
    }),
}


def elf_off(a):
    return a - 0x1AE000 + 0xAF000


def src_path(key):
    return os.path.join(REPO, "work", "atlas", key + ".png")


def out_path(key):
    return os.path.join(REPO, "work", "pics_en", key + ".png")


def old_rects(elf, spec):
    return [struct.unpack_from("<4H", elf, elf_off(spec["table"]) + 8 * i) for i in range(spec["n"])]


def font_size(spec, h, text):
    lines = text.count("\n") + 1
    per = h / lines
    return max(12, min(spec["size"], int(per * 0.95)))


def letter(spec, text, h, maxw):
    st = picedit.STYLES["white"]
    size = font_size(spec, h, text)
    img = picedit.lettering(maxw, h, text, st, "l", vpad=1, size=size, pad=2, valign="c")
    box = img.getchannel("A").getbbox()
    used = (box[2] + 4) if box else 8
    w = min(maxw, (used + 7) // 8 * 8)
    out = Image.new("RGBA", (w, h), BG)
    out.alpha_composite(img.crop((0, 0, w, h)))
    return out


def piece_images(elf, key, spec):
    src = Image.open(src_path(key)).convert("RGBA")
    rects = old_rects(elf, spec)
    out = {}
    for i in range(spec["n"]):
        t = spec["pieces"][i]
        x, y, w, h = rects[i]
        if t is None:
            out[i] = src.crop((x, y, x + w, y + h))
        elif isinstance(t, tuple):
            left, right, tw = t
            st = picedit.STYLES["white"]
            im = Image.new("RGBA", (tw, h), BG)
            size = font_size(spec, h, left)
            im.alpha_composite(picedit.lettering(tw, h, left, st, "l", vpad=1, size=size, pad=2))
            im.alpha_composite(picedit.lettering(tw, h, right, st, "r", vpad=1, size=size, pad=2))
            out[i] = im
        else:
            out[i] = letter(spec, t, h, spec["maxw"].get(i, spec["default_maxw"]))
    return out


def pack(imgs, size):
    """Shelf packing, tallest then widest first. -> {piece: (x, y, w, h)}"""
    W, H = size
    order = sorted(imgs, key=lambda i: (-imgs[i].height, -imgs[i].width))
    shelves = []                   # [y, height, used width]
    pos = {}
    for i in order:
        w, h = imgs[i].size
        for s in shelves:
            if h <= s[1] and s[2] + w <= W:
                pos[i] = (s[2], s[0], w, h)
                s[2] += w
                break
        else:
            y = shelves[-1][0] + shelves[-1][1] if shelves else 0
            if y + h > H:
                raise SystemExit("pieces: the English pieces do not fit the picture")
            shelves.append([y, h, w])
            pos[i] = (0, y, w, h)
    return pos


def build(elf, key):
    spec = PICTURES[key]
    imgs = piece_images(elf, key, spec)
    size = Image.open(src_path(key)).size
    pos = pack(imgs, size)
    atlas = Image.new("RGBA", size, (0, 0, 0, 0))
    for i, (x, y, w, h) in pos.items():
        atlas.alpha_composite(imgs[i], (x, y))
    return atlas, pos


def render(elf_path=None):
    elf = open(elf_path or os.path.join(REPO, "work", "disc", "SLPS_200.94"), "rb").read()
    for key in PICTURES:
        atlas, _pos = build(elf, key)
        os.makedirs(os.path.dirname(out_path(key)), exist_ok=True)
        atlas.save(out_path(key))


def patch_rects(elf):
    d = bytearray(elf)
    for key, spec in PICTURES.items():
        _atlas, pos = build(elf, key)
        for i, r in pos.items():
            struct.pack_into("<4H", d, elf_off(spec["table"]) + 8 * i, *r)
    return bytes(d)


def preview(elf, key):
    """Every piece with its number, English (left) next to the original (right)."""
    spec = PICTURES[key]
    atlas, pos = build(elf, key)
    src = Image.open(src_path(key)).convert("RGBA")
    rects = old_rects(elf, spec)
    rows = sum(max(pos[i][3], rects[i][3]) + 4 for i in range(spec["n"]))
    sheet = Image.new("RGBA", (900, rows), (70, 0, 70, 255))
    dr = ImageDraw.Draw(sheet)
    y = 0
    for i in range(spec["n"]):
        px, py, w, h = pos[i]
        sheet.alpha_composite(atlas.crop((px, py, px + w, py + h)), (30, y))
        ox, oy, ow, oh = rects[i]
        sheet.alpha_composite(src.crop((ox, oy, ox + ow, oy + oh)), (480, y))
        dr.text((2, y + 4), str(i), fill=(0, 255, 0, 255))
        y += max(h, oh) + 4
    p = os.path.join(REPO, "work", "pics_preview", key.split("/")[1] + "_pieces.png")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    sheet.save(p)
    return p


if __name__ == "__main__":
    e = open(os.path.join(REPO, "work", "disc", "SLPS_200.94"), "rb").read()
    render()
    for k in PICTURES:
        if len(sys.argv) < 2 or sys.argv[1] in k:
            print(preview(e, k))
