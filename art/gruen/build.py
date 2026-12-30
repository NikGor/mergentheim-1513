"""Собрать две учебные сцены и образцы для игры. Единицы — метры, +Z вверх.
tools/heavy.sh blender -t 4 -b --factory-startup --python-exit-code 1 -P art/gruen/build.py -- output.blend
"""
import math
import random
import sys
from math import cos, pi, sin, tau
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from survey import (BED, BED_HEIGHT, BED_LENGTH, BED_WIDTH, DITCH, GROUND, SLOPE,
                    STATIONS, STREAM, VINE, YARD)

SEED = 15130719
rng = random.Random(SEED)
UP = Vector((0, 0, 1))
COLORS = {
    "Stock": "79513a", "Branches": "ac7643", "Fine": "93653f", "Crown": "64844a",
    "Silver": "6f9582", "Bud": "95b868", "Ties": "c18437", "Stake": "b7824e",
    "Bed": "a57853", "Grass": "839754", "Ground": "c2a787", "Water": "52969f",
    "Turf": "78904f", "Backfill": "b4895d", "Roots": "654532", "Cane": "70442c",
}


def radial(theta):
    return Vector((cos(theta), sin(theta), 0.))


def point(line, pos):
    """Дробный номер узла на ломаной."""
    k = min(len(line) - 2, int(pos))
    return Vector(line[k]).lerp(Vector(line[k+1]), pos-k)


class Part:
    """Отдельная сетка на функцию. Компоненты внутри сетки могут быть разъединены."""
    def __init__(self):
        self.v, self.f = [], []
        self.paths, self.uv, self.pieces = [], {}, []

    def verts(self, points):
        start = len(self.v)
        self.v.extend(map(tuple, points))
        return list(range(start, len(self.v)))

    def loft(self, loops, caps=True):
        """Сечения в положительном обходе вокруг направления движения."""
        first = len(self.f)
        ids = [self.verts(row) for row in loops]
        u = 0.
        for a,b in zip(ids,ids[1:]):
            av,bv = (np.array([self.v[i] for i in ring]) for ring in (a,b))
            du = np.linalg.norm(av.mean(0)-bv.mean(0))
            v = 0.
            for k in range(len(a)):
                dv = (np.linalg.norm(av[k]-av[k-1])+np.linalg.norm(bv[k]-bv[k-1]))*.5
                self.uv[len(self.f)] = [(u,v),(u,v+dv),(u+du,v+dv),(u+du,v)]
                self.f.append((a[k-1],a[k],b[k],b[k-1]))
                v += dv
            u += du
        if caps:
            self.f.extend((ids[0][::-1], ids[-1]))
        self.pieces.append((first,len(self.f),caps))

    def rod(self, points, radii, sides=6):
        path = list(map(Vector, points))
        radii = [radii]*len(path) if isinstance(radii, (float, int)) else radii
        self.paths.append((path,radii,sides))
        n = (path[1]-path[0]).orthogonal().normalized()
        loops = []
        for j, (q, r) in enumerate(zip(path, radii, strict=True)):
            tangent = (path[min(j+1,len(path)-1)] - path[max(j-1,0)]).normalized()
            n = (n - tangent * n.dot(tangent)).normalized()
            side = tangent.cross(n)
            loops.append([q + (n*cos(tau*i/sides) + side*sin(tau*i/sides))*r for i in range(sides)])
        self.loft(loops)

    def mesh(self, name):
        data = bpy.data.meshes.new(name)
        data.from_pydata(self.v, [], self.f)
        if data.validate():
            raise ValueError(f"{name}: изменена геометрия при валидации")
        data.update()
        return data


def tint(ob, role):
    ob.color = tuple((int(COLORS[role][k:k+2],16)/255)**2.2 for k in (0,2,4)) + (1.,)


class Sample:
    def __init__(self, scene, name, xy, cite, offset):
        self.name = name
        self.xy = xy
        self.parts = {}
        self.col = bpy.data.collections.new("COL_" + name)
        self.col["source"] = cite
        scene.collection.children.link(self.col)
        self.offset = Vector(offset)

    def add(self, name, part, layer, role, lift=0):
        self.parts[name] = part
        label = f"SM_{self.name}_{name}"
        ob = bpy.data.objects.new(label, part.mesh(label))
        self.col.objects.link(ob)
        ob["sample"], ob["layer"], ob["function"] = self.name, layer, role
        ob["site_x"], ob["site_z"] = map(float, self.xy)
        ob["lift"] = lift
        tint(ob, role)
        ob.location = self.offset
        return ob


