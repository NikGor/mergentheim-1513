"""Rebake PBR channels from the selected RGB or fresh ImageGen sources."""
import argparse
import json
from pathlib import Path
import shutil
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

sys.dont_write_bytecode = True
from scan import albedo, surface, fuse

HERE = Path(__file__).resolve().parent
MAPS = json.loads((HERE / "palette.json").read_text())["maps"]
CROPS = {"tile": (1114,1149), "glass": (1111,1214)}


def clip(a):
    return np.clip(a,0,1)


class Field:
    def __init__(self, spec, seed):
        self.w, self.h, self.u, self.v = spec
        self.rng = np.random.default_rng(seed)
        y, x = np.indices((self.h, self.w), np.float32)
        self.x, self.y = (x + .5)/self.w, (y + .5)/self.h
        self.sand = self.rng.standard_normal(x.shape, dtype=np.float32)

    def noise(self, nx, ny=None, x=None, y=None):
        """Periodised value noise. x and y may themselves be warped fields."""
        nx, ny = int(nx), int(ny or nx)
        seed = self.rng.standard_normal((ny, nx), dtype=np.float32)
        coords = ((self.y if y is None else y)*ny, (self.x if x is None else x)*nx)
        return map_coordinates(seed, coords, order=1, mode="grid-wrap", prefilter=False)

    def surface(self, rgb, light, height_mm, roughness, warmth=0):
        """sRGB reflectance and linear roughness, tangent-space +Y normal."""
        shade = np.empty((*self.x.shape, 4), dtype=np.uint8)
        for i, t in enumerate((1, .1, -1)):
            shade[..., i] = np.rint(np.clip(rgb[i]*light + t*warmth, 1, 251))
        shade[..., 3] = np.round(255*clip(roughness))
        dx = (np.roll(height_mm, 1, 1) - np.roll(height_mm, -1, 1))*self.w/(2000*self.u)
        dy = (np.roll(height_mm, -1, 0) - np.roll(height_mm, 1, 0))*self.h/(2000*self.v)
        z = 1 / np.sqrt(1 + dx*dx + dy*dy)
        normal = np.stack((z*dx, z*dy, z), -1)
        return shade, np.rint((normal + 1)*127.5).astype('uint8')

    def dark(self):
        n = self.noise
        cloud = n(5) + .63*n(13) + .48*n(36)
        grit = n(100) + .81*n(258) + .54*self.sand
        return self.surface((12,10,8),1+.15*cloud,.02*grit,.99)


def paired_maps(sources,w,h,name):
    """Две согласованные половины листа ImageGen. Один шов для цвета и нормали."""
    if not sources:
        return tuple(np.asarray(Image.open(HERE/"maps"/f"{name}_{k}.png")) for k in ("color","normal"))
    with Image.open(sources/("rope.png" if name=="rope" else "brass_horn.png")) as im:
        rgb=np.asarray(im.convert("RGB"),np.float32)
    if name!="rope":
        rgb=np.split(rgb,2,axis=1)[int(name=="horn")][:,4:-4]
    half=len(rgb)//2
    pair=np.concatenate([rgb[3:half-3],rgb[half+3:2*half-3]],axis=2)
    # У рога шов лежит в припуске за пределами продольной развёртки.
    pair=fuse(pair,1,round((.972 if name=="horn" else .90)*pair.shape[1]))
    tile=fuse(pair,0,round(.90*pair.shape[0]))
    color,normal=[np.asarray(Image.fromarray(a.astype("uint8")).resize((w,h),Image.Resampling.LANCZOS))
                  for a in np.split(tile,2,axis=2)]
    n=normal.astype("f")/127.5-1
    n/=np.maximum(np.linalg.norm(n,axis=2,keepdims=True),.001)
    return np.dstack((color,np.full((h,w),{"brass":123,"horn":158,"rope":220}[name],"uint8"))),np.rint((n+1)*127.5).astype("uint8")


def generate(out, selection, sources, grids):
    if out.resolve() == (HERE/"maps").resolve():
        raise ValueError("Use a new preview folder")
    out.mkdir(parents=True,exist_ok=True)
    for name, spec in MAPS.items():
        if selection and name not in selection:
            continue
        w,h,u,v = spec
        if name in ("rope","brass","horn"):
            pair = paired_maps(sources,w,h,name)
        elif name == "dark":
            pair = Field(spec,1523).dark()
        else:
            if sources:
                rgb = albedo(sources/(name+".png"),(w,h),CROPS.get(name))
            else:
                with Image.open(HERE/"maps"/(name+"_color.png")) as im:
                    rgb = np.asarray(im.convert("RGB"))
                if rgb.shape != (h,w,3):
                    raise ValueError(name+" RGB dimensions")
            if grids:
                tile = Image.fromarray(rgb).resize((256,round(256*v/u)),Image.Resampling.LANCZOS)
                sheet = Image.fromarray(np.tile(np.asarray(tile),(4,4,1)))
                sheet.save(out/(name+"_grid.jpg"),quality=91)
            pair = surface(name.removesuffix("_fine"),rgb,u,v)
        for suffix, img in zip(("color","normal"),pair):
            target = out/f"{name}_{suffix}.png"
            Image.fromarray(img).save(target,compress_level=3 if name=="dark" else 4)
            print(target.name, flush=True)
    if not selection or "sign" in selection:
        shutil.copyfile(HERE/"maps/sign.png",out/"sign.png")
    if not selection or "wear" in selection:
        f = Field((1024, 1024, 2, 2), 191513)
        n = f.noise
        grain = n(73) + n(217)*.7 + f.sand*.48
        data = np.stack((n(11) + .67*n(32) + .94*grain,
                         n(88, 6) + .8*n(270, 11) + .54*grain,
                         n(7) + .67*n(22) + .49*grain), -1)
        Image.fromarray(np.uint8(255*clip(.5 + .21*data))).save(out / "wear.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("selection",nargs="*")
    parser.add_argument("--sources",type=Path,help="Directory with original unjoined KEY.png files")
    parser.add_argument("--grids",action="store_true",help="Save 4 × 4 test layouts")
    args = parser.parse_args()
    if set(args.selection) - MAPS.keys() - {"wear","sign"}:
        parser.error("Unknown texture name")
    generate(args.out,args.selection,args.sources,args.grids)
