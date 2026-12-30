"""Формы после листа 64. Изолированные макеты, без импорта и записи рабочих сцен."""
import math
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from gate_plan import GATES, SHIFT, OUTER, RADIUS, axis, site
from mesh import Batch, V, frame
from arches import locus

# Значения тона для читаемости разрезов в макете, без покрытий и UV.
CLAY, ROOF, FRAME, HOLE, FIG, GROUND, DECK, WATER = range(8)
TONES = [.69, .27, .106, .024, (.58,.06,.02), .55, .305, (.26,.37,.40)]


def solidify(b):
    mesh = bpy.data.meshes.new(b.name)
    mesh.from_pydata(b.pts, [], b.faces)
    assert not mesh.validate(), b.name
    ob = bpy.data.objects.new(b.name, mesh)
    bpy.context.scene.collection.objects.link(ob)
    for i, tone in enumerate(TONES):
        mat = bpy.data.materials.get('Study'+str(i)) or bpy.data.materials.new('Study'+str(i))
        mat.diffuse_color = (*(tone if isinstance(tone, tuple) else (tone, tone*.96, tone*.88)), 1)
        mat.use_nodes = True
        shader = mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Base Color'].default_value = mat.diffuse_color
        shader.inputs['Roughness'].default_value = .95
        mesh.materials.append(mat)
    for p, tag in zip(mesh.polygons, b.tags):
        p.material_index = tag[0]
    print(b.name, len(mesh.loop_triangles), 'треугольников', flush=True)
    return ob


def house(b, x, width, y, top, radius, base=0., pointed=False):
    """Проезд сквозной. У южной башни сохраняется стрела полевой арки."""
    r = radius
    for a,c in ((x-width/2, x-r), (x+r, x+width/2)):
        b.box((a,c), y, (base-.24, top), CLAY)
    points = [locus(r, base+(2.65 if r >= 1.62 else 2.85), j/12-1,
                    .76 if pointed else 0.) for j in range(25)]
    b.profile([(x+u,z) for u,z in points]+[(x+r,top),(x-r,top)], y, CLAY)


def roof(b, half, depth, eave, peak, hip=0., clip=0.):
    """Конёк по X. clip задаёт перепад полувальмы от конька до обреза щипца."""
    a, d = half+.22, depth/2+.24
    r = a-hip
    for s in (-1, 1):
        outline = [(x,s*d,eave) for x in (-a,a)]
        if clip:
            cut = d*clip/(peak-eave)
            outline += [(a,s*cut,peak-clip),(r,0,peak),(-r,0,peak),(-a,s*cut,peak-clip)]
        else:
            outline += [(r,0,peak),(-r,0,peak)]
        b.solid(outline, [(x,y,z-.16) for x,y,z in outline], ROOF)
        if hip:
            cut = d*clip/(peak-eave) if clip else d
            z = peak-clip if clip else eave
            face = [(s*a,y,z) for y in (-cut,cut)]+[(s*r,0,peak)]
            b.solid(face, [(x,y,h-.16) for x,y,h in face], ROOF)
    # Щипец или заполнение под вальмой.
    cut = d*clip/(peak-eave) if clip else 0
    side = [(-depth/2,eave),(depth/2,eave),(depth/2,eave+.18)]
    side += [(cut,peak-clip-.14),(-cut,peak-clip-.14)] if clip else [(0,peak-.14)]
    if not hip or clip:
        side += [(-depth/2,eave+.18)]
        b.solid(*[[(x,y,z) for y,z in side] for x in (-half,half)],CLAY)
    else:
        b.box((-half,half),(-depth/2,depth/2),(eave-.19,eave),CLAY)


def pane(b, x, y, z, width=.24, height=.77):
    # Обозначение положения отверстия в плоскости пробы.
    b.box((x-width/2,x+width/2),(y-.016,y+.016),(z,z+height),HOLE)


