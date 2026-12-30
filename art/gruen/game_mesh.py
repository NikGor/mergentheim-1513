"""Варианты для игры. В учебной сцене остаются объёмные листья для сравнения."""
from math import cos, sin, tau
import random

import bpy
import numpy as np
from mathutils import Vector

from build import Part, UP, radial, tree, rng, SEED
from survey import STREAM, DITCH, STATIONS

FOL, BARK, OAK = "MAT_Foliage","MAT_Bark","MAT_Oak_Old"
EARTH, GRASS, WATER = "MAT_Earth","MAT_Grass","MAT_Water"
SWATCH = {FOL:(.15,.22,.07),BARK:(.18,.103,.057),OAK:(.24,.15,.07),
          EARTH:(.23,.155,.095),GRASS:(.18,.22,.09),WATER:(.075,.18,.19)}
ZERO = Vector((0,0,0))


def tile(k,u,v):
    """Blender считает V снизу, PNG сверху. Один прозрачный пиксель до стебля."""
    foot = [236,236,236,236,235,235,234,234,234,236,233,233,233,233,233,234][k]
    return ((k%4*256+9+238*u)/1024,1-(k//4*256+foot+.75-(foot-9)*v)/1024)


def card(part,k,base,d,side,fold=0):
    """Основание и ось идут от настоящего побега. При fold разбить вдоль жилки."""
    anchor = [124,127,122,129,124,103,120,127,124,127,120,128,131,122,123,120][k]
    q = base-d*.003+side*((128-anchor)/238)
    offsets = [(0,-.5*side),(1,.5*side)]
    if fold:
        offsets.insert(1,(.5,d.cross(side).normalized()*fold))
    rows = []
    for u,v in offsets:
        rows.append((u,part.verts([q+side*(u-.5),q+d+v])))
    for (a,(i,j)),(b,(l,m)) in zip(rows,rows[1:]):
        part.uv[len(part.f)] = [tile(k,u,v) for u,v in ((a,0),(b,0),(b,1),(a,1))]
        part.f.append((i,l,m,j))


def component(part,indices):
    result = Part()
    for i in indices:
        result.rod(*part.paths[i])
    return result


def segment(part,base,tip,r1,r2,sides=4):
    part.rod([base,tip],[r1,r2],sides)


def body(name,radius,height):
    part = Part()
    segment(part,-UP*.18,UP*height,radius,.82*radius,7)
    return save(name,[(part,BARK)],None)


def metric(points):
    """Торец или кусок земли. Локальный базис в плоскости грани, длины в метрах."""
    p = Vector(points[0])
    x = (Vector(points[1])-p).normalized()
    n = max((x.cross(Vector(v)-p) for v in points[2:]),key=lambda v:v.length_squared)
    y = n.normalized().cross(x)
    return [((Vector(v)-p).dot(x),(Vector(v)-p).dot(y)) for v in points]


def swatch(row,u,v):
    if row==2 or row==3:
        return tile(14,.5+(v-.5)*(.76 if row==2 else .56),.05+.85*u)
    # Объёмная контрольная пластина. Окно внутри непрозрачного листа соответствующего вида.
    return tile(0 if row==0 else 4,.51+(u-.5)*.15,(.52 if row==0 else .69)+(v-.5)*.095)


def save(name,parts,lod,*,stem="Plant",sample=False):
    """Один статический меш. Wear на углах, единая поверхность на каждое имя."""
    label = ("COL_"+name if lod is None else f"SM_{name}_{stem}_LOD{lod}")
    merged,slots = Part(),[]
    surfaces,uvs,smooth,tones = [],[],[],[]
    tint = random.Random(SEED+sum(map(ord,name)))
    for spec in parts:
        part,mat,*option = spec
        if not part.f:
            continue
        if mat not in slots:
            slots.append(mat)
        offset = len(merged.v)
        merged.verts(part.v)
        marks = {}
        if lod is not None and mat in (BARK,OAK):
            for first,last,capped in part.pieces:
                value,shift = tint.uniform(.79,1.18),tint.random()*.999
                for index in range(first,last):
                    end = capped and index>=last-2
                    marks[index] = (value,shift+(4 if end else 2))
        for i,face in enumerate(part.f):
            merged.f.append([offset+j for j in face])
            surfaces.append(slots.index(mat))
            smooth.append((mat==BARK and len(face)==4) or (mat==EARTH and name in ("Bean","Onion","Bed")))
            if mat==FOL and option:
                row = option[0]
                # По индексам объёмного листа, с направлением жилки от основания.
                def coords(j):
                    if name=="Bed" and lod==0:
                        return (j%15//3/4,j%3/2)
                    return [(0,.5),(.48,0),(.48,.5),(.48,1),(1,.5)][j%5]
                uv = [swatch(row,*coords(j)) for j in face]
            else:
                uv = part.uv.get(i) or metric([part.v[j] for j in face])
            mark = marks.get(i,(0.,0.))
            if mark[1]>=4.:
                uv = np.array(uv)-np.mean(uv,axis=0)
            tones.extend([mark]*len(face))
            uvs.extend(uv)
    data = merged.mesh(label)
    for key in slots:
        data.materials.append(bpy.data.materials[key])
    uv = data.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv",np.asarray(uvs,dtype=np.float32).reshape(-1))
    if any(u>0 for u,v in tones):
        layer = data.uv_layers.new(name="Piece",do_init=False)
        layer.data.foreach_set("uv",np.asarray(tones,dtype=np.float32).reshape(-1))
        data.uv_layers.active_index = 0
        data.uv_layers[0].active_render = True
    data.polygons.foreach_set("material_index",np.asarray(surfaces,dtype=np.int32))
    data.polygons.foreach_set("use_smooth",np.asarray(smooth,dtype=bool))
    wear = data.color_attributes.new(name="Wear",type="FLOAT_COLOR",domain="CORNER")
    data.color_attributes.active_color_index = data.color_attributes.find("Wear")
    rgba = np.zeros((len(data.loops),4),dtype=np.float32)
    for poly in data.polygons:
        material = slots[poly.material_index]
        if material not in (OAK,BARK,EARTH,GRASS) or lod is None:
            continue
        for i in poly.loop_indices:
            x,y,z = merged.v[data.loops[i].vertex_index]
            if name=="WetteEdge":
                rgba[i] = (.35,0.,min(1.,max(0.,(.24-z)*5.)),.55)
            elif name=="Runoff":
                rgba[i] = (.14,0.,.91 if material==EARTH else .29,.04)
            elif name in ("Bean","Onion","Bed"):
                damp = .38+.18*cos(x*10.+y*4.2)+.12*sin(y*13.)
                rgba[i] = (.23,0.,damp,.06)
            elif name=="Hurdle":
                foot = max(0.,min(1.,(.29-z)/.41))
                rgba[i] = (.46*foot,0.,.39*foot,.39+.32*cos(z*29.6+x))
            elif name in ("Stream","Ditch"):
                # Выше уреза брызги стихают. В сухом рву темнее только дно.
                wet = min(1,max(0,(1.67-z)*2 if name=="Stream" else (-3.5-z)*.6))
                rgba[i] = (.0,0.,wet,.55 if material in (OAK,BARK) else 0.)
            else:
                foot = max(0.,min(1.,(.38-z)/.43))
                rgba[i] = (foot*.31,0.,foot*.22,.64 if material==OAK else .26)
    wear.data.foreach_set("color",rgba.reshape(-1))
    data.update()
    ob = bpy.data.objects.new(label,data)
    ob["prototype"] = name
    ob["comparison"] = sample
    coll = bpy.data.collections.get("Kit_"+name)
    if coll is None:
        coll = bpy.data.collections.new("Kit_"+name)
        bpy.data.scenes["03_Game"].collection.children.link(coll)
    coll.objects.link(ob)
    ob.hide_render = lod!=0 or name!="AppleA"
    ob.hide_set(ob.hide_render)
    return ob


class TreeParts:
    def __init__(self):
        self.parts = {}

    def add(self,key,part,*_):
        self.parts[key] = part


def grow(name,src,willow,*,orchard=False):
    old = src["Shoots"].paths
    limbs = src["Limbs"].paths
    stock,radii,_ = src["Stock"].paths[0]
    offset = 4 if willow else 0
    body(name,.27 if willow else .17,2.)
    for level in range(3):
        wood,sprays = Part(),Part()
        gen = random.Random(SEED+ord(name[-1])+offset*19)
        rnd = gen.uniform
        def bunch(start,direction,width):
            # Каждая карточка имеет собственный крен, никогда не обращается к камере.
            across = direction.cross(UP).normalized()
            a = rnd(-1.32,1.32)
            side = (across*cos(a)+direction.normalized().cross(across)*sin(a))*width
            card(sprays,offset+gen.randrange(2),start,direction,side,
                 width*rnd(-.19,.19) if level==0 else 0)
        if level==0:
            parts = [(src[k],BARK) for k in ("Stock","Roots","Limbs","Shoots")]
            for branch,_,_ in old:
                if not willow and len(branch)!=2:
                    continue
                a,b = branch[0],branch[-1]
                for i in range(5 if orchard else 4 if willow else 3):
                    d = (b-a).normalized()+radial(rnd(0,tau))*rnd(.62,1.65)
                    d.z += rnd(-.61,.62) if not willow else rnd(-.7,.1)
                    q = branch[i] if willow else a.lerp(b,i*(.245 if orchard else .49))
                    size = rnd(.28,.44) if orchard else rnd(.40,.65) if willow else rnd(.395,.672)
                    if willow:
                        d.z -= .44*i
                    else:
                        # Под тяжестью летней листвы наружная кромка нижних ветвей опускается.
                        d.z -= .53*max(0.,3.55-q.z)
                    bunch(q,d.normalized()*size,size*rnd(.86,1.16))
        elif level==1:
            parts = [(wood,BARK)]
            wood.rod(stock,radii,6)
            for path,r,_ in limbs:
                wood.rod(path[::2],r[::2],4)
            for path,_,_ in old:
                if not willow and len(path)==2:
                    continue
                if not willow:
                    segment(wood,path[0],path[-1],.031,.007,3)
                for i in range(3 if willow else 9):
                    start = path[gen.randrange(len(path))]
                    direction = (path[-1]-path[0]).normalized()+radial(rnd(0,tau))*1.56
                    direction.z += rnd(-1,.35)
                    size = rnd(.69,1.03)
                    bunch(start,direction.normalized()*size,size*1.12)
        else:
            parts = [(wood,BARK)]
            wood.rod([stock[j] for j in (0,3,6,7)],[radii[j] for j in (0,3,6,7)],4)
            for j,(path,r,_) in enumerate(limbs):
                if j<4:
                    segment(wood,path[0],path[3],r[0],.024,3)
                for i in range(3 if willow else 6):
                    q = path[gen.choice((1,2,2,3))]
                    d = ((path[-1]-q).normalized()+radial(rnd(0,tau))*.94).normalized()
                    bunch(q,d*rnd(1.34,2.02),rnd(1.85,2.45))
        parts.append((sprays,FOL))
        ob = save(name,parts,level)
        assert len(ob.data.loop_triangles)<=((12000 if orchard else 8000),1500,150)[level], ob.name
    if name.endswith("A"):
        # Контроль A/B использует тот же ствол и точные объёмные листья первого чертежа.
        save(name[:-1]+"Blades",[(src[k],BARK) for k in ("Stock","Roots","Limbs","Shoots")]+
             [(src["Crown"],FOL,int(willow))],0,sample=True)


def grapevine(src):
    proxy = Part()
    segment(proxy,Vector((.056,0,-.12)),Vector((.056,0,1.62)),.109,.091,7)
    save("Vine",[(proxy,BARK)],None)
    for lod in range(3):
        green,wood = Part(),Part()
        parts = []
        if lod==0:
            parts = [(src[k],BARK) for k in ("Roots","Head","Bow")]
            parts += [(src[k],OAK) for k in ("Stickel","Bindings")]
            for path,r,sides in src["Shoots"].paths:
                if len(path)==5:
                    wood.rod(path,r,sides)
                    side = (path[1]-path[0]).cross(UP).normalized()
                    for i in (1,2,3):
                        turn = side if i%2 else -side
                        away = (path[i]-Vector((.1,0,path[i].z))).normalized()
                        card(green,9,path[i],away*.252+UP*.19+turn*.08,
                             UP.cross(away)*.33,.038)
                    continue
                d = (path[-1]-path[0]).normalized()
                side = UP.cross(d).normalized()
                card(green,8,path[0],d*.203-UP*.142,side*.205,.046)
        elif lod==1:
            parts = [(src["Stickel"],OAK)]
            segment(wood,ZERO,UP*.66,.043,.023)
            for path,_,_ in src["Shoots"].paths:
                if len(path)!=5:
                    continue
                segment(wood,path[0],path[-1],.012,.003,3)
                for j in range(3):
                    side = (path[1]-path[0]).cross(UP).normalized()
                    card(green,9,path[j],(path[j+1]-path[j]).normalized()*.58,side*.54)
        else:
            for i in range(3):
                card(green,10,Vector((.075,0,-.05)),UP*2.,radial(tau*i/3)*.84)
        ob = save("Vine",parts+[(wood,BARK),(green,FOL)],lod)
        assert len(ob.data.loop_triangles)<=(800,150,20)[lod]
    # Три куста на ячейку. Кромка тянется по уклону между крайними кольями.
    for percent in (0,12,24,36,48):
        row = Part()
        for a in (-1.,1.):
            card(row,11,Vector((0,0,-.175)),UP*2.15+Vector((0,a*.33,0)),
                 Vector((3.30,a*.48,3.30*percent/100)))
        save("VineRow"+(str(percent) if percent else ""),[(row,FOL)],2)


def mound():
    """Осыпь по краям, плоская полоса земли для рассады, развёртка в плане."""
    p = Part()
    gen = random.Random(SEED+74)
    rings = []
    for z,a,b in [(-.07,.597,1.197),(.012,.585,1.185),(.093,.51,1.12),
                  (.131,.446,1.047),(.14,.37,.998)]:
        row = []
        for j in range(40):
            t = j*tau/40
            x,y = cos(t),sin(t)
            # Скруглённый прямоугольник. Камни и борта отсутствуют.
            g = (x**8 + y**8)**(-.125)
            row.append((x*g*a-gen.uniform(.0,.032)*x,y*g*b-gen.uniform(.0,.037)*y,
                        z+gen.uniform(-.011,.011) if z<.14 else z))
        rings.append(row)
    p.loft(rings)
    p.uv = {i:[p.v[j][:2] for j in face] for i,face in enumerate(p.f)}
    return p


def vegetable(src):
    soil = mound()
    save("Bed",[(src["Ridge"],EARTH)],None)
    for lod in range(3):
        parts = [(soil if lod==0 else src["Ridge"],EARTH)]
        if lod==0:
            parts += [(src["Cabbage"],BARK),(src["Blades"],FOL,2),(src["Hearts"],FOL,3)]
        else:
            leaves = Part()
            for path,_,_ in src["Cabbage"].paths:
                for j in range(9 if lod==1 else 3):
                    d = radial(2.4*j)
                    card(leaves,14,path[1],d*.24+UP*(.24 if j<3 else .11),UP.cross(d)*.24)
            parts.append((leaves,FOL))
        save("Bed",parts,lod)
    for name,k in (("Bean",15),("Onion",7)):
        save(name,[(src["Ridge"],EARTH)],None)
        wobble = random.Random(SEED+k)
        for lod in range(3):
            patch = Part()
            for row in range(6):
                for i in range(3):
                    base = Vector((.30*(i-1)+wobble.uniform(-.046,.046),
                                   .35*(row-2.5)+wobble.uniform(-.043,.043),.127))
                    size = (.49 if k==15 else .35)*wobble.uniform(.74,1.19)
                    for j in range((3,2,1)[lod]):
                        side = radial(i*.2+row*.31+j*1.98)
                        away = radial(3*i+row+2.4*j)*(.125 if k==15 else .095)
                        card(patch,k,base,UP*size+away,side*(.35 if k==15 else .28),.042 if lod==0 else 0)
            save(name,[(soil if lod==0 else src["Ridge"],EARTH),(patch,FOL)],lod)
    for lod in (0,1):
        blades = Part()
        for i in range(5 if lod==0 else 2):
            stem = radial(i*2.4)
            seed = i==1
            card(blades,12+int(seed),stem*.092-UP*.039,UP*(.37 if seed else .27)+stem*.062,
                 radial(i*1.72+.48)*(.20 if seed else .323))
        save("Tuft",[(blades,FOL)],lod)


def hurdle():
    posts,wicker = Part(),Part()
    stations = [-.774,-.241,.224,.796]
    for i,x in enumerate(stations):
        q = Vector((x,0,0))
        segment(posts,q-UP*.25,q+UP*(1.025+.064*cos(1.9*i)),.042,.035,4)
    for k in range(12):
        line,radii = [],[]
        for j,x in enumerate([-.9,*stations,.9]):
            r = .029+.003*sin(k*7.9+j*.96)
            d = (-1)**(j+k)
            # Одинаковая высота на концах двух соседних пролётов.
            y = d*(.036+r) if 0<j<5 else 0.
            z = .063+.077*k+.034*sin(3.43*x+k*.34)*cos(x*tau/3.6)+.016*sin(k*1.35)
            line.append(Vector((x,y,z)))
            radii.append(r)
        wicker.rod(line,radii,3)
    ob = save("Hurdle",[(posts,OAK),(wicker,BARK)],0)
    assert len(ob.data.loop_triangles)/1.8<=250
    simple = Part()
    simple.loft([[ (x,-.06,-.08),(x,.06,-.08),(x,.06,.94),(x,-.06,.94)] for x in (-.90,.90)])
    bars = Part()
    for i in range(6):
        z = .076+.156*i
        segment(bars,Vector((-.9,0,z)),Vector((.9,0,z+.017)),.067,.061,3)
    save("Hurdle",[(bars,BARK),(posts,OAK)],1)
    # Даже с противоположной бровки рва видны просветы, а не стенка коллизии.
    far = Part()
    for x in (-.72,.23):
        segment(far,Vector((x,0.,-.12)),Vector((x,0.,1.04)),.064,.049,3)
    for i in range(4):
        z = .111+.238*i
        segment(far,Vector((-.9,0,z)),Vector((.9,0,z+.011)),.092,.088,3)
    save("Hurdle",[(far,BARK)],2)
    save("Hurdle",[(simple,BARK)],None)


def opened(r,water=False):
    """Только ходовая оболочка. Под водой продолжается откос до русла."""
    p = Part()
    xs = [-r.toe,r.toe] if water else r.x
    rows = []
    for s,heights in zip(STATIONS,r.rows):
        row = []
        for x,h in zip(xs,heights):
            # Переход от травы к глине гуляет по откосу. Новые узлы лежат
            # на том же профиле. Урез, подошва и стыки не сдвигаются.
            if r.wet and not water and x in (-r.toe,r.rim):
                side = -1 if x<0 else 1
                u = side*(r.toe+.62+.27*sin(s*2.35+side)+.12*cos(s*3.1))
                row.append((u,s,r.surface(s,u)))
            # К существующей сетке у двух временных обрезов дно сходит на нет.
            # При продолжении открытого русла эти два пандуса снимаются.
            capped = r.wet and abs(s)==10 and abs(x)<=r.toe
            row.append((x,s,(r.level(s) if water or capped else h)-r.origin))
        rows.append(p.verts(row))
    for j,(a,b) in enumerate(zip(rows,rows[1:])):
        for k in range(len(a)-1):
            face = (a[k],a[k+1],b[k+1],b[k])
            def uv(n,m):
                line = np.array([p.v[i] for i in rows[n][:m+1]])
                return STATIONS[n],np.linalg.norm(np.diff(line,axis=0),axis=1).sum()
            p.uv[len(p.f)] = [uv(j,k),uv(j,k+1),uv(j+1,k+1),uv(j+1,k)]
            p.f.append(face)
    return p


def mapped(part,r):
    p = Part()
    for x,s,h in part.v:
        east,south = r.point(s,x)
        p.v.append((east,-south,h+r.origin))
    p.f,p.uv,p.pieces = part.f,part.uv,part.pieces
    return p


def edge(src,r,name):
    pieces = {"Sod":GRASS,"Pins":OAK,"Weave":BARK,"Posts":OAK,"Fill":EARTH}
    parts = [(mapped(src[key],r),val) for key,val in pieces.items() if key in src]
    local = opened(r)
    soil = mapped(local,r)
    save(name,[(soil,EARTH)],None,stem="Ground")
    layers = [(soil,EARTH)]
    if r.wet:
        clay,turf,grass = Part(),Part(),Part()
        for i,face in enumerate(local.f):
            green = all(abs(local.v[j][0])>r.toe for j in face)
            part = turf if green else clay
            corners = [soil.v[j] for j in face]
            part.uv[len(part.f)] = [(x,-y) for x,y,z in corners] if green else local.uv[i]
            part.f.append(part.verts(corners))
        layers = [(clay,EARTH),(turf,GRASS)]
        # Пучки, а не одиночные иглы. Оставить промоины и открытые концы плетня.
        rnd = random.Random(SEED+331)
        for group in range(64):
            side = (-1)**group
            low = group%3==0
            center = rnd.uniform(-9.35,9.35)
            across = (r.toe+rnd.uniform(.21,.57) if low else rnd.uniform(r.rim-.42,r.rim+1.93))
            if side==1 and abs(center)<4.22 and low:
                across += .80
            for _ in range(4):
                s = center+rnd.uniform(-.37,.37)
                x = side*(across+rnd.uniform(-.13,.14))
                east,south = r.point(s,x)
                root = Vector((east,-south,r.origin+r.surface(s,x)-.049))
                height = rnd.uniform(.28,.50) if low else rnd.uniform(.18,.37)
                for j in range(2):
                    seed = j==1 and rnd.random()<(.73 if low else .27)
                    card(grass,12+int(seed),root,UP*height+radial(rnd.uniform(0,tau))*.079,
                         radial(1.37+.97*j+rnd.uniform(-.29,.29))*rnd.uniform(.21,.37))
    else:
        grass = mapped(src["Grasses"],r)
        for i in range(len(grass.f)):
            grass.uv[i] = [swatch(0,u,v) for u,v in [(0,.3),(0,.7),(1,.48)]]
    obs = [save(name,layers+parts+[(grass,FOL)],0,stem="Bank")]
    if r.wet:
        obs.append(save(name,[(mapped(opened(r,True),r),WATER)],0,stem="Water"))
    assert sum(len(o.data.loop_triangles) for o in obs)<=5000


def make_samples(apple,willow,vine,bed,dry,wet):
    scene = bpy.data.scenes.new("03_Game")
    scene.unit_settings.system = "METRIC"
    bpy.context.window.scene = scene
    for name,color in SWATCH.items():
        bpy.data.materials.new(name).diffuse_color = (*color,1.)
    for name,src,will,n in (("Apple",apple,False,3),("Willow",willow,True,2)):
        for i in range(n):
            if i:
                rng.seed(SEED+11*i+int(will))
                source = TreeParts()
                tree(source,will,i)
                src = source.parts
            grow(name+chr(65+i),src,will)
    grapevine(vine)
    vegetable(bed)
    hurdle()
    edge(dry,DITCH,"Ditch")
    edge(wet,STREAM,"Stream")
    runoff()
    pond()
    print("03_Game",len(scene.objects),"objects")
    for ob in scene.objects:
        if ob.type=="MESH" and ob.name.startswith("SM_"):
            print(ob.name,len(ob.data.loop_triangles),len(ob.data.materials))



def runoff():
    from survey import TOWN,drain,south_edge
    # Для выреза нужен фактический треугольник, не высота сглаженной карты.
    with bpy.data.libraries.load(str(TOWN/"Stadtmodell.blend"),link=False) as (_,src):
        src.objects = ["SM_Boden_Stadt"]
    base, = src.objects
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromPolygons([v.co for v in base.data.vertices],
                                [tuple(f.vertices) for f in base.data.loop_triangles],all_triangles=True)
    def terrain(q):
        pt,_,hit,_ = bvh.ray_cast((q[0],-q[1],50),(0.,0.,-1.))
        assert hit is not None
        return pt.z
    def point(q,h):
        return Vector((q[0],-q[1],h))
    soil,grass,water,sedges = Part(),Part(),Part(),Part()
    gen = random.Random(SEED+22)
    sections = list(drain())
    end = sections[-2][0]
    prev = None
    for s,p,n,h,w in sections:
        if w is None:
            xs = np.linspace(south_edge(s),2.2,10)
            levels = [terrain(p+x*n) for x in xs]
        else:
            xs = [south_edge(s),-1.1,-w-.19,-w,-w*.57,w*.57,w,w+.19,1.1,2.2]
            # В середине 10 колонок. У начального и конечного срезов столько же.
            levels = [terrain(p+x*n) for x in xs]
            assert min(levels[1],levels[-2])>h
            levels[2:-2] = [h+.037,h,h-.085,h-.085,h,h+.037]
            for side in (-1,1):
                for _ in range(7 if s>end-4 else 1):
                    if s<end-4 and gen.random()<.54:
                        continue
                    u = gen.uniform(.13,.74)
                    x = (w+.19)+(1.1-w-.19)*u
                    z = (h+.037)*(1-u)+levels[1 if side<0 else -2]*u
                    root = point(p+side*n*x,z-.044)
                    length = gen.uniform(.32,.68) if s>end-4 else gen.uniform(.22,.40)
                    for i in range(2):
                        card(sedges,13,root,UP*length,radial(i*1.6+gen.random())*.42)
        row = [point(p+x*n,z) for x,z in zip(xs,levels)]
        if prev is not None:
            before,last,old_w = prev
            def span(part,k,l,left,right):
                part.uv[len(part.f)] = [(before,left),(before,right),(s,right),(s,left)]
                part.f.append(part.verts([last[k],last[l],row[l],row[k]]))
            for k in range(9):
                span(soil if 2<=k<=6 else grass,k,k+1,xs[k],xs[k+1])
            if w is not None and old_w is not None:
                span(water,3,6,-w,w)
        prev = s,row,w
    data = base.data
    bpy.data.objects.remove(base,do_unlink=True)
    bpy.data.meshes.remove(data)
    shore = [(soil,EARTH),(grass,GRASS)]
    bank = save("Runoff",shore+[(sedges,FOL)],0,stem="Bank")
    channel = save("Runoff",[(water,WATER)],0,stem="Water")
    save("Runoff",shore,None)
    total = len(bank.data.loop_triangles)+len(channel.data.loop_triangles)
    print("Hadertor length",round(end,3),"triangles/m",round(total/end,2))
    assert total < 250*end


def pond():
    """В плоскости пруда +U в сторону перелива, глубина и глина у strassen."""
    from wette import ORIGIN, RIM, WETTE_H, verify
    verify()
    sheet,wood,herbs = Part(),Part(),Part()
    def point(q):
        return Vector((q[0]-ORIGIN[0],ORIGIN[1]-q[1],0.))
    sheet.verts([point(q)+UP*.035 for q in RIM[::-1]])
    sheet.f.append(list(range(len(RIM))))
    sheet.uv[0] = [(y,-x) for x,y,z in sheet.v]
    ob = save("WettePool",[(sheet,WATER)],0)
    assert abs(sum(t.area for t in ob.data.loop_triangles)-65.29)<1e-4
    a,b = map(point,RIM[4:6])
    along = (b-a).normalized()
    outside = UP.cross(along)
    # Изломанный верх, три доски одна над другой на заглублённых кольях.
    for i in range(7):
        q = a.lerp(b,(i+1)/8)-outside*.10
        side = along*.021*sin(i*3.)
        wood.rod([q-UP*.71,q-UP*.42,q+side+UP*(.312+.039*cos(i*2.7))],
                 [.011,.056,.046],7)
    for k in range(3):
        rings = []
        for j in range(8):
            c = a.lerp(b,.078+.844*j/7)-outside*.02+UP*(-.22+k*.161+.006*sin(j*2.2))
            rings.append([c+outside*x+UP*z for x,z in [(-.033,.008),(-.026,0),(.025,0),
                          (.033,.009),(.033,.15),(.021,.161),(-.026,.161),(-.033,.153)]])
        wood.loft(rings)
    rnd = random.Random(SEED+82)
    for j in range(15):
        q = a.lerp(b,rnd.uniform(.07,.93))+outside*rnd.uniform(.05,.17)-UP*.015
        for i in range(3):
            card(herbs,12+i%2,q,UP*rnd.uniform(.31,.52)+radial(i*2.1)*.075,
                 radial(i*2.1+j*.35)*.27)
    # Вытоптанный западный спуск и устья лотков остаются открытыми.
    for i,lo,hi in [(0,.08,.72),(1,.24,.92),(2,.03,.80),(3,.22,.85)]:
        u,v = map(point,RIM[i:i+2])
        for j in range(5):
            f = rnd.uniform(lo,hi)
            for _ in range(4):
                root = u.lerp(v,f+rnd.uniform(-.033,.033))-UP*.027
                for k in range(2):
                    card(herbs,12+int(k and j%2),root,UP*rnd.uniform(.16,.33)+radial(1.3*j)*.049,
                         radial(j+1.51*k+rnd.uniform(-.2,.2))*rnd.uniform(.13,.22))
    save("WetteEdge",[(wood,OAK),(herbs,FOL)],0)
