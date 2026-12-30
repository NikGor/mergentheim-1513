"""Замеры в координатах сохранённого Blender. Вход — JSON из verify.py."""
from collections import defaultdict
from itertools import combinations
from math import sin, cos, sqrt
from pathlib import Path
import json
import sys
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import frame
from sheets import PLAN, local, read_plan, stream
from land import Land

EPS = 1.e-5


def bounds(v):
    return np.array([v.min(0),v.max(0)])


def axes(v):
    """Рёбра и нормали выпуклой призмы из двух одинаковых контуров."""
    f = v[:len(v)//2]
    d = v[len(f)]-v[0]
    edges = np.roll(f,-1,axis=0)-f
    return np.vstack([edges,d]),np.vstack([np.cross(edges,d),d])


def overlap(a,b):
    # Теорема разделяющей оси, включая все пары непараллельных рёбер.
    ea,na = axes(a)
    eb,nb = axes(b)
    test = np.vstack([na,nb,np.cross(ea[:,None],eb[None,:]).reshape(-1,3)])
    scale = np.linalg.norm(test,axis=1)
    good = scale>1.e-8
    test = test[good]/scale[good,None]
    x,y = a@test.T,b@test.T
    return min((x.max(0)-y.min(0)).min(),(y.max(0)-x.min(0)).min())


def split_stringer(v):
    """Разделить ступенчатый профиль боковины на выпуклые куски на границах проступей."""
    face = v[:len(v)//2,1:]
    ys = np.unique(face[:,0])
    x1,x2 = v[:,0].min(),v[:,0].max()
    for lo,hi in zip(ys,ys[1:]):
        mid = (lo+hi)/2
        lines = []
        for a,b in zip(face,np.roll(face,-1,axis=0)):
            if (a[0]<mid)!=(b[0]<mid):
                lines.append([a[1]+(b[1]-a[1])*(u-a[0])/(b[0]-a[0]) for u in (lo,hi)])
        assert len(lines)==2
        (a,b),(c,d) = sorted(lines)
        yield np.array([(x,y,z) for x in (x1,x2) for y,z in ((lo,a),(hi,b),(hi,d),(lo,c))])


def contacts(v,bb):
    """Предварительный отбор по габаритам, затем объёмные пересечения выпуклых частей."""
    hits = defaultdict(list)
    split = {}
    for k,q in v.items():
        if k.startswith("Tie_"):
            split[k]=[p[:,[1,0,2]] for p in split_stringer(q[:,[1,0,2]])]
        else:
            split[k]=list(split_stringer(q)) if k.startswith("Stringer") else [q]
    for a,b in combinations(v,2):
        if any(min(bb[a][1,k],bb[b][1,k])-max(bb[a][0,k],bb[b][0,k])<EPS for k in range(3)):
            continue
        depth = max(overlap(u,w) for u in split[a] for w in split[b])
        if depth>EPS:
            names = tuple(sorted(x.split("_")[0] for x in (a,b)))
            hits[names].append((a,b,depth))
    for label,items in hits.items():
        mm = [t*1000 for _,_,t in items]
        print("SAT",label,len(items),round(min(mm),3),round(max(mm),3),"mm",*items[0][:2])
    if not hits:
        print("SAT no volume overlaps > 0.01 mm")
    return hits


def area(points):
    return abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]+points[:1]))/2)


def clipped(poly,x1,x2,y1,y2):
    for axis,limit,sign in [(0,x1,1),(0,x2,-1),(1,y1,1),(1,y2,-1)]:
        out = []
        for a,b in zip(poly,poly[1:]+poly[:1]):
            da,db = sign*(a[axis]-limit),sign*(b[axis]-limit)
            if da>=0:
                out.append(a)
            if (da>=0)!=(db>=0):
                out.append(tuple(a[i]+da/(da-db)*(b[i]-a[i]) for i in [0,1]))
        poly = out
    return area(poly)


def town(x,y):
    cx,cz,a,d = frame.SITES["altes-rathaus"][:4]
    return (cx-x*sin(a)+(y-d/2)*cos(a),cz+x*cos(a)+(y-d/2)*sin(a))


