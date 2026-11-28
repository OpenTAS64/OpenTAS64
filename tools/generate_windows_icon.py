#!/usr/bin/env python3
"""Build a Windows .ico resource from the BMP in assets using a classic DIB."""
import struct
import sys
from pathlib import Path

icon_path = Path(sys.argv[1])
output_path = Path(sys.argv[2])
bmp = icon_path.read_bytes()
if bmp[:2] != b"BM":
    raise SystemExit("Embedded icon data is not a BMP file.")

pixel_offset = struct.unpack_from("<I", bmp, 10)[0]
width, height, planes, bits = struct.unpack_from("<iiHH", bmp, 18)
if width <= 0 or height <= 0 or bits not in (24, 32):
    raise SystemExit("Unsupported embedded BMP format.")
if planes != 1:
    raise SystemExit("Unsupported BMP plane count.")

# Normalize the extended BMP header (e.g. BITMAPV5HEADER) to a classic
# 40-byte BITMAPINFOHEADER, which Windows resource compiler accepts.
row_stride = ((width * bits + 31) // 32) * 4
pixel_data = bmp[pixel_offset:pixel_offset + row_stride * height]
if len(pixel_data) != row_stride * height:
    raise SystemExit("BMP pixel data is incomplete.")
dib_header = struct.pack("<IiiHHIIiiII", 40, width, height * 2, 1, bits,
                         0, len(pixel_data), 0, 0, 0, 0)
mask_stride = ((width + 31) // 32) * 4
and_mask = bytes(mask_stride * height)
image = dib_header + pixel_data + and_mask

directory = struct.pack("<HHH", 0, 1, 1)
entry = struct.pack("<BBBBHHII", 0 if width >= 256 else width,
                    0 if height >= 256 else height, 0, 0, 1, bits,
                    len(image), 22)
output_path.parent.mkdir(parents=True, exist_ok=True)
output_path.write_bytes(directory + entry + image)
