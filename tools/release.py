#!/usr/bin/env python3
"""Release: make the xdelta (VCDIFF) patch from the Redump .bin to the translated disc (test_j.bin), check it by
applying it to the original, and write work/release/ (patch + README.txt with checksums).

  python -X utf8 -I tools/release.py VERSION [--disc FILE.bin]

The translated disc is the same size as the original (files are rewritten in place; ET0M.BIN moved into free
sectors), so tools/vcdiff.py's same-offset windows suffice: plain RFC 3284 with xdelta3's Adler-32 per window,
so xdelta3 / Delta Patcher refuse a wrong source file.
"""
import hashlib
import os
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vcdiff  # noqa: E402

REPO = os.path.normpath(os.path.join(HERE, ".."))
ORIG_NAME = "TVware Jouhou Kakumei Series - Shin Seiki Evangelion - Typing E Keikaku (Japan)"
ORIGINAL = os.path.join(REPO, ORIG_NAME + ".bin")
TEST = os.path.join(REPO, "test_j.bin")
FILE_NAME = "Evangelion.Typing-E.Keikaku"
SRC_SIZE = 34007568                                  # Redump SLPS-20094, NOTES.md
SRC_CRC = 0x5ED6B6E5
SRC_MD5 = "5bf2ec1045193f9d4aa09704292ff1bd"
SRC_SHA1 = "a12d6813a25bea6a9132162142aceabf0cbfbde0"


def sums(b):
    return "%d bytes, CRC32 %08X, MD5 %s, SHA-1 %s" % (
        len(b), zlib.crc32(b), hashlib.md5(b).hexdigest(), hashlib.sha1(b).hexdigest())


def main(argv):
    version = argv[0]
    disc = argv[argv.index("--disc") + 1] if "--disc" in argv else TEST
    out = os.path.join(REPO, "work", "release")
    os.makedirs(out, exist_ok=True)
    src = open(ORIGINAL, "rb").read()
    assert len(src) == SRC_SIZE and zlib.crc32(src) == SRC_CRC and hashlib.md5(src).hexdigest() == SRC_MD5 \
        and hashlib.sha1(src).hexdigest() == SRC_SHA1, "not the Redump image"
    tgt = open(disc, "rb").read()
    assert len(tgt) == len(src), "translated disc has a different size"
    print("original (Redump SLPS-20094):", sums(src), flush=True)
    print("translated disc:", sums(tgt), flush=True)
    pname = "%s.English.%s.xdelta" % (FILE_NAME, version)
    ppath = os.path.join(out, pname)
    patch = vcdiff.make(src, tgt)
    open(ppath, "wb").write(patch)
    print("patch %s: %d bytes" % (pname, len(patch)), flush=True)
    back = vcdiff.apply(src, patch)
    assert back == tgt, "patch does not reproduce the disc"
    print("patch applied to the Redump image gives the translated disc")
    psha = hashlib.sha256(patch).hexdigest()
    open(os.path.join(out, "README.txt"), "w", encoding="utf-8", newline="\r\n").write(
        "Neon Genesis Evangelion: Typing Project E (PS2) - English translation %s by shadwolf-labs\n"
        "(original title: TVware Jouhou Kakumei Series - Shinseiki Evangelion: Typing E Keikaku,\n"
        " Gainax 2001, SLPS-20094)\n"
        "\n"
        "Apply \"%s\" with Delta Patcher or another xdelta patcher to the Redump image's .bin\n"
        "(Redump \"%s\"):\n"
        "  %s\n"
        "Keep the .cue that comes with it.\n\n"
        "Patched .bin:\n  %s\n\n"
        "Patch SHA-256: %s\n"
        "A USB keyboard is needed to play, as with the original game.\n"
        % (version, pname, ORIG_NAME, sums(src), sums(tgt), psha))
    print("->", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