def basal(wood, roots, willow):
    """Корневая шейка, ствол и только крупные корневые лапы."""
    if willow:
        path = [(0,0,-.24), (0,0,.03), (.045,-.065,.36), (.16,-.04,1.10),
                (.14,.05,1.6), (.1,.04,1.85), (.11,.025,2.0), (.08,.02,2.10)]
        radii = [.3,.37,.265,.238,.243,.34,.36,.25]
    else:
        path = [(0,0,-.18), (0,0,.04), (-.03,.01,.32), (-.09,.025,.79),
                (.0,0,1.29), (.105,.04,1.61), (.14,.1,1.93), (.03,.12,2.16)]
        radii = [.2,.25,.165,.141,.129,.112,.09,.063]
    wood.rod(path, radii, 11)
    for i in range(7):
        a = i*tau/7 + rng.uniform(-.12,.12)
        length = rng.uniform(.86,1.34)
        base = .14 if willow else .1
        roots.rod([(.0,0,.21), radial(a)*.3+UP*.025, radial(a+.15)*.58-UP*.12,
                   radial(a-.17)*length-UP*rng.uniform(.25,.48)], [base*1.35,base,.054,.011], 7)
    return path


def blade(leaves, base, angle, reach, width, drop):
    """Сложенная вдоль жилки листовая пластина, открытая поверхность."""
    d = radial(angle)
    n = UP.cross(d)
    m = base + d*reach*.49 + UP*(drop*.42+.018)
    edge = (n+UP*rng.uniform(-.65,.65))*width*.5
    i,j,k,f,t = leaves.verts([base, m-edge, m-UP*width*.16, m+edge,
                              base+d*reach+UP*drop])
    leaves.f.extend([(i,j,k),(i,k,f),(k,j,t),(k,t,f)])


def apple_limbs(path, arms, twigs, leaves, form=0):
    # Три широких плеча и три более коротких выше них. Концы идут вверх к свету.
    for i, (deg, start, span, gain) in enumerate([
            (13,3.8,1.87,1.31), (142,4.0,1.76,1.46), (237,4.45,1.76,1.16),
            (69,4.9,1.42,1.70), (193,5.55,1.22,1.80), (313,6.45,1.48,1.78),
            (115,6.92,.55,2.12)]):
        if form:
            deg += rng.uniform(-17,17)
            span *= rng.uniform(.82,1.22)*(.90 if form==1 else 1.07)
            gain *= rng.uniform(.85,1.19)*(1.12 if form==1 else .79)
        a = math.radians(deg)
        root = point(path,start)
        line = [root + radial(a+bend)*span*x + UP*gain*z for x,z,bend in
                [(0.,0.,0.),(.19,.28,.09),(.5,.46,-.08),(.81,.64,-.01),(1.,1.,.04)]]
        arms.rod(line, [.092,.080,.055,.033,.012], 7)
        for j in range(6):
            q = point(line,.78 + j*.585)
            b = a + (-1)**j*rng.uniform(.90,1.63)
            d = radial(b)*rng.uniform(.30,.66)
            u = UP*rng.uniform(.35,.85)
            branch = [q, q + d*.42+u*.36, q+d*.9+u*.57, q+d+u]
            twigs.rod(branch, [.036,.023,.013,.005],5)
            for k in range(5):
                bud = point(branch, .5+k*.60)
                direction = b+(-1)**k*rng.uniform(.62,2.22)
                end = bud+radial(direction)*rng.uniform(.18,.37)+UP*rng.uniform(.04,.31)
                twigs.rod([bud,end],[.009,.003],4)
                for l in range(7):
                    blade(leaves, bud.lerp(end,.21+l*.13), direction+2.41*l,
                          rng.uniform(.113,.198),rng.uniform(.087,.132),rng.uniform(-.092,.082))


