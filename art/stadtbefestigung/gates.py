"""Два последних выезда города. Отдельная сцена на каждые ворота, начало у городского порога."""
import sys,json,math
from pathlib import Path
import bpy
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE/'construction')]
from build import CITY, read_plan, Land, wall_collision, combine, move_to, LOD_MATS
from mesh import Batch, X,Y,Z, BOARD, OAK, NEW, STONE, CUT, TILE, BLACK, IRON, frame, material, put
from curtain import curtain,corners,DECK
from arches import head
from joinery import leaf
from pair import tower,span,cap,EAVE,HOF,BURGHOF_MID,BURGHOF_HALF,upper_beds

def site(burg):
    plan=read_plan()
    land=Land(CITY/'gelaende.npz',plan)
    by={e['id']:e['subs'][0][0] for e in plan['L60']}
    key='burggassentor' if burg else 'oberes-tor'
    asset='Burggassentor' if burg else 'OberesTor'
    code='gate_east' if burg else 'gate_south'
    a=3.4 if burg else 3.3
    def xy(p): return V((p[0],-p[1]))
    p,q,r,s=map(xy,by[key])
    origin=(p+s)/2
    x,y=(s-p).normalized(),(q-p).normalized()
    assert abs((s-p).length-2*a)<.0001 and abs((q-p).length-9)<.0001
    def local(q):
        d=xy(q)-origin
        return V((d.dot(x),d.dot(y)))
    def height(p): return float(land.boden([(p.x,-p.y)])[0])
    h=height(origin)
    def ground(u,v): return height(origin+x*u+y*v)-h
    base=frame((*origin,h),math.atan2(x.y,x.x))
    def coord(p): return [round(p.x,6),round(-p.y,6)]
    def row(id,name,kind,**extra):
        return dict(id=id,asset=name,kind=kind,status='accepted',source='art/stadtbefestigung/'+asset+'.blend',
                    origin=coord(origin)+[round(h,6)],street=coord(origin-y*4),house_tone=.899,**extra)
    rows=[row(code,asset,'gate',replaces=['SM_'+key])]
    walls=[]
    walks={}
    def add(name,path,width,walk):
        pts,c= corners(*path)
        length=sum((l-r).length for l,r in zip(pts,pts[1:]))
        walls.append((name,path,length,width))
        rows.append(row('curtain_'+name.lower(),name,'wall',
                        path=[coord(base@pt.to_3d()) for pt in pts],
                        cuts=[coord(base.to_3x3()@n.normalized().to_3d()) for n in (c[0],c[-1])],
                        length_m=round(length,6),width=width,walk_height=walk))
    line=list(map(local,reversed(by['stadtmauer'])))
    for sign,name in ([(1,'BurgSued')] if burg else [(-1,'OberOst'),(1,'OberWest')]):
        i,= [j for j,(l,r) in enumerate(zip(line,line[1:])) if l.x<sign*a<r.x and min(l.length,r.length)<12]
        l,r=line[i:i+2]
        pt=l.lerp(r,(sign*a-l.x)/(r.x-l.x))
        dest=l if sign<0 else r
        length=min((dest-pt).length,20.)
        end=pt+(dest-pt).normalized()*length
        path=([end,pt],None,(0,1)) if sign<0 else ([pt,end],(0,1),None)
        walks[sign]=(pt.y-4.5-.46,ground(*pt)+DECK)
        add(name,path,1.6,DECK)
    if burg:
        walks[-1]=(BURGHOF_MID,HOF[2])
        for name,axis,cut in [('BurgHof','schlossmauer-stadt',(1,0)),('BurgGraben','schlossmauer-ost-sued',(0,1))]:
            l,r=map(local,by[axis][-2:])
            start=r+(l-r).normalized()*min(14.,(l-r).length)
            add(name,([start,r],None,cut),1.2,None)
    print(asset,rows,walks,flush=True)
    return dict(asset=asset,code=code,walls=walls,ground=ground,walks=walks,rows=rows,a=a,burg=burg)

