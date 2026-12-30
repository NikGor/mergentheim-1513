"""Местные варианты утвари. Blender, в метрах. Лицевая сторона по −Y."""
import sys
from pathlib import Path
from math import atan2, cos, sin, tau
from random import Random
import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'geraete'))
sys.dont_write_bytecode = True
from game_mesh import asset, OAK, BOARD, NEW, IRON, STRAW, COLORS
from parts import loft
from small import bench, wood, barrel

COLORS.update(MAT_Limestone='90897b', MAT_Earth='493422')


def seat(m, variant):
    """Боковины, опорные башмаки и шипы штатной лавки. Сиденья на 1, 2 и 3 доски."""
    box = m.box

    def joinery(p, size, *args, **kw):
        if size[2] == .056 and m.lod < 2:
            n = variant + 1
            for i in range(n):
                y = .37*((i+.5)/n-.5)
                box((0, y, .442), (1.68-.012*(i%2), .37/n-.002, .056),
                    NEW if variant == 2 and i == 0 else BOARD, age=.33+.2*i)
        elif size[2] == .414 and variant and m.lod == 0:
            # Две ножки из расколотой боковины, вырез под сводом.
            x = p[0]
            box((x, 0, .32), (.064, .32, .188))
            for s in (-1, 1):
                box((x, s*.104, .113), (.064, .112, .226))
        else:
            box(p, size, *args, **kw)

    m.box = joinery
    bench(m)
    if m.lod == 0:
        for x in (-.638, .638):
            for y in (-.104, .104):
                m.bar((x,y,.408), (x,y,.472), .012, OAK, 8)
            box((x,0,.398), (.107,.33,.041), OAK)
            if variant:
                box((x,0,.204), (.062,.11,.056))
        if variant == 2:
            for x in (-.638,.638):
                m.bar((x,0,.23),(x*.59,0,.426),.035,OAK,5)


def hollow(m):
    """Целая колода с глухими торцами. Выемка заканчивается за 8 см до спила."""
    if m.lod < 0:
        m.box((0,0,.265),(1.836,.54,.53))
        return
    rng = Random(31)
    # Поперечные опоры с полукруглым седлом.
    for x in (-.58,.58):
        foot = [(-.283,0),(.283,0),(.226,.212),(.184,.205),(.09,.137),
                (0,.12),(-.09,.137),(-.184,.205),(-.226,.212)]
        m.add(loft([[(x*(1.12-.63*z)+i,y,z) for y,z in foot] for i in (-.086,.086)]),
              BOARD,1,wet=.47)
        if m.lod == 0:
            m.bar((x*1.07,-.267,.093),(x*1.07,-.22,.093),.017,NEW,9)
    start = len(m.geos)
    n = (18,10,6)[m.lod]
    outer = [(.278*cos(2.404+4.617*j/n),.396+.279*sin(2.404+4.617*j/n)) for j in range(n+1)]
    # Горизонтальные кромки, наружная поверхность с продольными гранями коры.
    outer[0],outer[-1] = (-.218,.531),(.218,.531)
    rows = (13,6,2)[m.lod]
    rim = []
    stations = [-cos(i*tau*.5/rows) for i in range(rows+1)]
    for i in range(rows+1):
        t = stations[i]
        x = .918*t
        rim.append([(x+.046*y-.035*(z-.3),y*(.98-.039*t+.019*sin(i))+.004*cos(i*.54),
                     min(.53,z)+rng.uniform(-.009,.009)) for y,z in outer])
    pts,fs = loft(rim)
    # Удаляем крышку колоды, оставляем сплошные торцы и настил по обе стороны чаши.
    faces = [f for k,f in enumerate(fs[:-2]) if k%(n+1)!=n]+fs[-2:]
    m.add((pts,faces),OAK,0,wet=.42,age=.67,tone=1.09)
    inner = [(-.174,.53),(-.185,.454),(-.185,.415),(-.183,.393),(-.169,.31),
             (-.123,.242),(-.061,.207),(.058,.205),(.12,.238),(.165,.31),
             (.183,.393),(.185,.415),(.185,.454),(.174,.53)]
    cuts = []
    for i in range(rows+1):
        t = stations[i]
        x = .835*t
        w = (1-.76*abs(t)**10)**.5
        cuts.append([(x,y*w+rng.uniform(-.008,.008),z+rng.uniform(-.006,.006)) for y,z in inner])
    for i in range(rows):
        for j in range(len(inner)-1):
            if m.lod and 3<=j<10:
                continue
            dark = j in (2,10)
            quad = [cuts[i][j],cuts[i][j+1],cuts[i+1][j+1],cuts[i+1][j]]
            m.add((quad,[(0,1,2,3)]),BOARD,0,wet=.96 if j not in (0,12) else .55,
                  soot=.72 if dark else .15,age=.45)
        for j in (0,-1):
            lip = [rim[i][j],rim[i+1][j],cuts[i+1][j],cuts[i][j]]
            m.add((lip,[(0,1,2,3)]),BOARD,0,wet=.38,tone=1.16)
    for i in (0,-1):
        m.add((cuts[i],[tuple(range(len(inner)))]),BOARD,0,wet=.74)
        lip = [rim[i][0],rim[i][-1],cuts[i][-1],cuts[i][0]]
        m.add((lip,[(0,1,2,3)]),BOARD,0,wet=.38,tone=1.18)
    # Общие рёбра позволяют пересчитать нормали выемки вместе с наружной стороной.
    indices = {}
    surfaces = []
    for vertices, polygons in m.geos[start:]:
        ids = [indices.setdefault(pt,len(indices)) for pt in vertices]
        surfaces.extend(tuple(ids[i] for i in f) for f in polygons)
    m.geos[start:] = [(list(indices),surfaces)]
    water = [[(.836*t,s*.195*(1-.76*abs(t)**10)**.5,.395) for s in (-1,1)] for t in stations]
    m.add(([v for pair in water for v in pair],[(j,j+2,j+3,j+1) for j in range(0,rows*2,2)]),
          'MAT_Water',wet=1.)


