"""Small original circular-arrows notification icon, rasterized at UI scale.

No added image library, fonts or downloaded graphics. Transparent PNG is built
once when a new release is available, not during game monitoring.
"""
import math
import struct
import zlib

ARROWS=(121,201,180)
DOT=(160,232,141)
HALO=(38,47,58)


def _inside_triangle(x,y,points):
    signs=[]
    for a,b in zip(points,points[1:]+points[:1]):
        signs.append((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))
    return all(s>=0 for s in signs) or all(s<=0 for s in signs)


def _head(angle):
    a=math.radians(angle);x=15.0+9.2*math.cos(a);y=16.0+9.2*math.sin(a)
    tx,ty=-math.sin(a),math.cos(a);nx,ny=math.cos(a),math.sin(a)
    return [(x+3.1*tx,y+3.1*ty),(x-1.9*tx+2.8*nx,y-1.9*ty+2.8*ny),(x-1.9*tx-2.8*nx,y-1.9*ty-2.8*ny)]


def _sample(x,y,heads):
    # Draw the notification dot above, not on top of the arrowhead.
    dist=(x-27)**2+(y-5)**2
    if dist<=4.3**2:return DOT if dist<=3.15**2 else HALO
    r=math.hypot(x-15,y-16)
    a=math.degrees(math.atan2(y-16,x-15))%360
    if (8.0<=r<=10.45 and (185<=a<=315 or 5<=a<=135)) or any(_inside_triangle(x,y,h) for h in heads):
        return ARROWS
    return None


def png(size):
    size=max(16,min(128,int(size)));samples=3;heads=[_head(315),_head(135)]
    rows=[]
    for y in range(size):
        row=bytearray([0])
        for x in range(size):
            covered=0;r=g=b=0
            for sy in range(samples):
                for sx in range(samples):
                    c=_sample((x+(sx+.5)/samples)*32/size,(y+(sy+.5)/samples)*32/size,heads)
                    if c:
                        covered+=1;r+=c[0];g+=c[1];b+=c[2]
            row.extend((round(r/covered),round(g/covered),round(b/covered),round(255*covered/samples**2)) if covered else (0,0,0,0))
        rows.append(row)
    def chunk(name,data):
        return struct.pack('>I',len(data))+name+data+struct.pack('>I',zlib.crc32(name+data)&0xffffffff)
    return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',size,size,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(rows)))+chunk(b'IEND',b'')
