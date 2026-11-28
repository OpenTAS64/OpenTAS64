#!/usr/bin/env python3
"""Generate a Windows ICO (256px) from a square BMP using only the Python stdlib."""
import struct
import sys
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
bmp = src.read_bytes()
if bmp[:2] != b"BM":
    raise SystemExit("Input must be BMP.")
offset = struct.unpack_from("<I", bmp, 10)[0]
header_size = struct.unpack_from("<I", bmp, 14)[0]
width, signed_height = struct.unpack_from("<ii", bmp, 18)
planes, bpp = struct.unpack_from("<HH", bmp, 26)
if width <= 0 or signed_height == 0 or planes != 1 or bpp not in (24, 32):
    raise SystemExit("Unsupported BMP format.")
height = abs(signed_height)
if width != height:
    raise SystemExit("Icon source must be square.")
stride = ((width*bpp+31)//32)*4
raw = bmp[offset:offset+stride*height]
if len(raw) != stride*height:
    raise SystemExit("Incomplete BMP pixels.")

# Convert to top-down RGBA rows, honoring BMP's bottom-up convention.
rows=[]
for y in range(height):
    src_y = y if signed_height < 0 else height-1-y
    row=raw[src_y*stride:(src_y+1)*stride]
    pixels=[]
    for x in range(width):
        i=x*(bpp//8)
        b,g,r=row[i:i+3]
        a=row[i+3] if bpp==32 else 255
        pixels.append((r,g,b,a))
    rows.append(pixels)

size=256
scaled=[]
for y in range(size):
    sy=min(height-1, y*height//size)
    row=[]
    for x in range(size):
        sx=min(width-1, x*width//size)
        row.append(rows[sy][sx])
    scaled.append(row)

# ICO DIB: BGRA pixels, bottom-up, with an all-zero AND mask.
pixel_data=b''.join(bytes((b,g,r,a)) for row in reversed(scaled) for r,g,b,a in row)
mask_stride=((size+31)//32)*4
mask=bytes(mask_stride*size)
dib=struct.pack("<IiiHHIIiiII",40,size,size*2,1,32,0,len(pixel_data),0,0,0,0)+pixel_data+mask
entry=struct.pack("<BBBBHHII",0,0,0,0,1,32,len(dib),22)
dst.parent.mkdir(parents=True,exist_ok=True)
dst.write_bytes(struct.pack("<HHH",0,1,1)+entry+dib)
