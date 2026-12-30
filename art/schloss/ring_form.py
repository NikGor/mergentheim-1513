"""Лист 60. Одноразовая сцена в памяти Blender. Источник Castle.blend только читается."""
from math import atan2, cos, sin, pi
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
CITY = HERE.parent / "stadtbefestigung"
sys.path.insert(0, str(CITY / "construction"))
import gate_forms as gf
from gate_forms import Batch, frame, CLAY, ROOF, FRAME, HOLE, FIG, GROUND, DECK, WATER

PLAN = json.loads((HERE / "plan-1513.json").read_text())
C = PLAN["contours"]
NEIGHBOURS = {r["id"]: r for r in json.loads((CITY / "placement.json").read_text())}
WEST, EAST = [np.array(NEIGHBOURS[k]["path"]) for k in ("curtain_burghof", "curtain_burggraben")]
START = np.array(C["schlossmauer-stadt"]["path"][0])
END = np.array(C["schlossmauer-ost-sued"]["path"][-3])
WALK = NEIGHBOURS["curtain_burghof"]["origin"][2] + 4.72
NW = (173.763, -58.909)
TAU = 2*pi


def unit(v):
    return v / np.linalg.norm(v)


def at(p, h=0., along=(1.,0.)):
    return frame((p[0], -p[1], h), atan2(-along[1], along[0]))


def cylinder(b, r, lo, hi, key=CLAY, tip=None, n=48):
    def ring(radius, z):
        return [(radius*cos(i*TAU/n), radius*sin(i*TAU/n), z) for i in range(n)]
    b.solid(ring(r,lo),ring(r if tip is None else tip,hi),key)


def drum(b, r, lo, hi, holes=(), thickness=.68):
    """Настоящие ниши. У сквозных проёмов хода нет задника."""
    angles = set(i*TAU/48 for i in range(48))
    openings = []
    for angle,width,sill,head,through in holes:
        spread = width/(2*r)
        angles.update(((angle-spread)%TAU,(angle+spread)%TAU))
        openings.append((angle, spread, sill, head, through))
    marks = sorted(angles)+[TAU]
    for a,c in zip(marks,marks[1:]):
        if c-a < 1e-5:
            continue
        def piece(bottom, top, inside, outside, key):
            def ring(z):
                return [(t*cos(v),t*sin(v),z) for t,v in
                        ((outside,a),(outside,c),(inside,c),(inside,a))]
            if top > bottom:
                b.solid(ring(bottom),ring(top),key)
        floor = lo
        for angle,spread,sill,head,through in sorted(openings,key=lambda w:w[2]):
            if abs(((a+c)/2-angle+pi)%TAU-pi) < spread:
                piece(floor,sill,r-thickness,r,CLAY)
                if not through:
                    piece(sill,head,r-thickness,r-.27,HOLE)
                floor = head
        piece(floor,hi,r-thickness,r,CLAY)


def slender(b, p, radius, eave, peak, front):
    b.mat = at(p)
    openings = [(front+delta,.44,eave-2.31,eave-1.09,False) for delta in (-.18,.18)]
    openings += [(front,.48,eave-6.25,eave-4.86,False),
                 (front+.17,.33,eave-10.35,eave-9.16,False),
                 (front+pi/2,.27,eave-3.85,eave-2.77,False)]
    drum(b,radius,-3.78,eave,openings)
    cylinder(b,radius+.12,-3.83,.9,tip=radius)
    cylinder(b,radius+.11,eave-.32,eave)
    cylinder(b,radius+.36,eave,eave+.18,ROOF)
    cylinder(b,radius+.36,eave+.18,peak,ROOF,.05)
    cylinder(b,.06,peak-.1,peak+.51,FRAME)


def bastion(p, direction, option):
    b = Batch("Bastei"+option,"Study")
    b.mat = at(p,0,direction)
    # Обе двери ведут на один помост за внутренней гранью стены.
    delta = .28
    drum(b,5.,-3.,13.05,[(a,2.1,WALK,WALK+2.42,True) for a in (delta,pi-delta)] +
         [(i*TAU/7+.13,.32,10.38,11.42,False) for i in range(7)],1.04)
    cylinder(b,4.36,WALK-.28,WALK,DECK)
    cylinder(b,5.04,13.,13.79,tip=5.46)
    cylinder(b,5.5,13.75,14.01)
    drum(b,5.46,14.,15.16,thickness=.57)
    drum(b,5.54,15.16,15.32,thickness=.72)
    roof = 5.95 if option=="A" else 3.87
    for i in range(16):
        b.mat = at(p,0,direction) @ frame((0,0,0),i*TAU/16)
        x = 5.08 if option=="A" else 3.3
        b.box((x-.12,x+.12),(-.11,.11),(15.26 if option=="A" else 14.,16.7),FRAME)
        if option=="A":
            b.box((4.92,5.41),(-.34,.34),(15.28,16.69),CLAY)
    b.mat = at(p,0,direction)
    if option=="B":
        drum(b,3.38,14.,16.68,[(i*TAU/12,.83,14.84,16.35,False) for i in range(1,12)]
             +[(0,1.18,14.,16.35,True)])
    cylinder(b,roof,16.66,16.86,ROOF)
    cylinder(b,roof,16.86,19.65,ROOF,.07)
    cylinder(b,.074,19.6,20.04,FRAME)
    return gf.solidify(b)