def willow_limbs(path, arms, twigs, leaves, form=0):
    for j in range(15):
        a = 2.4*j
        h = rng.uniform(2.1,3.3) - .50*(j%3)
        w = rng.uniform(.38,.82)+.48*(j%3)
        if form:
            h *= .72
            w *= 1.17
        base = point(path, rng.uniform(5.5,6.96))+radial(a)*rng.uniform(.04,.136)
        limb = [base+radial(a+bend)*x*w+UP*h*z for x,z,bend in
                [(0.,0.,0.),(.16,.27,.12),(.39,.61,-.04),(.70,.89,-.05),(1.,1.,.05)]]
        arms.rod(limb,[.059,.049,.034,.018,.005],6)
        for k in range(9):
            b = a + (-1)**k*rng.uniform(.4,1.72)
            start = point(limb,1.30 + .33*k)
            spread = radial(b)*rng.uniform(.33,.64)
            twig = [start, start+spread*.41+UP*.17, start+spread+UP*.17,
                    start+spread*1.21+UP*rng.uniform(-.43,.04)]
            twigs.rod(twig,[.012,.009,.005,.002],4)
            for l in range(16):
                blade(leaves, point(twig,.21+l*.184), b+(-1)**l*rng.uniform(.67,1.8),
                      rng.uniform(.104,.211),rng.uniform(.032,.058),rng.uniform(-.18,-.045))


def tree(sample, willow, form=0):
    wood, roots, arms, twigs, leaves = [Part() for _ in range(5)]
    path = basal(wood, roots, willow)
    (willow_limbs if willow else apple_limbs)(path, arms, twigs, leaves, form)
    sample.add("Roots", roots, 1, "Roots")
    sample.add("Stock", wood, 1, "Stock")
    sample.add("Limbs", arms, 2, "Branches", 1.65)
    sample.add("Shoots", twigs, 2, "Fine", 1.65)
    sample.add("Crown", leaves, 3, "Silver" if willow else "Crown", 5.32)

def hoop(part, pieces, h):
    """Петля по восьми опорным прямым действительного сечения, с небольшим натягом."""
    section = []
    for src in pieces:
        for face in src.f:
            for i,j in zip(face,face[1:]+face[:1]):
                a,b = src.v[i],src.v[j]
                if (a[2] <= h) != (b[2] <= h):
                    pt = Vector(a).lerp(Vector(b),(h-a[2])/(b[2]-a[2]))
                    if src is pieces[0] or h>1 or (pt.x>.10)==(h<.6):
                        section.append(pt)
    normals = [radial(i*tau/8) for i in range(8)]
    width = [max(p.dot(n) for p in section) for n in normals]
    loops = []
    for i,n in enumerate(normals):
        m = normals[i-1]
        def corner(d):
            q = width[i]+d
            return n*q + (m-n*m.dot(n))*((width[i-1]+d-q*m.dot(n))/(1-m.dot(n)**2))
        loops.append(part.verts([corner(.004)+UP*(h-.006),corner(-.001)+UP*h,corner(.009)+UP*(h+.006)]))
    first = len(part.f)
    for a,b in zip(loops,loops[1:]+loops[:1]):
        for i in range(3):
            part.f.append((a[i-1],a[i],b[i],b[i-1]))
    part.pieces.append((first,len(part.f),False))


