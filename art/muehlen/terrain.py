"""Перенос внешних участков на треугольники макета. Обычный Python из venv проекта."""
from pathlib import Path
import math
import sys
import json

import numpy as np
from shapely import Polygon, Point, LineString
from shapely.geometry import box

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/"tools/stadtaufbau"),str(HERE.parent/"stadtmodell")]
import layout as L
from geometry import Model, unit

ground=Model(ROOT/"game/assets/stadt.glb").floor("SM_Boden_Stadt")
def height(p):
    return ground.height(p, .00001)

def cross(path, step, memo):

    """Положения на оси и единичные отступы по биссектрисам."""
    pts=np.asarray(path,float)
    delta=np.diff(pts,axis=0)
    d=np.r_[0,np.cumsum(np.linalg.norm(delta,axis=1))]
    unitdirs=delta/np.diff(d)[:,None]
    normals=unitdirs[:,[1,0]]*[1,-1]
    between=(normals[:-1]+normals[1:])*.5
    norm=np.vstack([normals[0],between/(between**2).sum(1)[:,None],normals[-1]])
    # Из обычной сетки удаляется только лишняя станция рядом с точным торцом.
    fixed=np.unique(np.r_[d,memo])
    regular=np.arange(step,d[-1]-.02,step)
    samples=np.sort(np.r_[fixed,regular[np.min(abs(regular[:,None]-fixed),axis=1)>.012]])
    for s in samples:
        at=lambda rows: np.array([np.interp(s,d,col) for col in rows.T])
        yield s,d[-1],at(pts),at(norm)

def panel(name,path,step,extra):

    rows=[]
    for s,length,p,n in cross(path,step,extra):
        f=s/length
        attr={}
        def sample(x,h=None):
            here=p+x*n
            if h is None or s<.001 or length-s<.001:
                h=height(here)
            return [*here,h]
        land=height(p)
        if name=="MillReach":
            n=-n
            y=s-10
            # Импортированное русло уже врезано в землю. Новый участок включает
            # оба берега в месте падения и разгрузочный канал.
            level=np.interp(y,[-10,-9,-5.95,-5.92,-5.24,-3.,1.3,4.,9.85,11.4],[-2.90,-2.90,-2.90,-3.993,-4.09,-4.025,-4.031,-4.05,-4.06,-4.09])
            waste=np.interp(y,[-10,-6.2,-5.8,-4,10,11.4],[-2.90,-2.90,-3.,-4.02,-4.06,-4.09])
            bed=L.LEVEL+L.BED-.13
            lip=L.LEVEL+(-2.70 if y<=-5.64 else -3.82)
            attr["bed"]=bed
            attr["water"]=[L.LEVEL+level,L.LEVEL+waste]
            # n по плану направлен вдоль +X фасада.
            section=[(-6.5,None),(-4.06,L.LEVEL+(-2.72 if y<-5.4 else -3.86)),
                     (-3.81,bed),(-1.95,bed),(-1.85,lip),(-1.,lip),
                     (-.88,bed),(.88,bed),(1.,lip),(1.54,lip),(1.72,bed),(4.,bed),(6.50,None)]
        else:
            intake=name=="StadtFeed"
            n=-n
            if intake:
                # Верхом через ров идут поперечины, перпендикулярные лотку.
                # В приёмнике срезы по обе стороны щита тоже должны быть прямыми.
                remain=length-s
                if remain<18.:
                    n=(1-min(1.,(18.-remain)/3))*n + min(1.,(18.-remain)/3)*np.array(L.IN_CUT)
                from_box=abs(remain-L.TAP_FROM_GATE)
                if from_box<5.:
                    tangent=unit(np.subtract(path[-2],path[-3]))
                    radial=np.array([-tangent[1],tangent[0]])
                    k=min(1.,(5.-from_box)/2.5)
                    n=(1-k)*n+k*radial
                bed=L.END_LEVEL-L.STREAM_DEPTH+.0015485*(length-s)
                deep=length-s<=40.00001
                height0=bed if deep else land-.075
                # Под мостовым участком оставляем дно рва.
                floor=min(land, height0-.085)
                if from_box<1.3:
                    floor=min(floor,bed-L.TAP_DROP-.089)
                attr.update(deep=bool(deep),bed=bed,water=bed+L.STREAM_DEPTH)
                width=.30 if deep else .19
                if not deep:
                    floor=land-.065
            else:
                n=(1-f)*np.array(L.OUT_CUT)+f*n
                bed=L.OUT_BED+f*(L.OUT_LEVEL-.105-L.OUT_BED)
                attr.update(deep=True,bed=bed,water=bed+.105)
                width=.30+.10*f
                floor=min(land,bed-.085)
            margin=.48+(width-.30)
            side=margin+.001 if not attr["deep"] else margin
            extra_width=5*min(1,max(0,(2.3-from_box)/.94)) if intake else 0
            trench=width+.04+extra_width
            outer=min(floor,bed-.27*min(1.,extra_width))
            section=[(-side,None),(-width-.04,floor),(-width,floor),(width,floor),
                     (trench,outer),(side+extra_width,None)]
        row=[sample(x,h) for x,h in section]
        rows.append(dict(s=s,p=p.tolist(),n=n.tolist(),land=land,q=row,**attr))
    if name=="StadtFeed":
        # Верх съезда и землю под лотком до южной кромки ведут улицы.
        # Оставляем здесь целую водную линию, обрезаем только землю.
        last=min(range(len(rows)),key=lambda i:abs(length-rows[i]["s"]-2.65))
        assert abs(length-rows[last]["s"]-2.65)<1e-6
        for point in rows[last]["q"]:
            point[2]=height(point[:2])
        result=boundary(name,rows[:last+1],length-2.65)
        result["ground_end"]=last
        result["rows"]=rows
        return result
    return boundary(name,rows,length)