def castle_part(name,path,ground,lod):
    # Две узкие ограды замка без боевого хода. На последнем торце срез по грани башни.
    pts,cuts=corners(*path)
    b=Batch(name,'Collision' if lod<0 else name)
    n=1 if lod==2 else 6
    def strip(t,k,y0,y1,z0,z1,key):
        def point(u,y,h):
            p=pts[0].lerp(pts[1],u)
            return V((*(p+cuts[0].lerp(cuts[1],u)*y),ground(*p)+h))
        b.solid(*[[point(u,y,z) for y,z in ((y0,z0),(y1,z0),(y1,z1),(y0,z1))] for u in (t,k)],key)
    for i in range(n):
        t,k=i/n,(i+1)/n
        strip(t,k,-.6,.6,-1.65,5.25,STONE)
        if lod>=0:
            strip(t,k,-.66,.66,5.25,5.4,TILE)
        if lod==0:
            for j in range(5):
                strip(t+(k-t)*j/5,t+(k-t)*(j+1)/5,-.59,.59,5.4,5.43, TILE)
    return b

def doorway(b,sign,a,u,h,lod,half=.54,height=2.):
    # Срез бокового прохода в теле стены, дверь заперта со стороны хода.
    b.mat=frame((sign*a,u,h),-sign*math.pi/2) if sign else frame((0,a,h))
    b.mat=b.mat@Matrix.Diagonal((half/.54,1.,height/2.,1.))
    for s in (-1,1):
        b.box(span(.43*s,.54*s),(-.32,.018),(0,1.89),OAK)
    b.box((-.54,.54),(-.32,.018),(1.89,2),OAK)
    for k in range(6):
        x=-.433+k*.144
        b.box((x,x+.143),(-.195,-.113),(.015,1.899),BOARD,Z)
    for z in (.27,1.48):
        b.box((-.45,.43),(-.115,-.065),(z,z+.093),OAK)
        b.box((-.51,.19),(-.066,.023),(z+.026,z+.067),IRON)
    b.box((.08,.513),(-.053,.052),(.89,.936),IRON)
    if not lod:
        for x in (.165,.356,.475):
            b.box((x-.023,x+.023),(-.12,.074),(.868,.969),IRON)
        b.rod((.104,.04,.913),(.104,.115,.913),.024)
        b.eye((.104,.12,.847),.08,.056,.02,Y)
    b.mat=Matrix.Identity(4)

def post(b,lod,burg):
    # Доска сборов под навесом. Вход к посту со стены.
    x=2.61 if burg else -2.57
    b.box((x-.38,x+.38),(-4.64,-4.47),(1.18,1.86),BOARD)
    for z in (1.21,1.78): b.box((x-.41,x+.41),(-4.69,-4.64),(z,z+.056),OAK)
    b.solid(*[[(q,y,z) for y,z in [(-4.49,2.1),(-4.91,1.94),(-4.91,2.02),(-4.49,2.18)]]
              for q in (x-.475,x+.475)],BOARD,X)
    for s in (-1,1):
        b.beam((x+s*.30,-4.52,1.84),(x+s*.30,-4.82,1.995),.07,.065)
    if not lod:
        for j in range(4 if burg else 5):
            b.beam((x-.274+j*.052,-4.646,1.44),(x-.263+j*.052,-4.646,1.573),.012,.013,BLACK)

def vault(b,depth,steps):
    # Отметка ребра створки под открытым сводом доходит до 4,485 м.
    # Лучковая дуга радиуса 3,38 м на ширине 4,16 м.
    xs=[2.08*(2*i/steps-1) for i in range(steps+1)]
    arc=[(x,1.90+math.sqrt(3.38**2-x*x)) for x in xs]
    b.profile(arc+[(2.08,5.75),(-2.08,5.75)],depth,STONE)

def far(b,a,burg):
    h=15.6 if burg else EAVE
    for s in (-1,1):
        b.box(span(1.62*s,a*s),span(3.48*s,4.5*s),(-1.65,5.75),STONE)
        b.box(span(1.62*s,a*s),span(-4.5*s,-3.48*s),(-1.65,5.75),STONE)
        b.box(span(2.08*s,a*s),(-3.48,3.48),(-1.65,5.75),STONE)
        head(b,1.62,2.65,5.75,span(3.48*s,4.5*s),10,.76 if not burg and s==1 else 0)
    vault(b,(-3.48,3.48),6)
    if burg: b.tone=.92
    if burg:
        b.box((-a,a),(-4.5,4.5),(5.75,h),'Boss')
    else:
        b.box((-a,a),(-4.5,4.5),(5.75,8.65),STONE)
        b.box((-a+.16,a-.16),(-4.34,4.34),(8.65,h),'Lime')
    b.tone=None
    cap(b,burg)

