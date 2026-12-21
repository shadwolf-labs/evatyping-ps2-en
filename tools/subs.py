r"""Subtitles for voice clips that play with no text on screen (NOTES.md "Voice subtitles").

English: script/voices.tsv column 3 ("|" = next subtitle line, "\n" inside a line = row break; empty = none),
timing: script/subtimes.tsv (clip, start ms of each line; made by tools/subtimes.py from the clip's pauses).
Clips listed in NO_SUBS are left out (their words are already on screen: balloons, lesson text).

How it shows (all in one block of our own, loaded by the program header as a third segment at ORG, just above
the game's .bss; the heap start moves up past it):
- The game's window manager calls each window's callback with 3 (update) then 4 (draw) every frame. The root
  window's callback FUN_001015c8 only handles 3. Our sub_root replaces it (FUN_00101658 0x101738/0x10173c):
  it calls the original, and on 4 looks for a voice slot that is playing (busy word 0x1CE450+4n, kind
  0x1CE47A8[n] == 0x14 = ET_V clip, clip number 0x1CE46F8[n]); it notes when each slot started (ms from
  FUN_0014b2a8) and shows the line whose start time has passed.
- Drawing: a black box (the window frame's flat rectangle: FUN_00175988 colour, FUN_001759a8 rect,
  FUN_00175230) then each row with the game's own system-font printer (KANJIH.AGI, loaded at start-up by
  FUN_00151bf8(1); FUN_00151fb0/FUN_00152030 margins, FUN_00151db0 cursor, FUN_001528e0 prints).
- Memory: block at ORG (after .bss end 0x1D00230); SetupHeap start (0x10006C/0x100074), the malloc arena size
  (0x1000D8/0x1000DC) and sbrk's break word (0x1F3558) move to the block's end. The block is stored in the
  file over the ELF's debug sections (never loaded); the section table is dropped.

  python -X utf8 -I tools/subs.py check    -> wraps every line, reports problems
  TE_SUBTEST=1 (build): a test subtitle is shown all the time
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "ps2"))
import mipsasm  # noqa: E402

VOICES = os.path.join(REPO, "script", "voices.tsv")
TIMES = os.path.join(REPO, "script", "subtimes.tsv")

ORG = 0x1D00240
OLD_END = 0x1D00230
FILE_OFF = 0x102040            # in the ELF file, over the .mdebug sections (file 0x101A84 .. end)
HEAP_PAIRS = [(0x10006C, 0x100074), (0x1000D8, 0x1000DC)]
BREAK_WORD = 0x1F3558          # sbrk's current break (.data)
ROOT_SITE = (0x101738, 0x10173C)   # lui a0,0x10 / addiu a0,a0,0x15c8 -> FUN_0014f8c0(root callback)
ROOT_CB = 0x1015C8

NCLIPS = 113
SIZE = 1                        # font size table 0x1D1E78: 0 = 20x40, 1 = 24x48, 2 = 28x56 (half-width: w/2 x h/2)
ADV = 12.0                      # half-width advance = w / 2 (was w / 1.5: ADVANCE_SITES)
ADVANCE_SITES = (0x152524, 0x152554)    # FUN_00152510 "lui at,0x3fc0" (1.5) -> 0x4000 (2.0): letters sit
                                        # side by side (glyph = w / 2 wide); only the system font uses it
GLYPH_W, ROW_H = 12, 24
MAX_CHARS = 46                  # 46 * 12 = 552 px
ROW_Y = (366, 392)              # tops of the two rows (one row: the lower); 448-line screen, inside the safe area
ROW_Y_TOP = (26, 52)            # clips heard while the player types where the bottom rows would cover the input:
TOP_CLIPS = {"ET6V003", "ET6V004", "ET6V005", "ET6V006", "ET6V007", "ET6V014"}   # Lesson 6 MAGI announcements
#                                 (top band over the static MOTION / RESOLUTION headings; INPUT WORD is at the bottom)
BOX_PAD_X, BOX_PAD_Y = 8, 4
BOX_ALPHA = 0x80

CODE = r"""
sub_root:
    addiu sp, sp, -96
    sd ra, 0(sp)
    sd s0, 8(sp)
    sd s1, 16(sp)
    sd s2, 24(sp)
    sd s3, 32(sp)
    sd s4, 40(sp)
    move s0, a0
    jal ROOT_CB
    nop
    sd v0, 56(sp)
    addiu t0, zero, 4
    bne s0, t0, sr_out
    nop
    jal NOW_MS
    nop
    move s3, v0
    move s1, zero
    move s2, zero
    move s4, zero