def guard(m, side):
    if m.lod < 0:
        m.box((0,0,.3),(.29,.29,.60))
        return
    rng = Random(23+side)
    n = (19,10,6)[m.lod]
    profile = [(-.11,.16),(.05,.163),(.16,.15),(.24,.147),(.31,.142),
               (.37,.138),(.421,.119),(.463,.085),(.484,.047),(.491,.018)]
    rings = []
    for z,r in profile[::(1,2,3)[m.lod]]:
        ring = []
        for i in range(n):
            a = tau*i/n
            # Незначительная забоина со стороны колеса, наклон к стене.
            dx = r*cos(a)
            if .15 < z < .38 and dx*side < -.085 and sin(a)<.16:
                dx = -side*min(abs(dx),.096 if z == .24 else .119)
            ring.append((dx+rng.uniform(-.009,.009), r*sin(a)+.11*z,
                         z*(1.274+.045*side)+rng.uniform(-.007,.007)))
        rings.append(ring)
    m.add(loft(rings), 'MAT_Limestone', 0, age=.76, wet=.32)
    create = m.create

    def surface(name):
        mesh = create(name)
        for f in mesh.polygons:
            f.use_smooth = f.center.z > .32 or f.center.z < .15
        for loop, w in zip(mesh.loops, mesh.color_attributes['Wear'].data):
            z = mesh.vertices[loop.vertex_index].co.z
            mesh.uv_layers["Piece"].data[loop.index].uv = (1.23,2.38)
            w.color = (max(0,min(.82,.84-4*z)), 0, max(0,.41-2*z), .13)
        return mesh
    m.create = surface


def heap(m):
    if m.lod < 0:
        m.box((0,0,.17),(1.24,.81,.34))
        return
    rng = Random(1513)
    rings = []
    n = (27,14,9)[m.lod]
    for r in ([1.04,1,.84,.71,.60,.48,.31,.16,.05] if m.lod == 0 else [1,.75,.35,.1]):
        ring = []
        for j in range(n):
            a = tau*j/n
            t = r*(1+.064*sin(5*a)+.048*cos(3*a)+rng.uniform(-.055,.055))
            h = .51*(1-r**1.5)+rng.uniform(-.053,.048)
            ring.append((.78*t*cos(a)+.18*(1-r),.475*t*sin(a),h if r<1 else -.07))
        rings.append(ring)
    m.add(loft(rings),'MAT_Earth',0,wet=.75,soot=.29)
    if m.lod == 0:
        for _ in range(192):
            i = rng.randrange(1,len(rings)-1)
            j = rng.randrange(n)
            a,b,c = rings[i][j],rings[i+1][j],rings[i][j-1]
            u = rng.random()
            p = tuple(u*v+(1-u)*w for v,w in zip(a,c))
            q = tuple(.77*v+.23*w for v,w in zip(b,c))
            x,y,z = p
            dx,dy,dz = q
            angle = rng.uniform(0,tau)
            u,v = .059*cos(angle),.059*sin(angle)
            m.add(([(x,y,z),(x+.009,y+.002,z+.013),(dx+.009,dy,dz+.036),
                    (dx,dy,dz+.029),(dx+u,dy+v,dz+.058)],
                   [(0,1,2,3),(3,2,4)]),STRAW,0,wet=.14)
        create = m.create

        def wet_ground(name):
            mesh = create(name)
            for face in mesh.polygons:
                straw = mesh.materials[face.material_index].name == STRAW
                shade = rng.uniform(1.06,1.23) if straw else rng.uniform(.72,1.09)
                for i in face.loop_indices:
                    mesh.uv_layers['Piece'].data[i].uv = (shade,2.1)
            return mesh
        m.create = wet_ground


