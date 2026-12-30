"""Группировка частей до экспорта. Развёртка в метрах и линейные каналы Wear."""
import bpy
import random
from math import sin,cos
import bmesh
import numpy as np
from mathutils import Vector
from layout import BRIDGES, GATE, GATE_Z
from members import wood,Assembly
from delivery import ASSETS,collision

TINT={'Oak_Old':(.27,.16,.09),'Oak_Fresh':(.62,.42,.19),'Ashlar':(.60,.54,.42),
      'Rubble':(.36,.34,.29),'Tile':(.49,.16,.08),'Earth':(.32,.23,.16),
      'Board':(.37,.26,.21),'Cobble':(.44,.40,.32),'Iron':(.09,.08,.08)}
AXES=[Vector(p) for p in [(1,0,0),(0,1,0),(0,0,1)]]


def surface(p,k,lod):
    n=p.name
    if k in BRIDGES and p.role=='deck':
        return 'Oak_Fresh' if n[5:].isdigit() and int(n[5:]) in BRIDGES[k].repairs else 'Oak_Old'
    if p.role=='iron':
        return 'Iron' if lod<2 else 'Oak_Old'
    if p.role in ('frame','grillage','pile','rail'):
        return 'Oak_Old'
    if p.role=='tile':
        return 'Tile'
    if p.role=='board':
        return 'Board' if lod<2 else 'Oak_Old'
    if p.role in ('approach','road'):
        return 'Earth' if k in BRIDGES or k=='T' else 'Cobble'
    if p.role in ('gate','cheek','pier','parapet') and lod<2 and not n.endswith('Coping'):
        return 'Rubble'
    return 'Ashlar'


def trace(k,p,pos,key,seed):
    x,y,z=pos
    n=p.name
    if key=='Oak_Fresh':
        return (.06,0,.07,.07)
    dirt,damp,age=.08,.11,.44+.26*seed
    if k in BRIDGES:
        spec=BRIDGES[k]
        z-=y*spec.rise/spec.length
        if p.role=='deck':
            wheel=max(0,1-abs(abs(x)-.79)/.185)
            dirt=.18+.55*wheel+.25*max(0,1-min(y,spec.length-y)/2.5)
            damp=.16+.25*max(0,abs(x)-1.5)
            age-=.24*wheel
        elif z<0:
            damp=min(.94,.15-.22*z)
            dirt=min(.76,.11-.18*z)
        elif n.startswith(('Hand','Lap')):
            age=.20 if z>1 else .61
    elif k=='T':
        if p.role in ('base','pier','cutwater'):
            damp=max(.09,min(.97,(-z-3.)/2.5))
            dirt=damp*.58
        if p.role in ('approach','road'):
            track=x-.031*sin(y*.84)-.014*sin(y*1.83)
            rut=max(0,1-abs(abs(track)-.79)/.23)
            edge=max(0,min(1,(abs(x)-1.10)/.32))
            dirt=.12+(.57+.17*sin(y*1.14+x))*rut+.48*edge
            damp=.11+(.47+.11*cos(y*1.7+x))*edge+(.35+.10*sin(y*2.35))*rut
            age=.39-.26*rut
        if n.endswith('Coping'):
            dirt=.07+.30*seed
            damp=.12+.34*seed
            age=.24+.69*seed
        if p.role=='parapet':
            damp=.15+.36*max(0.,min(1.,.52-z))
            dirt=.12+.34*max(0.,min(1.,.62-z))
        if 'Patch' in n:
            age,dirt,damp=.09,.12,.19
        if p.role=='drain' or 'Bed' in n:
            damp=.85
    else:
        dirt=max(.02,min(.88,.7-z))
        if p.role in ('tile','frame','board'):
            age=.22+.4*seed
        if n.startswith('Jamb'):
            age=.10+.69*seed
            damp+=.24*max(0,min(1,.82-z))
    return (dirt,0.,damp,age)


