#!/usr/bin/env python3
"""
Drive Typing-E Keikaku in the private, invisible PCSX2 (tools/ps2/pcsx2_ctl.py) with a list of steps.
The game is played with a USB keyboard: PCSX2's "hidkbd" device passes the key messages we post to its
window on to the game (pcsx2_setup.py). Pad buttons are mapped to keys too (Return = Start, K = Cross ...).

  python -X utf8 -I tools/game.py [--disc test_j.bin] [--load SLOT] STEP ...
Steps:
  wait:SECONDS          let the game run
  key:NAME[*N]          tap a key (Return, Escape, Back, Space, Up, Down, Left, Right, Tab, F1.., a letter
                        or digit, or one of - ; : , . /), N times
  hold:NAME:SECONDS     hold a key down (pad d-pad moves the game's pointer)
  type:TEXT             type letters/digits/punctuation (space = Space), ~8 keys a second
  shot:NAME             screenshot -> captures/<NAME>.png
  save:SLOT             save state (PCSX2 slot 1-9)
  poke:ADDR:VALUE       write a 32-bit word to PS2 memory
  point:X:Y             put the game's pointer at X,Y (640x448 screen; 0x1CF2778/0x1CF277C)
  click                 press Cross (pointer click)
  menu                  from power-on to the main lesson menu (title, New Registration, format the card
                        if asked, default name, OK)
  peek:ADDR:LEN         print PS2 memory (hex)
  dump:ADDR:LEN:NAME    PS2 memory -> captures/<NAME>.bin (slow: ~50 KB/s)
  auto:ADDR:STRIDE:N[:S[:ZADDR]] play N targets: read the current entry index (32-bit at ADDR), look the entry up in
                        the lesson list the program copied to 0x1AE980 (index table 0x1AE4D0; STRIDE 4 =
                        single entries, 8 = pairs, typed form second) and type it once the index has
                        held still for S seconds (default 0.8). auto:...:S:ZADDR also zeroes the
                        32-bit counter at ZADDR before the last word (Lesson 2 mistypes: 1b0014). Lesson 2: auto:1fdb90:4:N
"""
import ctypes
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "ps2"))
sys.path.insert(0, os.path.join(HERE, "capture"))
import hidden_desktop  # noqa: E402
import pcsx2_ctl  # noqa: E402

user32 = ctypes.windll.user32
REPO = os.path.normpath(os.path.join(HERE, ".."))

VK = {"Return": 0x0D, "Escape": 0x1B, "Back": 0x08, "Space": 0x20, "Tab": 0x09,
      "Left": 0x25, "Up": 0x26, "Right": 0x27, "Down": 0x28,
      "-": 0xBD, ";": 0xBA, ":": 0xBA, ",": 0xBC, ".": 0xBE, "/": 0xBF, "Shift": 0x10}
for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
    VK[c] = ord(c)
for i in range(1, 13):
    VK[f"F{i}"] = 0x6F + i
EXTENDED = {"Left", "Up", "Right", "Down"}


def post_key(p, name, up):
    vk = VK[name.upper() if len(name) == 1 else name]
    scan = user32.MapVirtualKeyW(vk, 0)
    lparam = 1 | (scan << 16) | ((1 << 24) if name in EXTENDED else 0) | (((1 << 30) | (1 << 31)) if up else 0)
    hwnd = p.hwnd
    hidden_desktop.on_desktop(lambda: user32.PostMessageW(hwnd, 0x0101 if up else 0x0100, vk, lparam))


def tap(p, name, hold=0.08, after=0.12):
    post_key(p, name, False)
    time.sleep(hold)
    post_key(p, name, True)
    time.sleep(after)


MACROS = {
    "menu": ["wait:35", "key:Return", "wait:4", "key:Return", "wait:4", "point:560:352", "wait:0.5",
             "key:Return", "wait:3", "point:264:248", "wait:0.3", "key:Return", "wait:8", "point:360:229",
             "wait:0.3", "key:Return", "wait:8", "key:Return", "wait:5"],
}


LIST, INDEX = 0x1AE980, 0x1AE4D0
STATE = 0x1AFFF8  # Lesson 2 round state (99 while a word is typed, 0xB.. at the end)
KEYS = {0x18: "Space", 0x44: "-", 0x45: ";", 0x46: ":", 0x47: "/", 0x48: ",", 0x49: "."}
for _i in range(10):
    KEYS[0x20 + _i] = str(_i)
for _i in range(26):
    KEYS[0x2A + _i] = chr(65 + _i)


def target(p, addr, stride):
    """The current entry's typed form as key names, and its index."""
    i = p.pine.read32(addr)
    slot = i * 2 + 1 if stride == 8 else i
    off = p.pine.read32(INDEX + slot * 4)
    raw = p.pine.read_block(LIST + off, 64).split(b"\0")[0]
    return i, [KEYS[c] for c in raw if c in KEYS]