def approach():
    from plates import channel
    road=channel()[2]
    rows=[]
    for x in np.r_[5.8,np.arange(6.,24.01,.25)]:
        axis=float(np.interp(x,road[:,0],road[:,1]))
        start=axis-2.35
        end=axis+2.35
        apron=max(.012,min(1.,(15.-x)/1.3))
        finish=end+(.80-end)*apron
        section=[]
        ylist=np.r_[np.linspace(start,end,21),np.linspace(end,finish,35)[1:]]
        for k,y in enumerate(ylist):
            p=L.site(x,y)
            h=height(p)
            if x>5.801 and x<23.99 and k not in (0,len(ylist)-1):
                rut=min(abs(abs(y-axis)-.78-.038*math.sin(1.7*x)),abs(abs(x-7.5)-.78))
                h+=.004*math.sin(13*y+7*x)-.034*math.exp(-((rut/.134)**2))
                # Камень перед настоящим входом лежит на отметке порога.
                blend=max(0.,min(1.,(.76-abs(y))/.44,(1.52-abs(x-7.5))/.25))
                h=h*(1-blend)+L.LEVEL*blend
            section.append([*p,h])
        rows.append(dict(s=x,p=list(L.site(x,axis)),q=section))
    return boundary("MillYard",rows,18.2)


def boundary(name,rows,length):
    outline=[r["q"][0][:2] for r in rows]+[r["q"][-1][:2] for r in rows[::-1]]
    outline.append(outline[0])
    assert Polygon(outline).is_valid, name
    print(name,len(rows),"stations, length",round(length,3))
    # На каждом из четырёх краёв меняем профиль точно на изломах земли.
    # Вдоль внутренней границы сечения остаются прежними.
    rim=[]
    for j in (0,-1):
        for run in ([r["q"][j] for r in rows],rows[j]["q"]):
            for a,b in zip(run,run[1:]):
                path=LineString([a[:2],b[:2]])
                cuts=[]
                for idx in ground.tree.query(path,predicate="intersects"):
                    part=ground.polygons[idx].intersection(path)
                    for x,z in part.coords:
                        dist=path.project(Point(x,z))
                        if .0004<dist<path.length-.0004:
                            cuts.append((dist,x,z))
                extra_pts=[]
                last=0.
                for dist,x,z in sorted(cuts):
                    if dist-last>.0004:
                        h=height((x,z))
                        extra_pts.append([x,z,h])
                        last=dist
                if extra_pts and max(abs(r[2]-np.interp(path.project(Point(r[:2])),[0,path.length],[a[2],b[2]]))
                                     for r in extra_pts)>.001:
                    rim.append([a,*extra_pts,b])
    print("RIM",name,len(rim))
    return dict(rows=rows,outline=outline,rim=rim)


def yard():
    town=json.loads((HERE.parent/"haeuser/stadt.json").read_text())
    house=next(h for h in town["buildings"] if "place.engineer" in h.get("places",[]))
    court=next(r for r in town["yards"] if r["id"]==house["yards"][0])
    region=Polygon(court["polygon"][0],court["polygon"][1:])
    entry=house["drive"]
    path=np.array(entry["path"])
    aim=unit(path[1]-path[0])
    # Рабочая ось +Y станка на восток. Привязка условная по месту work_engineer.
    place=next(i["at"] for i in court["fixtures"] if i["type"]=="work_engineer")
    bench=[place[0]-.85,place[1]-.06]
    lift=[-190.3,6.53]
    # Разворот на свободной площадке за проездом. По дороге бревно несут вдоль оси.
    turn=np.array([-198.35,10.36])
    sweep=[]
    block=Polygon(next(h["outline"] for h in town["buildings"] if h["id"]==entry["through"]))
    slit=LineString(path[:2]).buffer(entry["width"]/2,cap_style="square")
    angle=math.atan2(aim[1],aim[0])
    for p,t in [(p,angle) for p in np.linspace(path[0],path[1]-aim*1.35,60)]+[
            (p,angle) for p in np.linspace(path[1]-aim*1.35,turn,20)]+[
            (turn,t) for t in np.linspace(angle,angle-math.pi,181)]+[
            (turn,t) for t in np.linspace(angle-math.pi,-math.pi,65)]+[
            (p,0) for p in np.linspace(turn,bench,61)]:
        direction=np.array([math.cos(t),math.sin(t)])
        log=LineString([p-direction*1.8,p+direction*1.8]).buffer(.14,cap_style="flat")
        assert log.intersection(block.difference(slit)).area<1e-6
        if np.linalg.norm(p-turn)<.001 or t==0:
            assert region.contains(log),p
        sweep.append(log)
    fixed=[Point(i["at"]).buffer(i["radius"]) for i in court["fixtures"] if i["type"]!="work_engineer"]
    dist=min(g.distance(b) for b in fixed for g in sweep)
    print("YARD",len(sweep),"positions, width",entry["width"],"hard clearance",round(dist,3))
    assert dist>.01
    for p,half in [(bench,(1.83,1.32)),(lift,(1.35,1.28))]:
        assert region.contains(box(p[0]-half[0],p[1]-half[1],p[0]+half[0],p[1]+half[1]))
    site=box(-198.35,5.25,-188.52,11.86)
    assert region.contains(site)
    return dict(bench=[*bench,height(bench)],lift=[*lift,height(lift)],turn=turn.tolist(),
                drive=entry["path"],area=list(site.bounds),plants=court["planting"])


