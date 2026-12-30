"""Сверка упрощённых GLB с актуальным макетом. Не устанавливает ассеты в игру."""
import json
from pathlib import Path
import sys
import numpy as np
import shapely as geo
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(ROOT/"tools"),str(ROOT/"art/stadtmodell")]
from stadtaufbau.assemble import Model,add_ground,locate,resolve,section,wall_axes,GROUND


def inspect_uv(model,asset):
    """Проверка фактических GLB. Полноценная развёртка, тон и лицевая сторона накладок."""
    cells=set()
    count=0
    for name in model.nodes:
        if not name.startswith("SM_"):
            continue
        for primitive in model.batches(name):
            attrs=primitive["attributes"]
            material=model.data["materials"][primitive["material"]]["name"]
            normal=model.array(attrs["NORMAL"])
            faces=model.array(primitive["indices"]).reshape(-1,3)
            uv=model.array(attrs["TEXCOORD_0"])[faces]
            pos=model.array(attrs["POSITION"])[faces]
            delta=pos[:,1:]-pos[:,:1]
            area=np.linalg.norm(np.cross(delta[:,0],delta[:,1]),axis=1)
            assert np.min(area)>1.e-9,(name,material,"вырожденная грань")
            assert np.abs(np.linalg.det(uv[:,1:]-uv[:,:1])).min()>1.e-10,(name,material,"вырожденная UV")
            uv2=model.array(attrs["TEXCOORD_1"])
            assert np.max(np.ptp(uv2[faces,0],axis=1))<1.e-6,(name,material,"тон")
            assert np.isfinite(model.array(attrs["TANGENT"])).all(),name
            if material=="MAT_Sign":
                # V уже перевёрнута экспортом. Ячейки с 8 по 15 снизу в Blender.
                a=4*model.array(attrs["TEXCOORD_0"])
                index=a.astype(int)
                assert np.all((a-index>=.03125)&(a-index<=.96875))
                ids=index[:,0]+4*index[:,1]
                assert np.all(np.ptp(ids[faces],axis=1)==0)
                cells.update(ids.tolist())
                assert np.all(normal[ids<=13,2]>.5), "оборот накладки на стене"
                assert np.all(normal[ids>13,1]>.99), "оборот накладки на земле"
                count+=len(faces)//2
    if asset=="Schloss":
        assert cells=={8,9,10,11,13,14,15} and count==23
        print("Накладки",count,"ячейки",sorted(cells))


directory=Path(sys.argv[1])
base=Model(ROOT/"game/assets/stadt.glb")
ground=base.floor(GROUND)
lines=wall_axes()
masks={name:[] for name in [*lines,"Approaches"]}
plots=[]
owners={}
items=json.loads((HERE/"city.json").read_text())["items"]
for row in sorted(items,key=lambda q:q["kind"]!="terrain"):
    refs,names,anchors=resolve(row,base,owners)
    name=row["asset"]
    obj=Model(directory/(name+".glb"))
    inspect_uv(obj,name)
    info=json.loads(obj.nodes["COL_"+name]["extras"]["plot"])
    item=dict(kind=row["kind"],asset=name)
    if row["kind"]=="terrain":
        add_ground(row,obj,ground,item,plots)
        print("Кромка земли, мм",1000*item["edge_error"])
    else:
        locate(row,base,info,names,item,masks)
        if row["kind"]=="wall":
            section(item,obj,ground,lines)
        if row["kind"] in ("tower","gate","complex"):
            x,z,h=item["origin"]
            for area,surface,visible,_ in plots:
                if area.covers(geo.Point(x,z)):
                    err=max(abs(h-g.height([x,z])) for g in (surface,visible))
                    print(name, "стык, мм",round(err*1000,3))
                    assert err<=.01
    print(name,"OK")
print("Сверены строки",len(items),"замены",len(owners))