def gallery(b, start, end, city=False):
    """Ось +X к городским воротам, +Y во двор. Проход вдоль внутренней грани."""
    length = np.linalg.norm(end-start)
    b.mat = at(start,WALK,end-start)
    count = max(2,round(length/3.15))
    span = length/count
    b.box((0,length),(-.6,.6),(-10.,.57),CLAY)
    b.box((0,length),(.54,2.11),(-.22,0.),DECK)
    for i in range(count+1):
        x = span*i
        b.box((x-.09,x+.09),(.53,2.23),(-.42,-.22),FRAME)
        b.beam((x,.45,-1.7),(x,1.97,-.39),.16,.16,FRAME)
        b.box((x-.085,x+.085),(1.93,2.1),(0.,2.33 if not city else 1.05),FRAME)
    for h in (.48,1.):
        b.box((1.77 if np.allclose(start,START) else 0,length),(1.97,2.07),(h,h+.1),FRAME)
    if city:
        return
    b.box((0,length),(-.58,.44),(.57,.84),CLAY)
    for i in range(count):
        x = span*i
        for a,c in ((x,x+span/2-.133),(x+span/2+.133,x+span)):
            b.box((a,c),(-.58,.44),(.84,1.77),CLAY)
    b.box((0,length),(-.58,.44),(1.77,2.39),CLAY)
    b.box((0,length),(1.93,2.11),(2.28,2.43),FRAME)
    for edge in (-.87,2.42):
        b.solid(*[[(x,y,h) for y,h in ((edge,2.23),(.75,3.41),(.75,3.56),(edge,2.38))]
                  for x in (0,length)],ROOF)


def south(b):
    axis = unit(WEST[0]-START)
    pos = START + axis * np.dot([213,34]-START,axis)
    print("Bastei",pos,"walk",WALK)
    gallery(b,START,pos-4.34*axis)
    gallery(b,pos+4.34*axis,WEST[0])
    gallery(b,*WEST,city=True)
    b.mat = at(START,WALK,axis)
    b.box((.63,61.),(-100.,-.5),(-12.,-5.3),GROUND)
    b.box((-54.,.64),(-100.,-1.09),(-12.,-7.5),GROUND)
    b.box((-92.,148.),(-145.,102.),(-14.,-10.61),WATER)
    # Разворот на площадке. Подъём идёт вдоль стены над сушей.
    b.box((0,1.77),(2.09,3.98),(-.24,0.),DECK)
    for h in (.48,1.):
        b.box((0,1.77),(3.86,3.97),(h,h+.1),FRAME)
        b.box((0,.1),(.56,3.89),(h,h+.1),FRAME)
    for y in (2.,3.84):
        for x in (.12,1.68):
            b.box((x-.08,x+.08),(y-.08,y+.08),(-7.,1.1),FRAME)
    for j in range(29):
        b.box((1.77+j*.295,2.08+j*.295),(2.25,3.92),(-.36-.19*j,-.19*j),DECK)
    for y in (2.34,3.84):
        b.beam((1.62,y,-.24),(10.39,y,-5.84),.21,.25,FRAME)
        b.beam((1.62,y,1.),(10.39,y,-4.59),.11,.11,FRAME)
        for j in range(0,29,4):
            b.box((1.78+j*.295,1.91+j*.295),(y-.07,y+.07),(-.4-j*.19,1.04-j*.19),FRAME)
    gf.figure(b,7.9,1.2,0.)
    gf.figure(b,28.86,1.34,0.)
    for a,c in (EAST,(EAST[0],END)):
        b.mat = at(a,WALK,c-a)
        n = np.linalg.norm(c-a)
        b.box((0,n),(-.6,.6),(-9.,.95),CLAY)
        b.box((0,n),(-.68,.68),(.95,1.1),ROOF)
    east = EAST[0]+unit(END-EAST[0])*5.2
    print("Round east",east)
    slender(b,east,3.33,19.33,26.42,-pi/2)
    slender(b,NW,3.596,16.23,22.64,pi)
    return [bastion(pos,axis,k) for k in "AB"]


