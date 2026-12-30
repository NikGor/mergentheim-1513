"""Положение и профили второй пробы. Читает L20/L30/L70, очищенный DGM и оси улиц."""
import math
from pathlib import Path
import sys

import numpy as np

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"stadtmodell"))
import layout as L
from land import Land, abstand
from plan import read_plan


def outflow(ground):
    # Из крытой части улицы до лотка в оси рва.
    route=np.array(L.OUTFLOW)
    chain=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(route,axis=0),axis=1))]
    dist=np.union1d(np.arange(0,chain[-1],.5),chain)
    pts=np.column_stack([np.interp(dist,chain,q) for q in route.T])
    bed=np.interp(dist,[0,dist[-1]],[L.OUT_BED,L.OUT_LEVEL-L.STREAM_DEPTH])
    return dist,pts,bed,ground.hoehe(pts)


def spans(label,dist,pts,values):
    ids=np.where(values>0)[0]
    for g in np.split(ids,np.where(np.diff(ids)>1)[0]+1):
        if not len(g):
            continue
        i=g[values[g].argmax()]
        print(label,"chainage start / end",np.round(dist[g[[0,-1]]],2),
              "peak difference",round(values[i],3),"at",pts[i].round(2))


def main():
    np.set_printoptions(precision=4,suppress=True)
    p=read_plan()
    land=Land(HERE.parent/"stadtmodell/gelaende.npz",p)
    assert "pfaffenmuehle" in {e["id"] for e in p["L70"]}
    print("MILL origin / street / plot",L.site(0,0),L.site(0,-12.7),L.site(0,5.5))
    print("MILL local axle / gate / inlet / outlet", [np.round(L.site(L.WX,y),3) for y in (L.WY,L.GATE,L.INLET_Y,L.OUTLET_Y)])
    y=np.array([L.INLET_Y,L.GATE,L.WY,5.5,L.OUTLET_Y])
    water=land.hoehe([L.site(L.WX,t) for t in y])-L.LEVEL
    print("MILL y | model water | height over bed",np.c_[y,water,water-L.BED].T)
    print("MILL blocked head above gate edge / rise above lowest blade",
          round(water[1]-(L.BED+L.OPEN),4),round(water[2]-(L.WZ-L.RADIUS),4))
    print("MILL sill at entrance, terrain relative to door",land.hoehe(L.site(7.5,0))-L.LEVEL)
    road=next(e["subs"][0][0] for e in p["L30"] if e["id"]=="weg-nord")
    print("MILL centre of street offset (m)",abstand(np.array([L.site(0,-12.7)]),road)[0])
    # Верхний предел из энергии столба воды. Кинематический угол задаётся отдельно.
    head=L.UP-(L.BED+L.OPEN/2)
    v=math.sqrt(2*9.81*head)
    print("IDEAL jet / loaded rim / ratio / exact stream match rpm",
          np.round([v,L.VELOCITY,L.VELOCITY/v,60*v/(math.tau*L.RADIUS)],4))
    print("MILL clear width / blade width / return reach",1.6,1.56,L.OUTLET_Y-L.WY-L.RADIUS)
    dist,pts,level,surface=L.intake_profile()
    slope=-np.diff(level)/np.diff(dist)
    print("FEED length / start / end / slope per mille / maximum dig",
          np.round([dist[-1],level[0],level[-1],min(slope)*1000,max(surface-level+L.STREAM_DEPTH)],4))
    assert np.min(slope)>.0015
    spans("FEED bed above terrain",dist,pts,level-L.STREAM_DEPTH-surface)
    d,q,bed,h=outflow(land)
    print("OUT length / initial bed / max cut / bed at handoff / ditch floor",
          np.round([d[-1],bed[0],max(land.boden(q)-bed),bed[-1],h[-1]],4))
    assert np.max(np.diff(bed)/np.diff(d))<-.001499
    spans("OUT bed above terrain",d,q,bed-h)
    print("OUT road centre nearest (m)",np.min(abstand(q,road)[0]))
    # Текущий стык с чужой задачей, не часть генератора и не условие открытия .blend.
    if (HERE.parent/"strassen/water.py").exists():
        sys.path.insert(0,str(HERE.parent/"strassen"))
        import water
        inlet,west,east,outlet=water.profiles(land)
        print("JOIN plan offsets (m)",np.linalg.norm(pts[-1]-water.INLET[0]),np.linalg.norm(q[0]-water.OUTLET[-1]))
        print("JOIN bed offsets (mm)",np.round(1000*np.array([level[-1]-L.STREAM_DEPTH-inlet[0],bed[0]-outlet[-1]]),3))
        print("JOIN air at bridge assuming design depth",water.DEPTH-water.BOARD-L.STREAM_DEPTH)
        for actual,desired in [(pts[-1],water.INLET[0]),(q[0],water.OUTLET[-1]),
                               (level[-1]-L.STREAM_DEPTH,inlet[0]),(bed[0],outlet[-1])]:
            assert np.linalg.norm(actual-desired)<.01, "Изменился стык с улицей"


if __name__=="__main__":
    main()
