#!/usr/bin/env python3
"""
Lesson word lists of Typing-E Keikaku (ET_M/ET0M.BIN, 27 members ET0Mnnn.BIN, stored plain).

A member is a run of 0-terminated entries in the game's lesson code (program: loaded by FUN_0010a8e0,
entries indexed by offset table 0x1AE4D0). Codes (one byte unless noted):
  0x18 space   0x20-0x29 digits 0-9   0x2A-0x43 A-Z   0x44-0x49  - ; : / , .
  0x5E-0xE6 kana (romaji for each in the program's table at 0x1CE588: 0x5F A, 0x60 I, ... 0x8C NN ...)
  0x10/0x11/0x12 + byte: kanji / other glyphs (index 0x100 + byte etc. in the font picture ET0S001)
Display: one-byte codes 0x18 and 0x20-0x5D are drawn from the 24-per-row Latin part of ET0S001 (glyph =
code + 0x10); other codes from the 16-per-row kana/kanji part.
Typing check: in "direct" levels the entry itself is the target; in the others an entry pair (display,
kana reading) is shown and the reading is turned into romaji by FUN_0014c900 (table 0x1CE588: ASCII
upper case, then -0x17 back to lesson code, ' ' -> 0x18, '-' -> 0x44).

  python -X utf8 -I tools/lesson.py dump [ET0M.BIN]           decoded text of every member
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import pac  # noqa: E402

ELF = os.path.join(REPO, "work", "disc", "SLPS_200.94")
SYMS = "-;:/,."


def _romaji_table():
    d = open(ELF, "rb").read()

    def off(v):
        return v - 0x1AE000 + 0xAF000 if v < 0x1F3D00 else v - 0x1F3D00 + 0xF4D00

    out = []
    for c in range(256):
        p = struct.unpack_from("<I", d, off(0x1CE588) + 4 * c)[0]
        o = off(p)
        out.append(d[o:d.index(b"\0", o)].decode("ascii"))
    return out


ROMAJI = _romaji_table() if os.path.exists(ELF) else [""] * 256


def decode_entry(b):
    """Entry bytes -> readable text: Latin as is, kana as lower-case romaji in <...>, others as {xxxx}."""
    out, k = [], 0
    while k < len(b):
        c = b[k]
        k += 1
        if 0x10 <= c <= 0x12:
            out.append("{%02x%02x}" % (c, b[k]))
            k += 1
        elif c == 0x18:
            out.append(" ")
        elif 0x20 <= c <= 0x29:
            out.append(chr(c - 0x20 + 0x30))
        elif 0x2A <= c <= 0x43:
            out.append(chr(c - 0x2A + 0x41))
        elif 0x44 <= c <= 0x49:
            out.append(SYMS[c - 0x44])
        elif c >= 0x5E and ROMAJI[c]:
            out.append("<" + ROMAJI[c].lower() + ">")
        else:
            out.append("[%02x]" % c)
    return "".join(out).replace("><", "")


def encode_entry(text):
    """Upper-case Latin text -> lesson code (letters, digits, space, - ; : / , .)."""
    out = bytearray()
    for ch in text:
        if ch == " ":
            out.append(0x18)
        elif "0" <= ch <= "9":
            out.append(0x20 + ord(ch) - 0x30)
        elif "A" <= ch <= "Z":
            out.append(0x2A + ord(ch) - 0x41)
        elif ch in SYMS:
            out.append(0x44 + SYMS.index(ch))
        else:
            raise ValueError(f"character {ch!r} cannot be typed in the lesson code")
    return bytes(out)


def entries(data):
    """Split at 0 bytes like FUN_0010a8e0 (a 0x10-0x12 prefix byte takes the next byte with it, even 0)."""
    out, start, k = [], 0, 0
    while k < len(data):
        c = data[k]
        if 0x10 <= c <= 0x12:
            k += 2
            continue
        if c == 0:
            out.append(data[start:k])
            start = k + 1
        k += 1
    if start < len(data):
        out.append(data[start:])
    return out


def main(argv):
    if not argv or argv[0] != "dump":
        print(__doc__)
        return 2
    path = argv[1] if len(argv) > 1 else os.path.join(REPO, "work", "disc", "ET_M", "ET0M.BIN")
    for name, _o, _s, data in sorted(pac.read(path)):
        es = entries(data)
        print(f"== {name} ({len(es)} entries)")
        print(" | ".join(decode_entry(e) for e in es))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
