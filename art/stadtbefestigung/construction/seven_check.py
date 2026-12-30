"""Лист формы № 7. L60 остаётся на месте, сдвиг только в пробе."""
import sys,json
from pathlib import Path
import numpy as np
from shapely.geometry import LineString,Point,Polygon,MultiPoint
from shapely.affinity import translate
root=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(root/'art/stadtmodell'),str(root/'tools')]
from plan import read_plan
from stadtaufbau.geometry import Model

def check(out):
    assert not out.is_relative_to(root)
    plan=read_plan()
    line={e['id']:e for e in plan['L60']}
    tower=line['turm-7']
    assert (tower['height'],tower['shape'],tower['roof'])==(10,'open','platform')
    site=Polygon(tower['subs'][0][0])
    wall=LineString(line['stadtmauer']['subs'][0][0])
    foot=wall.interpolate(wall.project(site.centroid))
    normal=(np.array(foot.coords[0])-site.centroid.coords[0])/2.45
    assert abs(np.linalg.norm(normal)-1)<1e-5
    shifted=translate(site,*(normal*1.6))
    city=Model(root/'game/assets/stadt.glb')
    floor=city.floor('SM_Boden_Stadt')
    planhouses=[Polygon(e['subs'][0][0]) for e in plan['L50']]
    meshes=[]
    for name in city.nodes:
        if not name.startswith('SM_Haus_'):continue
        pos,rot=city.pose(name)
        if foot.distance(Point(pos[:2]))<45:
            meshes.append(MultiPoint(city.points(name)[:,[0,2]]@rot.T+pos[:2]).convex_hull)
    for t in (site,shifted):
        gaps=[min(t.distance(p) for p in group) for group in (planhouses,meshes)]
        print('Центр',t.centroid,'L50, GLB',gaps)
    assert min(gaps)>3.5
    start=json.loads((root/'art/stadtbefestigung/schotten.json').read_text())[-1]['path'][-1]
    path=[start,[-224,-55.5],[-214,-87.5],list(foot.coords[0])]
    assert all(wall.distance(Point(p))<.001 for p in path)
    print('До оси',LineString(path).length,'до южной щеки',LineString(path).length-2)
    def lift(p):return [*p,floor.height(p)]
    direction=np.array([normal[1],-normal[0]])
    path[-1]=list(foot.coords[0]+2*direction)
    far=[list(foot.coords[0]-2*direction),[-206,-109.5],[-196,-133.5]]
    views=[]
    lanes=json.loads((root/'art/stadtmodell/lanes.json').read_text())['streets']
    for k in ('9','14'):
        lane=LineString(lanes[k])
        p=lane.interpolate(lane.project(shifted.centroid))
        views.append(lift(p.coords[0]))
        print('улица',k,'до центра',p.distance(shifted.centroid),p)
    (out/'seven.json').write_text(json.dumps(dict(center=[*shifted.centroid.coords[0],floor.height(foot.coords[0])],
        near=list(map(lift,path)),far=list(map(lift,far)),views=views)))

if __name__=='__main__':check(Path(sys.argv[1]).resolve())
