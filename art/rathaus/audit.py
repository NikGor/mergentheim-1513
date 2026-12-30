"""Приёмка в метрах. Исполняется после verify.py на повторно открытых файлах."""
from pathlib import Path
import json
import sys
import struct
import numpy as np
from form import Survey as House
from frame import SITES
from measure import bounds, contacts, clipped, Land, read_plan, local

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools"))
from export_to_game import check_glb, anchors
from stadtaufbau.assemble import Model,unit
from stadtaufbau.inspect_rows import inspect

NAMES={"Rathaus":"altes-rathaus","Tuchhaus":"markt-4","Gewuerz":"markt-8"}


def distant_materials(m,name):
    """Отличаем затенённые проёмы от кладки в одном слоте самого дальнего меша."""
    slots=m.batches("SM_"+name+"_LOD2")
    mats={m.data["materials"][p["material"]]["name"]:p for p in slots}
    oak="MAT_Oak_Fresh" if name=="Gewuerz" else "MAT_Oak_Old"
    assert len(slots)==4 and set(mats)=={"MAT_Rubble","MAT_Tile","MAT_Lime",oak}
    stone=mats["MAT_Rubble"]
    attr=stone["attributes"]
    colour=m.array(attr["COLOR_0"])[:,1]
    strength=np.iinfo(colour.dtype).max if colour.dtype.kind=="u" else 1.
    shadow=colour==strength
    assert np.all(shadow | (colour==0))
    indices=m.array(stone["indices"]).reshape(-1,3)
    dark=shadow[indices]
    assert np.all(dark.all(axis=1)==dark.any(axis=1))
    # Две грани на проём. У торговцев добавлены дверь, прилавок и выход во двор.
    expected=20 if name=="Rathaus" else 19 if name=="Tuchhaus" else 18
    assert dark.all(axis=1).sum()==2*expected
    base=m.array(attr["POSITION"])[~shadow]
    assert base[:,1].min()<-1.5 and base[:,1].max()>=2.97
    print("DISTANT",name,expected,"shadows, stone base")


def packed(path,key):
    check_glb(path,anchors(*SITES[key][:2]))
    m=Model(path)
    distant_materials(m,path.stem)
    def pair(attribute):
        a=m.data["accessors"][attribute]
        buf=m.data["bufferViews"][a["bufferView"]]
        assert a["type"]=="VEC2" and a["componentType"]==5126
        return np.ndarray((a["count"],2),"<f4",m.binary,
                          buf.get("byteOffset",0)+a.get("byteOffset",0),(buf.get("byteStride",8),4))
    info=[]
    col=m.bounds("COL_"+path.stem)
    worst=0.
    for i in range(3):
        model=f"SM_{path.stem}_LOD{i}"
        count=marked=cuts=0
        for p in m.batches(model):
            att=p["attributes"]
            ix=m.array(p["indices"]).reshape(-1,3)
            count+=len(ix)
            u,v=pair(att["TEXCOORD_1"]).T
            v=1.-v
            assert np.all(((u==0)&(abs(v)<1e-6)) | ((u>=.69-1e-6)&(u<=1.23+1e-6)&
                         (((v>=2)&(v<3))|((v>=4)&(v<5)))))
            cuts+=int((v>=4).sum())
            marked+=int((u>0).sum())
            if m.data["materials"][p["material"]]["name"]=="MAT_Sign":
                assert i==0 and np.all((pair(att["TEXCOORD_0"])>=0)&(pair(att["TEXCOORD_0"])<=1))
                continue
            def edges(points):
                q=points[ix]
                return np.linalg.norm(q-np.roll(q,1,1),axis=2)
            xyz=edges(m.array(att["POSITION"]))
            uv=edges(pair(att["TEXCOORD_0"]))
            if abs(xyz-uv).max()>.00004:
                j,q=np.unravel_index(abs(xyz-uv).argmax(),xyz.shape)
                print("UV",model,m.data["materials"][p["material"]]["name"],xyz[j,q],uv[j,q],m.array(att["POSITION"])[ix[j]])
            worst=max(worst,float(abs(xyz-uv).max()))
        assert marked>cuts
        # У дальних поясов видны торцы. Проверка каменного низа и теней
        # выполняется выше отдельно в distant_materials.
        assert cuts>0,(model,cuts)
        info.append((count,len(m.batches(model)),marked,cuts))
    print("GLB",path.stem,"tri/materials/Piece/end-grain",info,"UV max mm",round(worst*1000,4))
    assert worst<.00004
    return (col[1]-col[0])[[0,2]],m.bounds(f"SM_{path.stem}_LOD0")


