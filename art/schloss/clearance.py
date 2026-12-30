"""Плановый габарит короткой телеги на повороте. Не симуляция лошади и подвески."""
import json
from pathlib import Path
import sys
import numpy as np
import shapely as geo
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parents[1]/"tools"),str(HERE.parents[1]/"art/stadtmodell")]
from stadtaufbau.geometry import Model,Surface
import scheme as s

def survey(folder):
    spec=json.loads((folder.parent/"probe.json").read_text())
    block=[]
    ground=[]
    for row in spec["parts"]:
        name=row["asset"]
        if name not in ("Schlosstor","SchlossWallWalk","SchlossInner","SchlossCourt","YardSurround","Burgbruecke"):
            continue
        model=Model(folder/(name+".glb"))
        for v,n,i in model.triangles("COL_"+name):
            tri=v[i].astype(float)
            tri[:,:,2]*=-1
            tri[:,:,[0,2]]=tri[:,:,[0,2]]@np.asarray(row["axes"])
            tri+=np.asarray(row["origin"])[[0,2,1]]
            if name in ("YardSurround","SchlossCourt"):
                ground.extend(tri)
                continue
            if name=="Burgbruecke":
                ground.extend(tri[(np.abs(tri[:,:,1])<.001).all(1)])
                tri=tri[tri[:,:,1].max(1)>.3]
            elif name=="Schlosstor":
                tri=tri[tri[:,:,1].min(1)<s.GATE_FLOOR+2.80]
            elif name=="SchlossInner":
                tri=tri[tri[:,:,1].min(1)<2.80]
            for t in tri:
                hull=geo.MultiPoint(t[:,[0,2]]).convex_hull
                block.append(hull)
    return geo.union_all(block),Surface(np.array(ground))

def check(folder):
    solid,floor=survey(folder)
    route=geo.LineString(s.APPROACH_ROUTE)
    lengths=np.arange(0,route.length,.05)
    def coord(delta):
        return geo.get_coordinates(geo.line_interpolate_point(route,np.clip(lengths+delta,0,route.length)))
    p=coord(0)
    d=coord(.78)-coord(-.78)
    d/=np.linalg.norm(d,axis=1)[:,None]
    n=d[:,::-1]*[1,-1]
    sweep=np.stack([p+i*d+j*n for i,j in s.rect(-1.72,-1.2,1.72,1.2)],axis=1)
    outlines=geo.polygons(sweep)
    gap=geo.distance(outlines,solid)
    print("Корпус 3,44 × 2,40 м. Позиций",len(p),"минимум сбоку, м",round(gap.min(),4),"в",np.round(p[gap.argmin()],3))
    if gap.min()<=0:
        print("Пересечений",sum(gap<=0),"от",p[gap<=0][0],"до",p[gap<=0][-1])
    indices=np.flatnonzero((p[:,0]>-22)&(p[:,1]<0))
    wheels=np.stack([p[indices]+i*n[indices] for i in (-.85,.85)])
    height=np.array([[floor.height(x) for x in line] for line in wheels])
    print("Обе колеи, точек",height.size,"дельта высот через 50 мм",np.abs(np.diff(height,axis=1)).max(),
          "максимальный поперечный перепад",np.abs(height[0]-height[1]).max())
    assert gap.min()>0 and np.abs(np.diff(height,axis=1)).max()<.03

if __name__=="__main__":
    check(Path(sys.argv[1]))