def vine(sample):
    root, stock, stake, cane, ties, shoots, leaves = [Part() for _ in range(7)]
    for j in range(4):
        a = .84+j*pi/2
        root.rod([(0,0,.01), radial(a)*.10-UP*.17, radial(a+.1)*.28-UP*.38],
                 [.019,.013,.004],3)
    stock.rod([(0,0,-.12), (0,0,.06), (-.067,.014,.17), (-.037,.04,.32), (.009,0,.38)],
              [.031,.041,.039,.034,.044],6)
    ground = .1*SLOPE[0]
    stake.rod([(.1,0,ground+h) for h in (-.45,-.33,1.65)],[.003,.038,.032],6)
    arc = [(0,0,.37),(-.057,.006,.56),(.018,0,.74),(.039,-.062,.88),(.103,-.081,.935),
           (.203,-.058,.877),(.226,-.025,.71),(.164,.0,.50),(.158,.008,.42)]
    cane.rod(arc, [.023,.019,.016,.014,.013,.012,.011,.010,.008],4)
    for i,t in enumerate((.5, 1.65, 2.8, 4.3, 5.5, 6.7)):
        b = point(arc,t)
        direction = radial(pi+.06+i*(pi-.12)/5)
        stem = [b, b+direction*.108+UP*.19, Vector((.1,0,1.26))+direction*.058,
                Vector((.1,0,1.58))+direction*.175, Vector((.1,0,rng.uniform(1.63,1.9)))+direction*.245]
        shoots.rod(stem,[.011,.010,.009,.006,.002],3)
        for j in range(8):
            q = point(stem,.36+j*.51)
            d = (q-Vector((.1,0,q.z))).normalized()
            a = math.atan2(d.y,d.x)+(-1)**j*.85
            d,n = radial(a),radial(a+pi/2)
            petiole = q+d*.046+UP*.021
            shoots.rod([q,petiole],[.0035,.002],3)
            radius = rng.uniform(.066,.099)
            mid = petiole+d*radius*.83
            silhouette = [(0,0),(.03,-.69),(.46,-.54),(.83,-1.),(1.,-.51),(1.86,0),
                          (1.,.51),(.83,1.),(.46,.54),(.03,.69)]
            ids = leaves.verts([petiole+radius*(d*x+n*y-UP*(x*x*.31 + abs(y)*.24))
                                for x,y in silhouette])
            center = leaves.verts([mid])[0]
            leaves.f.extend((ids[j-1],ids[j],center) for j in range(len(ids)))
    for h in (.50,.74):
        hoop(ties,[stake,cane],h)
    hoop(ties,[stake,shoots],1.26)
    sample.add("Roots",root,1,"Roots")
    sample.add("Head",stock,1,"Stock")
    sample.add("Stickel",stake,1,"Stake")
    sample.add("Bow",cane,2,"Cane",1.58)
    sample.add("Shoots",shoots,2,"Branches",1.58)
    sample.add("Bindings",ties,2,"Ties",1.58)
    sample.add("Leaves",leaves,3,"Crown",3.29)


