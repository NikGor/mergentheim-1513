"""Врезка в пробную копию рельефа общим кодом сборки и проверка дворовых коробок."""
import json
from pathlib import Path
import sys
import numpy as np
from shapely import union_all, Point
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/"tools"),str(HERE.parent/"stadtmodell")]
from stadtaufbau.assemble import Model, GROUND, ROOT, add_ground, read, resolve, locate, accepted, scatter
from stadtaufbau.geometry import trim_ground
from review import WORK,PREVIEW


def validate_layers(model,asset):
    """Смотрим фактические атрибуты GLB, включая V после смены начала в glTF."""
    tagged=ends=0
    lengths=[]
    for name in model.nodes:
        if not name.startswith("SM_"):
            continue
        for primitive in model.batches(name):
            attrs=primitive["attributes"]
            uv=model.array(attrs["TEXCOORD_0"])
            assert np.isfinite(uv).all(),asset
            if model.data["materials"][primitive["material"]]["name"]=="MAT_Water":
                lengths.append(round(float(np.ptp(uv[:,0])),3))
            if "TEXCOORD_1" not in attrs:
                continue
            piece=model.array(attrs["TEXCOORD_1"]).copy()
            piece[:,1]=1-piece[:,1]
            u,v=piece.T
            use=(u!=0)|(v!=0)
            valid=(u>=.689999)&(u<=1.230001)&(((v>=2)&(v<3))|((v>=4)&(v<5)))
            assert not (use&~valid).any(), (name,piece[use&~valid][:4])
            indices=model.array(primitive["indices"]).reshape(-1,3)
            assert np.max(np.ptp(piece[indices],axis=1))<1e-5,name
            tagged+=int(use.sum())
            ends+=int((v>=4).sum())
    if asset in ("Pfaffenmuehle","Engineer","PipeBench","BlockWinch"):
        assert tagged and ends,asset
    if asset in ("MillReach","StadtFeed","HadertorRun"):
        assert lengths and min(lengths)>2.,asset
    print(asset,"Piece corners / ends",tagged,ends,"water U",lengths)


def check():
    base=Model(ROOT/"game/assets/stadt.glb")
    ground=base.floor(GROUND)
    plots=[]
    owners={}
    rows=read(WORK/"city.json")["items"]
    # Приёмку строк имитируем только в памяти, не меняя статус на диске.
    selected=list(accepted([dict(r,status="accepted") for r in rows]))
    for row in sorted(selected,key=lambda r:r["kind"]!="terrain"):
        model=Model(PREVIEW/(row["id"]+".glb"))
        item=dict(asset=row["asset"],kind=row["kind"])
        validate_layers(model,row["asset"])
        if row["kind"]=="terrain":
            add_ground(row,model,ground,item,plots)
            continue
        if row["kind"]=="prop":
            scatter(row,ground,plots,item)
        second=[]
        counts=[]
        for key in model.nodes:
            if key.startswith("SM_"):
                batch=model.batches(key)
                counts.append((sum(model.data["accessors"][p["indices"]]["count"]//3 for p in batch),len(batch)))
                second+=["TEXCOORD_1" in p["attributes"] for p in batch]
        print(row["asset"],"geometry",counts,"Piece",sum(second),"/",len(second))
        if row["asset"] in ("Pfaffenmuehle","Engineer","BlockWinch","PipeBench"):
            assert all(second),row["asset"]
        refs,names,anchors=resolve(row,base,owners)
        for anchor in anchors:
            assert any(n["name"]==anchor for n in model.data["nodes"]),anchor
        if row["kind"]!="prop":
            col=model.nodes["COL_"+row["asset"]]
            spec=json.loads(col["extras"]["plot"])
            locate(row,base,spec,names,item,{})
            print(row["asset"],"orientation",item["front"],"origin",item["origin"])
            # Давать пробе точную посадку того же сборщика, даже при смене макета.
            row.update(origin=item["origin"],front=item["front"])
            x,z,h=item["origin"]
            for area,floor,skin,_ in plots:
                if area.covers(Point((x,z))):
                    for layer in (floor,skin):
                        assert abs(layer.height((x,z))-h)<.01,(row["id"],h)
    # Крышка у южных ворот и полоса рва принадлежат соседним участкам.
    # Здесь проверяем общий край грунта, не торчащий за него конец лотка.
    seam={}
    outline=union_all([p for p,_,_,_ in plots])
    from shapely import Polygon
    for other in ("strassen/upper.json","strassen/wette.json","strassen/placement.json","gruen/city.json"):
        path=HERE.parent/other
        if not path.is_file():
            continue
        data=json.loads(path.read_text())
        for part in data.get("items",[data]):
            skin=part.get("cut",part.get("outline",[]))
            if skin:
                area=outline.intersection(Polygon(skin)).area
                assert area<1e-6,(part.get("id"),area)
                print("SEAM",part.get("id"),"overlap m2",area)
    drawing=[]
    for args in base.triangles(GROUND):
        v,n,faces=trim_ground(*args,outline,seam)
        tri=v[faces]
        centers=tri.mean(axis=1)[:,[0,2]]
        used=np.zeros(len(tri),bool)
        for p in ([103,-558],[-208,6],[-10,205],[47,-245]):
            used |= np.linalg.norm(centers-np.array(p),axis=1)<50
        drawing.append(tri[used])
    np.concatenate(drawing).astype("<f4").tofile(PREVIEW/"land.dat")
    peaks=[]
    for p,s,v,item in plots:
        pts=[(x,h) for x,h in seam.items() if p.boundary.distance(Point(x))<.0001]
        worst=max((abs(layer.height(x,.001)-h),x) for x,h in pts for layer in (s,v))
        print(item["asset"],"cut vertices",len(pts),"max error",worst)
        peaks.append(worst[0])
    assert max(peaks)<.01,peaks
    # Кадры пары с генератором сохраняют исходную камеру. Для листов у рва
    # дополнительно снимаем по фактической опоре ног, включая вырезы грунта.
    eyes={}
    for key,p in {"trestle":[-16.1,207.],"outlet":[49.8,-242.9],"yard":[-197.75,8.]}.items():
        floor=next((base_surface for shape,base_surface,_,_ in plots if shape.covers(Point(p))),ground)
        eyes[key]=float(floor.height(p)+1.65)
    print("EYES ground + 1.65 m",eyes)
    (PREVIEW/"city.json").write_text(json.dumps({"items":selected,"eyes":eyes}))


if __name__=="__main__":
    check()