def rack(m):
    """Начало отсчёта у нижней полки. Зацепы на шестах развернуты от лестницы."""
    if m.lod < 0:
        m.box((0,0,.54),(4.51,.22,1.08))
        return
    for s in (-1,1):
        m.box((0,0,.784+s*.232),(4.51,.073,.072),BOARD)
        for z in (0,.214,.485):
            x = s*1.52
            m.box((x,0,z),(.062,.26,.058))
            if m.lod == 0:
                m.box((x,-.108,z+.049),(.058,.04,.103))
        m.box((s*1.52,.092,.249),(.087,.077,.64))
    for j in range(15):
        if m.lod == 2 and j%2:
            continue
        x = (j-7)*.285
        m.bar((x,0,.519),(x,0,1.054),.023,OAK,(8,5,4)[m.lod])
    for s,z in ((1,.064),(-1,.278)):
        m.bar((-s*1.86,0,z),(s*1.87,0,z),.035,BOARD,7)
        if m.lod == 2:
            continue
        m.bar((s*1.73,0,z),(s*1.95,0,z),.041,IRON,7)
        arc = [(s*(1.93+.156*sin(i*.36)),0,z-.147*(1-cos(i*.36))) for i in range(7)]
        for a,b in zip(arc,arc[1:]):
            m.bar(a,b,.021,IRON,6)
        m.bar(arc[-1],(s*1.98,0,z-.322),.014,IRON,5)


def fitted(batch, draw):
    """Узкие варианты исходных заготовок без изменения высоты и числа обручей."""
    draw(batch)
    make = batch.create

    def build(key):
        mesh = make(key)
        for v in mesh.vertices:
            if 'Barrel' in key:
                v.co.x *= .891
                v.co.y *= .891
            elif 'Wood' in key:
                v.co.y *= .81
                if 'Garden' in key:
                    v.co.x, v.co.y = -v.co.x, -v.co.y
            elif 'Dung' in key:
                v.co.y *= .54
        mesh.update()
        if batch.lod >= 0 and 'Trough' in key:
            uv = mesh.uv_layers['UVMap'].data
            piece = mesh.uv_layers['Piece'].data
            wear = mesh.color_attributes['Wear'].data
            for f in mesh.polygons:
                mat = mesh.materials[f.material_index].name
                for i in f.loop_indices:
                    p = mesh.vertices[mesh.loops[i].vertex_index].co
                    if 'Trough' in key and mat == OAK and abs(f.normal.x)<.8:
                        # Одна развёртка вдоль колоды без смещения рисунка по секциям.
                        uv[i].uv = (p.x,.28*atan2(p.y,.396-p.z))
                        piece[i].uv = (1.11,2.52)
                        f.use_smooth = True
        return mesh
    m.create = surface


def heap(m):
    if m.lod < 0:
        m.box((0,0,.17),(1.24,.81,.34))
        return
    rng = Random(1513)
    rings = []
    n = (27,14,9)[m.lod]
    for r in ([1.04,1,.84,.71,.60,.48,.31,.16,.05] if m.lod == 0 else [1,.75,.35,.1]):
        ring = []
        for j in range(n):
            a = tau*j/n
            t = r*(1+.064*sin(5*a)+.048*cos(3*a)+rng.uniform(-.055,.055))
            h = .51*(1-r**1.5)+rng.uniform(-.053,.048)
            ring.append((.78*t*cos(a)+.18*(1-r),.475*t*sin(a),h if r<1 else -.07))
        rings.append(ring)
    m.add(loft(rings),'MAT_Earth',0,wet=.75,soot=.29)
    if m.lod == 0:
        for _ in range(192):
            i = rng.randrange(1,len(rings)-1)
            j = rng.randrange(n)
            a,b,c = rings[i][j],rings[i+1][j],rings[i][j-1]
            u = rng.random()
            p = tuple(u*v+(1-u)*w for v,w in zip(a,c))
            q = tuple(.77*v+.23*w for v,w in zip(b,c))
            x,y,z = p
            dx,dy,dz = q
            angle = rng.uniform(0,tau)
            u,v = .059*cos(angle),.059*sin(angle)
            m.add(([(x,y,z),(x+.009,y+.002,z+.013),(dx+.009,dy,dz+.036),
                    (dx,dy,dz+.029),(dx+u,dy+v,dz+.058)],
                   [(0,1,2,3),(3,2,4)]),STRAW,0,wet=.14)
        create = m.create

        def wet_ground(name):
            mesh = create(name)
            for face in mesh.polygons:
                straw = mesh.materials[face.material_index].name == STRAW
                shade = rng.uniform(1.06,1.23) if straw else rng.uniform(.72,1.09)
                for i in face.loop_indices:
                    mesh.uv_layers['Piece'].data[i].uv = (shade,2.1)
            return mesh
        m.create = wet_ground