def figure(b, x, y, base):
    def p(u,v,h):
        return x+u,y+v,base+h
    for s in (-1,1):
        b.rod(p(.1*s,0,.81),p(.135*s,.077*s,.045),.092,FIG,end=.061)
        b.rod(p(.135*s,.077*s,.055),p(.135*s,.077*s+.14,.055),.067,FIG)
        b.rod(p(.2*s,0,1.35),p(.268*s,-s*.13,.81),.074,FIG,end=.047)
    b.rod(p(0,0,.73),p(0,0,1.37),.18,FIG,10,end=.22)
    b.rod(p(0,0,1.37),p(0,0,1.49),.22,FIG,10,end=.08)
    b.rod(p(0,0,1.47),p(0,0,1.65),.082,FIG,10,end=.127)
    b.rod(p(0,0,1.65),p(0,0,1.75),.127,FIG,10,end=.056)


def timber(b, half, depth, z, h, west):
    """Один ярус. Раскосы по крайним полям, поперечины в местах постов."""
    stop = b.mat.copy()
    b.box((-half,half),(-depth/2,depth/2),(z,h),CLAY)
    for j in range(4):
        b.mat = stop @ frame((0,0,0), math.pi/2*j)
        a,d = (half,depth/2) if j%2 == 0 else (depth/2,half)
        y = (d-.13,d+.025)
        posts = [-a+.10,-.58*a,.18,.51*a,a-.1]
        for t in (z+.12,z+1.39,h-.12):
            b.box((-a,a),y,(t-.105,t+.105),FRAME)
        for u in posts:
            b.box((u-.095,u+.095),y,(z,h),FRAME)
        for i in (0,3):
            u,v = posts[i],posts[i+1]
            for f,g in ((u,v),(v,u)):
                b.beam((f,d-.067,z+.19),(g,d-.067,h-.19),.19,.165,FRAME)
        if j==0 and west:
            for x in (-1.79,-1.23,.81,1.36):
                pane(b,x,d,z+1.54,.36,.78)
        else:
            for u in (-.99,.75) if j==3 else (-.85,):
                pane(b,u,d,z+1.54,.38,.72)
    b.mat = stop


def tower(b, key):
    name, width, depth, h, peak, r, mid = GATES[key]
    foot = h-3.15 if key in 'MH' else h
    house(b,0,width-2*abs(mid),(0,depth),foot,r,pointed=key=='O')
    if mid:
        b.box((mid-width/2,-width/2-mid),(0,depth),(-.24,foot),CLAY)
    b.mat = frame((mid,depth/2,0))
    a,d = width/2,depth/2
    if key=='O':
        for x,z,w in ((-1.11,8.2,.26),(1.6,8.48,.21),(-1.68,13.43,.41),(.84,13.37,.37)):
            pane(b,x,d,z,w,.92)
        roof(b,a,depth,h,peak)
    if key=='B':
        pane(b,-1.43,d,9.3)
        pane(b,.56,d,13.21,.38,.86)
        roof(b,a,depth,h,peak)
    if key in 'MH':
        a += .15 if key=='M' else .24
        d += .14 if key=='M' else .23
        timber(b,a,2*d,foot,h,key=='M')
        if key=='M':
            pane(b,.08,4.,9.48,.23,.8)
            pane(b,1.42,4.,9.65,.21,.76)
            roof(b,a,2*d,h,peak,hip=1.94)
            # Одно слуховое окно на полевом скате.
            b.mat @= frame((.32,2.95,0))
            b.profile([(-.55,17.05),(.55,17.05),(.55,18.05),(0,18.68),(-.55,18.05)],(-1.83,0),CLAY)
            pane(b,0,0,17.24,.53,.74)
            for s in (-1,1):
                b.profile([(0,18.8),(s*.68,18.01),(s*.68,17.87),(0,18.66)],(-1.84,.12),ROOF)
        else:
            pane(b,-1.22,3.5,9.65,.19,.72)
            roof(b,a,2*d,h,peak,hip=1.42,clip=1.62)
            for s in (-1,1):
                b.mat = frame((mid,depth/2,0),s*math.pi/2)
                for x in (-1.08,.22,1.21):
                    b.box((x-.095,x+.095),(a-.11,a+.023),(h,h+3.32),FRAME)
                for z,w in ((h+1.57,2.52),(h+3.29,1.19)):
                    b.box((-w,w),(a-.11,a+.023),(z,z+.17),FRAME)
                for k in (-1,1):
                    b.beam((k*3.48,a-.063,h),(k*1.14,a-.063,h+3.34),.18,.18,FRAME)
                pane(b,-.42,a,h+.59,.4,.69)
    b.mat = frame((0,0,0))
    # Боковые отметки лестницы и поста.
    for sign in (-1,1):
        b.mat = frame((mid,depth/2,0),sign*math.pi/2)
        pane(b,1.31, width/2, 8.82,.21,.76)
        if key in 'OB':
            pane(b,-.65,width/2,12.77,.38,.71)
            if key=='B':
                pane(b,.74,width/2,12.9,.26,.61)
    b.mat = frame((0,0,0))


