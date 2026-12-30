"""Сечение проёмов в готовых GLB и привязка настила в системе двора."""
import sys
import json
from pathlib import Path
import numpy as np
from bastei import S,START,U,N,WALK,F,BASE,R,SLITS,TAU
from wehrsteg import FLIGHTS,GATE
from layout import BASE as TOWN, GROUND, HERE
from stadtaufbau.geometry import Model,axes
from stadtaufbau.assemble import resolve,locate,check_threshold,outline
from export_to_game import check_glb


def hit(tris,origin,direction,length):
    # Двусторонний луч. Проверяем также изнанку откосов, скрытую отсечением.
    d=np.array(direction)
    a,b,c=tris.transpose(1,0,2)
    u,v=b-a,c-a
    normal=np.cross(d,v)
    det=np.sum(u*normal,axis=1)
    keep=np.abs(det)>1.e-9
    t=origin-a[keep]
    h=np.cross(t,u[keep])
    i=(normal[keep]*t).sum(1)/det[keep]
    j=(d*h).sum(1)/det[keep]
    k=(h*v[keep]).sum(1)/det[keep]
    return np.any((i>=-1.e-6)&(j>=-1.e-6)&(i+j<=1.000001)&(k>0)&(k<length))


def geometry(model,name):
    return np.concatenate([v[f] for v,_,f in model.triangles(name)])


def landing(gate,walk):
    # Обе сетки в локальной системе Burggassentor. Откос виден и за крайними
    # досками двери. Ближний настил уходит в камень на сантиметр.
    direction=np.subtract(GATE["street"],GATE["origin"][:2])
    basis=axes(direction)
    def points(model,mesh,mat):
        part=next(p for p in model.batches(mesh) if model.data["materials"][p["material"]]["name"]==mat)
        return model.array(part["attributes"]["POSITION"])
    ashlar=points(gate,"SM_Burggassentor_LOD0","MAT_Ashlar")
    x,h,z=ashlar.T
    frame=ashlar[(abs(x+3.4)<.001)&(z<-.28)&(z>-1.83)&(h>4.5)&(h<7.)]
    assert np.allclose([frame.min(0),frame.max(0)],[[-3.4,4.72,-1.68],[-3.4,6.83,-.41]],atol=.001)
    boards=points(walk,"SM_SchlossWehrsteg_LOD0","MAT_Oak_Old")
    x,z=((boards[:,[0,2]]@axes(-U).T+START-GATE["origin"][:2])@basis).T
    h=boards[:,1]+WALK-GATE["origin"][2]
    edge=(abs(x+3.39)<.001)&(z<0.)&(z>-2.37)&(h>4.71)&(h<4.82)
    assert z[edge].min()<-1.68 and z[edge].max()>-.41
    step=frame[:,1].min()-h[edge]
    assert abs(step).max()<.004
    print("Burggassentor, проём 1,27 × 2,11 м, перепад у двери, мм",round(float(step.max()*1000),2))


def scan(model,row):
    bastion=row["id"]=="schloss_bastei"
    name=row["asset"]
    assert row["replaces"]==[] and row["house_age"]["years"]["lime"]==1506
    frame=axes(row["front"])
    xy=np.array(row["origin"][:2])
    if bastion:
        assert np.linalg.norm(xy-frame[:,1]*R-(START+S*U))<.001
    else:
        assert np.linalg.norm(xy-START)<.001 and np.linalg.norm(frame[:,1]+U)<1.e-5
        assert np.isclose(row["origin"][2],WALK)
    for lod in range(3):
        mesh=f"SM_{name}_LOD{lod}"
        for p in model.batches(mesh):
            attr=p["attributes"]
            assert {"TEXCOORD_0","TEXCOORD_1","COLOR_0","TANGENT","NORMAL"}<=attr.keys()
            tri=model.array(p["indices"]).reshape(-1,3)
            uv=model.array(attr["TEXCOORD_0"])[tri]
            det=np.abs(np.linalg.det(uv[:,1:]-uv[:,:1]))
            assert np.min(det)>1.e-11,(mesh,model.data["materials"][p["material"]]["name"],sum(det<=1.e-11))
            assert np.isfinite(model.array(attr["TANGENT"])).all()
        xyz=geometry(model,mesh)
        if bastion:
            assert np.isclose(xyz[:,:,1].max()+BASE,20.04)
            def radial(angle,h):
                return hit(xyz,np.array([0.,h,-R]),[np.sin(angle),0,np.cos(angle)],6.1)
            blocked=[i for i in range(16) if radial(TAU*(i+.50)/16,15.92-BASE)]
            assert blocked==[14],(lod,blocked)
            if lod!=2:
                for s in SLITS:
                    assert not radial(s/R,9.12),s
                for y in (1.14,1.36,1.60):
                    assert not hit(xyz,np.array([-6.,F+1.6,-R-y]),[1,0,0],12.),y
        elif lod!=2:
            for a,b in FLIGHTS:
                spans=np.linspace(a,b,round((b-a)/3.17)+1)
                for l,r in zip(spans,spans[1:]):
                    x=(l+r)/2+.109*np.cos(l*1.78)
                    assert not hit(xyz,np.array([-1.26,1.415,-x]),[1,0,0],2.65),x
                    assert hit(xyz,np.array([-1.26,1.415,-x-.57]),[1,0,0],2.65)
    print(name,"проверены привязка, проёмы и UV трёх уровней")


if __name__=="__main__":
    from verify import northwest
    w=Path(sys.argv[1])
    rows=json.loads((w/"city.json").read_text())["items"]
    ground=[]
    if len(sys.argv)>2:
        # Порог башенки на крыле, начало осей у рва. Южная башня примыкает к улице.
        folder=Path(sys.argv[2])
        street=json.loads((HERE.parent/"strassen/weikersheim/city.json").read_text())
        for item in (next(r for r in street if r["id"]=="kapuziner"),
                     next(r for r in rows if r["id"]=="burggraben")):
            terrain=Model(folder/(item["id"]+".glb"))
            ground.append((outline(item.get("cut") or item["outline"]),terrain.floor("COL_"+item["asset"]),
                           terrain.floor("SM_"+item["asset"]+"_LOD0",True),item))
    ring={r["id"]:r for r in rows if r["id"] in ("schloss_nw","schloss_bastei","schloss_wehrsteg")}
    assert len(ring)==3
    for row in ring.values():
        path=w/(row["id"]+".glb")
        model=Model(path)
        check_glb(path,[],False)
        info=json.loads(model.nodes["COL_"+row["asset"]]["extras"]["plot"])
        _,names,_=resolve(row,TOWN,{})
        locate(row,TOWN,info,names,row,{})
        if ground and row["kind"]=="tower":
            check_threshold(row,row,GROUND,ground)
        if row["id"]=="schloss_nw":
            northwest(model,row)
        else:
            scan(model,row)
            if row["id"]=="schloss_wehrsteg" and (w/"gate_east.glb").exists():
                landing(Model(w/"gate_east.glb"),model)