def work_yard(stations):
    """Вырез под козлами, барабаном и разворотом. Ровные площадки только под лежнями."""
    xmin,zmin,xmax,zmax=stations["area"]
    plants=[Polygon(a[0],a[1:]) for a in stations["plants"]]
    bx,bz,bh=stations["bench"]
    wx,wz,wh=stations["lift"]
    rows=[]
    for x in np.linspace(xmin,xmax,51):
        q=[]
        slots=[]
        for z in np.linspace(zmin,zmax,36):
            land=height([x,z])
            margin=max(0.,min(x-xmin,xmax-x,z-zmin,zmax-z))
            path=abs(z-10.50-.22*math.sin(1.6*x))
            rut=abs(path-.74)
            foot=math.exp(-((rut/.135)**2))
            use=min(1.,margin/.21)
            pad=max(abs(x-bx)-1.51,abs(z-bz-.382)-.91)
            hoist=max(abs(x-wx)-.78,abs(z-wz)-1.14)
            depression=.027*foot + .009*math.exp(-((z-8.64)/.63)**2)
            h=land-depression+.007*math.sin(4.5*x+5.9*z)
            t=max(0.,min(1.,1.-min(pad,hoist)*3.))
            h=land+use*(h+(bh-h if pad<hoist else wh-h)*t-land)
            pos=Point([x,z])
            grow=(any(p.covers(pos) for p in plants) and min(pad,hoist)>.22
                  and (x>bx+1.93 or path>1.41))
            q.append([x,z,h])
            slots.append([bool(grow),float(foot),float(min(pad,hoist))])
        rows.append(dict(s=x-xmin,p=[x,9.23],q=q,slots=slots))
    result=boundary("PipeCourt",rows,xmax-xmin)
    assert Polygon(result["outline"]).within(box(*stations["area"]))
    return result


def entrance():
    # Только внутреннее полотно за воротами. Полосу улицы оставляем улицам.
    sys.path.insert(0,str(ROOT/"tools"))
    from stadtaufbau.assemble import facade
    model=Model(ROOT/"game/assets/stadt.glb")
    name=model.lookup(np.array([-212.642883,8.244502]))
    origin,front=facade(model,name,np.array([-217.944306,1.383847]),dict(width=8.40,depth=11.34))
    along=np.array([front[1],-front[0]])
    rows=[]
    for s in np.r_[-.074,0.,np.linspace(.155,11.30,45)]:
        axis=origin[:2]-s*front
        q=[]
        for x in np.linspace(-1.35,1.35,19):
            pos=axis+x*along
            land=height(pos)
            rut=.026*math.exp(-((abs(x)-.79)/.126)**2)
            h=land
            if abs(x)<1.349 and -.07<s<11.299:
                h=origin[2]+(land-origin[2])*min(1.,s/10.)-rut*min(1.,s/.61)
            q.append([*pos,h])
        rows.append(dict(s=s,p=axis.tolist(),q=q))
    result=boundary("EngineerPass",rows,11.374)
    result["sill"]=origin.tolist()
    return result


if __name__=="__main__":
    # Отвод реконструирован на последних 40 м. Остальное — след в грунте.
    dist=L.intake_profile()[0][-1]
    data=dict(yard=yard())
    data["MillYard"]=approach()
    data["PipeCourt"]=work_yard(data["yard"])
    data["EngineerPass"]=entrance()
    data["MillReach"]=panel("MillReach",[L.site(L.WX,y) for y in (-10,11.4)],.20,[.05,3.82,4.05,4.08,4.1,4.36,4.76,21.35])
    tap=[dist-L.TAP_FROM_GATE+t for t in (-1.29,-.95,-.32,0,.32,.95,1.29)]
    data["StadtFeed"]=panel("StadtFeed",L.FEED,.42,[.07,dist-40,dist-39.92,dist-2.65,dist-.07,*tap])
    data["HadertorRun"]=panel("HadertorRun",L.OUTFLOW,.12,[.04,2.34])
    Path(sys.argv[1]).write_text(json.dumps(data))
