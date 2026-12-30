"""Сборка визуальных уровней и COL. Материалы и метры до экспорта, без запекания карт."""
from mathutils import Vector
import bpy
import bmesh
from math import sin,cos
from random import Random
from workshop import OAK,NEW,BOARD,BLOCK,STONE,LIME,TILE,SIGN,DARK,GLASS,IRON,PAVE
from finish import details

HEX = {OAK:"#59402e", NEW:"#c18f53", BOARD:"#856647", LIME:"#ded7be", DARK:"#221e1d",
       GLASS:"#486066", BLOCK:"#978879", STONE:"#a0937e", TILE:"#974f39", PAVE:"#958672",
       IRON:"#33322f", SIGN:"#9a784f"}


def material(m):
    name = "MAT_"+m
    mat = bpy.data.materials.get(name)
    if mat is None:
        from build import color
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = color(HEX[m])
    return mat


def projection(n,part):
    """Фиксированная длина на каждой грани. На торцах берём вторую ось."""
    grain = Vector(part.grain)
    if part.material in (BLOCK,STONE,LIME):
        grain = Vector((0,0,1)).cross(n)
    u=n.cross(grain.cross(n))
    if u.length<max(1.e-6,grain.length*.002):
        u=n.orthogonal()
    u.normalize()
    v=n.cross(u)
    if (part.material==TILE and v.z<0) or (part.material in (LIME,BLOCK,STONE) and v.z<0):
        v.negate()
    return u,v


SHADOWS={"room-light","door","yard-door","shop"}


def wear(asset,p,pt,vertex,coat):
    """Следы заданы местом контакта. Копоти нет, у этих фасадов нет горна."""
    x,y,z = pt
    street = y<.76
    eave = asset=="Rathaus" and x>6.70
    foot = max(0.,min(1.,1.-z/.74))
    wet = eave or (asset=="Rathaus" and y>18.04)
    a=p.age
    if coat:
        # Возраст побелки независим от возраста дубовых стоек. Рисунок сырости
        # начинается под отливом, заканчивается на той же отвесной линии.
        wetness=(p.runoff or {}).get(vertex,0.)
        return .43*foot,0.,max(.14*foot,wetness),coat[2]
    if asset=="Rathaus" and z<.6 and abs(x)<1.9:
        a*=.52
    if p.solid.key in ("splice","shim","patched-slab","worn-nose"):
        a=min(.14,a)
    if p.material==GLASS:
        a*=.21
    if p.material==TILE and asset=="Tuchhaus" and 4<y<8:
        a=.16
    elif p.material==TILE and x<0 and asset!="Gewuerz":
        a=min(.92,a+.08)
    return (.84 if street else .49 if eave else .23)*foot,0.,(.75 if wet else .27)*foot,a


