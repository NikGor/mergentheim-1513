"""Временные GLB для пробы. Стандартная проверка города выполняется заново для каждого типа."""
import sys
import json
import runpy
import struct
from pathlib import Path
import bpy

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/'tools'),str(ROOT/'art/strassen')]
from game_mesh import Batch, COLORS, STONE
from export_to_game import check_glb
from game_props import MODELS
from layout import market, MARKET_KIND, ROWS, CROSSINGS, channel, datum


def floor_sample(path):
    """Только контрольная поверхность по разрезам дорог. Временная подложка за её краем."""
    COLORS.update(MAT_Cobble='958777',MAT_Earth='806145')
    ground=Batch(0)
    def surface(vertices,key,grain=0):
        ground.add((vertices,[(0,1,2,3)]),key,grain,wet=.40 if key==STONE else .08)
    for a,b in zip(ROWS,ROWS[1:]):
        if b-a<1e-5:
            continue
        pa,pb=market(a),market(b)
        for i,k in enumerate(MARKET_KIND):
            if k=='Channel':
                continue
            surface([(p[j][0],-z,p[j][1]) for p,j,z in ((pa,i,a),(pb,i,b),(pb,i+1,b),(pa,i+1,a))],
                    'MAT_Earth' if k=='Earth' else 'MAT_Cobble')
        mid=(a+b)/2
        for axis in CROSSINGS:
            for k,x,y,lo,hi in channel(mid,axis):
                if k not in ('Cheek','Bed'):
                    continue
                def point(u,z,h):
                    return u,-z,h+datum(z)-datum(mid)
                surface([point(x,a,hi),point(x,b,hi),point(y,b,hi),point(y,a,hi)],STONE)
                if k=='Bed':
                    x,y=axis-.30,axis+.30
                    h=hi+.196
                    surface([point(x,a,h),point(x,b,h),point(y,b,h),point(y,a,h)],'MAT_Water',1)
                else:
                    l,r=(a,b) if x>axis else (b,a)
                    u=x if x>axis else y
                    surface([point(u,l,lo),point(u,r,lo),point(u,r,hi),point(u,l,hi)],STONE,1)
                    if hi<datum(mid):
                        for z in (a,b):
                            if any(abs(z-v)<1e-6 for pair in CROSSINGS[axis] for v in pair):
                                face=[point(x,z,hi),point(y,z,hi),point(y,z,datum(mid)+.012),point(x,z,datum(mid)+.012)]
                                surface(face if z==a else face[::-1],STONE)
        # За пределами фрагмента закрываем разрыв с дальними домами макета.
        for idx,u in ((0,-150),(-1,150)):
            face=[(pa[idx][0],-a,pa[idx][1]),(pb[idx][0],-b,pb[idx][1]),(u,-b,.1),(u,-a,.1)]
            surface(face if u>0 else face[::-1],'MAT_Earth')
    for a,b in ((-120,ROWS[0]),(ROWS[-1],210)):
        surface([(-150,-a,.1),(-150,-b,.1),(150,-b,.1),(150,-a,.1)],'MAT_Earth')
    ob=bpy.data.objects.new('SM_Market_LOD0',ground.create('Market',oriented=True))
    bpy.context.scene.collection.objects.link(ob)
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
        export_materials='VIEWPORT',export_vertex_color='ACTIVE',export_tangents=True,
        export_animations=False,export_cameras=False,export_lights=False)
    check_glb(path,terrain=True)


def inspect(folder):
    scene=bpy.data.scenes['00_Props']
    bpy.context.window.scene=scene
    checks={}
    assert len({name for name,*_ in MODELS})==len(MODELS)
    for name,_,_,caps,_ in MODELS:
        base=scene.objects['BASE_Game_'+name]
        assert list(base['budget'])==list(caps)
        checks[name]=[]
        for level in range(3):
            obj=scene.objects[f'SM_{name}_LOD{level}']
            assert obj.parent==base and obj.matrix_local.is_identity
            assert obj.data.uv_layers.active.name=='UVMap'
            assert obj.data.uv_layers[1].name=='Piece'
            tri=len(obj.data.loop_triangles)
            slots=len(obj.data.materials)
            assert 0<tri<=caps[level],(name,level,tri)
            if name in ('Wagon','Leiter'):
                assert slots<=4
            checks[name].append([tri,slots])
        col=scene.objects['COL_'+name]
        assert col.parent==base and col.matrix_local.is_identity
        checks[name].append(len(col.data.loop_triangles))
        dest=folder/(name+'.glb')
        spec=dict(asset=name,kind='prop',city=True,anchors=[],freeze=True)
        sys.argv=['asset.py',str(dest),json.dumps(spec)]
        runpy.run_path(str(ROOT/'tools/spielreife/asset.py'),run_name='__main__')
        check_glb(dest)
        with dest.open('rb') as stream:
            n=struct.unpack_from('<I',stream.read(20),12)[0]
            gltf=json.loads(stream.read(n))
        for node in gltf['nodes']:
            if node['name'].startswith('SM_'):
                for part in gltf['meshes'][node['mesh']]['primitives']:
                    assert 'TEXCOORD_1' in part['attributes'],node['name']
        print('CHECKED',name,checks[name],flush=True)
    (folder.parent/'counts.json').write_text(json.dumps(checks))
    floor_sample(folder/'market.glb')
    print('PASS props',len(checks))


if __name__=='__main__':
    inspect(Path(sys.argv[-1]).resolve())
