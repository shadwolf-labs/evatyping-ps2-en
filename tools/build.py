#!/usr/bin/env python3
"""
Build the English test disc test_j.bin/.cue from the original image (never modified).

  python -X utf8 tools/build.py      (needs Pillow + numpy, so no -I)

Inputs:
  - program: tools/elfpatch.py patches (data, same size)
  - pictures: script/pics/<ET_M|ET_S|ET_Q>/<MEMBER>.png = edited atlas of that member (tools/pics.py atlas);
    the archive is rebuilt with our run-length packer, members on 0x800 steps like the original, and must not
    grow past the original size (the program loads ET_M.PAC at 0xD91D40 and ET_S.PAC 0x195EA10 back to back)
  - lessons: script/lessons/ET0Mnnn.txt (one entry per line, upper-case English; lines starting '#' are
    comments) replaces that member of ET_M/ET0M.BIN; members without a file stay as they are
Files are written in place on the raw CD image (tools/ps2/binpatch.py, EDC/ECC rebuilt); each must fit the
sectors its original owns.
"""
import glob
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "ps2"))
import binpatch  # noqa: E402
import pics  # noqa: E402
import elfpatch  # noqa: E402
import balloons  # noqa: E402
import stamp  # noqa: E402
import subs  # noqa: E402
import pieces  # noqa: E402
import lesson  # noqa: E402
import pac  # noqa: E402
import picedit  # noqa: E402

ORIGINAL = os.path.join(REPO, "TVware Jouhou Kakumei Series - Shin Seiki Evangelion - Typing E Keikaku (Japan).bin")
OUT = os.path.join(REPO, "test_j.bin")
DISC = os.path.join(REPO, "work", "disc")


def lessons():
    src = os.path.join(DISC, "ET_M", "ET0M.BIN")
    members = [(n, data) for n, _o, _s, data in pac.read(src)]
    changed = 0
    for i, (name, data) in enumerate(members):
        txt = os.path.join(REPO, "script", "lessons", name.replace(".BIN", ".txt"))
        if not os.path.exists(txt):
            continue
        lines = [ln.rstrip("\n") for ln in open(txt, encoding="utf-8")]
        ents = [lesson.encode_entry(ln) for ln in lines if ln.strip() and not ln.startswith("#")]
        members[i] = (name, b"".join(e + b"\0" for e in ents))
        changed += 1
    return pac.build(members, align=1), changed


ARCHIVES = {"ET_M": "ET_M/ET_M.PAC", "ET_S": "ET_S/ET_S.PAC", "ET_Q": "ET_Q/ET_Q.PAC"}


def edited_atlas(key, name):
    """Hand-made script/pics/<key>/<MEMBER>.png wins over work/pics_en (tools/picedit.py render)."""
    for d in (os.path.join(REPO, "script", "pics"), os.path.join(REPO, "work", "pics_en")):
        p = os.path.join(d, key, name.replace(".BIN", ".png"))
        if os.path.exists(p):
            return p
    return None


def archive(key):
    """Rebuilt archive bytes, or None when no picture of it is edited."""
    from PIL import Image
    path = os.path.join(DISC, ARCHIVES[key])
    orig = open(path, "rb").read()
    members, edits = [], 0
    for name, _o, _s, data in pac.read(orig):
        png = edited_atlas(key, name)
        if png:
            new = pics.from_atlas(pac.unrle(data), Image.open(png))
            data = pac.rle(new)
            edits += 1
        members.append((name, data))
    if not edits:
        return None, 0
    out = pac_build_0x800(members)
    if len(out) > len(orig):
        raise SystemExit(f"{key}: rebuilt archive {len(out)} bytes > original {len(orig)}")
    return out, edits


def pac_build_0x800(members):
    """Like the original: index, then members starting on 0x800 steps counted from the first member."""
    import struct
    n = len(members)
    first = 4 + 20 * n
    head = bytearray(struct.pack("<I", n))
    body = bytearray()
    for name, data in members:
        head += struct.pack("<II", first + len(body), len(data)) + name.encode("ascii").ljust(12, b"\0")
        body += data
        body += b"\0" * (-len(body) % 0x800)
    return bytes(head + body)


def main():
    files = {}
    files["SLPS_200.94"] = subs.apply(pieces.patch_rects(
        elfpatch.apply_all(open(os.path.join(DISC, "SLPS_200.94"), "rb").read())))
    et0m, n = lessons()
    if n:
        files["ET_M/ET0M.BIN"] = et0m
    print(f"lesson lists replaced: {n}")
    picedit.render()
    pieces.render()                   # after picedit: it owns the piece pictures (tools/pieces.py)
    balloons.render()                 # speech balloons (tools/balloons.py)
    stamp.render()                    # Lesson 6 FAILED stamp, on top of picedit's ET6M006
    for key, path in ARCHIVES.items():
        data, k = archive(key)
        if data is not None:
            files[path] = data
            print(f"{key}: {k} edited atlases")
    et_s = files.get("ET_S/ET_S.PAC") or open(os.path.join(DISC, "ET_S", "ET_S.PAC"), "rb").read()
    et0m_now = files.get("ET_M/ET0M.BIN") or open(os.path.join(DISC, "ET_M", "ET0M.BIN"), "rb").read()
    if elfpatch.ET_S_ADDR + len(et_s) > elfpatch.ET0M_ADDR:
        raise SystemExit("ET_S.PAC would overwrite the lesson lists in memory")
    if elfpatch.ET0M_ADDR + len(et0m_now) > elfpatch.ET0M_END:
        raise SystemExit("ET0M.BIN too big for its memory area (%d bytes)" % len(et0m_now))
    print("ET0M.BIN %d bytes at 0x%X (room %d)" % (len(et0m_now), elfpatch.ET0M_ADDR,
                                                   elfpatch.ET0M_END - elfpatch.ET0M_ADDR - len(et0m_now)))
    binpatch.patch(ORIGINAL, OUT, files)
    return 0


if __name__ == "__main__":
    sys.exit(main())