def detail_faces(b):
    # Влажность и осыпь задаём в вершинах. Делим только наружные поля, сохраняя исходный UV.
    count=len(b.faces)
    for i in range(count):
        f=b.faces[i]
        key,grain,age=b.tags[i]
        if len(f)!=4 or key not in ('Lime',STONE,CUT): continue
        p,q,r,s=[b.pts[j] for j in f]
        if key==CUT and (p.y>0 or min(p.z,q.z,r.z,s.z)>4): continue
        if min(abs(p.y),abs(q.y),abs(r.y),abs(s.y))<4.3: continue
        if max(v.y for v in (p,q,r,s))-min(v.y for v in (p,q,r,s))>.001: continue

        if (p+r-q-s).length>.0001: continue
        m,n=[max(1,math.ceil(edge.length/(.29 if not b.lod else .63))) for edge in (q-p,s-p)]
        for j in range(m):
            for k in range(n):
                base=len(b.pts)
                b.pts.extend(p+(q-p)*(u/m)+(s-p)*(v/n) for u,v in ((j,k),(j+1,k),(j+1,k+1),(j,k+1)))
                face=tuple(range(base,base+4))
                if not j and not k: b.faces[i]=face
                else:
                    b.faces.append(face)
                    b.tags.append(b.tags[i])
                    b.pieces.append(b.pieces[i])

def traces(ob,burg):
    mesh=ob.data
    wear=mesh.color_attributes['Wear'].data
    for f in mesh.polygons:
        key=mesh.materials[f.material_index].name
        if key not in ('MAT_Lime','MAT_Ashlar','MAT_Boss','MAT_Rubble'): continue
        for li in f.loop_indices:
            x,y,z=mesh.vertices[mesh.loops[li].vertex_index].co
            y-=4.5
            r,g,b,age=wear[li].color
            if key=='MAT_Lime':
                age=.09+.56*max(0,min(1,(15.8-z)/4))
                if z>=8.64:
                    edge=max(0,1-(z-8.64)/(.32+.14*math.cos(3.9*x+2.7*y)))
                    r=max(r,.94*edge)
                    b=max(b,.77*edge)
                for u,h in ([(1.57,9.2),(-1.09,9.),(.84,14.66),(-1.68,14.45)] if y>0 else [(-1.32,13.01)]):
                    if 0<h-z<2.8 and abs(y)>4.22:
                        drip=math.exp(-((x-u+.033*math.sin(z*4))/.202)**2)*(1-(h-z)/2.8)
                        b=max(b,.89*drip)
                        r=max(r,.71*drip)
                        g=max(g,.32*drip)
            if not burg and 7<z<8.66 and abs(y)>4.38:
                g=max(g,.22*max(0,(z-8.28)/.38))
                b=max(b,.81*math.exp(-((abs(x)-2.69)/.26)**2)*(z-7)/1.63)
            if y<-4.25:
                px=2.61 if burg else -2.57
                if 2.13<z<3.86:
                    g=max(g,.53*math.exp(-((x-px+.12*(z-2.13))/.36)**2-((z-2.34)/.73)**2))
                u,h=(-1.52,7.88) if burg else (1.63,7.62)
                if z>h-.22:
                    smoke=math.exp(-((x-u-.14*(z-h))/.53)**2-((z-h-.31)/.93)**2)
                    g=max(g,.64*smoke)
            wear[li].color=(min(1,r),min(1,g),min(1,b),age)