sr_loop:
    sll t4, s2, 2
    la t0, BUSY
    addu t0, t0, t4
    lw t1, 0(t0)
    sltu t1, zero, t1
    la t2, SUB_PREV
    addu t2, t2, s2
    lbu t3, 0(t2)
    sb t1, 0(t2)
    beq t1, zero, sr_next
    nop
    bne t3, zero, sr_started
    nop
    la t5, SUB_START
    addu t5, t5, t4
    sw s3, 0(t5)
sr_started:
    bne s1, zero, sr_next
    nop
    la t5, KIND
    addu t5, t5, t4
    lw t6, 0(t5)
    addiu t7, zero, 0x14
    bne t6, t7, sr_next
    nop
    la t5, CLIP
    addu t5, t5, t4
    lw t6, 0(t5)
    sltiu t7, t6, NCLIPS
    beq t7, zero, sr_next
    nop
    sll t6, t6, 2
    la t5, SUB_TABLE
    addu t5, t5, t6
    lw s1, 0(t5)
    la t5, SUB_START
    addu t5, t5, t4
    lw t6, 0(t5)
    subu s4, s3, t6
sr_next:
    addiu s2, s2, 1
    sltiu t0, s2, 22
    bne t0, zero, sr_loop
    nop
    lui t0, %hi(SUB_TEST)
    lw t0, %lo(SUB_TEST)(t0)
    beq t0, zero, sr_test_done
    nop
    move s1, t0
    move s4, zero
sr_test_done:
    beq s1, zero, sr_out
    nop
sr_pick:
    lw t0, LREC(s1)
    slt t1, s4, t0
    bne t1, zero, sr_draw
    nop
    b sr_pick
    addiu s1, s1, LREC
sr_draw:
    lw t0, 12(s1)
    beq t0, zero, sr_out
    nop
    jal BEGIN
    nop
    move a0, zero
    move a1, zero
    move a2, zero
    jal COLOUR
    addiu a3, zero, BOX_ALPHA
    lw a0, 28(s1)
    lw a1, 32(s1)
    lw a2, 36(s1)
    lw a3, 40(s1)
    jal RECT
    ori t0, zero, 0xffff
    jal FLUSH
    nop
    jal END
    nop
    jal SETSIZE
    addiu a0, zero, SIZE
    lui t9, %hi(SUB_ZERO)
    lwc1 f12, %lo(SUB_ZERO)(t9)
    lwc1 f13, %lo(SUB_ZERO)(t9)
    jal MARGIN_X
    nop
    lui t9, %hi(SUB_ZERO)
    lwc1 f12, %lo(SUB_ZERO)(t9)
    lwc1 f13, %lo(SUB_ZERO)(t9)
    jal MARGIN_Y
    nop
    lwc1 f12, 4(s1)
    lwc1 f13, 8(s1)
    jal CURSOR
    nop
    jal PRINT
    lw a0, 12(s1)
    lw t0, 24(s1)
    beq t0, zero, sr_out
    nop
    lwc1 f12, 16(s1)
    lwc1 f13, 20(s1)
    jal CURSOR
    nop
    jal PRINT
    lw a0, 24(s1)
sr_out:
    ld v0, 56(sp)
    ld s4, 40(sp)
    ld s3, 32(sp)
    ld s2, 24(sp)
    ld s1, 16(sp)
    ld s0, 8(sp)
    ld ra, 0(sp)
    jr ra
    addiu sp, sp, 96