def curtain(b,key):
    _,width,depth,_,_,_,mid = GATES[key]
    for s in (-1,1):
        edge = mid+s*width/2
        x = tuple(sorted((edge,edge+s*(10.3 if key=='O' else 6.3))))
        y = 2.5 if key=='H' else depth/2
        covered = key=='O' or (key=='M' and s==1) or (key in 'HB' and s==1)
        b.box(x,(y-.8,y+.8),(-1.6,6.65 if covered else 5.52),CLAY)
        if covered:
            b.solid(*[[(u,y+v,z) for v,z in ((-1.39,6.35),(.99,6.35),(.99,6.59),(-1.39,7.99))] for u in x],ROOF)


def deck(b, key, ends):
    _,_,depth,*_ = GATES[key]
    half = {'B':2.05,'M':2.,'H':2.15}[key]
    start, end = map(V, ends)
    vec = end-start
    if key=='B':
        # D42, уточнение 03:06. На листе мост выходит из переднего блока.
        start += vec*((13.5-start.y)/vec.y)
        vec = end-start
        house(b,0,7.8,(9.,13.5),7.48,1.76,.14)
        for i in range(4):
            x = -3.9+i*2.15
            b.box((x,x+1.35),(12.65,13.5),(7.48,8.35),CLAY)
        for s in (-1,1):
            for y in (9.,10.89):
                b.box(tuple(sorted((s*3.9,s*3.09))),(y,y+1.25),(7.48,8.35),CLAY)
        pane(b,2.4,13.5,5.48,.21,.64)
    side = V((vec.y,-vec.x,0)).normalized()
    def strip(pt):
        return [pt+side*u+V((0,0,h)) for u,h in ((-half,0),(half,0),(half,-.26),(-half,-.26))]
    b.solid(strip(V((0,depth,0))),strip(start),DECK)
    b.solid(strip(start),strip(end),DECK)
    for s in (-1,1):
        offset = side*(half-.13)*s
        for t in np.linspace(.015,.985,8):
            p = start+vec*t+offset
            b.beam(p,p+V((0,0,1.06)),.13,.13,FRAME)
        for z in (.47,1.):
            p = start+offset+V((0,0,z))
            b.beam(p,p+vec,.14,.12,FRAME)
        for t in (.04,.37,.68,.96):
            p = start+vec*t+offset*.77
            b.beam(p,p-V((0,0,3.5)),.25,.25,FRAME)
    if key=='B':
        house(b,0,5.25,(29.9,34.4),6.02,1.68,end.z)
        b.mat = frame((0,32.15,0),math.pi/2)
        roof(b,2.25,5.25,6.02,9.0)
        b.mat = frame((0,0,0))
        figure(b,1.99,34.84,end.z)
    if key=='M':
        house(b,0,6.02,(8,10.64),5.24,1.64,.24)
        b.solid(*[[(x,y,z) for y,z in ((8,5.19),(10.64,5.19),(8,6.63))] for x in (-3.01,3.01)],CLAY)
        b.beam((0,7.94,6.72),(0,10.96,5.15),6.44,.2,ROOF)
        figure(b,-1.55,12.2,.31)
    if key=='H':
        # Поднятый шлагбаум у дальнего конца, простой мост без наружной башни.
        p = end-side*1.72
        b.beam(p,p+V((0,0,1.39)),.21,.22,FRAME)
        b.beam(p+V((0,0,1.1)),p+side*1.34+V((0,0,4.59)),.145,.145,FRAME)
        figure(b,4.82,25.89,end.z)
        figure(b,-2.,-.89,0)
    b.box((-40,40),(end.y-.12,65),(-3.2,end.z-.015),GROUND)
    b.box((-40,40),(-42,start.y+.02),(-3.2,-.035),GROUND)
    b.box((-40,40),(-42,65),(-3.8,-2.62),WATER)