def settle(p, addr, still=0.8, limit=8):
    """Wait until the index stops changing (the program re-rolls a random pick until it finds an unused one)."""
    last, since, t0 = p.pine.read32(addr), time.time(), time.time()
    while time.time() - t0 < limit:
        time.sleep(0.1)
        v = p.pine.read32(addr)
        if v != last:
            last, since = v, time.time()
        elif time.time() - since >= still:
            break


def auto(p, addr, stride, n, still=0.8, zero=None):
    for w in range(n):
        settle(p, addr, still)
        if zero is not None and w == n - 1:  # test aid: clear a counter (e.g. mistypes) before the last word
            p.pine.write32(zero, 0)
        i, keys = target(p, addr, stride)
        print("auto", i, "".join(" " if k == "Space" else k for k in keys))
        state = p.pine.read32(STATE)
        last = w == n - 1 and n > 1
        for attempt in range(3):  # keys can be dropped during an animation: type it again (a few misses)
            for j, k in enumerate(keys):
                tap(p, k)
                if j == 0:
                    time.sleep(0.3)  # the key after a word's first letter was sometimes lost
            t = time.time()
            # the last word of a round: no new index comes, the round state changes instead (and quickly:
            # the end-of-round balloon is short)
            while time.time() - t < (2 if last else 9):
                if (p.pine.read32(STATE) != state) if last else (p.pine.read32(addr) != i):
                    break
                time.sleep(0.05)
            else:
                print("  again")
                continue
            break


def run(steps, disc="test_j.bin", load=None):
    p = pcsx2_ctl.Pcsx2(os.path.join(REPO, disc))
    try:
        p.wait_ready()
        if load:
            p.load_state(int(load))
        flat = []
        for s in steps:
            flat.extend(MACROS.get(s, [s]))
        for s in flat:
            kind, _, arg = s.partition(":")
            if kind == "wait":
                time.sleep(float(arg))
            elif kind == "key":
                name, _, n = arg.partition("*")
                for _ in range(int(n or 1)):
                    tap(p, name, after=0.35)
            elif kind == "hold":
                name, sec = arg.rsplit(":", 1)
                post_key(p, name, False)
                time.sleep(float(sec))
                post_key(p, name, True)
                time.sleep(0.3)
            elif kind == "type":
                for ch in arg:
                    tap(p, "Space" if ch == " " else ch)
            elif kind == "shot":
                out = os.path.join(REPO, "captures", arg + ".png")
                os.makedirs(os.path.dirname(out), exist_ok=True)
                p.shot(out)
                print("shot", out)
            elif kind == "save":
                p.save_state(int(arg))
                print("saved state", arg)
            elif kind == "poke":
                a, v = arg.split(":")
                p.pine.write32(int(a, 16), int(v, 0) & 0xFFFFFFFF)
            elif kind == "point":
                x, y = arg.split(":")
                for _ in range(3):  # the drift can move it back between frames
                    p.pine.write32(0x1CF2778, int(x))
                    p.pine.write32(0x1CF277C, int(y))
                    time.sleep(0.05)
            elif kind == "click":
                p.press("Cross", hold=0.12, after=0.5)
            elif kind == "peek":
                a, n = arg.split(":")
                print(a, p.pine.read_block(int(a, 16), int(n, 0)).hex(" "))
            elif kind == "auto":
                a, st, n, *w = arg.split(":")
                auto(p, int(a, 16), int(st), int(n), float(w[0]) if w else 0.8,
                     int(w[1], 16) if len(w) > 1 else None)
            elif kind == "dump":  # dump:ADDR:N:file -> captures/file.bin
                a, n, f = arg.split(":")
                out = os.path.join(REPO, "captures", f + ".bin")
                os.makedirs(os.path.dirname(out), exist_ok=True)
                a, n, buf = int(a, 16), int(n, 0), bytearray()
                while len(buf) < n:
                    k = min(0x4000, n - len(buf))
                    buf += p.pine.read_block(a + len(buf), k)
                open(out, "wb").write(bytes(buf))
                print("dumped", out)
            else:
                raise SystemExit("unknown step " + s)
    finally:
        p.stop()


def main(argv):
    disc, load, steps = "test_j.bin", None, []
    i = 0
    while i < len(argv):
        if argv[i] == "--disc":
            disc = argv[i + 1]
            i += 2
        elif argv[i] == "--load":
            load = argv[i + 1]
            i += 2
        else:
            steps.append(argv[i])
            i += 1
    if not steps:
        print(__doc__)
        return 2
    run(steps, disc, load)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
