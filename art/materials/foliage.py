"""Pack the gardens' sRGB atlas into an RGBA8 mip chain for Image.create_from_data."""
from pathlib import Path
import struct
import numpy as np
from PIL import Image

GRID = 4
CUT = 115  # ceil(.45 * 255)


def mip_atlas(source):
    with Image.open(source) as im:
        if im.mode != "RGBA" or im.width != im.height or im.width not in (1024,2048):
            raise ValueError(f"{source.name}: expected square RGBA, 1024 or 2048")
        pixels = np.array(im)
    size = len(pixels)
    yield struct.pack("<I",size)
    yield pixels.tobytes()
    width = size // GRID
    original = pixels[:,:,3].reshape(GRID,width,GRID,width)
    coverage = (original >= CUT).mean(axis=(1,3))
    # Width and height divide exactly by four. Downsample unmodified coverage,
    # then correct a copy for each mip. Never feed an amplified mip into the next.
    while size > 1:
        size //= 2
        pixels = pixels.reshape(size,2,size,2,4).mean(axis=(1,3),dtype=np.float32)
        level = np.rint(pixels).astype(np.uint8)
        width = size // GRID
        if width >= 2:
            for j,i in np.ndindex(GRID,GRID):
                rows = slice(j*width,(j+1)*width)
                cols = slice(i*width,(i+1)*width)
                a = pixels[rows,cols,3]
                count = round(coverage[j,i]*a.size)
                if count == 0:
                    level[rows,cols,3] = 0
                    continue
                rank = np.argsort(a,axis=None)
                threshold = max(.5,float(a.flat[rank[-count]]))
                fixed = np.clip(np.rint(a*(CUT/threshold)),0,255).astype(np.uint8)
                # Resolve ties in the quantized alpha histogram at the cut.
                fixed.flat[rank[:-count]] = np.minimum(fixed.flat[rank[:-count]],CUT-1)
                fixed.flat[rank[-count:]] = np.maximum(fixed.flat[rank[-count:]],CUT)
                level[rows,cols,3] = fixed
        yield level.tobytes()


def atlas_path():
    here = Path(__file__).resolve().parent
    source = here/"maps/foliage.png"
    return source if source.is_file() else here.parent/"gruen/foliage.png"


def pack(target):
    with target.open("wb") as stream:
        stream.writelines(mip_atlas(atlas_path()))