def distant_courses(mesh,lod):
    # От юго-восточного угла непрерывно по периметру. Та же метрика, что в bake_rustica.
    uv,piece=mesh.uv_layers[0].data,mesh.uv_layers[1].data
    slot=len(mesh.materials)
    mesh.materials.append(material('Rustica'))
    for face in mesh.polygons:
        name=mesh.materials[face.material_index].name
        if name!='MAT_Boss' and not (lod==2 and name=='MAT_Rubble'): continue
        x,y,_=face.center
        nx,ny,_=face.normal
        if ny>.999 and abs(y-9)<.001: origin,axis=3.4,-X
        elif nx<-.999 and abs(x+3.4)<.001: origin,axis=15.8,-Y
        elif ny<-.999 and abs(y)<.001: origin,axis=19.2,X
        elif nx>.999 and abs(x-3.4)<.001: origin,axis=22.6,Y
        else: continue
        face.material_index=slot
        for li in face.loop_indices:
            p=mesh.vertices[mesh.loops[li].vertex_index].co
            uv[li].uv=(origin+p.dot(axis),p.z-15.6)
            piece[li].uv=(0.,0.)  # Тон каждого блока уже записан в карту.


def gate(layout,lod):
    a,burg,name=layout['a'],layout['burg'],layout['asset']
    b=Batch(name+'_Shaft',name)
    b.lod=lod
    if lod==2:
        far(b,a,burg)
    else:
        tower(b,burg,layout['walks'])
        for side,(u,h) in layout['walks'].items():
            if burg and side==-1:
                doorway(b,side,a,u,h,lod,BURGHOF_HALF,HOF[3]-HOF[2])
            else: doorway(b,side,a,u,h,lod)
        if burg:
            # Доступ на помост переднего блока из башни.
            beds=upper_beds()
            doorway(b,0,4.5,0,beds[4],lod,.61,beds[11]-beds[4])
        post(b,lod,burg)
        # За воротами расширение под раскрытые створки. Лучковый свод до площадки поста.
        vault(b,(-3.48,3.48),14 if not lod else 8)
        for side in (-1,1):
            b.box(span(side*1.62,side*a),(-4.5,4.5),(-1.67,-.57),STONE)
            b.box(span(2.08*side,2.46*side),(-3.48,3.48),(4.69,5.75),STONE)
        if not burg:
            detail_faces(b)
            # У старого ствола обмазка ещё держится выше зоны брызг.
            for i,(key,grain,age) in enumerate(b.tags):
                if key!=STONE or min(b.pts[j].y for j in b.faces[i])<4.49: continue
                b.tags[i]=('Lime_Rubble',grain,age)
                def lime(v):
                    x,z = v.x,v.z
                    f=.41+.18*(z-2.5)+.19*math.sin(4*x-2*z)+.16*math.cos(5*z+2*x)
                    return (.6*max(0,1-z/1.1),.42*max(0,1-z/3.6),min(1,max(0,f)))
                b.paints[i]=lime
    b.pts=[v+Y*4.5 for v in b.pts]
    body=b.finish()
    traces(body,burg)
    if burg and lod: distant_courses(body.data,lod)
    if burg and not lod:
        mesh=body.data
        names=[m.name for m in mesh.materials]
        normals=[(0.,0.,0.)]*len(mesh.loops)
        for face in mesh.polygons:
            if names[face.material_index]!='MAT_Boss': continue
            face.use_smooth=True
            for li in face.loop_indices:
                normals[li]=b.boss_normals[mesh.loops[li].vertex_index]
        for i,coords in b.crown_uv.items():
            for li,uv in zip(mesh.polygons[i].loop_indices,coords):
                mesh.uv_layers[0].data[li].uv=uv
        mesh.normals_split_custom_set(normals)
        from statistics import mean
        print("Beds",[(round(min(x),4),round(max(x),4)) for x in list(zip(*b.ashlars))[1:3]],
              "mean widths foot/shaft",[round(mean(a[2] for a in b.ashlars if (a[0]<2.6)==low),4)
                                        for low in (True,False)],
              "repair",sum(a[3] for a in b.ashlars),flush=True)
        print('Boss',b.boss_count,'chipped',sum(h<.010 for z,h in b.boss_depths),flush=True)
    for s in (-1,1):
        leaf(s,8.85,lod,.36 if not burg else .165,name)

