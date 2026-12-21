r"""The whole script in one workbook: script/TypingE_script.xlsx (not in git: game text).

Sheets
- Voices: every voice clip - Japanese (Whisper consensus), English, how it is shown (subtitle / speech balloon /
  none), subtitle line start times.
- Pictures: every lettered box of script/pictures.json - the original picture lettering (cropped image) next to
  the English, archive member and box.
- Pieces: lecture and info-page phrases (tools/pieces.py) - original piece image and English.
- Balloons: speech balloons (tools/balloons.py) - original balloon image and English.
- Lessons: every lesson list - the original entries (work/et0m_decoded.txt; <...> = kana reading) and ours.

  python -X utf8 tools/script_xlsx.py      (openpyxl + Pillow; no -I)
"""
import io
import json
import os
import re
import struct
import sys

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Font
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import balloons  # noqa: E402
import pieces  # noqa: E402
import subs  # noqa: E402

OUT = os.path.join(REPO, "script", "TypingE_script.xlsx")
ATLAS = os.path.join(REPO, "work", "atlas")
MAXW, MAXH = 360, 120
_atlas = {}


def atlas(key):
    if key not in _atlas:
        _atlas[key] = Image.open(os.path.join(ATLAS, key + ".png")).convert("RGBA")
    return _atlas[key]


def put_image(ws, row, col, img):
    img = img.copy()
    img.thumbnail((MAXW, MAXH))
    bg = Image.new("RGB", img.size, (64, 64, 64))
    bg.paste(img, mask=img.split()[3])
    buf = io.BytesIO()
    bg.save(buf, "PNG")
    buf.seek(0)
    xi = XLImage(buf)
    ws.add_image(xi, "%s%d" % (col, row))
    ws.row_dimensions[row].height = max(ws.row_dimensions[row].height or 15, img.size[1] * 0.75 + 4)


def header(ws, names, widths):
    ws.append(names)
    for c in ws[1]:
        c.font = Font(bold=True)
    for i, w in enumerate(widths):
        ws.column_dimensions[chr(65 + i)].width = w
    ws.freeze_panes = "A2"


def wrapcells(ws):
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")


def voices(wb):
    ws = wb.active
    ws.title = "Voices"
    header(ws, ["clip", "Japanese", "English (| = next subtitle line)", "shown as", "line starts (ms)", "notes"],
           [10, 60, 70, 14, 22, 30])
    rows = [l.rstrip("\n").split("\t") for l in open(subs.VOICES, encoding="utf-8")][1:]
    times = {}
    for l in open(subs.TIMES, encoding="utf-8"):
        if l.strip() and not l.startswith("#"):
            p = l.rstrip("\n").split("\t")
            times[p[0]] = p[1]
    for r in rows:
        r += [""] * (4 - len(r))
        name, jp, en, notes = r[:4]
        if not en.strip():
            how = "none (no words)"
        elif name in subs.NO_SUBS:
            how = "speech balloon"
        else:
            how = "subtitle"
        ws.append([name, jp, en, how, times.get(name, "") if how == "subtitle" else "", notes])
    wrapcells(ws)


def pictures(wb):
    ws = wb.create_sheet("Pictures")
    header(ws, ["archive/member", "box (atlas x0,y0,x1,y1)", "original lettering", "English"], [16, 22, 50, 50])
    table = json.load(open(os.path.join(REPO, "script", "pictures.json"), encoding="utf-8"))
    for key, spec in table.items():
        if key.startswith("_"):
            continue
        for b in spec.get("boxes", []):
            if len(b) < 5 or not isinstance(b[4], str) or not b[4].strip():
                continue
            x0, y0, x1, y1 = b[:4]
            ws.append([key, "%d,%d,%d,%d" % (x0, y0, x1, y1), "", b[4]])
            try:
                put_image(ws, ws.max_row, "C", atlas(key).crop((x0, y0, x1 + 1, y1 + 1)))
            except (OSError, ValueError):
                pass
    wrapcells(ws)


def piece_sheet(wb):
    ws = wb.create_sheet("Pieces")
    header(ws, ["archive/member", "piece", "original", "English"], [16, 8, 50, 50])
    elf = open(os.path.join(REPO, "work", "disc", "SLPS_200.94"), "rb").read()
    for key, spec in pieces.PICTURES.items():
        rects = pieces.old_rects(elf, spec)
        for n, text in spec["pieces"].items():
            if not text:
                continue
            if isinstance(text, (tuple, list)):     # (left text, right text, x of the right part)
                text = "  ".join(t for t in text if isinstance(t, str))
            x, y, w, h = rects[n]
            ws.append([key, n, "", text])
            try:
                put_image(ws, ws.max_row, "C", atlas(key).crop((x, y, x + w, y + h)))
            except (OSError, ValueError):
                pass
    wrapcells(ws)


def balloon_sheet(wb):
    ws = wb.create_sheet("Balloons")
    header(ws, ["archive/member", "balloon (atlas box)", "original", "English"], [16, 22, 30, 40])
    for key, items in balloons.BALLOONS.items():
        for box, _, text, _ in items:
            ws.append([key, "%d,%d,%d,%d" % box, "", re.sub(r"\{#[0-9a-f]*\}", "", text).replace("\n", " ")])
            try:
                put_image(ws, ws.max_row, "C", atlas(key).crop(box))
            except (OSError, ValueError):
                pass
    wrapcells(ws)


def lessons(wb):
    ws = wb.create_sheet("Lessons")
    header(ws, ["member", "entry", "original (<...> = kana reading)", "English (ours)"], [12, 8, 40, 40])
    orig, cur = {}, None
    for l in open(os.path.join(REPO, "work", "et0m_decoded.txt"), encoding="utf-8"):
        m = re.match(r"== (ET0M\d+)\.BIN", l)
        if m:
            cur = m.group(1)
            orig[cur] = []
        elif cur and l.strip():
            orig[cur] += [x.strip() for x in l.rstrip("\n").split(" | ")]
    for name in sorted(orig):
        p = os.path.join(REPO, "script", "lessons", name + ".txt")
        ours = [x.rstrip("\n") for x in open(p, encoding="utf-8") if not x.startswith("#")] if os.path.exists(p) \
            else None
        for i, o in enumerate(orig[name]):
            ws.append([name, i, o, (ours[i] if ours and i < len(ours) else ("(unchanged)" if ours is None else ""))])
    wrapcells(ws)


def main():
    wb = Workbook()
    voices(wb)
    pictures(wb)
    piece_sheet(wb)
    balloon_sheet(wb)
    lessons(wb)
    wb.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    sys.exit(main())
