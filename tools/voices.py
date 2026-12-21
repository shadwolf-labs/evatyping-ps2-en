#!/usr/bin/env python3
"""
Voice clips of Typing-E Keikaku: ET_V/EVA.IPA = "HEAD" (u32 data start 0x800, entry count 0x80 ...),
"OFFT" at 0x20: from 0x30, 16-byte records (u32 offset, u32 size, 0, 0); 113 of 128 used. Each clip is
headerless mono PS2 ADPCM (16-byte frames). The program names clip i "ET_V/<name>" in the list of
pointers at 0x1CE288 (index in that list = record number; FUN_0014b368 looks names up).

  python -X utf8 -I tools/voices.py names              record -> name
  python -X utf8 -I tools/voices.py wav OUTDIR [RATE]   every clip as WAV (default 22050 Hz)
"""
import os
import struct
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
import vag  # noqa: E402

IPA = os.path.join(REPO, "work", "disc", "ET_V", "EVA.IPA")
ELF = os.path.join(REPO, "work", "disc", "SLPS_200.94")


def off(v):
    return v - 0x1AE000 + 0xAF000 if v < 0x1F3D00 else v - 0x1F3D00 + 0xF4D00


def names():
    d = open(ELF, "rb").read()
    out, i = [], 0
    while True:
        p = struct.unpack_from("<I", d, off(0x1CE288) + 4 * i)[0]
        if not p:
            return out
        o = off(p)
        out.append(d[o:d.index(b"\0", o)].decode("ascii"))
        i += 1


def clips():
    d = open(IPA, "rb").read()
    out = []
    for i in range(128):
        o, s = struct.unpack_from("<II", d, 0x30 + 16 * i)
        out.append(d[o:o + s] if s else b"")
    return out


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    ns = names()
    cs = clips()
    if argv[0] == "names":
        for i, n in enumerate(ns):
            print(i, n, len(cs[i]) if i < len(cs) else "-")
    elif argv[0] == "wav":
        rate = int(argv[2]) if len(argv) > 2 else 22050
        os.makedirs(argv[1], exist_ok=True)
        for i, c in enumerate(cs):
            if not c:
                continue
            name = ns[i].split("/")[-1].replace(".BIN", "") if i < len(ns) else f"clip{i:03d}"
            pcm = vag.decode(c)
            with wave.open(os.path.join(argv[1], f"{i:03d}_{name}.wav"), "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
                w.writeframes(pcm.tobytes())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