def collision(layout):
    name,a=layout['asset'],layout['a']
    def save(b):
        o=b.finish()
        o.name=o.data.name='COL_'+b.name
        o.display_type='WIRE'
        o.hide_render=True
        o.data.materials.clear()
        assert len(o.data.loop_triangles)<=512
    b=Batch(name,'Collision')
    for s in (-1,1):
        b.box(span(1.62*s,a*s),(0,1.02),(-1.65,5.75),STONE)
        b.box(span(1.62*s,a*s),(7.98,9),(-1.65,5.75),STONE)
        b.box(span(2.08*s,a*s),(1.02,7.98),(-1.65,5.75),STONE)
    head(b,1.62,2.65,5.75,(0,1.02),14)
    head(b,1.62,2.65,5.75,(7.98,9),14,0 if layout['burg'] else .76)
    vault(b,(1.02,7.98),14)
    b.box((-a,a),(0,9),(5.75,15.6 if layout["burg"] else EAVE),STONE)
    save(b)
    for key,path,length,width in layout['walls']:
        if width==1.6:
            wall_collision(dict(paths=[path],ground=layout['ground']),[key],save)
        else:
            save(castle_part(key,path,layout['ground'],-1))

def level(layout,lod):
    name=layout['asset']
    gate(layout,lod)
    lengths={}
    for key,path,length,width in layout['walls']:
        lengths[key]=length
        if width==1.6:
            pts,start,end=path
            curtain(key,pts,layout['ground'],start,end,1132+len(key),lod,group=key)
        else:
            castle_part(key,path,layout['ground'],lod).finish()
    suffix='LOD'+str(lod)
    for key in (name,*lengths,'Mechanism'):
        items=list(bpy.data.collections[key].objects)
        for ob in items:
            for slot in ob.material_slots:
                src=slot.material.name[4:]
                if key in lengths and src==NEW: src=OAK
                if lod==2 and src==BLACK: src=OAK
                if lod==2 and key=='Burggassentor' and src==STONE: src='Boss'
                if lod==1 and src==IRON: src=BLACK
                if lod==1 and src=="Lime_Rubble": src=STONE
                slot.material=material(LOD_MATS[lod].get(src,src))
        if key!='Mechanism':
            items=[combine(key,'SM_'+key+'_Body_'+suffix)]
            if key in lengths: items[0]['length_m']=lengths[key]
        for ob in items:
            if key=='Mechanism':
                ob.name+='_'+suffix
                ob.data.name=ob.name
            move_to(ob,suffix)
    bpy.context.scene.frame_set(1)
    for key in (name,*lengths):
        objects=[o for o in bpy.data.collections[suffix].objects if o.name.startswith('SM_'+key+'_')]
        triangles=sum(len(o.data.loop_triangles) for o in objects)
        mats=set(slot.material.name for o in objects for slot in o.material_slots)
        print(key,lod,triangles,len(mats),round(triangles/lengths.get(key,1),2),flush=True)
        for ob in objects:
            for f in ob.data.polygons:
                assert f.area>1e-10,(ob.name,f.index)
            for loop in ob.data.uv_layers['Piece'].data:
                if loop.uv.x: loop.uv.x=max(.69,min(loop.uv.x,1.23))
    if lod:
        bpy.data.collections[suffix].hide_viewport=True
        bpy.data.collections[suffix].hide_render=True

def build(burg,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    layout=site(burg)
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.frame_end=150
    scene.render.fps=24
    for lod in range(3): level(layout,lod)
    collision(layout)
    for group in (layout['asset'],*[t[0] for t in layout['walls']],'Mechanism'):
        bpy.data.collections.remove(bpy.data.collections[group])
    anchor=put(bpy.data.objects.new('ANCHOR_place__'+layout['code'],None),'Anchors')
    anchor.location=(2.61 if burg else -2.57,-.19,1.52)
    bpy.data.collections['Collision'].hide_viewport=True
    bpy.data.collections['Collision'].hide_render=True
    scene.frame_set(1)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(layout['asset']+'.blend')),compress=True)
    return layout['rows']

if __name__=='__main__':
    out=Path(sys.argv[-1]).resolve()
    assert not out.is_relative_to(HERE.parents[1])
    east='--east' in sys.argv
    rows=[] if east else build(False,out)
    if "--south" not in sys.argv: rows+=build(True,out)
    (out/('east.json' if east else 'pair.json')).write_text(json.dumps(rows,indent=2)+'\n')
