"""A piece of a scanned page, enlarged, for reading by eye.   python tools/crop.py rail_0203 OUT.png [x0 y0 x1 y1] [--turn 90] [--zoom 2]
Coordinates are those of the scan (1404 x 2016), or parts of it from 0 to 1. --turn is counter-clockwise: 90 rights text that runs downwards, -90 text that runs upwards."""
import argparse
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parent.parent
a=argparse.ArgumentParser(); a.add_argument('page'); a.add_argument('out'); a.add_argument('box',nargs='*',type=float); a.add_argument('--turn',type=int,default=0); a.add_argument('--zoom',type=float,default=0); a=a.parse_args()
im=Image.open(R/f'work/pages/{a.page}.jpeg').convert('L'); W,H=im.size
if a.box:
    b=[v*(W if i%2==0 else H) if max(a.box)<=1 else v for i,v in enumerate(a.box)]; im=im.crop(tuple(map(int,b)))
if a.turn: im=im.rotate(a.turn,expand=True)
z=a.zoom or min(3,1950/max(im.size)); im=im.resize((round(im.width*z),round(im.height*z)),Image.LANCZOS); im.save(a.out); print(a.out,im.size)
