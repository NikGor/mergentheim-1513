"""Read back the actual GLBs, not the pre-export Blender data."""
import json
from pathlib import Path
import re
import struct
import sys

import numpy as np
from PIL import Image

from foliage import CUT, GRID, atlas_path, mip_atlas
from sign import bounds

HERE = Path(__file__).resolve().parent
CAT = json.loads((HERE / "palette.json").read_text())
LIMITS = CAT["limits"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def leaves():
    chain = mip_atlas(atlas_path())
    side, = struct.unpack("<I",next(chain))
    require(side <= LIMITS["texture_side"], "Foliage dimensions")
    total, error = 0, 0
    for level,raw in enumerate(chain):
        require(len(raw) == side*side*4, "Foliage mip length")
        total += len(raw)
        if side >= 32:
            w = side//GRID
            a = np.frombuffer(raw,np.uint8).reshape(GRID,w,GRID,w,4)[...,3]
            cover = (a >= CUT).mean(axis=(1,3))
            if not level:
                original = cover
                require(np.all((cover>0) & (cover<1)), "Foliage alpha")
            delta = abs(cover-original).max()
            require(delta <= .5/(w*w), f"Foliage mip {level} coverage")
            error = max(error,delta)
        side //= 2
    require(side == 0, "Foliage mip chain truncated")
    print(f"Foliage RGBA8 {total:,} B, maximum cell coverage error {error*100:.3f} pp")
    return total


def textures():
    names = re.findall(r"^\| `(MAT_\w+)` \|", (HERE/"README.md").read_text(), re.M)
    require(sorted(names) == sorted(CAT["materials"]), "README / palette mismatch")
    sizes = {"wear": (1024, 1024), "sign": (2048,2048), "fields": (2048,2048),
             "rubble_height": (2048,1024)}
    for key, (w,h,u,v) in CAT["maps"].items():
        require(u > 0 and v > 0 and max(w,h) <= LIMITS["texture_side"], key+" size")
        sizes[key+"_color"] = sizes[key+"_normal"] = (w,h)
    require({p.stem for p in (HERE/"maps").glob("*.png")} - {"foliage"} == set(sizes), "Missing or extra map")
    total = 0
    for name, (w,h) in sizes.items():
        with Image.open(HERE/"maps"/(name+".png")) as im:
            require(im.size == (w,h), name+" dimensions")
            require(im.mode == ("L" if name=="rubble_height" else "RGBA" if name.endswith("_color") or name in ("sign","fields") else "RGB"), name+" channels")
            pixels = np.asarray(im, dtype=np.float32)
            if name.endswith("_normal"):
                length = np.linalg.norm(pixels / 127.5 - 1, axis=-1)
                require(abs(length - 1).max() < .008, name+" normal length")
            elif name.endswith("_color"):
                require(pixels[...,3].min() >= 1, name+" roughness")
            if name == "sign":
                for slot in ("ox","crown",*range(8,16)):
                    x,y,dx,dy = bounds(slot)
                    alpha = pixels[y:y+dy,x:x+dx,3]
                    require(alpha.min()<2 and alpha.max()>=CUT,f"Sign alpha {slot}")
                    require(not pixels[y-16:y,x:x+dx,3].any() and
                            not pixels[y:y+dy,x-16:x,3].any(),f"Sign gutter {slot}")
            for axis in (() if name in ("sign","fields") else (0,1)):
                jump = abs(pixels.take(0,axis) - pixels.take(-1,axis)).mean()
                typical = abs(np.diff(pixels,axis=axis)).mean()
                require(jump < 3*typical+2, f"{name} seam {axis}: {jump:.2f} / {typical:.2f}")
        while True:
            # One BPTC block per 4×4 texels, even for the final 1×1 level.
            total += ((w+3)//4)*((h+3)//4)*16
            if (w,h) == (1,1):
                break
            w,h = max(w//2,1), max(h//2,1)
    require(total + leaves() <= LIMITS["texture_bytes"], "Exceeded texture budget")
    print(f"Maps {len(sizes)}, BPTC {total:,} B including mipmaps")


class Model:
    def __init__(self, path):
        self.raw = path.read_bytes()
        length = struct.unpack_from("<I", self.raw, 12)[0]
        self.data = json.loads(self.raw[20:20+length])
        self.start = 28+length

    def read(self, index):
        a = self.data["accessors"][index]
        view = self.data["bufferViews"][a["bufferView"]]
        dtype = np.dtype({5121:"u1",5123:"<u2",5125:"<u4",5126:"<f4"}[a["componentType"]])
        n = {"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
        offset = self.start + view.get("byteOffset",0) + a.get("byteOffset",0)
        stride = view.get("byteStride",n*dtype.itemsize)
        x = np.ndarray((a["count"],n), dtype, self.raw, offset, (stride,dtype.itemsize))
        if a.get("normalized"):
            return x.astype(np.float32)/np.iinfo(dtype).max
        return x

    def check(self, label):
        require(not self.data.get("images"), "Embedded textures in GLB")
        triangles, road, slots = 0,0,0
        names, colors, parts = set(), [], set()
        for mesh in self.data["meshes"]:
            parts.add(mesh["name"])
            for p in mesh["primitives"]:
                mat = self.data["materials"][p["material"]]
                name = mat["name"]
                require(name in CAT["materials"], "Unknown material "+name)
                require(mat.get("alphaMode","OPAQUE") == "OPAQUE", name+" transparent")
                attrs = p["attributes"]
                for key in ("POSITION","NORMAL","TANGENT","TEXCOORD_0","COLOR_0"):
                    require(key in attrs, f"{mesh['name']} {name} missing {key}")
                xyz, normal, tg, uv, rgba = [self.read(attrs[k]) for k in
                    ("POSITION","NORMAL","TANGENT","TEXCOORD_0","COLOR_0")]
                require(rgba.shape == (len(xyz),4) and rgba.min() >= 0 and rgba.max() <= 1,
                        name+" Wear")
                require((abs((normal*tg[:,:3]).sum(1)) < .002).all(), name+" tangent")
                require((abs(abs(tg[:,3]) - 1) < .001).all(), name+" tangent sign")
                idx = self.read(p["indices"]).reshape(-1,3)
                for j,k in ((0,1),(1,2),(2,0)):
                    def edges(a):
                        return np.linalg.norm(a[idx[:,j]]-a[idx[:,k]],axis=1)
                    require(np.allclose(edges(xyz),edges(uv),rtol=.004,atol=.00002),
                            name+" UV/metre")
                if "Street" in mesh["name"]:
                    road += len(idx)
                else:
                    names.add(name)
                    colors.append(rgba)
                    triangles += len(idx)
                    slots += 1
        require(parts == {label+"_"+k+"_LOD0" for k in ("Door","Frame","Shutter","Street")},
                "Part missing")
        require(triangles <= LIMITS["triangles"] and len(names) <= LIMITS["materials"], "Budget")
        masks = np.concatenate(colors)
        require((np.ptp(masks,axis=0) > .01).all(), "Wear lost a channel")
        print(f"{label} LOD0 {triangles} tris, {len(names)} names, {slots} surfaces, street +{road} tris")
        return masks.mean(axis=0)


if __name__ == "__main__":
    try:
        folder = Path(sys.argv[1])
        if len(sys.argv) > 2:
            Model(Path(sys.argv[2])).check("Used")
        else:
            textures()
            stats = [Model(folder/(label+".glb")).check(label) for label in ("Kept","Used","Worn")]
            require((np.diff(stats,axis=0) > 0).all(), "Wear order invalid")
            print("PASS export")
    except ValueError as e:
        sys.exit("FAIL "+str(e))
