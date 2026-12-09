#!/usr/bin/env python3
"""
kct_dial_pack.py — build a custom photo watch-face ("dial.bin") for the
Denver SWG-339 and other Fundo/KCT SiFli watches, reverse-engineered from the
Smart Life Plus / ORunning Plus app (class com.oplayer...dialNewDesign.m0).

File format ("JKDZ", type "100" = raw RGB565 background), 64-byte header:

  off size field
  0   4    CRC32 of body (everything after byte 64), little-endian
  4   4    magic 0x4A 0x4B 0x44 0x5A  = "JKDZ"
  8   4    total file length, LE
  12  1    header size = 64 (0x40)
  13  1    0
  14  1    version = 1
  15  1    0
  16  2    screen width,  LE16   (360 for SWG-339)
  18  2    screen height, LE16   (360)
  20  4    dial id (lower 32 bits), LE
  24  2    image width,  LE16
  26  2    image height, LE16
  28  4    image-data offset = 64, LE
  32  4    image-data size = w*h*2 (RGB565), LE
  36  4    offset of trailing/extra block = 64 + image size, LE
  40  4    secondary-resource size (0 for a plain photo), LE
  44  2    secondary-resource count/flag (0), LE16
  46  2    0
  48  1    type flag = 1
  49  1    0
  50..63   0xFF padding
  64..     body: RGB565 big-endian pixels, row-major, top-left first

Pixel packing (app's pi.f.a + pi.f.e):
  565 = ((B>>3)&31) | (((R>>3)&31)<<11) | (((G>>2)&63)<<5)   ; written big-endian

Transfer (BLE): start packet is inner frame cmd=0x16 key=0x03 with payload
  [0x01, 0x03, slot, lenLE(4)]  (slot = target dial index),
then stream the whole dial.bin in MTU-sized chunks over the write char.

Usage:
  python3 kct_dial_pack.py photo.jpg dial.bin [--w 360] [--h 360] [--id N] [--fit cover|contain]
"""
import sys, struct, zlib, argparse
from PIL import Image

MAGIC = bytes([0x4A, 0x4B, 0x44, 0x5A])  # "JKDZ"

def to_rgb565_be(img: Image.Image) -> bytes:
    img = img.convert("RGB")
    px = img.load()
    w, h = img.size
    out = bytearray(w * h * 2)
    i = 0
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            v = ((b >> 3) & 0x1F) | (((r >> 3) & 0x1F) << 11) | (((g >> 2) & 0x3F) << 5)
            out[i] = (v >> 8) & 0xFF   # big-endian: high byte first
            out[i + 1] = v & 0xFF
            i += 2
    return bytes(out)

def fit_image(img, w, h, mode):
    if mode == "contain":
        im = img.copy(); im.thumbnail((w, h), Image.LANCZOS)
        bg = Image.new("RGB", (w, h), (0, 0, 0))
        bg.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
        return bg
    # cover (default): scale to fill, center-crop
    src_r = img.width / img.height; dst_r = w / h
    if src_r > dst_r:
        nh = h; nw = round(h * src_r)
    else:
        nw = w; nh = round(w / src_r)
    im = img.resize((nw, nh), Image.LANCZOS)
    return im.crop(((nw - w) // 2, (nh - h) // 2, (nw - w) // 2 + w, (nh - h) // 2 + h))

def build_dial(image_path, screen_w, screen_h, dial_id, fit):
    img = fit_image(Image.open(image_path), screen_w, screen_h, fit)
    body = to_rgb565_be(img)            # raw RGB565 background
    img_w, img_h = img.size
    img_size = img_w * img_h * 2
    total = 64 + len(body)
    hdr = bytearray(b"\xFF" * 64)
    struct.pack_into("<I", hdr, 0, zlib.crc32(body) & 0xFFFFFFFF)
    hdr[4:8] = MAGIC
    struct.pack_into("<I", hdr, 8, total)
    hdr[12] = 64; hdr[13] = 0; hdr[14] = 1; hdr[15] = 0
    struct.pack_into("<H", hdr, 16, screen_w)
    struct.pack_into("<H", hdr, 18, screen_h)
    struct.pack_into("<I", hdr, 20, dial_id & 0xFFFFFFFF)
    struct.pack_into("<H", hdr, 24, img_w)
    struct.pack_into("<H", hdr, 26, img_h)
    struct.pack_into("<I", hdr, 28, 64)
    struct.pack_into("<I", hdr, 32, img_size)
    struct.pack_into("<I", hdr, 36, 64 + img_size)
    struct.pack_into("<I", hdr, 40, 0)
    struct.pack_into("<H", hdr, 44, 0)
    hdr[46] = 0; hdr[47] = 0
    hdr[48] = 1; hdr[49] = 0
    return bytes(hdr) + body

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image"); ap.add_argument("out")
    ap.add_argument("--w", type=int, default=360); ap.add_argument("--h", type=int, default=360)
    ap.add_argument("--id", type=int, default=1000); ap.add_argument("--fit", choices=["cover","contain"], default="cover")
    a = ap.parse_args()
    data = build_dial(a.image, a.w, a.h, a.id, a.fit)
    with open(a.out, "wb") as f: f.write(data)
    print(f"wrote {a.out}: {len(data)} bytes  ({a.w}x{a.h} RGB565)")
    print(f"start packet payload (inner 0x16/0x03): 01 03 <slot> " +
          " ".join(f"{b:02X}" for b in struct.pack('<I', len(data))))

if __name__ == "__main__":
    main()