def board_shape(p,k):
    # Скруглённые рёбра, две неглубоких дорожки по колее 1,58 и плоские постели.
    spec=BRIDGES[k]
    w=spec.half
    a,b=p.verts[:,1].min(),p.verts[:,1].max()
    j=int(p.name[5:])
    groove=0 if j in spec.repairs else .004+.0008*(j%5)
    grid=[-w,-1.06,-.88,-.79,-.70,-.52,.52,.70,.79,.88,1.06,w]
    def ring(x):
        z=-groove*max(0,1-abs(abs(x)-.79)/.20)
        bevel=.005+(j%3)*.0008
        return [(x,y,h+y*spec.rise/spec.length) for y,h in
                [(a,-.10),(b,-.10),(b,z-bevel),(b-bevel,z),(a+bevel,z),(a,z-bevel)]]
    v=[q for x in grid for q in ring(x)]
    f=[list(range(6)),list(range(len(v)-6,len(v)))]
    for i in range(len(grid)-1):
        for j in range(6):
            a=6*i+j
            b=6*i+(j+1)%6
            f.append([a,b,b+6,a+6])
    return v,f


def hewn(p,seed):
    # Две постели сохраняют размеры. На длинной грани ручной тес слегка уходит от прямой.
    origin=p.verts[0]
    edges=p.verts[[1,3,4]]-origin
    order=np.argsort(np.linalg.norm(edges,axis=1))
    v,w,u=edges[order]
    n=6 if np.linalg.norm(u)>1.1 else 2
    pts,faces=[],[]
    for i in range(n):
        t=i/(n-1)
        bend=.0025*sin(6.28*t+seed*3.1) if i not in (0,n-1) else 0
        bevel=.006+seed*.005+.002*sin(1.7*i)
        a,b=[min(.20,bevel/np.linalg.norm(q)) for q in (v,w)]
        for x,y in [(a,0),(1-a,0),(1,b),(1,1-b),(1-a,1),(a,1),(0,1-b),(0,b)]:
            pts.append(origin+u*t+v*x+w*y+np.array((bend,0,bend*.8)))
        if i:
            for j in range(8):
                r=8*(i-1)+j
                q=8*(i-1)+(j+1)%8
                faces.append([r,q,q+8,r+8])
    faces.extend((list(range(8)),list(range(8*n-8,8*n))))
    return pts,faces


def cards(sc,k,part,key,v,faces,uv):
    name='SM_'+ASSETS[k]+'_'+part+'_LOD0'
    me=bpy.data.meshes.new(name)
    me.from_pydata(v,[],faces)
    ob=bpy.data.objects.new(name,me)
    ob.visible_shadow=key=='MAT_Foliage'
    sc.collection.objects.link(ob)
    me.materials.append(bpy.data.materials.get(key) or bpy.data.materials.new(key))
    me.uv_layers.new(name='UVMap')
    wear=me.color_attributes.new(name='Wear',type='FLOAT_COLOR',domain='CORNER')
    for i,pair in enumerate(uv):
        me.uv_layers[0].data[i].uv=pair
        wear.data[i].color=(0.,0.,0.,0.)
    me.update()


