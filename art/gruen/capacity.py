"""Счёт геометрии, не замер GPU. Сами MM01 и макет не меняются."""
from pathlib import Path
import math
import json
from collections import Counter
import struct
import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def forest():
    groups = []
    with (ROOT / 'game/assets/forest.dat').open('rb') as f:
        magic, count = struct.unpack('<4sI', f.read(8))
        assert magic == b'MM01'
        for _ in range(count):
            x,z,n = struct.unpack('<iiI', f.read(12))
            groups.append((x,z,n))
            f.seek(64*n,1)
        assert f.tell() == f.seek(0,2)
    return groups


def patch_area(polygon):
    def area(ring):
        x,z = np.array(ring).T
        return abs(x@np.roll(z,1)-z@np.roll(x,1))*.5
    return area(polygon[0]) - sum(area(r) for r in polygon[1:])


def clearance(q,polygon):
    """Радиус круга до ближайшего края planting, включая отверстия. Знак минус снаружи."""
    p = np.array(q)
    inside = False
    best = math.inf
    for ring in polygon:
        a = np.array(ring)
        d = np.roll(a,-1,axis=0)-a
        f = np.clip(np.sum((p-a)*d,axis=1)/np.maximum(1e-14,np.sum(d*d,axis=1)),0,1)
        best = min(best,np.linalg.norm(p-a-f[:,None]*d,axis=1).min())
        high = a[:,1]>p[1]
        cut = high != np.roll(high,-1)
        hits = a[cut,0]+(p[1]-a[cut,1])*d[cut,0]/d[cut,1]
        inside ^= bool((hits>p[0]).sum()%2)
    return best if inside else -best


def backyard():
    file = ROOT/"art/haeuser/stadt.json"
    if not file.exists():
        print("No yard layer, skipping mask checks")
        return
    city = json.loads(file.read_text())
    yards = city["yards"]
    print("haeuser",city["generated_sha256"][:12],"open_land",round(sum(b["open_land"] for b in city["blocks"]),2))
    print("yards",len(yards),Counter(g for y in yards for g in y["garden"]))
    print("planting m²",round(sum(patch_area(q) for y in yards for q in y["planting"]),2))
    for label,q,kit in [("Apple",(-126,8),"fruit"), ("Bed",(-122,8),"vegetable"),
                        ("Abbey",(99,127),"herb")]:
        yard, = [y for y in yards if clearance(q,y["polygon"])>0]
        assert kit in yard["garden"]
        gap = max(clearance(q,patch) for patch in yard["planting"])
        print(label,yard["id"],yard["garden"],"radius m",round(gap,3))
    for name in ("monastery_garden","yard_schoental_1","cemetery","yard_house_-1020_72_1"):
        y, = [y for y in yards if y["id"]==name]
        print(name,y["area"],"planting m²",round(sum(map(patch_area,y["planting"])),2))


def capacity():
    groups = forest()
    total = sum(g[-1] for g in groups)
    with np.load(ROOT / 'art/stadtmodell/umland.npz') as data:
        assert total == len(data["trees"])
        a,b,c = data["Weinberge_v"][data["Weinberge_tri"]].astype(float).transpose(1,0,2)
        u,v = b-a,c-a
        area = abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]).sum()*.5
    print("MM01",len(groups),"cells",total,"trees",2*64*total,"B / two buffers without headers")
    for x,z in [(0,0), (162,-638)]:
        near = sum(n for a,b,n in groups if math.hypot(x-a,z-b)<1450)
        far = total-near
        print("XZ",x,z,"horizontal test",near,far,"triangles before culling",36*near+10*far)
    print("Vine strips",round(area,1),"m². 1.10 m grid theoretical count",int(area/1.1**2))
    print("Example 3x3 patches of 16 m, one close, eight medium")
    for sample,qty,hi,mid in [("Fruit",2,7550,1324),("Vine",6,776,128),("Bed",3,2316,172)]:
        print(sample,qty*(hi+8*mid),"triangles in 9 patches")
    print("Two apple surfaces, three vine surfaces, beds 3/2",9*(2+3)+3+8*2,"batches / main pass")


if __name__ == "__main__":
    capacity()
    backyard()