def rack(m):
    """Начало отсчёта у нижней полки. Зацепы на шестах развернуты от лестницы."""
    if m.lod < 0:
        m.box((0,0,.54),(4.51,.22,1.08))
        return
    for s in (-1,1):
        m.box((0,0,.784+s*.232),(4.51,.073,.072),BOARD)
        for z in (0,.214,.485):
            x = s*1.52
            m.box((x,0,z),(.062,.26,.058))
            if m.lod == 0:
                m.box((x,-.108,z+.049),(.058,.04,.103))
        m.box((s*1.52,.092,.249),(.087,.077,.64))
    for j in range(15):
        if m.lod == 2 and j%2:
            continue
        x = (j-7)*.285
        m.bar((x,0,.519),(x,0,1.054),.023,OAK,(8,5,4)[m.lod])
    for s,z in ((1,.064),(-1,.278)):
        m.bar((-s*1.86,0,z),(s*1.87,0,z),.035,BOARD,7)
        if m.lod == 2:
            continue
        m.bar((s*1.73,0,z),(s*1.95,0,z),.041,IRON,7)
        arc = [(s*(1.93+.156*sin(i*.36)),0,z-.147*(1-cos(i*.36))) for i in range(7)]
        for a,b in zip(arc,arc[1:]):
            m.bar(a,b,.021,IRON,6)
        m.bar(arc[-1],(s*1.98,0,z-.322),.014,IRON,5)


def fitted(batch, draw):
    """Узкие варианты исходных заготовок без изменения высоты и числа обручей."""
    draw(batch)
    make = batch.create

    def build(key):
        mesh = make(key)
        for v in mesh.vertices:
            if 'Barrel' in key:
                v.co.x *= .891
                v.co.y *= .891
            elif 'Wood' in key:
                v.co.y *= .81
                if 'Garden' in key:
                    v.co.x, v.co.y = -v.co.x, -v.co.y
            elif 'Dung' in key:
                v.co.y *= .54
        mesh.update()
        if batch.lod >= 0 and 'Trough' in key:
            uv = mesh.uv_layers['UVMap'].data
            piece = mesh.uv_layers['Piece'].data
            wear = mesh.color_attributes['Wear'].data
            for f in mesh.polygons:
                mat = mesh.materials[f.material_index].name
                for i in f.loop_indices:
                    p = mesh.vertices[mesh.loops[i].vertex_index].co
                    if 'Trough' in key and mat == OAK and abs(f.normal.x)<.8:
                        # Одна развёртка вдоль колоды без смещения рисунка по секциям.
                        uv[i].uv = (p.x,.28*atan2(p.y,.396-p.z))
                        piece[i].uv = (1.11,2.52)
                        f.use_smooth = True
                    elif 'Wood' in key and mat == NEW and abs(f.normal.y)>.82:
                        piece[i].uv = (1.23,4.27)
                        wear[i].color = (0,0,0,.01)
        return mesh
    batch.create = build


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.name = 'Dinge'
for i,(name,fn) in enumerate([
    ('BenchRope',lambda m: seat(m,0)), ('BenchBroom',lambda m: seat(m,1)),
    ('BenchTurner',lambda m: seat(m,2)), ('WoodVine',wood),
    ('WoodGarden',wood), ('GuardN',lambda m: guard(m,1)),
    ('GuardS',lambda m: guard(m,-1)), ('Dung',heap), ('FireRack',rack),
    ('BarrelNarrow',barrel),('FireBarrelNarrow',lambda m: barrel(m,True)),('TroughShortFeet',hollow)]):
    asset(name,((i%3)*5,(i//3)*2,0),lambda m: fitted(m,fn),(1500,850,300))
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'Dinge.blend'),compress=True)