def neighbour():
    b = Batch("Burggassentor","Study")
    gf.tower(b,"B")
    _, ends = gf.site("B")
    gf.deck(b,"B",ends)
    # Убираем из соседнего этюда большие подставки, пересекающие замковый ров.
    b.faces, b.tags = map(list,zip(*[(face,tag) for face,tag in zip(b.faces,b.tags)
                                     if tag[0] not in (GROUND,WATER)]))
    b.mat = frame((0,0,0))
    b.box((-20,58),(-14.,13.5),(-7.3,-.035),GROUND)
    b.box((-110.,110.),(29.8,110.),(-7.3,.96),GROUND)
    b.box((-90.,90.),(13.5,29.8),(-7.3,-2.62),WATER)
    # Обход за городской стеной выходит к боковой двери.
    b.box((-4.88,-3.39),(-.16,2.36),(4.5,4.72),DECK)
    for h in (5.21,5.72):
        b.box((-4.86,-4.75),(-.12,2.32),(h,h+.11),FRAME)
        b.box((-4.86,-3.39),(2.24,2.36),(h,h+.11),FRAME)
    for y in (.16,2.21):
        b.beam((-3.34,y,3.),(-4.81,y,4.5),.18,.18,FRAME)
        b.box((-4.88,-4.72),(y-.08,y+.08),(4.7,5.82),FRAME)
    b.box((-3.415,-3.38),(.41,1.68),(4.72,6.83),HOLE)
    o = np.array(NEIGHBOURS["curtain_burghof"]["origin"])
    d = unit(o[:2]-NEIGHBOURS["curtain_burghof"]["street"])
    ob = gf.solidify(b)
    ob.matrix_world = at(o[:2],o[2],(-d[1],d[0]))
    return ob


def gate(b):
    front,back = np.array(C["schloss-east"]["axis"])
    d = unit(back-front)
    right = np.array([-d[1],d[0]])
    root = at(front,-2.16,right)
    b.mat = root
    gf.house(b,0,6.8,(0.,6.),5.36,1.8)
    b.mat = root @ frame((0,3,0))
    gf.roof(b,3.4,6.,5.36,8.35)
    for sign in (-1,1):
        for x in (-1.71,1.71):
            gf.pane(b,x,sign*3,4.52,.23,.55)
    b.mat = root
    for edge,tip in ((-3.4,C["schlossmauer"]["path"][-2]),
                     (3.4,C["schlossmauer-ost-sued"]["path"][1])):
        start = front+3*d+edge*right
        b.mat = at(start,-2.16,tip-start)
        k = np.linalg.norm(tip-start)
        b.box((-.06,k),(-.6,.6),(-2.,4.47),CLAY)
        b.box((-.1,k),(-.71,.71),(4.47,4.63),ROOF)
    b.mat = root
    # Сухой конец подхода, настил и низкая ограда. Высота пока только для пробы.
    b.box((-15,15),(28.97,62.),(-3.,-.04),GROUND)
    b.box((-12,12),(-27.,.01),(-2.,-.10),GROUND)
    b.box((-36,36),(5.85,29.),(-3.,-1.6),WATER)
    b.box((-3.4,3.4),(-.02,6.02),(-2.,-.008),CLAY)
    b.box((-2.,2.),(-21.,6.),(-.1,.01),DECK)
    b.box((-2.,2.),(29.,41.),(-.1,.01),DECK)
    for i in range(73):
        y = 6.+23.*i/73.
        b.box((-2.2,2.2),(y,y+.304),(-.18,0),DECK)
    for s in (-1,1):
        x = s*2.08
        b.box((x-.09,x+.09),(6.,29.),(.89,1.03),FRAME)
        b.box((x-.17,x+.17),(6.,29.),(-.45,-.18),FRAME)
        for y in np.linspace(6.08,28.92,9):
            b.box((x-.086,x+.086),(y-.086,y+.086),(-.41,.94),FRAME)
            if abs(y-17.5)<10 and abs(y-17.5)>2:
                b.box((x-.15,x+.15),(y-.15,y+.15),(-3.1,-.38),FRAME)
    gf.figure(b,-1.23,7.,.02)
    return root


def postern(b):
    start,end = np.array(C["burgbruecke"]["axis"])
    d = unit(end-start)
    root = at(end,-2.9,(-d[1],d[0]))
    root @= frame((-.46,-.77,0))
    b.mat = root
    # Карман перед южным краем устоя. Дверь отнесена на 40 см за лицо кладки.
    for x in ((.49,.89),(1.78,2.28)):
        b.box(x,(-.97,.47),(-1.5,2.54),CLAY)
    b.box((.89,1.78),(-.97,.47),(1.76,2.54),CLAY)
    b.box((.49,2.28),(-1.13,.47),(-1.5,0.),CLAY)
    b.box((.87,1.8),(-.55,.47),(0.,1.79),HOLE)
    for i in range(5):
        x = .89+i*.178
        b.box((x,x+.169),(-.593,-.55),(.022,1.735),DECK)
    for z in (.29,1.35):
        b.box((.91,1.68),(-.65,-.59),(z,z+.093),HOLE)
        for x in (.96,1.21,1.49):
            b.rod((x,-.65,z+.047),(x,-.68,z+.047),.021,FRAME)
    b.box((1.58,1.79),(-.65,-.59),(.75,.89),HOLE)
    b.box((.72,1.93),(-1.39,-1.08),(-.45,-.18),CLAY)
    return root