def site(b):
    plan = read_plan()
    land = Land(Path(__file__).resolve().parents[1]/"stadtmodell/gelaende.npz",plan)
    def relative(pts):
        return land.boden([town(*p) for p in pts])-frame.SITES["altes-rathaus"][-1]
    wall = b["NorthWall"]
    left,right = wall[0,0],b["RearWall"][1,0]
    front,rear = wall[:,1]
    ring = list(map(local,PLAN["altes-rathaus"]))
    total = (right-left)*(rear-front)
    inside = clipped(ring,left,right,front,rear)
    print("SITES", {key:round(area(p),4) for key,p in PLAN.items()})
    print("SITE footprint, intersection, outside (m²)",np.round([total,inside,total-inside],4))
    # Две границы в общем плане. Сначала дом, затем квартал, за которым начинается улица.
    block = next(e for e in plan["L40"] if e["id"]=="block-3")
    assert len(block["subs"])==1 and block["subs"][0][1]
    quarter = list(map(local,block["subs"][0][0]))
    street = total-clipped(quarter,left,right,front,rear)
    assert total-inside<EPS and street<EPS, "Нарушена граница дома или L40"
    print("SITE outside block-3 (m²)", round(street,5))
    outside = []
    for name,p in b.items():
        if not name.startswith(("Plinth_","Pier_", "NorthWall","RearWall")):
            continue
        err = np.prod((p[1]-p[0])[:2])-clipped(ring,*p[:,0],*p[:,1])
        if err>EPS:
            outside.append((name,round(float(err),4)))
    print("SITE outside standing stones (m²)",outside)
    for x in [frame.MARCH,0.,-frame.MARCH]:
        entry = relative([(x,0),(x,stream(x))])
        print("APPROACH x=",x,"threshold, stream at X,Z",np.round(town(x,stream(x)),3),
              "door", np.round(town(x,0),3), "distance", round(-stream(x),3),"difference road to floor (mm)",np.rint(-entry*1000))
    u = b["Stringer_0"]
    assert abs(b["StairFoot"][1,2]-u[0,2])<EPS
    print("STAIR base raw ground (mm)",round(1000*relative([(u[:,0].mean(),u[0,1])])[0],2))
    t = np.linspace(left,right,61)
    h = relative([(x,rear) for x in t])
    print("REAR ground min/max (mm)",np.round([h.min()*1000,h.max()*1000],1))
    for side,x in [(-1,left),(1,right)]:
        eave = b[f"Tail_00_{side}"][int(side>0),0]
        ys = np.array([b[f"Tail_{n:02}_{side}"][:,1].mean() for n in range(37)])
        z = relative([(eave,y) for y in ys])
        dz = z-relative([(x,y) for y in ys])
        print("DRAIN side",side,"X",round(eave,3),"rise toward drip (mm)",np.round([dz.min()*1000,dz.max()*1000],2),
              "inward",(dz>EPS).sum(),"of",len(ys),"fall to front",round((z[-1]-z[0])*1000,1))


