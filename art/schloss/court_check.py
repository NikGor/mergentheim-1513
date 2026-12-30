"""Проверка выпущенной земли. Сечения по колеям и список проходов для court_step.gd."""
from pathlib import Path
import json
import sys
import numpy as np
import shapely as sh
import layout as site
from stadtaufbau.geometry import Model
from court_tracks import routes,sample
from schafscheune import approaches


def run(game):
    folder=game/"assets/city"
    model=Model(folder/"burggraben.glb")
    floor=model.floor("COL_SchlossCourt")
    street=Model(folder/"burgstrasse.glb").floor("COL_Burgstrasse")
    lane=sh.Polygon(json.loads((site.ROOT/"art/strassen/burg/city.json").read_text())[0]["cut"])
    plot=sh.Polygon(json.loads((site.HERE/"city.json").read_text())["items"][0]["outline"])
    edge=lane.boundary&plot.boundary
    assert edge.length>1.
    error=max(abs(floor.height(p)-street.height(p)) for p in sh.get_coordinates(edge.segmentize(.1)))
    print("Burgstraße",round(edge.length,3),"м, расхождение, мм",error*1000)
    assert error<.001
    # Земля до порога. Обмер от бровок, поперечный уклон двора вычитается.
    paths=routes(site)
    for name,line in paths.items():
        p,n=sample(line,.44)
        depths=[]
        for side in (-1,1):
            t=p+side*n*.74
            depth=[(floor.height(x+.25*r)+floor.height(x-.25*r))*.5-floor.height(x)
                   for x,r in zip(t,n)]
            depths.append(np.median(depth))
        print(name,len(p),"сечений, глубина, мм",np.round(np.array(depths)*1000,1))
        assert min(depths)>.009
    # UV идут от одной пары осей на всех полосах и в траве. Соседние
    # треугольники имеют общую нормаль на вершинах, включая сторону колеи.
    pts=[]
    normals=[]
    for part in model.batches("SM_SchlossCourt_LOD0"):
        material=model.data["materials"][part["material"]]["name"]
        if material not in ("MAT_Earth","MAT_Grass"):
            continue
        p,n,uv=[model.array(part["attributes"][k]) for k in ("POSITION","NORMAL","TEXCOORD_0")]
        valid=(p[:,0]>183.)&(p[:,2]<-81.)&(p[:,1]>-2.5)&(p[:,0]<305.)
        south=(p[:,0]>205.)&(p[:,0]<242.)&(p[:,2]>19.)&(p[:,2]<56.)&(p[:,1]>.6)
        assert south.sum()>100 and np.max(np.abs(uv[south]-np.column_stack(
            [p[south,0],1.+p[south,2]])))<.001,material
        print(material,"вдоль южной тропы",south.sum())
        valid|=south
        mapped=np.abs(uv[valid]-np.column_stack([p[valid,0],1.+p[valid,2]])).max(1)<.001
        print(material,"метрическая развёртка",mapped.sum(),len(mapped))
        assert np.mean(mapped)>.90,material
        pts.extend(p[valid][mapped])
        normals.extend(n[valid][mapped])
    _,ids,count=np.unique(pts,axis=0,return_inverse=True,return_counts=True)
    lo=np.full((len(count),3),1.)
    hi=-lo.copy()
    np.minimum.at(lo,ids,normals)
    np.maximum.at(hi,ids,normals)
    print("Разброс нормалей у",sum(count>1),"общих точек",(hi-lo).max())
    assert sum(count>1)>3000 and (hi-lo).max()<.003

    town,field,_,grain_a,grain_b=approaches(site)
    from shapely.ops import substring
    paths["gate"]=substring(town,160,313.)
    paths["grain_a"]=grain_a
    paths["grain_b"]=substring(grain_b,40,grain_b.length)
    # От края улицы до оси моста. Дальше путь продолжает gate.
    paths["seam"]=sh.LineString([(148.9,-57.),(149.6,-62.),(150.8,-67.),(154.261428,-71.392345)])
    legs={key:sh.get_coordinates(line.simplify(.025)).tolist() for key,line in paths.items()}
    (game/"court-paths.json").write_text(json.dumps(legs))


if __name__=="__main__":
    run(Path(sys.argv[1]))