def study(w,h):
    v={k:np.array(q) for k,q in json.loads((w/(h.name+".json")).read_text()).items()}
    b={k:bounds(q) for k,q in v.items()}
    assert not contacts(v,b)
    # Отдельно проверяем горизонтальную постель. Взаимное касание торцами её не даёт.
    for k,q in b.items():
        name=k.split("_")[0]
        if name not in ("well-post","ledger-post","ledger","trimmer","chair","stud","post","core-post","joist","rafter"):
            continue
        required=2 if name in ("joist","ledger") else 1
        seats=[r for r in b.values() if abs(r[1,2]-q[0,2])<1e-5 and
               (np.minimum(q[1,:2],r[1,:2])-np.maximum(q[0,:2],r[0,:2])>.033).all()]
        # Две крайние балки над сплошной торцевой обвязкой лежат всей длиной.
        if name=="joist" and len(seats)==1:
            assert seats[0][0,0]<=q[0,0]+1e-5 and seats[0][1,0]>=q[1,0]-1e-5,k
        else:
            assert len(seats)>=required,(k,len(seats))
    print("FRAME",h.name,len(v),"ok")


def site(base,h,size,extents):
    key=h.plan
    cx,cz,a,dep,*_=SITES[key]
    ob="SM_"+key
    # После обмера ALKIS ширина отличается от старой коробки более чем на 6 %.
    # Явное начало complex согласно stadtaufbau.assemble, с проверкой центра по плану.
    rows=(ROOT/"docs/handoffs/tasks/rathaus.md").read_text().splitlines()
    row=next(json.loads(line) for line in rows if line.startswith('{"id":"'+key+'"'))
    origin=np.array(row["origin"])
    front=unit(np.array(row["street"])-origin[:2])
    center,_=base.pose(ob)
    assert np.linalg.norm(center[:2]+front*size[1]/2-origin[:2])<.00003
    assert abs(size[0]-h.w)<.00001
    pose=h.pose()
    assert np.linalg.norm(origin-[pose["x"],pose["z"],pose["h"]])<.00003,(key,origin,pose)
    def point(pt):
        x,y=local(pt,key)
        return x,y-(dep-size[1])/2
    plan=read_plan()
    quarter=next(p for p in plan["L40"] if p["id"]=="block-13")
    q=[point(p) for p in quarter["subs"][0][0]]
    assert h.d*h.w-clipped(q,-h.r,h.r,0,h.d)<1.e-5
    for name,obj in base.nodes.items():
        if name==ob or not obj.get("extras",{}).get("placeholder"):
            continue
        at,basis=base.pose(name)
        if np.linalg.norm(at[:2]-origin[:2])>37:
            continue
        lo,hi=base.bounds(name)
        q=[point(at[:2]+basis@np.array([x,z])) for x,z in
           ((lo[0],lo[2]),(lo[0],hi[2]),(hi[0],hi[2]),(hi[0],lo[2]))]
        low,high=extents
        area=clipped(q,low[0],high[0],-high[2],-low[2])
        assert area<1e-5,(key,name,area)
    land=Land(ROOT/"art/stadtmodell/gelaende.npz",plan)
    for y,l,r in ((0,h.left,h.right),(h.d,.78,2.05)):
        pts=[origin[:2]-front*y+t*np.array([front[1],-front[0]]) for t in np.linspace(l,r,17)]
        diff=origin[2]+.045-land.boden(pts)
        print(h.name,"threshold",np.round(pts[8],4),"min/max mm",np.round([diff.min()*1000,diff.max()*1000],1))
        assert abs(diff).max()<.09

    if h.name=="Gewuerz":
        # Порог и поверхность рынка не совпадают. Проверяем край извести
        # с шагом в миллиметр по наружному лицу, пропуская дверной проём.
        touches=length=0
        for p in h.exterior(0).pieces:
            if p.solid.key!="whitewash" or getattr(p,"wall_side",())!=(1,-1):
                continue
            edge=sorted({(x,z) for x,y,z in p.solid.vertices if z<.5})
            if not edge:
                continue
            depth=min(y for x,y,z in p.solid.vertices)
            samples=np.arange(edge[0][0],edge[-1][0],.001)
            loc=origin[:2]-front*depth+np.outer(samples,[front[1],-front[0]])
            touches+=np.count_nonzero(origin[2]+np.interp(samples,*zip(*edge))<=land.boden(loc))
            length+=len(samples)
        print("Gewuerz whitewash reaches ground (mm)",touches,"of",length)
        assert 0<touches<length


