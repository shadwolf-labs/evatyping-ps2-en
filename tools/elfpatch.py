#!/usr/bin/env python3
"""
Program (SLPS_200.94) changes for the English version. Each patch is data only, same size, in place.

1. English typing in every level ("passthrough"): FUN_0014c900 turns a lesson entry into the letters to type
   by looking each code up in the romaji table at 0x1CE588 (256 pointers to ASCII strings, then -0x17 back to
   lesson code). Codes 0x20-0x49 (digits, A-Z, - ; : / , .) pointed at the kana-combination strings KYA ..
   PYO (and nothing for 0x48/0x49), so an English word in a kana level came out as garbage. Each of those
   strings (8-byte slots at 0x1FE0E8-0x1FE220) is rewritten to the one character c + 0x17, which the routine
   turns back into code c; the 0x48/0x49 pointers get two new one-character strings in spare bytes of the
   0x31 slot ("FA"). Afterwards a level that types a kana reading as romaji types an English entry as is.
   The kana combinations (kya, sha ...) can no longer be typed - the English lessons have no kana.

  python -X utf8 -I tools/elfpatch.py IN_ELF OUT_ELF
"""
import struct
import sys

TABLE = 0x1CE588


def off(v):
    if 0x1AE000 <= v < 0x1F3D00:
        return v - 0x1AE000 + 0xAF000
    if 0x1F3D00 <= v < 0x1FD900:
        return v - 0x1F3D00 + 0xF4D00
    if 0x1FDA00 <= v < 0x200A00:
        return v - 0x1FDA00 + 0xFEA00
    raise ValueError(hex(v))


def ptr(d, code):
    return struct.unpack_from("<I", d, off(TABLE) + 4 * code)[0]


def passthrough(d):
    d = bytearray(d)
    # check we patch the original layout
    assert d[off(ptr(d, 0x20)):off(ptr(d, 0x20)) + 4] == b"KYA\0", "unexpected program (KYA)"
    assert d[off(ptr(d, 0x47)):off(ptr(d, 0x47)) + 4] == b"PYO\0", "unexpected program (PYO)"
    for c in range(0x20, 0x48):
        p = ptr(d, c)
        d[off(p):off(p) + 2] = bytes([c + 0x17, 0])
    spare = ptr(d, 0x31) + 2  # "FA" slot: 8 bytes, we used 2
    for i, c in enumerate((0x48, 0x49)):
        a = spare + 2 * i
        d[off(a):off(a) + 2] = bytes([c + 0x17, 0])
        struct.pack_into("<I", d, off(TABLE) + 4 * c, a)
    return bytes(d)


# The lesson lists (ET_M/ET0M.BIN, read whole by FUN_0010a898) were loaded at 0x1CDF238, with only 0x5400
# bytes before the next buffer (0x1CE4638); the English lists are ~30 KB. They now load at ET0M_ADDR, in the
# unused tail of the area the program keeps for ET_S.PAC (0x195EA10 .. 0x1CDEA10, read whole at start-up;
# nothing else in the program points inside it). build.py checks that our ET_S.PAC ends below ET0M_ADDR.
ET0M_ADDR = 0x1CD6000         # above the end of even the original ET_S.PAC (0x1CD4494)
ET0M_END = 0x1CDEA10
ET_S_ADDR = 0x195EA10


def text_off(v):
    return v - 0x100000 + 0x1000


def move_lessons(d):
    d = bytearray(d)
    a = text_off(0x10A8B0)
    assert struct.unpack_from("<2I", d, a) == (0x3C0501CE, 0x24A5F238)      # lui a1,0x1ce / addiu a1,a1,-0xdc8
    hi, lo = (ET0M_ADDR + 0x8000) >> 16, ET0M_ADDR & 0xFFFF
    struct.pack_into("<2I", d, a, 0x3C050000 | hi, 0x24A50000 | lo)
    return bytes(d)


# Lessons 4 (ship signs, FUN_0011a148) and 5 (word bar, FUN_001215d0) centre the shown word assuming 24 px
# per character (x -= 12 * count); English letters are 16 px wide, so the factor becomes 8 (all their lists
# are English now). Each is "addiu reg,zero,12" just before the mult.
CENTRE_12 = {0x11C614: 0x2403000C, 0x11C71C: 0x2404000C, 0x12217C: 0x2403000C, 0x12233C: 0x2403000C}


def centre_latin(d):
    d = bytearray(d)
    for a, w in CENTRE_12.items():
        assert struct.unpack_from("<I", d, text_off(a))[0] == w, hex(a)
        struct.pack_into("<I", d, text_off(a), (w & 0xFFFF0000) | 8)
    return bytes(d)


# Subtitles for voiced lines: with the voice switched off in OPTION the game shows the same line as a speech
# balloon (a picture we letter in English); with the voice on it only plays the voice. Each site below is
# "if (voice flag 0x1AF2D0 == 0) show/hide balloon sprite N" (lui v0,0x1b / lb v0,-0xd30(v0) / bnez v0,skip):
# the bnez becomes a nop, so the balloon is shown while the voice plays and hidden when it ends (the game
# hides it in the voice-finished handler). With the voice off nothing changes. Sites: tools/survey/
# voiceflag_sites.py (work/voiceflag_sites.txt). Branch address -> (sprite, what)
BALLOON_SITES = {
    0x113B1C: (0x0C, "Lesson 2 start, show"),
    0x1144EC: (0x0F, "Lesson 2 clear, show"),
    0x1147C4: (0x12, "Lesson 2 fault, show"),
    0x116134: (0x0C, "Lesson 2 start, hide"),
    0x1161AC: (0x0F, "Lesson 2 clear, hide"),
    0x11621C: (0x12, "Lesson 2 fault, hide"),
    # Lesson 3 (FUN_001162f8): FUN_00119428 shows balloon sprites 0x91/0x92; FUN_00119118 hides them always
    0x116648: (0x91, "Lesson 3 start, show"),
    0x117FC0: (0x91, "Lesson 3 clear, show"),
    0x1181D4: (0x91, "Lesson 3 fault, show"),
    # Lesson 4 (FUN_001204b8 / FUN_00120a20): balloon sprites 0xB6/0xB7
    0x120970: (0xB7, "Lesson 4 end, show"),
    0x1209C8: (0xB6, "Lesson 4 show"),
    0x120A50: (0xB6, "Lesson 4 hide"),
    # Lesson 6 (FUN_00125a78): FUN_001282b8 shows balloon sprite 0x91; FUN_00127848 hides it always
    0x125CB0: (0x91, "Lesson 6 start, show"),
    0x126DB4: (0x91, "Lesson 6 result, show"),
    0x12701C: (0x91, "Lesson 6 end, show"),
}


def balloons_with_voice(d):
    d = bytearray(d)
    for a in BALLOON_SITES:
        w = struct.unpack_from("<I", d, text_off(a))[0]
        assert w >> 16 == 0x1440, hex(a)  # bnez v0, ...
        assert struct.unpack_from("<I", d, text_off(a - 4))[0] == 0x8042F2D0, hex(a)  # lb v0,-0xd30(v0)
        struct.pack_into("<I", d, text_off(a), 0)
    return bytes(d)


def apply_all(d):
    return balloons_with_voice(centre_latin(move_lessons(passthrough(d))))


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    data = open(argv[0], "rb").read()
    open(argv[1], "wb").write(apply_all(data))
    print("wrote", argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
