"""Pack a painted, transparent RGBA source into one free rectangle of MAT_Sign."""
from pathlib import Path
import argparse
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

SIDE = 2048


def bounds(slot):
    if slot == "ox":
        return 32,192,960,640
    if slot == "crown":
        return 1056,32,960,960
    n = int(slot)
    if not 8 <= n <= 15:
        raise ValueError("the first two rows are reserved for the inn signs")
    return n%4*512+16,n//4*512+16,480,480


def insert(source, target, slot):
    x,y,w,h = bounds(slot)
    if target.exists():
        with Image.open(target) as old:
            atlas = old.copy()
    else:
        atlas = Image.new("RGBA",(SIDE,SIDE))
    if atlas.mode != "RGBA" or atlas.size != (SIDE,SIDE):
        raise ValueError("expected RGBA8 atlas")
    if atlas.crop((x,y,x+w,y+h)).getchannel("A").getbbox():
        raise ValueError(f"{slot}: rectangle occupied, keep existing artwork")
    with Image.open(source) as art:
        if art.mode != "RGBA" or not (art.getchannel("A").getextrema()[0] < 12 and
                                     art.getchannel("A").getextrema()[1] >= 115):
            raise ValueError("expected transparent RGBA artwork")
        piece = art.copy()
    piece.thumbnail((w,h),Image.Resampling.LANCZOS)
    card = Image.new("RGBA",(w+32,h+32))
    card.paste(piece,((card.width-piece.width)//2,(card.height-piece.height)//2))
    raw = np.array(card)
    # Pad the transparent pixels with the closest painted colour, keep their alpha.
    nearest = distance_transform_edt(raw[:,:,3]<100,return_indices=True,return_distances=False)
    raw[:,:,:3] = raw[tuple(nearest)][:,:,:3]
    atlas.paste(Image.fromarray(raw),(x-16,y-16))
    atlas.save(target)
    print(slot,"Blender UV", x/SIDE,(x+w)/SIDE,1-(y+h)/SIDE,1-y/SIDE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slot",help="ox, crown, 8 through 15")
    parser.add_argument("artwork",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    insert(args.artwork,args.output,args.slot)