def apertures(name):
    """Центры окон и число проёмов в четырёх стенах от рынка по часовой стрелке."""
    import hall
    from finish import details
    civic=name=="Rathaus"
    model=hall.exterior if civic else House(name).exterior
    expected=(11,5,3,1) if civic else (10 if name=="Tuchhaus" else 9,0,6,0)
    for lod in range(3):
        shop=model(lod)
        if lod==0:
            details(shop,name)
        if name=="Gewuerz" and lod<2:
            for key in ("joist","console"):
                assert sum(p.solid.key==key for p in shop.pieces)==33
        if not civic and lod==2:
            assert any(p.solid.key=="gable-knee" for p in shop.pieces)
        sides=[[] for _ in range(4)]
        for p in shop.pieces:
            key=p.solid.key
            assert key!="stud-end"
            if key!="room-light":
                continue
            points=np.asarray(p.solid.vertices)
            x,y,z=(points.min(axis=0)+points.max(axis=0))/2
            side=(1 if x>0 else 3) if civic and abs(x)>7 else (0 if y<1 else 2)
            # На дальнем уровне ратуши проём включает два косяка по 65 мм.
            w,h=np.ptp(points[:,[side%2,2]],axis=0)
            if civic and lod==2:
                w,h=w-.13,h-.13
            sides[side].append(tuple(round(float(v),5) for v in (x if side%2==0 else y,z,w,h)))
        assert tuple(map(len,sides))==expected,(name,lod,sides)
        openings=[sorted(part,key=lambda q:(q[1],q[0])) for part in sides]
        if not lod:
            baseline=openings
            front=set(openings[0])
            reflected={(-x,z,w,h) for x,z,w,h in front}
            print("MIRROR",name,len(front & reflected),"/",len(front))
            for low,high in ([(4,8),(8,18)] if civic else [(3,7),(7,10.6),(10.6,20)]):
                row=sorted(q for q in front if low<q[1]<high)
                assert row and not reflected.issuperset(row),(name,low,row)
                for i in range(len(row)-3):
                    assert len({q[1:] for q in row[i:i+4]})>1,(name,row)
        for side,ref in zip(openings,baseline):
            # Кривизна меняет порядок окон с близкой высотой. Проверяем
            # каждое из четырёх рёбер, включая добавленные точки, до 10 мм.
            remaining=list(ref)
            for x,z,w,h in side:
                near=min(remaining,key=lambda q:(q[0]-x)**2+(q[1]-z)**2)
                remaining.remove(near)
                u,t,a,b=near
                delta=max(abs(x-u)+abs(w-a)/2,abs(z-t)+abs(h-b)/2)
                assert delta<=.01001,(name,lod,near,(x,z,w,h),delta)
            assert not remaining
        if not civic and lod==2:
            assert sum(p.solid.key=="yard-door" for p in shop.pieces)==1
    print("WINDOWS",name,expected,"centers and sizes match")


if __name__=="__main__":
    w,src=map(Path,sys.argv[1:])
    base=Model(ROOT/"game/assets/stadt.glb")
    for name,key in NAMES.items():
        apertures(name)
        size,box=packed(src/(name+".glb"),key)
        if name!="Rathaus":
            house=House(name)
            study(w,house)
            site(base,house,size,box)
    inspect(ROOT/"game",[ROOT/"docs/handoffs/tasks/rathaus.md"])
    print("PASS market audit")
