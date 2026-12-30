"""Проверка подходов на сетках Wette и городской земли. Blender, без записи в исходные сцены."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from layout import ROOT,BATHS


def read(rel,prefixes):
    with bpy.data.libraries.load(str(ROOT/'art'/rel),link=False) as (source,dest):
        dest.objects=[name for name in source.objects if name.startswith(prefixes)]
    rows={}
    for ob in dest.objects:
        vertices=np.array([ob.matrix_world @ q.co for q in ob.data.vertices])
        rows[ob.name]=(vertices,[list(f.vertices) for f in ob.data.polygons])
    assert rows,rel
    return rows


def surface(pair):
    tree=BVHTree.FromPolygons(*pair)
    def h(x,z):
        pt=tree.ray_cast(Vector((x,-z,100)),Vector((0,0,-1)),200)[0]
        return pt.z if pt else None
    return h


def main():
    old=read('stadtmodell/Stadtmodell.blend',('SM_Boden_Stadt','SM_obere-badstube','SM_untere-badstube'))
    terrain=surface(old['SM_Boden_Stadt'])
    pool=read('strassen/strassen.blend',('COL_wette',))
    edge=read('gruen/Gruen.blend',('SM_WetteEdge','SM_WettePool'))
    pond=surface(pool['COL_wette'])
    gruen=json.loads((ROOT/'art/gruen/city.json').read_text())['items']
    pos={r['asset']:r['points'][0] for r in gruen if r['asset'].startswith('Wette')}
    points=[]
    for key,(verts,_) in edge.items():
        anchor=pos[key.split('_')[1]]
        xyz=verts[:,[0,1,2]]*[1,-1,1]+anchor[:3]
        if key.startswith('SM_WettePool'):
            assert abs(np.median(xyz[:,2])-.875)<.002
        points.extend(xyz[:,1])
    gap=154.65-.47-max(points)
    assert gap>0, gap
    print('WETTE outermost vertex Z %.3f, free before path %.3f'%(max(points),gap))
    heights=[]
    for z in [154.18,154.65,155.12]:
        stations=[]
        for x in np.linspace(-29,-14.5,146):
            value=pond(x,z)
            stations.append(value if value is not None else terrain(x,z))
        heights+=stations
        assert np.max(np.abs(np.diff(stations))) < .12
    print('WETTE cross-alley',len(heights),'heights',round(min(heights),4),round(max(heights),4))
    result=[]
    for b in BATHS:
        ref='SM_'+b.plan
        assert ref in old,ref
        if b.upper:
            # Статус принятой игровой сцены хранится один раз, в строке сборщика.
            entry = next(q for q in json.loads((HERE / "city.json").read_text()) if q["id"] == b.plan)
            assert entry["asset"] == b.key and entry["replaces"] == [ref]
            assert entry["anchors"] == ["ANCHOR_" + b.place.replace(".", "__")]
            assert np.allclose(entry["origin"], b.origin)
        else:
            entry=dict(id=b.plan,asset=b.key,kind='complex',status='trial',source=f'art/badstuben/{b.key}.blend',
                       scene='00_Game',plot=b.world(0,b.depth*.5),origin=b.origin,street=b.world(0,-1.7),replaces=[ref],
                       anchors=['ANCHOR_'+b.place.replace('.','__')])
        result.append(entry)
        for label,(x,w,h,top) in zip(['Front','Furnace'],[b.main,b.service]):
            pts=[b.world(x+j,-.03) for j in np.linspace(-w/2,w/2,11)]
            levels=[terrain(*p) for p in pts]
            deltas=b.origin[2]+h-np.array(levels)
            print(b.key,label,'to unsurfaced ground mm',np.round([deltas.min()*1000,deltas.max()*1000],1))
            assert min(deltas)>0 and max(deltas)<.18
    dst=Path(sys.argv[sys.argv.index('--')+1])
    (dst/'city.json').write_text(json.dumps({'items':result},indent=2)+'\n')


if __name__=='__main__':
    main()