def yard(b, ends):
    # Две боковые стены с открытым пролётом над рвом. Высота 6 м от настила.
    def level(y):
        return float(np.interp(y,[9,*ends[:,1]],[0,*ends[:,2]]))
    for sign in (-1,1):
        xa,xb = sorted((sign*9.1,sign*10))
        start = 2.37 if sign<0 else 6.26
        for lo,hi in ((start,12.2),(23.6,27.8)):
            b.box((xa,xb),(lo,hi),(-3.1,-.28),CLAY)
        for u,v in ((start,11.03),(11.03,26.72),(26.72,27.8)):
            b.solid(*[[(x,y,h) for x,h in ((xa,-.32),(xb,-.32),(xb,level(y)+6.),(xa,level(y)+6.))]
                      for y in (u,v)],CLAY)
        for y in (9.5,15.2,22.):
            b.box((xa-.01,xb+.01),(y,y+.15),(level(y)+2.12,level(y)+2.76),HOLE)
    base = level(27)
    for x in ((-9.14,SHIFT-2.67),(SHIFT+2.67,9.14)):
        b.box(x,(27.,27.8),(base-.51,base+6.4),CLAY)
    for x in (-7.36,-4.21,7.36):
        pane(b,x,27.8,base+2.37,.15,.68)
    house(b,SHIFT,5.34,OUTER,base+5.33,RADIUS,base)
    b.mat = frame((SHIFT,27.08,0))
    roof(b,2.67,4.,base+5.33,base+9.57,hip=2.72)
    b.mat = frame((-1.68,29.34,0))
    b.box((-1.67,1.67),(-1.56,1.56),(base-.19,base+3.46),CLAY)
    b.mat @= frame((0,0,0),math.pi/2)
    roof(b,1.56,3.34,base+3.46,base+5.7)
    b.mat = frame((0,0,0))
    pane(b,-1.995,30.9,base+1.57,.32,.71)
    pane(b,-1.68,27.,base+1.04,.92,2.12)
    # Настил над рвом. Проём водовода и новая западная полоса остаются под ним.
    for y0,y1 in zip((4.5,9.,11.03,26.72),(9.,11.03,26.72,27.3)):
        b.solid(*[[(x,y,level(y)+z) for x,z in ((-9.1,-.03),(9.1,-.03),(9.1,-.29),(-9.1,-.29))]
                  for y in (y0,y1)],GROUND)
    def section(y):
        return [(axis(y)+x,y,level(y)+z) for x,z in ((-2.2,0),(2.2,0),(2.2,-.12),(-2.2,-.12))]
    for y in np.arange(9.,29.,.5):
        b.solid(section(y),section(y+.5),DECK)
    figure(b,5.15,29.24,base)
    figure(b,-1.1,23.72,level(23.72))