def scene():
    s = bpy.context.scene
    assert s.name=="03_Game"
    b = Batch("Ring","Study")
    variants = south(b)
    gate_root = gate(b)
    secret = postern(b)
    model = gf.solidify(b)
    neighbour()
    for ob in s.objects:
        if not (ob.name.startswith("SM_") or ob.name.startswith("COL_")):
            continue
        ob.hide_render = not (ob.name.endswith("_LOD1") or ob.name=="SM_SchlossCourt_LOD0")
        if ob.hide_render:
            continue
        for i,m in enumerate(ob.data.materials):
            key = m.name.removeprefix("MAT_")
            tone = {"Tile":ROOF,"Oak_Old":FRAME,"Board":DECK,"Iron":HOLE,"Glass":HOLE,
                    "Dark":HOLE,"Earth":GROUND,"Water":WATER,"Grass":GROUND,
                    "Foliage":GROUND,"Straw":ROOF,"Oak_Fresh":DECK}.get(key,CLAY)
            ob.data.materials[i] = model.data.materials[tone]
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = 6 if SCALE>=80 else 2
    s.cycles.max_bounces = 2
    s.cycles.use_denoising = True
    s.render.resolution_percentage = SCALE
    s.render.image_settings.file_format = "PNG"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.world = bpy.data.worlds.new("Sky")
    sky = s.world.node_tree.nodes.get("Background")
    sky.inputs["Color"].default_value = (.61,.72,.90,1.)
    sun = bpy.data.lights.new("Sun","SUN")
    sun.energy = 3.2
    sun.angle = .12
    light = bpy.data.objects.new("Light",sun)
    s.collection.objects.link(light)
    data = bpy.data.cameras.new("Study")
    cam = bpy.data.objects.new("Camera",data)
    s.collection.objects.link(cam)
    s.camera = cam

    def shot(name, size, target, eye, width=None, option="A", source=(-1,-.69,1.1)):
        if FILTER and name not in FILTER and "steps" not in FILTER:
            return
        variants[0].hide_render = option!="A"
        variants[1].hide_render = option!="B"
        light.rotation_euler = (-Vector(source)).to_track_quat("-Z","Y").to_euler()
        data.type = "ORTHO" if width else "PERSP"
        if width:
            data.ortho_scale = width
        s.view_settings.exposure = 1.15 if name=="exit" else 0.
        data.lens = 30 if name=="exit" else 34
        cam.location = Vector(eye)
        cam.rotation_euler = (Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
        s.render.resolution_x,s.render.resolution_y = size
        s.render.filepath = str(OUT/(name+".png"))
        bpy.ops.render.render(write_still=True)

    if "steps" in FILTER:
        # Проход через середину № 7, концы хода и оба устья нижних ворот.
        along = unit(WEST[0]-START)
        for i,u in enumerate((44.,30.,24.,20.,16.,12.,6.)):
            stance = at(START,WALK,along)
            shot(f"walk{i}",(800,450),stance @ Vector((u-6,1.31,1.51)),
                 stance @ Vector((u,1.31,1.65)))
        for i,u in enumerate((21.,7.,3.,-1.)):
            shot(f"gate{i}",(800,450),gate_root @ Vector((0,u-6,1.5)),
                 gate_root @ Vector((0,u,1.65)))
        return
    shot("guard",(1280,790),(216,-36,7.),(260,-9,32),63,source=(.34,1.,1.))
    shot("west",(2112,825),(198,11,12.4),(-137,46,43),115)
    shot("south",(1212,1080),(241,-52,14),(277,-345,55),55)
    for k in "AB":
        shot(k,(914,726),(213,-34,11),(162,-56,30),26,k)
    shot("corner",(768,904),(174,58,9.6),(130,82,16),31)
    shot("east",(1192,750),gate_root @ Vector((0,3,2.34)),
         gate_root @ Vector((3.7,30,3.45)),source=(.2,1.,.84))
    shot("exit",(896,678),secret @ Vector((1.31,-.61,.83)),
         secret @ Vector((2.23,-3.64,1.31)),source=(-.62,-1,.19))


if __name__=="__main__":
    dest,scale,*FILTER = sys.argv[sys.argv.index("--")+1:]
    OUT,SCALE = Path(dest).resolve(),int(scale)
    scene()

