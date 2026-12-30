"""Сверить берег и въезд с фактическим COL улиц, без второй чаши у сада."""
import json
from pathlib import Path
import sys
import numpy as np
import shapely as geo

from plant import ROOT,Model
from wette import HERE,RIM,WETTE_H,WETTE_FLOOR,WETTE_IN,WETTE_OUT,verify
sys.path.insert(0,str(ROOT/"tools"))
from export_to_game import export


def inspect(stage):
    verify()
    row = json.loads((HERE.parent/"strassen/wette.json").read_text())
    path = stage/"pond.glb"
    spec = dict(asset=row["asset"],kind="terrain",anchors=[],scene=row["scene"],freeze=True,city=True)
    export(ROOT/row["blend"],path,spec)
    check_meshes(stage,row["asset"])


def check_meshes(stage,asset):
    """После экспорта можно повторить проверку стыка без повторного запуска Blender."""
    ground = Model(stage/"pond.glb").floor("COL_"+asset)
    shore = [ground.height(a*t+b*(1-t),.0001)
             for a,b in zip(RIM,np.roll(RIM,1,axis=0)) for t in np.linspace(0,1,21)]
    mismatch = max(abs(h-WETTE_H) for h in shore)
    floor = ground.height([-21.,148.])
    assert abs(floor-WETTE_FLOOR)<.01 and mismatch<.01
    access = [ground.height([x,148.20]) for x in np.linspace(-27.,-22.,101)]
    print("Rim error mm",round(mismatch*1000,3),"clay",round(floor,4),
          "west approach",np.round(access[::20],4))
    items = json.loads((HERE/"city.json").read_text())["items"]
    poses = {r["asset"]:r["points"] for r in items if r["asset"].startswith("Wette")}
    assert abs(poses["WettePool"][0][2]+.035-WETTE_H)<1.e-6
    green = Model(stage/"green.glb")
    offset = np.array(poses["WetteEdge"][0][:2])
    pieces = np.concatenate([v[f][:,:,[0,2]]+offset for v,_,f in green.triangles("SM_WetteEdge_Plant_LOD0")])
    # Полная оболочка, включая выступающие углы травяных карточек.
    extent = geo.convex_hull(geo.multipoints(pieces))
    margins = [float(geo.distance(extent,geo.LineString(np.array(line)[:,:2])).min()-.185)
               for line in (WETTE_IN,WETTE_OUT)]
    passage = 154.65-pieces[:,:,1].max()
    print("Gap from ducts and bath path in metres",np.round([*margins,passage],4))
    # Последнее согласование с баней. Проверить и траву на досках, и берег въезда.
    road = geo.LineString([(-26.47,140.),(-29.47,160.)])
    west = float(geo.distance(extent,road).min())
    basin = geo.Polygon(RIM).distance(road)
    path_gap = passage-.94/2
    gable = 156.12-pieces[:,:,1].max()
    print("Gap from footpath edge, bath and west axis (wood / rim)",
          np.round([path_gap,gable,west,basin],4))
    assert min(margins)>.3 and path_gap>.5 and gable>2.4 and min(west,basin)>2.6
    (stage/"pond.json").write_text(json.dumps(poses))


if __name__=="__main__":
    inspect(Path(sys.argv[1]))