# Угол от +Y к +X и возвышение подбираются по видимым граням, без зеркалирования.
# Объектив орто. Последние пять чисел: м по вертикали, сдвиг вправо и вверх, пиксели.
VIEWS = {
    'O': [(-15,20,36.,-3.35,7.5,860,1215),(-15,65,41.,-2.8,-5.7,488,484)],
    'B': [(23,22,35.8,4.87,5.2,888,1215)],
    'M': [(-24,14,26.,.6,9.2,538,810)],
    'H': [(-119,14,30.,0.,10.,513,624),(-16,19,36.,-1.6,6.65,495,810)],
}


def render(key, out, scale, walk=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = 8 if scale==100 else 3
    s.cycles.max_bounces = 2
    s.cycles.use_denoising = True
    s.render.resolution_percentage = scale
    s.render.image_settings.file_format = 'PNG'
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.world = bpy.data.worlds.new('Studio')
    s.world.use_nodes = True
    s.world.node_tree.nodes.get('Background').inputs['Color'].default_value = (.61,.72,.90,1.)
    sun = bpy.data.lights.new('Sun','SUN')
    sun.energy = 3.2
    sun.angle = .15
    light = bpy.data.objects.new('Light',sun)
    s.collection.objects.link(light)
    data = bpy.data.cameras.new('Ortho')
    data.type = 'ORTHO'
    cam = bpy.data.objects.new('Study',data)
    s.collection.objects.link(cam)
    s.camera = cam
    _,ends = site(key)
    b = Batch('Gate'+key,'Study')
    tower(b,key)
    curtain(b,key)
    if key=='O':
        y = Batch('Torzwinger','Study')
        yard(y,ends)
        solidify(y)
        b.box((-45,45),(-40,11),(-3.1,-.05),GROUND)
        b.box((-45,45),(26.7,60),(-3.1,ends[1,2]-.02),GROUND)
        b.box((-45,45),(-10,60),(-3.4,-2.59),WATER)
    else:
        deck(b,key,ends)
    b.box((-220,220),(-220,220),(-5.4,-4.5),GROUND)
    solidify(b)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    if key=='O':
        # Луч от стрелы арки к камере должен выйти над передней стеной.
        a,e = map(math.radians, VIEWS[key][0][:2])
        ray = V((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))
        assert not s.ray_cast(deps, V((0,9.01,4.7)),ray)[0]
    for i,(az,el,h,dx,dz,w,ph) in enumerate(VIEWS[key]):
        a,e = map(math.radians,(az,el))
        direction = V((math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)))
        rot = (-direction).to_track_quat('-Z','Y')
        cam.rotation_euler = rot.to_euler()
        cam.location = V((0,4.5,0))+rot@V((dx,dz,90))
        data.ortho_scale = h * max(1,w/ph)
        s.render.resolution_x,s.render.resolution_y = w,ph
        light.rotation_euler = (-(direction*1.12+rot@V((-.98,1.03,0)))).to_track_quat('-Z','Y').to_euler()
        s.render.filepath = str(out/f'{key}{i}.png')
        bpy.ops.render.render(write_still=True)


    if key=='O' and walk:
        data.type, data.lens = 'PERSP', 22
        s.render.resolution_percentage = 100
        s.render.resolution_x,s.render.resolution_y = 400,250
        s.cycles.samples = 3
        for j,y in enumerate((36,30,26,23,19,15,11,7)):
            def eye(t):
                z = np.interp(t,[0,9,*ends[:,1]],[0,0,*ends[:,2]])
                return V((axis(t),t,1.65+z))
            cam.location = eye(y)
            cam.rotation_euler = (eye(y-6)-eye(y)+V((0,0,1.13))).to_track_quat('-Z','Y').to_euler()
            s.render.filepath = str(out/f'walk{j}.png')
            bpy.ops.render.render(write_still=True)


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    for key in args[2] if len(args)>2 else GATES:
        render(key,Path(args[0]),int(args[1]),'walk' in args[3:])
