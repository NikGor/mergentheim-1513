"""Проверка сохранённой сцены и передача её фактических вершин в measure.py."""
import json
import sys
from pathlib import Path
import bpy
import bmesh
import numpy as np

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from members import stone,wood
from layout import SITES

args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0])
result={}
for sc in bpy.data.scenes:
    if sc.name.startswith('Game_'):
        continue
    bpy.context.window.scene=sc
    bpy.context.view_layer.update()
    expected={}
    if 'site' in sc:
        key={'01':'T','02':'H','08':'M','09':'O','10':'B'}[sc.name[:2]]
        assert np.allclose(sc['site'],SITES[key],rtol=0,atol=1e-5),sc.name
        expected={p.name:p for p in (stone() if key=='T' else wood(key))}
    bodies={}
    error=0.
    tris=0
    cam=sc.camera
    projection=cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(),
                                      x=sc.render.resolution_x,y=sc.render.resolution_y)
    frame=np.array(projection @ cam.matrix_world.inverted())
    edge=0.
    for ob in sc.objects:
        if ob.type!='MESH':
            continue
        me=ob.data
        bm=bmesh.new()
        bm.from_mesh(me)
        assert all(e.is_contiguous and e.is_manifold for e in bm.edges),ob.name
        assert bm.calc_volume(signed=True)>1e-8,ob.name
        assert all(f.calc_area()>1e-8 for f in bm.faces),ob.name
        bm.free()
        assert ob.name.startswith('SM_') and not me.materials and tuple(ob.scale)==(1,1,1),ob.name
        name=ob['part']
        verts=np.array([tuple(ob.matrix_world @ v.co) for v in me.vertices])
        image=verts @ frame[:2,:3].T+frame[:2,3]
        edge=max(edge,float(np.max(abs(image))))
        if 'original' in ob:
            source=bpy.data.objects[ob['original']]
            assert source.data == me
            offset=np.array(ob.location)-np.array(ob['delta'])-np.array(source.location)
            assert np.abs(offset).max()<1e-5,ob.name
        if 'site' in sc:
            src=expected.pop(name)
            assert src.role==ob['role'] and src.group==ob['unit']
            if name.startswith('Leaf'):
                pivot=np.array([verts[:,0].mean(),verts[:,1].min(),verts[:,2].min()])
                assert np.max(abs(pivot-np.array(ob.location)))<1e-5
            error=max(error,float(abs(verts-src.verts).max()))
        assert name not in bodies,name
        bodies[name]={'v':verts.round(7).tolist(),'f':[list(p.vertices) for p in me.polygons],
                      'tri':[list(t.vertices) for t in me.loop_triangles],'role':ob['role'],'group':ob['unit']}
        tris+=len(me.loop_triangles)
    assert not expected and error < 1e-5 and edge < .99,(list(expected)[:2],error,edge)
    print(f'{sc.name}: {len(bodies)} solids, {tris} tris, max vertex delta {error*1000:.5f} mm, frame {edge:.3f}')
    result[sc.name]=bodies
out.write_text(json.dumps(result,separators=(',',':')))
