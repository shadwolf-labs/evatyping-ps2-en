#!/usr/bin/env python3
"""
PAC archives of Typing-E Keikaku (ET_M.PAC, ET_S.PAC, ET_Q.PAC, also ET0M.BIN).

Layout: u32 count, then count records of 20 bytes: u32 offset, u32 size, char name[12].
Members of the .PAC files are run-length packed (program FUN_00109d90):
  byte b < 0x80: b literal bytes follow;  b >= 0x80: next byte repeated (b & 0x7f) times.
The packed size in the record is the stream length; unpacking stops when it is used up.
ET0M.BIN members (lesson word lists) are stored plain.

  python -X utf8 -I tools/pac.py list ARCHIVE
  python -X utf8 -I tools/pac.py unpack ARCHIVE OUTDIR      (unpacks members, *.BIN = unpacked data)
"""
import os
import struct
import sys


def read(path_or_bytes):
    d = open(path_or_bytes, "rb").read() if isinstance(path_or_bytes, str) else path_or_bytes
    n = struct.unpack_from("<I", d)[0]
    out = []
    for i in range(n):
        o, s = struct.unpack_from("<II", d, 4 + i * 20)
        name = d[12 + i * 20:24 + i * 20].split(b"\0")[0].decode("ascii")
        out.append((name, o, s, d[o:o + s]))
    return out


def unrle(src):
    out = bytearray()
    i = 0
    while i < len(src):
        b = src[i]
        if b & 0x80:
            out += bytes([src[i + 1]]) * (b & 0x7F)
            i += 2
        else:
            out += src[i + 1:i + 1 + b]
            i += 1 + b
    return bytes(out)


def rle(data):
    """Pack so that FUN_00109d90 gives `data` back (runs of 3+ as repeats, max 127 per command)."""
    out = bytearray()
    i, n = 0, len(data)
    lit = bytearray()

    def flush():
        while lit:
            chunk = lit[:127]
            out.append(len(chunk))
            out.extend(chunk)
            del lit[:127]

    while i < n:
        j = i
        while j < n and j - i < 127 and data[j] == data[i]:
            j += 1
        if j - i >= 3:
            flush()
            out += bytes([0x80 | (j - i), data[i]])
            i = j
        else:
            lit.append(data[i])
            i += 1
    flush()
    return bytes(out)


def build(members, align=4):
    """members: list of (name, stored bytes). Returns archive bytes (offsets aligned like the original)."""
    n = len(members)
    pos = 4 + 20 * n
    pos = (pos + align - 1) // align * align
    head = bytearray(struct.pack("<I", n))
    body = bytearray()
    for name, data in members:
        head += struct.pack("<II", pos + len(body), len(data)) + name.encode("ascii").ljust(12, b"\0")
        body += data
        while (pos + len(body)) % align:
            body += b"\0"
    head += b"\0" * (pos - len(head))
    return bytes(head + body)


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd, arc = argv[0], argv[1]
    packed = arc.upper().endswith(".PAC")
    if cmd == "list":
        for name, o, s, data in read(arc):
            print(f"{name:12s} {o:8x} {s:8d}" + (f" -> {len(unrle(data)):8d}" if packed else ""))
    elif cmd == "unpack":
        os.makedirs(argv[2], exist_ok=True)
        for name, o, s, data in read(arc):
            open(os.path.join(argv[2], name), "wb").write(unrle(data) if packed else data)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