"""

EXT = {"ROOT_CB": ROOT_CB, "NOW_MS": 0x14B2A8, "BUSY": 0x1CE450, "KIND": 0x1CE47A8, "CLIP": 0x1CE46F8,
       "BEGIN": 0x14F230, "END": 0x14F278, "COLOUR": 0x175988, "RECT": 0x1759A8, "FLUSH": 0x175230,
       "SETSIZE": 0x1520B0, "MARGIN_X": 0x151FB0, "MARGIN_Y": 0x152030, "CURSOR": 0x151DB0,
       "PRINT": 0x1528E0, "NCLIPS": NCLIPS, "LREC": 48, "SIZE": SIZE, "BOX_ALPHA": BOX_ALPHA}
LREC = 48
END_START = 0x7FFFFFFF
OK_CHARS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,!?'\"-:;()/&%+=*")

# Clips whose words are already shown as text: the speech balloons (tools/balloons.py), now also shown while the
# voice plays (DECISIONS #21) - no subtitle.
NO_SUBS = {"ET2V%03d" % i for i in range(2, 9)} | {"ET3V002"} | {"ET3V%03d" % i for i in range(6, 12)} | \
    {"ET4V002", "ET4V004", "ET4V005", "ET6V002"} | {"ET6V%03d" % i for i in range(8, 14)} | \
    {"ET0V001"}     # the title call: the title screen shows the name (logo + NEON GENESIS EVANGELION PROJECT-E)


def wrap(text):
    text = text.strip()
    bad = set(text) - OK_CHARS - {"\n"}
    if bad:
        raise SystemExit("subs: characters not in the font list in %r: %s" % (text, "".join(sorted(bad))))
    rows = []
    for part in text.split("\n"):
        part = " ".join(part.split())
        if len(part) <= MAX_CHARS:
            rows.append(part)
            continue
        best = None                 # two rows of about equal length, a break after punctuation preferred
        for i, c in enumerate(part):
            if c != " ":
                continue
            a, b = part[:i], part[i + 1:]
            if len(a) > MAX_CHARS or len(b) > MAX_CHARS:
                continue
            cost = abs(len(a) - len(b)) - (8 if a[-1] in ".,!?:;-" else 0)
            if best is None or cost < best[0]:
                best = (cost, a, b)
        if best is None:
            raise SystemExit("subs: cannot fit %r in two rows of %d" % (part, MAX_CHARS))
        rows += [best[1], best[2]]
    if len(rows) > 2:
        raise SystemExit("subs: more than 2 rows (%d chars max): %r" % (MAX_CHARS, text))
    return rows


def load():
    """-> {clip number: [(start ms, [rows]), ...]}"""
    rows = [l.rstrip("\n").split("\t") for l in open(VOICES, encoding="utf-8")][1:]
    times = {}
    if not os.path.exists(TIMES):
        print("subs: no %s yet - no subtitles" % TIMES)
        return {}
    if True:
        for l in open(TIMES, encoding="utf-8"):
            if l.strip() and not l.startswith("#"):
                p = l.rstrip("\n").split("\t")
                times[p[0]] = [int(x) for x in p[1].split(",")] if p[1:] and p[1] else [0]
    out = {}
    for n, r in enumerate(rows):
        name, en = r[0], (r[2] if len(r) > 2 else "")
        notes = r[3] if len(r) > 3 else ""
        if not en.strip() or name in NO_SUBS or "balloon" in notes.lower():
            continue
        lines = [x.strip() for x in en.split("|")]
        t = times.get(name, [0])
        if len(t) != len(lines):
            raise SystemExit("subs: %s has %d lines but %d times in %s" % (name, len(lines),
                                                                         len(times.get(name, [0])), TIMES))
        top = name in TOP_CLIPS
        out[n] = [(t[i], wrap(lines[i].replace("\\n", "\n")), top) for i in range(len(lines))]
    return out


def layout(rws, top=False):
    """rows -> (x0, y0, x1, y1 floats per row, box ints)"""
    ys = ROW_Y_TOP[:len(rws)] if top else ROW_Y[-len(rws):]
    pos = []
    for r, y in zip(rws, ys):
        w = len(r) * ADV - (ADV - GLYPH_W)
        pos.append((320.0 - w / 2.0, float(y), w))
    bx0 = int(min(p[0] for p in pos)) - BOX_PAD_X
    bx1 = int(max(p[0] + p[2] for p in pos)) + BOX_PAD_X
    by0 = ys[0] - BOX_PAD_Y
    by1 = ys[-1] + ROW_H + BOX_PAD_Y
    return pos, (bx0, by0, bx1, by1)


def block(subs, test=False):
    """-> (bytes at ORG, labels)"""
    dummy = dict(EXT, SUB_PREV=0, SUB_START=0, SUB_TABLE=0, SUB_ZERO=0, SUB_TEST=0)
    n = len(mipsasm.assemble(CODE, ORG, dummy, ee=True)[0])
    a = ORG + ((n + 15) & ~15)
    prev, start = a, a + 32
    zero = start + 4 * 24
    testw = zero + 4
    table = testw + 12
    recs = table + 4 * NCLIPS
    blob = bytearray()            # line records, then strings appended after
    strings = bytearray()
    entries = {}
    items = sorted(subs.items())
    if test:
        items.append((-1, [(0, wrap("TEST subtitle: Welcome to NERV, the special agency. I'm Maya Ibuki."), False)]))
    nrec = sum(len(v) + 1 for _, v in items)
    str_base = recs + LREC * nrec
    for clip, lines in items:
        entries[clip] = recs + len(blob)
        for t, rws, top in lines:
            pos, box = layout(rws, top)
            ptrs = []
            for r in rws:
                ptrs.append(str_base + len(strings))
                strings += r.encode("ascii") + b"\0"
            rec = struct.pack("<I", t)
            for i in range(2):
                if i < len(rws):
                    rec += struct.pack("<ffI", pos[i][0], pos[i][1], ptrs[i])
                else:
                    rec += struct.pack("<ffI", 0.0, 0.0, 0)
            rec += struct.pack("<4i", *box) + bytes(4)
            assert len(rec) == LREC
            blob += rec
        blob += struct.pack("<I", END_START) + bytes(LREC - 4)
    ext = dict(EXT, SUB_PREV=prev, SUB_START=start, SUB_TABLE=table, SUB_ZERO=zero, SUB_TEST=testw)
    code, labels = mipsasm.assemble(CODE, ORG, ext, ee=True)
    out = bytearray(str_base + len(strings) - ORG)
    out[:len(code)] = code
    struct.pack_into("<f", out, zero - ORG, 0.0)
    if test:
        struct.pack_into("<I", out, testw - ORG, entries[-1])
    for clip, addr in entries.items():
        if clip >= 0:
            struct.pack_into("<I", out, table - ORG + 4 * clip, addr)
    out[recs - ORG:recs - ORG + len(blob)] = blob
    out[str_base - ORG:] = strings
    end = (ORG + len(out) + 255) & ~255
    out += bytes(end - ORG - len(out))
    labels["end"] = end
    return bytes(out), labels


def at(addr):
    return addr - 0x100000 + 0x1000


def dat(addr):
    return addr - 0x1AE000 + 0xAF000


def apply(elf, test=None):
    if test is None:
        test = bool(os.environ.get("TE_SUBTEST"))
    subs = load()
    b = bytearray(elf)
    data, labels = block(subs, test)
    end = labels["end"]
    assert FILE_OFF + len(data) <= len(b), "subtitle block too big for the debug-section room"
    # root callback -> sub_root
    w1, w2 = struct.unpack_from("<2I", b, at(ROOT_SITE[0]))
    assert (w1, w2) == (0x3C040010, 0x248415C8), (hex(w1), hex(w2))
    hi, lo = (labels["sub_root"] + 0x8000) >> 16, labels["sub_root"] & 0xFFFF
    struct.pack_into("<2I", b, at(ROOT_SITE[0]), 0x3C040000 | hi, 0x24840000 | lo)
    for a in ADVANCE_SITES:
        assert struct.unpack_from("<I", b, at(a))[0] == 0x3C013FC0, hex(a)
        struct.pack_into("<I", b, at(a), 0x3C014000)
    # heap start
    hi, lo = (end + 0x8000) >> 16, end & 0xFFFF
    o_hi, o_lo = (OLD_END + 0x8000) >> 16, OLD_END & 0xFFFF
    for lui, addiu in HEAP_PAIRS:
        w1, w2 = struct.unpack_from("<I", b, at(lui))[0], struct.unpack_from("<I", b, at(addiu))[0]
        assert w1 >> 26 == 0x0F and w1 & 0xFFFF == o_hi and w2 >> 26 == 0x09 and w2 & 0xFFFF == o_lo, hex(lui)
        struct.pack_into("<I", b, at(lui), (w1 & 0xFFFF0000) | hi)
        struct.pack_into("<I", b, at(addiu), (w2 & 0xFFFF0000) | lo)
    assert struct.unpack_from("<I", b, dat(BREAK_WORD))[0] == OLD_END
    struct.pack_into("<I", b, dat(BREAK_WORD), end)
    # third program header; drop the section table (it describes the debug data we overwrite)
    phoff, = struct.unpack_from("<I", b, 0x1C)
    phnum, = struct.unpack_from("<H", b, 0x2C)
    assert phnum == 2 and b[phoff + 64:phoff + 96] == bytes(32)
    b[FILE_OFF:FILE_OFF + len(data)] = data
    struct.pack_into("<8I", b, phoff + 64, 1, FILE_OFF, ORG, ORG, len(data), len(data), 7, 0x10)
    struct.pack_into("<H", b, 0x2C, 3)
    struct.pack_into("<I", b, 0x20, 0)           # e_shoff
    struct.pack_into("<3H", b, 0x2E, 0, 0, 0)     # e_shentsize, e_shnum, e_shstrndx
    print("subtitles: %d clips, block 0x%X-0x%X%s" % (len(subs), ORG, end, " (TEST line on)" if test else ""))
    return bytes(b)


def check():
    subs = load()
    for clip, lines in sorted(subs.items()):
        for t, rws, top in lines:
            print("%3d %6d %s %s" % (clip, t, "top" if top else "   ", " / ".join(rws)))
    print("%d clips with subtitles" % len(subs))


if __name__ == "__main__":
    if sys.argv[1:2] == ["check"]:
        check()
