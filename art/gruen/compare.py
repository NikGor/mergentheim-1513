"""Запуск на Stadtmodell.blend в фоне. Сверка с треугольниками фактической поверхности."""
from pathlib import Path
import sys
import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from survey import STREAM, DITCH, YARD, BED, VINE, GROUND, STATIONS

city = bpy.data.objects["SM_Boden_Stadt"]


def level(point):
    x,z = point
    hit,v,_,_ = city.ray_cast((x,-z,100),(0.,0.,-1.))
    assert hit, point
    return v.z


for reach in (DITCH, STREAM):
    print(reach.name)
    for name,xs in [("axis",[0]),("toe",[-reach.toe,reach.toe]),
                    ("rim",[-reach.rim,reach.rim]),("seam",[-8.,8.])]:
        samples = []
        for t in STATIONS:
            for x in xs:
                z = reach.level(t) if x==0 else reach.surface(t,x)+reach.origin
                samples.append((t,x,z,level(reach.point(t,x))-z))
        worst = max(samples,key=lambda row:abs(row[3]))
        print(name,"s,x,H,actual-minus-ideal",np.round(worst,4))
    a = np.array([level(reach.point(t,0)) for t in STATIONS])
    print("sampled axis",a.round(4),"max rise (mm)",round(1000*max(np.diff(a)),2))
for name,q,h in [("Apple",YARD,GROUND.hoehe([YARD])[0]),("Bed",BED,GROUND.hoehe([BED])[0]),
                 ("Vine",VINE[:2],VINE[2]),("Willow",STREAM.point(0,-6.5),STREAM.surface(0,-6.5)+STREAM.origin)]:
    print(name,"H table, mesh, difference in mm",round(h,4),round(level(q),4),round((level(q)-h)*1000,1))