def mesh(name,shop,asset):
    if shop.lod==2:
        # Четвёртый слот — кладка. Для тени в проёмах берём её матовую
        # поверхность без древесного волокна, как внизу, с отдельной маской.
        for p in shop.pieces:
            if p.solid.key in SHADOWS:
                p.material=STONE
    verts,faces,parts = [],[],[]
    first={}
    for p in shop.pieces:
        off = len(verts)
        first[id(p)]=off
        verts.extend(p.solid.vertices)
        for f in p.solid.faces:
            if p.outer:
                # На расстоянии оставляем лишь наружные щёки замкнутых ячеек.
                i,sign=p.outer
                coord=max(sign*v[i] for v in p.solid.vertices)
                if any(abs(sign*p.solid.vertices[k][i]-coord)>1e-6 for k in f):
                    continue
            faces.append(tuple(off+i for i in f))
            parts.append(p)
    me=bpy.data.meshes.new(name)
    me.from_pydata(verts,[],faces)
    # После тески боковые щеки неплоские. До расчёта UV даём каждой
    # такой грани собственную плоскость проекции, сохраняя порядок вершин.
    if shop.lod==0:
        me.calc_loop_triangles()
        tris,owners=[],[]
        for t in me.loop_triangles:
            i=t.polygon_index
            if getattr(parts[i],"hewn",False):
                tris.append(tuple(t.vertices))
            else:
                continue
            owners.append(parts[i])
        for f,part in zip(faces,parts):
            if not getattr(part,"hewn",False):
                tris.append(f)
                owners.append(part)
        parts=owners
        me.clear_geometry()
        me.from_pydata(verts,[],tris)
    assert not me.validate(verbose=True),name
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    assert all((e.is_contiguous and e.is_manifold) or (shop.lod>0 and e.is_boundary) for e in bm.edges),name
    assert bm.calc_volume(signed=True)>0
    bm.free()
    if shop.lod<0:
        return me
    slots = sorted({p.material for p in parts})
    for key in slots:
        me.materials.append(material(key))
    uv = me.uv_layers.new(name="UVMap")
    me.uv_layers.new(name="Piece",do_init=False)
    me.uv_layers.active_index = 0
    me.uv_layers[0].active_render = True
    uv,meta=me.uv_layers[0],me.uv_layers[1]
    random=Random(1513)
    # Один и тот же сдвиг на всех гранях одной детали. Сплошные покрытия не размечаем.
    style={}
    coats={}
    for p in shop.pieces:
        key=p.solid.key
        if p.material==LIME and key not in ("selvedge","hang"):
            rng=Random(repr((asset,key,p.solid.vertices if key=="gable-fill" else p.solid.vertices[0])))
            coats[id(p)]=(rng.uniform(-1.5,1.5),rng.uniform(-1.5,1.5),
                           min(.39,p.age*.46)*rng.uniform(.69,1.06),rng.uniform(-.14,.14))
        if key in ("barge-tile","drip-tile","ridge-cover","ridge-lap"):
            style[id(p)]=(random.uniform(.96,1.08) if asset=="Gewuerz" else random.uniform(.69,1.23),2.+random.random())
        elif p.material in (OAK,BOARD,NEW) or key in ("ashlar","Plinth","threshold-step"):
            style[id(p)]=(random.uniform(.98,1.23),2.+random.random())
    attr = me.color_attributes.new(name="Wear",type="FLOAT_COLOR",domain="CORNER")
    me.color_attributes.active_color_index = me.color_attributes.find("Wear")
    for f,part in zip(me.polygons,parts):
        f.material_index = slots.index(part.material)
        assert f.area>1e-8, (name,part.solid.key,f.area)
        u,v = projection(f.normal,part)
        tone,phase=style.get(id(part),(0.,0.))
        shadow=shop.lod==2 and part.solid.key in SHADOWS
        if shadow:
            tone,phase=.69,2.5
        coat=coats.get(id(part))
        base=first[id(part)]
        end=part.material in (OAK,NEW,BOARD) and abs(f.normal.dot(Vector(part.grain).normalized()))>.985
        if end:
            phase+=2.
        if part.material==SIGN:
            cell=int(part.solid.key.split("-")[1])
            indices=([0,2],[0,1],[1,2])[0 if abs(f.normal.y)>.9 else 1 if abs(f.normal.z)>.9 else 2]
            coords=[[v[i] for v in part.solid.vertices] for i in indices]
        for ix in f.loop_indices:
            vertex=me.loops[ix].vertex_index
            pt = me.vertices[vertex].co
            if part.material==SIGN:
                rel=[(pt[i]-min(c))/(max(c)-min(c)) for c,i in zip(coords,indices)]
                uv.data[ix].uv=((cell%4*512+16+rel[0]*480)/2048,1.-(cell//4*512+496-rel[1]*480)/2048)
            else:
                q=pt-f.center if end else pt
                du,dv=coat[:2] if coat else (0.,0.)
                a,b=q.dot(u),q.dot(v)
                if coat:
                    c,s=cos(coat[3]),sin(coat[3])
                    a,b=c*a-s*b,s*a+c*b
                uv.data[ix].uv = a+du,b+dv
            meta.data[ix].uv=(tone,phase)
            attr.data[ix].color = (0.,1.,0.,.5) if shadow else wear(asset,part,pt,vertex-base,coat)
    if shop.lod==0:
        streams=sum(bool(p.runoff) for p in shop.pieces)
        print("WASH",asset,len(coats),"fields",streams,"sills")
        assert len({c[:2] for c in coats.values()})==len(coats)
    return me


def populate(scene,asset,model,anchor,point):
    from build import camera
    for i in (0,1,2,-1):
        col=bpy.data.collections.new("Game_"+("Collision" if i==-1 else f"LOD{i}"))
        scene.collection.children.link(col)
        name = f"SM_{asset}_Body_LOD{i}" if i>=0 else "COL_"+asset
        s=model(i)
        if i==0:
            details(s,asset)
        data = mesh(name,s,asset)
        ob = bpy.data.objects.new(name,data)
        col.objects.link(ob)
        col.hide_viewport=col.hide_render=i!=0
        ob["house_tone"] = {"Rathaus":-.21,"Tuchhaus":.38,"Gewuerz":-.81}[asset]
        ob["floor_y"]=0.
        ob["parts"]=len(s.pieces)
        n = len(data.loop_triangles)
        names = len(data.materials)
        limits = ((45000,12000,1200,512),(12,8,4,0)) if asset=="Rathaus" else ((45000,12000,1200,512),(8,5,4,0))
        print("GAME",name,n,names,flush=True)
        assert n<=limits[0][i] and names<=limits[1][i]
    ob=bpy.data.objects.new("ANCHOR_"+anchor,None)
    ob.location=point
    ob.empty_display_type="ARROWS"
    ob.empty_display_size=.28
    scene.collection.objects.link(ob)
    camera(scene,False)
    scene.camera.name="CAM_Market"
    scene.display.shading.color_type="MATERIAL"
