#!/usr/bin/env python3
"""Convert a 24/32-bit uncompressed BMP to a 256x256 RGBA PNG using stdlib."""
import struct, zlib, sys

src, dst = sys.argv[1:3]
data=open(src,'rb').read()
if data[:2] != b'BM': raise SystemExit("Not a BMP")
off=struct.unpack_from('<I',data,10)[0]
w,h=struct.unpack_from('<ii',data,18)
bits=struct.unpack_from('<H',data,28)[0]
compression=struct.unpack_from('<I',data,30)[0]
if bits not in (24,32) or compression != 0: raise SystemExit("Unsupported BMP format")
height=abs(h); top_down=h<0; stride=((w*bits+31)//32)*4
raw=[]
for y in range(height):
    row=data[off+y*stride:off+(y+1)*stride]
    if not top_down: row=data[off+(height-1-y)*stride:off+(height-y)*stride]
    px=[]
    for x in range(w):
        i=x*(bits//8); b,g,r=row[i:i+3]; a=row[i+3] if bits==32 else 255
        px.extend((r,g,b,a))
    raw.append(px)
# nearest-neighbour scale to a 256 square canvas, preserving aspect ratio
scale=min(256/w,256/height); nw=max(1,int(w*scale)); nh=max(1,int(height*scale))
canvas=[bytearray(256*4) for _ in range(256)]
ox=(256-nw)//2; oy=(256-nh)//2
for y in range(nh):
    sy=min(height-1,int(y/scale))
    for x in range(nw):
        sx=min(w-1,int(x/scale)); canvas[oy+y][(ox+x)*4:(ox+x+1)*4]=raw[sy][sx*4:sx*4+4]
def chunk(t,b): return struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b)&0xffffffff)
png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',256,256,8,6,0,0,0))
png+=chunk(b'IDAT',zlib.compress(b''.join(b'\x00'+bytes(r) for r in canvas),9))+chunk(b'IEND',b'')
open(dst,'wb').write(png)