def grass(sc,k):
    # Только грунт у бортов. За пределами съездов берег, ров и растительность собираются отдельно.
    from layout import CLEAR,L,GATE_FALL,ramp,deck
    rng=random.Random('grass'+k)
    v,faces,uv=[],[],[]
    def tuft(x,y,h):
        for i in range(4):
            slot=12+int(i==3 and rng.random()<.48)
            a=1.79*i+rng.uniform(-.31,.31)
            w=rng.uniform(.028,.081)
            r=rng.uniform(.048,.139)*(1.26 if slot==13 else 1.)
            side=Vector((cos(a)*w,sin(a)*w,0.))
            root=Vector((x+rng.uniform(-.017,.017),y+rng.uniform(-.072,.072),h-.015))
            top=root+Vector((-.024*np.sign(x),rng.uniform(-.051,.051),r))
            first=len(v)
            v.extend((root-side,root+side,top+side,top-side))
            faces.append(list(range(first,first+4)))
            # Те же полевые травы и границы рисунка, что в art/gruen/game_mesh.py.
            uv.extend([((slot%4*256+9+238*u)/1024,1-(slot//4*256+233.75-224*t)/1024)
                       for u,t in ((0,0),(1,0),(1,1),(0,1))])
    for north in (False,True):
        a,b,z,t=ramp(k,north)
        half=CLEAR if k=='T' else BRIDGES[k].half
        for s in (-1,1):
            for j in range(int((b-a)*2.1)+2):
                y=rng.uniform(a+.12,b-.12)
                x=s*(half-rng.uniform(.025,.10))
                if k=='T':
                    p,q=(deck(L,x),t+GATE_FALL*x) if north else (z-x*.0098,deck(0,x))
                else:
                    spec=BRIDGES[k]
                    _,left,right=spec.far if north else spec.near
                    offset=x*(right-left)/(2*half)
                    p,q=(z,t+offset) if north else (z+offset,t)
                tuft(x,y,p+(q-p)*(y-a)/(b-a))
    if k=='T':
        for s in (-1,1):
            for mid in (1.3,5.74,18.75,42.28,55.55,59.7):
                for j in range(4):
                    x=s*(CLEAR-rng.uniform(.034,.12))
                    y=mid+rng.uniform(-.26,.26)
                    tuft(x,y,deck(y,x))
    cards(sc,k,'Sprigs','MAT_Foliage',v,faces,uv)


def marks(sc,k):
    if k=='G':
        return
    from layout import AXES,deck,HALF
    from timber import plank_edges
    v,uv,faces=[],[],[]
    def patch(points,slot):
        j=len(v)
        v.extend(points)
        faces.append(list(range(j,j+4)))
        uv.extend([((slot%4*512+16+480*s)/2048,1-(slot//4*512+16+480*t)/2048)
                   for s,t in ((0,1),(1,1),(1,0),(0,0))])
    if k=='T':
        for i in (0,1,3,4):
            y=(AXES[i]+AXES[i+1])/2
            z=deck(y,1.425)-.145
            s=1 if i in (1,4) else -1
            patch([(s*(HALF+.0025),y+s*r,z+h) for r,h in
                   [(-.4,-.78),(.4,-.78),(.4,0),(-.4,0)]],13)
    else:
        grid=plank_edges(k)
        spec=BRIDGES[k]
        for j,x,r in ((1,1.38,.29),(2,-.06,.39),(3,-1.34,.26),(16,1.42,.34),(len(grid)-4,-1.37,.28)):
            a,b=grid[j]+.015,grid[j+1]-.015
            patch([(t,y,y*spec.rise/spec.length+.0025) for t,y in
                   [(x-r,a),(x+r,a),(x+r,b),(x-r,b)]],14)
    cards(sc,k,'Traces','MAT_Sign',v,faces,uv)
    grass(sc,k)


def mesh(sc,k,name,parts,lod,pivot=(0.,0.,0.)):
    verts,faces,owners=[],[],[]
    base=Vector(pivot)
    if k=='G' and lod>=0:
        base+=Vector((0,GATE,GATE_Z))
    mat_names=[]
    props=[]
    for p in parts:
        key=surface(p,k,lod)
        if key not in mat_names:
            mat_names.append(key)
        coords,polys=board_shape(p,k) if lod==0 and p.name.startswith('Board') and k in BRIDGES else (p.verts,p.faces)
        seed=random.Random(k+p.name).random()
        if lod==0 and len(p.verts)==8 and (p.role in ('rail','board') or
                p.name.startswith(('Hand','Peg','Header','Ridge','Tie','Plate','Girder','Corbel','B1_Post','B2_Post','Jamb'))):
            coords,polys=hewn(p,seed)
        first=len(verts)
        verts.extend(Vector(q)-base for q in coords)
        axis=max((Vector(p.verts[j])-Vector(p.verts[i]) for face in p.faces
                  for i,j in zip(face,face[1:]+face[:1])),key=lambda d:d.length_squared).normalized()
        if axis[max(range(3),key=lambda j:abs(axis[j]))]<0:
            axis.negate()
        if p.name.startswith('Leaf'):
            axis=AXES[2]
        props.append((p,key,axis,seed))
        for face in polys:
            faces.append([first+j for j in face])
            owners.append(len(props)-1)
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    assert not me.validate(verbose=True),name
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_contiguous and e.is_manifold for e in bm.edges),name
    bm.to_mesh(me)
    bm.free()
    me.update()
    ob=bpy.data.objects.new(name,me)
    sc.collection.objects.link(ob)
    ob.location=pivot
    if lod<0:
        ob.display_type='WIRE'
        ob.hide_render=True
        return ob
    for key in mat_names:
        mat=bpy.data.materials.get('MAT_'+key) or bpy.data.materials.new('MAT_'+key)
        mat.diffuse_color=(*TINT[key],1)
        me.materials.append(mat)
    me.uv_layers.new(name='UVMap')
    me.uv_layers.new(name='Piece')
    me.uv_layers.active_index=0
    me.uv_layers[0].active_render=True
    wear=me.color_attributes.new(name='Wear',type='FLOAT_COLOR',domain='CORNER')
    me.color_attributes.active_color_index=me.color_attributes.find('Wear')
    layer,piece=me.uv_layers
    for f,owner in zip(me.polygons,owners):
        p,key,axis,seed=props[owner]
        f.material_index=mat_names.index(key)
        n=f.normal
        grain=key in ('Oak_Old','Oak_Fresh','Board')
        if grain:
            u=axis-n*axis.dot(n)
        elif key=='Tile':
            u=AXES[1]-n*n.y
        elif abs(n.z)<.65:
            u=AXES[2].cross(n)
        else:
            u=AXES[0]-n*n.x
        if u.length<1e-4:
            u=n.orthogonal()
        u.normalize()
        v=n.cross(u)
        if key=='Tile' and v.z<0:
            v.negate()
        end=grain and abs(n.dot(axis))>.96
        marked=grain or key=='Ashlar' or (key=='Tile' and p.name!='Shade')
        tone=.70+.52*seed if key in ('Tile','Ashlar','Board') else (.77+.42*seed)
        if p.name.startswith(('Header','Tie','Plate')):
            tone=.71
        if 'Patch' in p.name:
            tone=1.22
        for idx in f.loop_indices:
            pos=me.vertices[me.loops[idx].vertex_index].co+base
            point=pos-(f.center+base) if end else pos
            layer.data[idx].uv=(u.dot(point),v.dot(point))
            piece.data[idx].uv=(tone,(4. if end else 2.)+(0 if key=='Ashlar' else seed)) if marked else (0,0)
            wear.data[idx].color=trace(k,p,pos,key,seed)
    return ob


def game_scene(k):
    name=ASSETS[k]
    sc=bpy.data.scenes.new('Game_'+name)
    sc.unit_settings.system='METRIC'
    bpy.context.window.scene=sc
    for lod in range(3):
        if k in BRIDGES:
            parts=wood(k,lod)
        else:
            from masonry_game import exterior
            parts=exterior(k,lod)
        if k=='G':
            for side in 'WE':
                moving=[p for p in parts if p.name.startswith(('Leaf'+side,'Strap'+side))]
                pivot=(moving[0].verts[:,0].mean(),.12,moving[0].verts[:,2].min()-GATE_Z)
                door=mesh(sc,k,f'SM_{name}_Leaf{side}_LOD{lod}',moving,lod,pivot)
                door['kind']='door'
                door['swing']=90 if side=='E' else -90
                door.hide_set(lod>0)
                parts=[p for p in parts if p not in moving]
        ob=mesh(sc,k,f'SM_{name}_Body_LOD{lod}',parts,lod)
        ob.hide_set(lod>0)
        print(name,lod,len(ob.data.loop_triangles),'tris',len(ob.data.materials),'slots')
    marks(sc,k)
    ob=mesh(sc,k,'COL_'+name,collision(k),-1)
    ob.hide_set(True)
    return sc