def stairs(v,b):
    # Ступенчатый профиль невыпуклый. Сопоставляем верх каждого выреза с собственной доской.
    steps = sorted(k for k in b if k.startswith("Step_"))
    for s in ("Stringer_0","Stringer_1"):
        side = v[s][:len(v[s])//2]
        ds = []
        for i,k in enumerate(steps):
            q = b[k]
            level = side[abs(side[:,2]-q[0,2])<EPS,1]
            assert len(level)==2 and np.max(np.abs(sorted(level)-q[:,1]))<EPS, k
            ds.append(min(q[1,0],b[s][1,0])-max(q[0,0],b[s][0,0]))
        print(s,"supported steps",len(ds),"min width",round(1000*min(ds),2),"mm")
    top = b["Stringer_0"]
    head = b["StairHead"]
    for i in range(2):
        pts = v[f"Stringer_{i}"]
        contact = np.ptp(pts[abs(pts[:,2]-head[1,2])<EPS,1])
        assert contact>.179 and abs(top[1,1]-head[1,1])<EPS
    print("STRINGER upper seat length (mm)",round(1000*contact,2))
    clear = b["Trimmer_1"][0,0]-b["Trimmer_0"][1,0]
    print("STAIR clear width, boards",round(clear,3),round(np.ptp(b["Step_01"][:,0]),3))
    # Продольный профиль. На линии марша нижняя грань пересекающей балки ограничивает темя.
    cx = b[steps[0]][:,0].mean()
    overhead = [q for k,q in b.items() if k.startswith("Joist_") and q[0,0] < cx < q[1,0]]
    under = []
    collision = []
    height,radius = 1.78,.31
    for k in steps:
        q = b[k]
        for beam in overhead:
            if beam[0,2]<=q[1,2]:
                continue
            d = max(0.,q[0,1]-beam[1,1],beam[0,1]-q[1,1])
            if d<EPS:
                under.append((beam[0,2]-q[1,2],k))
            if d<radius and beam[0,2] >= q[1,2]+height-radius:
                z = q[1,2]+height-radius+sqrt(radius**2-d**2)
                if z>beam[0,2]+EPS:
                    collision.append((k,round(float(z-beam[0,2])*1000,1),round(float(d),3)))
    clearance,key = min(under)
    print("STAIR on-axis headroom",key,round(clearance,3),
          "m above center line")
    print("STAIR crown collision (step, vertical mm, horizontal m)",collision)
    # Манёвр с грузом. Диаметр 1,50 — критерий этого эскиза, не строительная норма.
    entry = b["Step_01"][0,1]
    assert not collision and clearance>2.1 and entry>=1.50
    for n in (5,):
        # Последняя полная балка у переднего края нового проёма.
        edge = b[f"Joist_{n:02}_0"][1,1]
        lower = b[f"Joist_{n:02}_0"][0,2]
        under = [lower-b[k][1,2] for k in steps if b[k][0,1] < edge+radius]
        assert min(under)>2.10
        print("LOAD envelope width 0.62, height 2.10, edge Y",round(edge,3),
              "min clearance (mm)",round(min(under)*1000,1),"reserve (mm)",round((min(under)-2.1)*1000,1))
    print("STAIR covered approach",round(entry,3),"reserve for 1.50 m turning circle",round(entry-1.50,3))


def timbers(b):
    def size(name):
        return b[name][1]-b[name][0]
    ends = []
    for i in range(3):
        for j in range(5):
            q = b[f"CrossPlate_{i}_{j}"]
            ends += [q[0,0]-b[f"Post_{i}_{j}"][1,0],b[f"Post_{i+1}_{j}"][0,0]-q[1,0]]
    assert max(map(abs,ends))<EPS
    print("CROSS PLATE post gaps",len(ends),np.round([min(ends)*1000,max(ends)*1000],3),"mm")
    ties = sorted(k for k in b if k.startswith("Tie_"))
    gaps = [b[y][0,1]-b[x][1,1] for x,y in zip(ties,ties[1:])]
    print("LOFT gap count, max width (mm), short of capsule (mm)",len(gaps),
          round(1000*max(gaps),2),round(1000*(.62-max(gaps)),2))
    bearing = []
    for k,q in b.items():
        if k.startswith("Trimmer_"):
            rest = b[k.replace("Trimmer_", "TrimmerSeat_")]
            assert abs(q[0,2]-rest[1,2])<EPS
            bearing.extend([q[0,1]-rest[0,1],rest[1,1]-q[1,1]])
    assert min(bearing)>.099
    print("TRIMMERS seat extensions (mm)",np.round(np.array(bearing)*1000,3))
    counts = []
    for j in (1,2,3):
        y = b[f"Post_1_{j}"][:,1].mean()
        counts.append(sum(1 for k,q in b.items() if k.startswith("MidBrace_") and q[0,1]<=y<=q[1,1]))
    assert counts==[6,6,6]
    print("COUNCIL transverse braces on intermediate axes",counts)
    # Осмысленные сопряжения от затяжки до низа. Оси, контакт по Z и положительная площадь.
    contacts_count = 0
    for i in (1,2):
        for j in (1,2,3):
            names = [f"Pad_{i}_{j}",f"Plinth_{i}_{j}",f"Pier_{i}_{j}",f"Cap_{i}_{j}",
                     f"Saddle_{i}_{j}",f"Summer_{i}_{int(j>2)}",f"Joist_{9*j:02}_{int(j==1)}",f"Foot_{i}_{j}",
                     f"Post_{i}_{j}",f"Plate_{i}_{int(j>2)}",f"Tie_{9*j:02}"]
            for a,c in zip(names,names[1:]):
                assert abs(b[a][1,2]-b[c][0,2])<EPS,(a,c)
                assert np.all(np.minimum(b[a][1,:2],b[c][1,:2])-np.maximum(b[a][0,:2],b[c][0,:2])>EPS)
                contacts_count += 1
    print("LOAD path central axes, bounding contacts",contacts_count)
    assert abs(b["Sill_0_0"][0,0]-b["Joist_00_0"][0,0])<EPS
    print("LEDGE stone/plate (mm)", round(1000*(b["Sill_0_0"][0,0]-b["Joist_00_0"][0,0]),3))
    print("LANDING depth (m)",round(size("Landing")[1],3))
    # Каждый лежень второго яруса опирается на ригель, уже уложенный в группе 08.
    groups = {p.key:p.group for p in frame.parts()}
    gaps = []
    for side in (-1,1):
        for j in (0,1):
            key = f"Sleeper_1_{side}_{j}"
            q = b[key]
            tops = [p[1,2] for k,p in b.items() if k.startswith("Collar_0_") and groups[k]<groups[key] and
                    np.all(np.minimum(q[1,:2],p[1,:2])-np.maximum(q[0,:2],p[0,:2])>EPS)]
            gaps.append(q[0,2]-max(tops))
    assert max(map(abs,gaps))<EPS
    print("ASSEMBLY upper sleeper gaps (mm)",np.round(np.array(gaps)*1000,3))
    # Каждая пятка обрезана по плоскости затяжки. Измеряем запас до наружного конца.
    ends = [s*(b[f"Tie_{n:02}"][int(s>0),0]-b[f"Rafter_{n:02}_{s}"][int(s>0),0])
            for s in (-1,1) for n in range(len(ties))]
    assert min(ends)>.18
    print("HEEL end margin (mm)",len(ends),np.round([min(ends)*1000,max(ends)*1000],3))
    for j in (0,4):
        width=b[f"HatchPost_{j}_1"][0,0]-b[f"HatchPost_{j}_-1"][1,0]
        height=b[f"HatchRail_{j}_1"][0,2]-b[f"HatchRail_{j}_0"][1,2]
        assert width>1.17 and height>1.60
        print("HATCH opening (m)",j,round(width,3),round(height,3))
    # Реальная длина опирания подкладки на балку и свесы.
    ledges = []
    for i in (1,2):
        for j in (1,2,3):
            a,c = b[f"Foot_{i}_{j}"], b[f"Joist_{9*j:02}_{int(j==1)}"]
            ledges.append((np.ptp(a[:,1]),np.ptp(c[:,1]),c[0,1]-a[0,1],a[1,1]-c[1,1]))
    assert max(abs(p) for t in ledges for p in t[2:])<EPS
    print("FOOT length, supported, free edges (mm)",np.round(1000*np.array(ledges),2).tolist())
    print("JOIST pitch (m)",round(b["Joist_01_0"][:,1].mean()-b["Joist_00_0"][:,1].mean(),5))


def main():
    data = json.loads(Path(sys.argv[1]).read_text())
    v = {k:np.array(p) for k,p in data["frame"].items()}
    assert set(v)=={p.key for p in frame.parts()}
    b = {k:bounds(p) for k,p in v.items()}
    assert not contacts(v,b)
    for n in range(37):
        tie=v[f"Tie_{n:02}"]
        for s in (-1,1):
            p=v[f"Rafter_{n:02}_{s}"]
            pts=p[abs(p[:,2]-7.94)<EPS]
            seat=tie[(abs(tie[:,2]-7.94)<EPS) & (s*tie[:,0]>0)]
            assert len(pts)==len(seat)==4 and abs(np.ptp(pts[:,0])-np.ptp(seat[:,0]))<EPS
            assert np.max(abs(np.sort(pts[:,0])-np.sort(seat[:,0])))<EPS
    site(b)
    stairs(v,b)
    timbers(b)
    print("PASS Rathaus structure")


if __name__=="__main__":
    main()