def bed(sample):
    ridge, stems, leaves, hearts = [Part() for _ in range(4)]
    def edge(z, inset):
        x,y = BED_WIDTH*.5-inset, BED_LENGTH*.5-inset
        return [(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    ridge.loft([edge(-.07,0),edge(0,0),edge(.10,.09),edge(BED_HEIGHT,.16)])
    for col in (-1,1):
        for row in (-.9,-.3,.3,.9):
            c = Vector((col*.266,row+.033*col,BED_HEIGHT))
            stems.rod([c-UP*.19,c,c+UP*.104],[.008,.026,.017],6)
            a = rng.uniform(0,tau)
            for i in range(13):
                d = radial(a + 2.4*i)
                side = UP.cross(d)
                open_leaf = i<8
                radius = rng.uniform(.201,.248) if open_leaf else rng.uniform(.079,.14)
                rise = rng.uniform(.09,.16) if open_leaf else rng.uniform(.18,.235)
                leaf = leaves if open_leaf else hearts
                base = c+UP*(.022 + .005*i)
                rows = []
                for t,width in [(0,.012),(.38,.057),(.74,.098),(.93,.086),(1.,.048)]:
                    m = base+d*radius*t + UP*(rise*(t if not open_leaf else sin(t*2.32))-.039*t)
                    rows.append(leaf.verts([m-side*width+UP*t*.04,m,m+side*width+UP*t*.035]))
                for u,v in zip(rows,rows[1:]):
                    leaf.f.extend([(u[0],v[0],v[1],u[1]),(u[1],v[1],v[2],u[2])])
    sample.add("Ridge",ridge,1,"Bed")
    sample.add("Cabbage",stems,2,"Stock",.42)
    sample.add("Blades",leaves,3,"Crown",1.04)
    sample.add("Hearts",hearts,3,"Bud",1.04)


def turf(r, sample):
    sod, pins = Part(), Part()
    # Одна оболочка с бороздами между пластами, без совпадающих стенок.
    for j in range(11):
        y = -3+j*.6
        line = []
        for i in range(6):
            x = r.toe+i*.5
            z = r.surface(y,x)
            line.append((x,y,z+.066))
            if i<5:
                mid = x+.25
                line.append((mid,y,r.surface(y,mid)+.078))
            if j<10 and i in (0,2,4):
                px,py = x+.40,y+.30
                h = r.surface(py,px)
                pins.rod([(px+.14,py,h-.17),(px-.04,py,h+.12)],[.009,.021],5)
        if not j:
            rows = []
        # Внизу один скат. Торцы получат веер при триангуляции.
        rows.append([(line[0][0],y,line[0][2]-.066),*line,(line[-1][0],y,line[-1][2]-.066)])
    sod.loft(rows)
    sample.add("Sod",sod,2,"Turf",2.4)
    sample.add("Pins",pins,2,"Stake",2.4)


def wattle(r, sample):
    pegs, weave, bank = Part(),Part(),Part()
    x = r.toe+.052
    for j in range(25):
        y = -3.60 + .30*j
        deep,rad = (.85,.034) if j%4 == 0 else (.34,.016)
        z = r.level(y)-r.origin
        pegs.loft([[(x+rad*scale*cos(tau*i/6),y+rad*scale*sin(tau*i/6),z+h) for i in range(6)]
                   for h,scale in [(-deep,.09),(-.19,1.),(.29+.018*sin(j),1.)]])
    # По три хлыста на ярус. Возвраты в откос в середине пролёта,
    # в соседних ярусах зазоры сдвинуты на один кол.
    for k in range(6):
        breaks = [0,8+k%2,16+k%2,25]
        for lo,hi in zip(breaks,breaks[1:]):
            y0,y1 = -3.60+.30*lo,-3.60+.30*(hi-1)
            line = [(x+.18,y0-.134)]
            for j in range(lo,hi):
                y = -3.60+.30*j
                dx = (-1)**(j+k)*(.049 if j%4==0 else .031)
                step = .052 if j%4==0 else .026
                line.extend([(x+dx,y-step),(x+dx,y+step)])
            line.append((x+.18,y1+.134))
            weave.loft([[(u+.016*cos(tau*i/4),v,r.level(v)-r.origin+.007+.037*k-.016*sin(tau*i/4))
                         for i in range(4)] for u,v in line])
    bank.loft([[(x,y,r.surface(y,x)), (x,y,r.surface(y,x)+.16), (x+.23,y,r.surface(y,x+.23))]
               for y in np.arange(-3.7,3.8,.74)])
    sample.add("Posts",pegs,2,"Stock",1.8)
    sample.add("Weave",weave,2,"Branches",1.8)
    sample.add("Fill",bank,2,"Backfill",1.8)


def reach(r, sample):
    ground, water, grass = Part(), Part(), Part()
    # Нормаль замкнутого обхода среза направлена вдоль +Y.
    ground.loft([[(-8,t,-1.35)] + [(x,t,z-r.origin) for x,z in zip(r.x,row)] + [(8,t,-1.35)]
                 for t,row in zip(STATIONS,r.rows)])
    sample.add("Cut",ground,1,"Ground")
    if r.wet:
        for t in STATIONS:
            a,b = water.verts([(-r.toe,t,r.level(t)-r.origin),(r.toe,t,r.level(t)-r.origin)])
            if a:
                water.f.append((a-2,b-2,b,a))
        sample.add("Level",water,3,"Water",4.4)
        wattle(r,sample)
    else:
        turf(r,sample)
    for _ in range(70):
        side = rng.choice([-1,1])
        x = side*rng.uniform(r.rim+.03,r.rim+1.1)
        y = rng.uniform(-9.80,9.80)
        for j in range(rng.randint(4,8)):
            q = Vector((x,y,r.surface(y,x)-.018))
            d = radial(rng.uniform(0,tau))
            edge = UP.cross(d)*.016
            grass.f.append(grass.verts([q-edge,q+edge,q+d*rng.uniform(.04,.18)+UP*rng.uniform(.12,.32)]))
    sample.add("Grasses",grass,3,"Grass",3.95)


def aim(cam, target, azimuth, elevation, width):
    a,e = math.radians(azimuth), math.radians(elevation)
    ray = Vector((sin(a)*cos(e),-cos(a)*cos(e),sin(e)))
    cam.location = Vector(target) + ray*48.
    cam.rotation_euler = (-ray).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale = width


def setup(scene, center, angle, elevation, width):
    scene.unit_settings.system = "METRIC"
    scene["seed"] = SEED
    scene["source"] = "Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0. План и DGM изменены. 1513 C."
    cam = bpy.data.objects.new("Camera_"+scene.name,bpy.data.cameras.new(scene.name))
    scene.collection.objects.link(cam)
    cam.data.type = 'ORTHO'
    aim(cam,center,angle,elevation,width)
    scene.camera = cam
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = 1500, 900
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = True
    scene.view_settings.view_transform = "Standard"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.display.render_aa = "8"
    shade(scene.display.shading)


def shade(shading):
    shading.light = 'STUDIO'
    shading.color_type = "OBJECT"
    shading.show_object_outline = False
    shading.show_cavity = True
    shading.cavity_type = "WORLD"
    shading.curvature_ridge_factor = 1.15
    shading.curvature_valley_factor = 1.35
    shading.show_specular_highlight = False


def explode(scene, target, azimuth, elevation, width):
    """1 и 65 — те же объекты. Двигаем только целые части, без изменения масштаба."""
    scene.frame_start, scene.frame_end = 1, 65
    for frame, title in ((1,"Assembled"),(33,"Layers"),(65,"Exploded")):
        scene.timeline_markers.new(title, frame=frame)
    for ob in scene.objects:
        if ob.type != "MESH" or not ob["lift"]:
            continue
        ob.keyframe_insert(data_path="location",frame=1,index=2)
        ob.location.z += ob["lift"]
        ob.keyframe_insert(data_path="location",frame=65,index=2)
    cam = scene.camera
    for frame in (1,65):
        if frame == 65:
            aim(cam,target,azimuth,elevation,width)
        cam.keyframe_insert(data_path="location",frame=frame)
        cam.data.keyframe_insert(data_path="ortho_scale",frame=frame)
    scene.frame_set(1)


def main():
    out = Path(sys.argv[sys.argv.index("--")+1]).resolve()
    if out.exists():
        raise FileExistsError("Для сборки укажи свободный путь в рабочем каталоге")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    plants = bpy.context.scene
    plants.name = "01_Growth"
    apple = Sample(plants,"Apple",YARD,"L40 block-13. C",(-5.,0,0))
    tree(apple,False)
    willow = Sample(plants,"Willow",STREAM.point(0,-6.5),"L20 wachbach. C",(.8,0,0))
    tree(willow,True)
    grape = Sample(plants,"Vine",VINE[:2],"L10 weinberge-nord. C",(4.27,0,0))
    vine(grape)
    plot = Sample(plants,"Bed",BED,"L40 block-13. C",(6.43,0,0))
    bed(plot)
    setup(plants,(-.35,0,2.1),12,16,17.3)
    banks = bpy.data.scenes.new("02_Banks")
    dry = Sample(banks,"Ditch",DITCH.center,"L20 stadtgraben. C",(-9.4,0,0))
    wet = Sample(banks,"Stream",STREAM.center,"L20 wachbach. C",(9.4,0,0))
    reach(DITCH,dry)
    reach(STREAM,wet)
    # Образец на западной бровке, с общей сеткой и самостоятельной привязкой.
    tree_site = Vector((9.4-6.5,0,STREAM.surface(0,-6.5)))
    copy = bpy.data.collections.new("COL_WillowSite")
    banks.collection.children.link(copy)
    for ob in willow.col.objects:
        placed = ob.copy()
        placed.name = ob.name.replace("Willow","WillowSite")
        placed["sample"] = "WillowSite"
        placed.location = tree_site
        placed["lift"] = 4.4
        copy.objects.link(placed)
    setup(banks,(0,0,1.3),16,28,43.)
    explode(plants,(-.35,0,5.2),12,16,22.8)
    explode(banks,(0,0,3.8),16,28,47.)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                shade(space.shading)
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = "CAMERA"
                space.region_3d.view_camera_zoom = 10
    for scene in (plants,banks):
        print(scene.name, len(scene.objects), "objects",
              sum(len(o.data.loop_triangles) for o in scene.objects if o.type=="MESH"), "triangles")
    from game_mesh import make_samples
    make_samples(apple.parts,willow.parts,grape.parts,plot.parts,dry.parts,wet.parts)
    bpy.context.window.scene = plants
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)


if __name__ == "__main__":
    main()
