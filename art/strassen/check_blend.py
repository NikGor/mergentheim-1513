"""Проверка заново открытого .blend и выборка высот для независимых замеров."""
import sys
from pathlib import Path
from collections import Counter
import json
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from layout import ROOT, HERE, PALETTE, ZW, ZE
from parts import LIFTS

CACHE=Path.home()/'.cache/hohenlohe1380/work/strassen'
CACHE.mkdir(exist_ok=True,parents=True)
DOWN=Vector((0,0,-1))


def top_mesh(objects):
    """Только верхние грани. Вычисляем по сохранённой геометрии."""
    vertices=[]
    tri=[]
    roles=[]
    errors=Counter()
    for obj in objects:
        if 'cells' not in obj:
            continue
        me=obj.data
        assert not me.materials
        bm=bmesh.new()
        bm.from_mesh(me)
        errors['nonmanifold']+=sum(not e.is_manifold for e in bm.edges)
        errors['normals']+=sum(not e.is_contiguous for e in bm.edges)
        errors['bad_area']+=sum(f.calc_area()<1e-10 for f in bm.faces)
        errors['volume']+=bm.calc_volume(signed=True)<=0
        bm.free()
        assert len(me.vertices)==obj['cells']*8
        offset=len(vertices)
        vertices.extend((obj.matrix_world@v.co) for v in me.vertices)
        me.calc_loop_triangles()
        for face in me.loop_triangles:
            if face.normal.z>.0001:
                tri.append(tuple(offset+k for k in face.vertices))
                roles.append(obj['role'])
    print('mesh',len(vertices)//8,'cells',len(tri),'top triangles',dict(errors))
    assert not sum(errors.values())
    return BVHTree.FromPolygons(vertices,tri,all_triangles=True),roles


def support(objects,bvh,roles):
    """9 нижних точек на ячейку. У настила проверяются зоны опор и свободный пролёт."""
    counts=Counter()
    max_gap=0.
    failures=[]
    gaps={}
    for obj in objects:
        if 'cells' not in obj or obj['role']=='Soil':
            continue
        coords=[obj.matrix_world@v.co for v in obj.data.vertices]
        for k in range(0,len(coords),8):
            a,b,c,d=coords[k:k+4]
            plank=obj['role']=='Board'
            for i in (.07,.5,.93):
                for j in (.07,.5,.93):
                    p=a+(b-a)*i+(c-b)*j if i>=j else a+(c-d)*i+(d-a)*j
                    hit,_,idx,_=bvh.ray_cast(p-DOWN*.026,DOWN,2.)
                    # Доска может быть повёрнута на любую сторону плана.
                    u=i if (a-b).length>(a-d).length else j
                    hollow=plank and (obj['stage']=='DeckFree' or (obj['stage']=='Board' and u==.5))
                    if obj['stage']=='PondFree':
                        hollow=True
                    gap=(p.z-hit.z if hit else 2.)-((.108 if obj['stage']=='PondFree' else .26) if hollow else 0)
                    if obj['stage']=='DeckFree' and gap>0:
                        gap=0  # Дополнительный просвет со стороны входного моста.
                    max_gap=max(max_gap,abs(gap))
                    counts['probes']+=1
                    if plank:
                        counts['clear' if hollow else 'seat']+=1
                    if abs(gap)>.0001 or (plank and roles[idx]!=('Bed' if hollow else 'Cheek')):
                        counts['errors']+=1
                        counts[obj.name.split('_')[2]+'.'+obj['role']+('.intersect' if gap<0 else '.void')]+=1
                        key=obj.name.split('_')[2]+'.'+obj['role']+('.hollow' if hollow else '')
                        if key not in gaps or abs(gap)>abs(gaps[key][0]):
                            gaps[key]=(gap,tuple(round(q,4) for q in p))
                        if len(failures)<1:
                            failures.append((obj.name,tuple(p),gap))
    print('supports',dict(counts),'max residual mm',round(max_gap*1000,4))
    if failures:
        print("worst",gaps)
        raise AssertionError(f"Опоры и пролёты: {len(failures)} или более расхождений")


def surface(tree,x,z):
    return tree.ray_cast((x,-z,9.),DOWN)


def sample_grid(tree,roles,ground,step):
    codes=('',*PALETTE)
    index=[codes.index(r) for r in roles]
    xs=np.arange(-95+step/2,14.,step)
    zs=np.arange(51+step/2,80.,step)
    h=np.full((len(zs),len(xs)),np.nan,np.float32)
    g=np.full_like(h,np.nan)
    role=np.zeros_like(h,dtype='uint8')
    for j,z in enumerate(zs):
        for i,x in enumerate(xs):
            point,_,k,_=surface(tree,x,z)
            if point:
                h[j,i]=point.z
                role[j,i]=index[k]
                g[j,i]=surface(ground,x,z)[0].z
    print('grid',step,h.shape,'hits',np.count_nonzero(role),flush=True)
    np.savez_compressed(CACHE/f'grid_{round(step*1000)}.npz',xs=xs,zs=zs,h=h,g=g,role=role,codes=codes)


def city():
    # Только чтение объектов макета. Никаких изменений или сохранения.
    path=ROOT/'art/stadtmodell/Stadtmodell.blend'
    with bpy.data.libraries.load(str(path), link=False) as (src,dst):
        dst.objects=[n for n in src.objects if n=='SM_Boden_Stadt' or n.startswith('SM_Haus_') or 'berlich' in n.lower()]
    houses=[]
    for obj in dst.objects:
        if obj.name=='SM_Boden_Stadt':
            mesh=obj.data
            assert obj.matrix_basis.is_identity
            verts=np.empty(len(mesh.vertices)*3,np.float32)
            mesh.vertices.foreach_get('co',verts)
            verts=verts.reshape(-1,3)
            assert all(p.loop_total==3 for p in mesh.polygons)
            ids=np.empty(len(mesh.loops),dtype=np.int32)
            mesh.loops.foreach_get('vertex_index',ids)
            idx=ids.reshape(-1,3)
            inside=((verts[:,0]>=-110)&(verts[:,0]<=32)&(verts[:,1]>=-100)&(verts[:,1]<=-31))
            idx=idx[inside[idx].any(axis=1)]
            unique,inverse=np.unique(idx.ravel(),return_inverse=True)
            ground=BVHTree.FromPolygons(verts[unique].tolist(),inverse.reshape(-1,3).tolist(),all_triangles=True)
            print('SM_Boden_Stadt',len(idx),'nearby triangles')
        elif -110<obj.location.x<32 and -100<obj.location.y<-31:
            xy=[obj.matrix_basis@v.co for v in obj.data.vertices[:4]]
            houses.append(dict(name=obj.name,base=obj.location.z,outline=[[v.x,-v.y] for v in xy]))
    (CACHE/'houses.json').write_text(json.dumps(houses))
    print('nearby boxes',len(houses),[a['name'] for a in houses if 'berlich' in a['name'].lower()])
    return ground


def measure_boundary(tree,ground):
    # Контур CCW в координатах плана. 0,1 мм внутрь, чтобы попасть в верхнюю грань.
    cuts=json.loads((HERE/'placement.json').read_text())['cut']
    values=[]
    holes=[]
    for a,b in zip(cuts,cuts[1:]):
        p,q=np.array(a),np.array(b)
        x,z=q-p
        length=np.linalg.norm(q-p)
        n=int(np.ceil(length/.025))
        offset=np.array([-z,x])*.0001/length
        for i in range(n):
            x,z=p+(q-p)*((i+.5)/n)+offset
            hit,_,k,_=surface(tree,x,z)
            city=surface(ground,x,z)[0]
            if not hit or not city:
                holes.append((x,z))
            else:
                values.append((x,z,hit.z-city.z,length/n))
    val=np.array(values)
    print('rim probes',len(values),'miss',len(holes),'length',round(val[:,3].sum(),5),
          'm, outside 1cm',round(val[np.abs(val[:,2])>.01,3].sum(),5),'m')
    for mask in [np.ones(len(val),bool), (val[:,1]>51.01)&(val[:,1]<79.99)]:
        v=val[mask]
        print('min,max edge',v[v[:,2].argmin()].round(6),v[v[:,2].argmax()].round(6))
    np.savetxt(CACHE/'edge.csv',val,fmt='%.7f',delimiter=',')


def measure_boards():
    # Перепад опор на стыках и измерение шва глобальными координатами.
    for sname in ['01_Street','03_Water']:
        boards=[o for o in bpy.data.scenes[sname].objects if o.get('role')=='Board']
        dims=[]
        for o in boards:
            v=[o.matrix_world@q.co for q in o.data.vertices[:4]]
            dims.append(sorted((v[0]-p).xy.length for p in (v[1],v[3])))
        print(sname,'board count',len(boards),'min/max',np.min(dims,0),np.max(dims,0))
    ys=[]
    for o in bpy.data.scenes['01_Street'].objects:
        if o.get('role')!='Bed':
            continue
        for p in o.data.vertices:
            v=o.matrix_world@p.co
            if abs(v.x+16)<.50 and abs(v.y+69.65)<.001:
                ys.append(-v.y)
    print('seam at z 69.65',sorted(set(ys)),'spread microns',(max(ys)-min(ys))*1e6)


def main():
    assert Path(bpy.data.filepath).resolve()==(HERE/'strassen.blend').resolve()
    street=bpy.data.scenes['01_Street'].objects
    assembly=bpy.data.scenes['02_Assembly'].objects
    linked=0
    for obj in assembly:
        if obj.type=='MESH':
            src=street[obj['source']]
            assert src.data==obj.data
            assert (obj.location-src.location-Vector((0,0,LIFTS[obj['stage']]))).length<1e-6
            linked+=1
    print('assembly',linked,'linked meshes')
    assert linked==len(bpy.data.collections['Junction'].objects)
    for name in ('03_Water','05_Sills','01_Street'):
        scene=bpy.data.scenes[name]
        bpy.context.window.scene=scene
        bpy.context.view_layer.update()
        tree,roles=top_mesh(scene.objects)
        support(scene.objects,tree,roles)
    for axis in (ZW,ZE):
        bed=BVHTree.FromPolygons(*bed_faces(street),all_triangles=True)
        z=np.arange(79.99,51,-.02)
        heights=[surface(bed,axis,u)[0] for u in z]
        seams=[float(z[i]) for i,p in enumerate(heights) if p is None]
        print('bed seams',axis,len(seams),seams[:5])
        cuts=np.array([(p if p is not None else surface(bed,axis,z[i]+.00003)[0]).z for i,p in enumerate(heights)])
        print('stream',axis,'min/max fall per mille',np.round([min(-np.diff(cuts)),max(-np.diff(cuts))],9)*50000)
    game=bpy.data.scenes['04_Game']
    bpy.context.window.scene=game
    bpy.context.view_layer.update()
    body=game.objects['COL_strassen']
    codes=['',*PALETTE]
    roles=[codes[v.value] for v in body.data.attributes['Part'].data]
    tree=BVHTree.FromPolygons([v.co for v in body.data.vertices],
                              [tuple(p.vertices) for p in body.data.polygons],all_triangles=True)
    visible=[]
    for obj in game.objects:
        if obj.name.startswith('SM_'):
            assert obj.data.color_attributes.active_color.name=='Wear' and obj.data.uv_layers.active
            visible.append(obj)
    assert len(visible)==2 and not body.data.materials
    print('game',len(roles),'physical triangles',sum(len(o.data.polygons) for o in visible),'visible')
    ground=city()
    measure_boundary(tree,ground)
    measure_boards()
    if '--fast' in sys.argv:
        return
    for step in (.05,.025):
        sample_grid(tree,roles,ground,step)


def bed_faces(street):
    v,tri=[],[]
    for obj in street:
        if obj.get('role')!='Bed':
            continue
        off=len(v)
        v.extend((obj.matrix_world@p.co) for p in obj.data.vertices)
        tri.extend([off+j for j in t.vertices] for t in obj.data.loop_triangles if t.normal.z>.5)
    return v,tri


if __name__=='__main__':
    main()
