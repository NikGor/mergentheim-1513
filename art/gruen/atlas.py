"""Измерить готовую карту. Растения создаёт image_gen, упаковка в pack.gd."""
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent


def check(atlas):
    raw = HERE/"foliage-cutouts.png"
    assert sha256(raw.read_bytes()).hexdigest()=="337bae03f7609baf52ff8359498090d55090b784fbcbd65776c77f388797ca8a"
    print("Atlas SHA-256",sha256(atlas.read_bytes()).hexdigest())
    a = np.asarray(Image.open(atlas))
    assert a.shape==(1024,1024,4)
    seen = white = light = 0
    for i in range(16):
        j,k = divmod(i,4)
        tile = a[256*j:256*(j+1),256*k:256*(k+1)]
        rgb = tile[:,:,:3]
        mask = tile[:,:,3]>=115
        y,x = np.nonzero(mask)
        margin = min(x.min(),y.min(),255-x.max(),255-y.max())
        assert margin>=8 and .035<mask.mean()<.85
        edge = mask & ~np.logical_and.reduce([np.roll(mask,(r,c),(0,1))
                    for r in (-1,0,1) for c in (-1,0,1)])
        seen += int(edge.sum())
        white += int((rgb[edge].min(axis=1)>=225).sum())
        light += int((rgb[edge].min(axis=1)>200).sum())
        assert not (rgb.max(axis=2)==0).any(),i
        print(f"{i:2}  {mask.mean():.3f}  {margin:2} px")
    print("Edges",seen,"all channels >=225",white,">200",light)
    assert white==0 and light/seen<.001


if __name__=="__main__":
    default = HERE/"foliage.png"
    if not default.exists():
        default = HERE.parent/"materials/maps/foliage.png"
    check(Path(sys.argv[1]) if len(sys.argv)>1 else default)
