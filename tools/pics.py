#!/usr/bin/env python3
"""
Pictures of Typing-E Keikaku: unpacked PAC members (tools/pac.py) hold u32 count, then count x (u32 offset,
u32 size), then the pictures. Picture: 0x30-byte header (u16 width at 0x18, u16 height at 0x1A, u32 palette offset at 0x1C, 0x13 =
PSMT8 at 0x0E), width*height 8-bit pixels, then a 256-colour RGBA palette (PS2 order: entries 8-15 and
16-23 of every 32 swapped; alpha 0x80 = opaque).

  python -X utf8 tools/pics.py png MEMBER.BIN OUTDIR       one PNG per picture
  python -X utf8 tools/pics.py all PACDIR OUTDIR           every member of a folder
  python -X utf8 tools/pics.py sheet PNGDIR OUT.png        contact sheet (thumbnails, file names)
  python -X utf8 tools/pics.py atlas PACDIR OUTDIR         one atlas PNG per member (strips side by side):
                                                           the editing unit (script/pics/<ARCHIVE>/<MEMBER>.png)
"""
import glob
import os
import struct
import sys

from PIL import Image, ImageDraw


def unswizzle_index(i):
    """PS2 CSM1 palette order: within each block of 32, entries 8-15 and 16-23 swap."""
    b = i & 0x18
    return (i & ~0x18) | (0x10 if b == 0x08 else 0x08 if b == 0x10 else b)


def pictures(data):
    n = struct.unpack_from("<I", data)[0]
    for k in range(n):
        o, s = struct.unpack_from("<II", data, 4 + 8 * k)
        yield k, data[o:o + s]


def to_image(pic):
    w, h = struct.unpack_from("<HH", pic, 0x18)
    psm = pic[0x0E]
    if psm != 0x13:
        raise ValueError(f"pixel format {psm:#x} not handled")
    px = pic[0x30:0x30 + w * h]
    pal = pic[0x30 + w * h:0x30 + w * h + 1024]
    rgba = []
    for i in range(256):
        j = unswizzle_index(i)
        r, g, b, a = pal[j * 4:j * 4 + 4]
        rgba.append((r, g, b, min(255, a * 2)))
    img = Image.new("RGBA", (w, h))
    img.putdata([rgba[p] for p in px])
    return img


def palette_rgba(pic):
    w, h = struct.unpack_from("<HH", pic, 0x18)
    pal = pic[0x30 + w * h:0x30 + w * h + 1024]
    out = []
    for i in range(256):
        j = unswizzle_index(i)
        r, g, b, a = pal[j * 4:j * 4 + 4]
        out.append((r, g, b, min(255, a * 2)))
    return out


def from_image(pic, img):
    """Put an edited RGBA image back into picture bytes `pic`, keeping its palette: every pixel takes the
    nearest palette colour (RGB distance, alpha weighted). Returns new picture bytes (same size)."""
    import numpy as np
    w, h = struct.unpack_from("<HH", pic, 0x18)
    img = img.convert("RGBA")
    if img.size != (w, h):
        raise ValueError(f"picture is {w}x{h}, image is {img.size}")
    pal = np.array(palette_rgba(pic), dtype=np.int32)                # 256 x 4
    px = np.array(img, dtype=np.int32).reshape(-1, 4)                # N x 4
    out = np.frombuffer(pic[0x30:0x30 + w * h], dtype=np.uint8).copy()
    changed = np.nonzero((pal[out] != px).any(1))[0]                 # only edited pixels are re-mapped
    for s in range(0, len(changed), 65536):
        idx = changed[s:s + 65536]
        chunk = px[idx]
        d = ((chunk[:, None, :3] - pal[None, :, :3]) ** 2).sum(2) + 4 * (chunk[:, None, 3] - pal[None, :, 3]) ** 2
        out[idx] = d.argmin(1)
    return pic[:0x30] + out.tobytes() + pic[0x30 + w * h:]


def replace_pictures(member, images):
    """member: unpacked member bytes; images: {index: PIL image}. Returns new member bytes."""
    n = struct.unpack_from("<I", member)[0]
    m = bytearray(member)
    for k in range(n):
        if k in images:
            o, s = struct.unpack_from("<II", member, 4 + 8 * k)
            new = from_image(member[o:o + s], images[k])
            m[o:o + s] = new
    return bytes(m)


def atlas(member):
    """All pictures of an unpacked member side by side (x = 256 * index), as one RGBA image."""
    ims = [to_image(pic) for _k, pic in pictures(member)]
    W = sum(256 for _ in ims[:-1]) + ims[-1].width
    A = Image.new("RGBA", (W, max(i.height for i in ims)), (0, 0, 0, 0))
    for k, im in enumerate(ims):
        A.paste(im, (256 * k, 0))
    return A


def from_atlas(member, img):
    """Split an edited atlas back into the member's pictures (only pictures that changed are rewritten)."""
    img = img.convert("RGBA")
    images = {}
    for k, pic in pictures(member):
        w, h = struct.unpack_from("<HH", pic, 0x18)
        part = img.crop((256 * k, 0, 256 * k + w, h))
        if part.tobytes() != to_image(pic).tobytes():
            images[k] = part
    return replace_pictures(member, images)


def member_pngs(path, outdir):
    os.makedirs(outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(path))[0]
    data = open(path, "rb").read()
    out = []
    for k, pic in pictures(data):
        p = os.path.join(outdir, f"{base}_{k}.png")
        to_image(pic).save(p)
        out.append(p)
    return out


def sheet(pngdir, out, thumb=256, cols=6):
    files = sorted(glob.glob(os.path.join(pngdir, "*.png")))
    rows = (len(files) + cols - 1) // cols
    S = Image.new("RGB", (cols * (thumb + 8), rows * (thumb + 24)), (40, 40, 40))
    d = ImageDraw.Draw(S)
    for i, f in enumerate(files):
        im = Image.open(f)
        im.thumbnail((thumb, thumb))
        x, y = (i % cols) * (thumb + 8), (i // cols) * (thumb + 24)
        S.paste(im, (x, y + 16), im)
        d.text((x, y), os.path.basename(f), fill=(255, 255, 0))
    S.save(out)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    if argv[0] == "png":
        for p in member_pngs(argv[1], argv[2]):
            print(p)
    elif argv[0] == "all":
        for f in sorted(glob.glob(os.path.join(argv[1], "*.BIN"))):
            try:
                member_pngs(f, argv[2])
            except Exception as e:  # noqa: BLE001
                print(f, "skipped:", e)
    elif argv[0] == "atlas":
        os.makedirs(argv[2], exist_ok=True)
        for f in sorted(glob.glob(os.path.join(argv[1], "*.BIN"))):
            try:
                atlas(open(f, "rb").read()).save(os.path.join(argv[2], os.path.basename(f)[:-4] + ".png"))
            except Exception as e:  # noqa: BLE001
                print(f, "skipped:", e)
    elif argv[0] == "sheet":
        sheet(argv[1], argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
