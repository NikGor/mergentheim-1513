"""Секции садовых оград, ворошёное сено и пучки у северной дороги."""
from math import sin, cos, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).parent))
from game_mesh import Part, OAK, FOL, EARTH, BARK, UP, SWATCH, card, radial, save, segment

STRAW = "MAT_Straw"


def fence(name,lod):
    # Двухметровое прясло несёт левый столб. За правый отвечает сосед.
    plank,twig = Part(),Part()
    gate = name=="Wicket"
    woven = name in ("Withies","BrushPatch")
    if lod is None:
        plank.loft([[(x,y,z) for x,y in ((-1,-.09),(1,-.09),(1,.09),(-1,.09))]
                    for z in (-.15,1.04)])
    else:
        def bar(a,b,r,wood=plank):
            segment(wood,Vector(a),Vector(b),r,r*.87,6 if not lod else 4)
        bar((-1,0,-.21),(-.98,.014,1.32 if gate else 1.13),.089 if gate else .072)
        if gate:
            # Створка на двух петлях. Раскос поднимается от нижней петли.
            for x in [-.81,.94]:
                bar((x,0,.14),(x,0,1.05),.058)
            bar((-.8,0,.24),(.93,0,.89),.047)
            for x in [-.49,-.13,.23,.59]:
                bar((x,.012,.19),(x+.018,.014,1.025+.055*sin(28*x)),.03)
            for z in [.26,.91]:
                bar((-.94,-.047,z),(1,-.047,z+.017),.051)
                if not lod:
                    for h in [-.023,0,.023]:
                        twig.rod([(-.9+.192*cos(i*tau/10),.112*sin(i*tau/10),z+h)
                                  for i in range(11)],.013,5)
        elif woven and lod<2:
            for j in range(1,6):
                x = -1+j/3
                bar((x,0,-.1),(x+.017,.004,1.01+.073*sin(15*x)),.033)
            for j in range(16 if not lod else 9):
                z = .076+j*(.058 if not lod else .102)
                # Лоза проходит попеременно снаружи и изнутри каждого кола.
                twig.rod([(-1+i/6,(-1)**j*(.062 if i in (0,12) else .049)*cos(i*tau/4),
                           z+.018*sin(i*.7+j*.3)) for i in range(13)],
                         .029 if not lod else .053,5 if not lod else 4)
        else:
            levels = {"Rails":[.38,.88],
                      "Paling":[.27,.83],"Withies":[.135,.31,.491,.67,.842]}["Withies" if woven else name]
            for z in levels:
                bar((-1.055,-.065,z),(1.05,-.065,z+.027),.098 if woven else .058)
            if woven:
                for x in [-.5,0,.5]:
                    bar((x,.023,-.05),(x+.014,.008,1.01+.047*sin(x*9)),.046)
            if name=="Paling":
                for i in range(7):
                    x = -.82+i*.26
                    bar((x,.005,.06),(x+.106,.013,1.01+.065*sin(i*7)),.059)
        if not gate and not woven and lod==0:
            for z in levels:
                bar((-.992,-.141,z),(-.996,.054,z),.019,twig)
    if name=="BrushPatch" and lod in (0,1):
        # Сухой хворост защемлён между верхними прутьями.
        rng = Random(21)
        for i in range(18 if not lod else 7):
            x = rng.uniform(-.86,.48)
            foot = Vector((x,.065,rng.uniform(.36,.79)))
            elbow = foot+Vector((.29,-.084,.27))
            twig.rod([foot,elbow,elbow+Vector((rng.uniform(.09,.43),.043,rng.uniform(.14,.46)))],
                     [.019,.014,.004],4)
            segment(twig,elbow,elbow+Vector((-.11,.07,.29)),.01,.003)
    save(name,[(plank,OAK),(twig,BARK)],lod)


def hay(lod):
    heap = Part()
    rng = Random(197)
    n = [19,12,8][lod]
    loops = []
    for h,size in [(-.09,.94),(.13,1),(.41,.84),(.69,.53),(.81,.23)]:
        loops.append([radial(tau*i/n)*size*rng.uniform(.78,1.07)+UP*(h+rng.uniform(-.046,.046))
                      +Vector((.12*h,.08*h,0)) for i in range(n)])
    heap.loft(loops)
    for i in range([176,42,0][lod]):
        d = radial(i*2.39)
        a = rng.uniform(.14,.81)
        start = d*(.93-a*.76)+UP*a
        bend = start+d*.23+UP*.04
        end = bend+d*.16+UP.cross(d)*rng.uniform(-.22,.22)-UP*rng.uniform(.16,.42)
        heap.rod([start,bend,end],[.032,.023,.005],3)
    save("Windrow",[(heap,STRAW)],lod)


def grass(lod):
    leaf = Part()
    rng = Random(1513)
    for i in range([17,7,3][lod]):
        d = radial(i*2.39)
        base = d*rng.uniform(.06,.68)-UP*.036
        axis = UP*rng.uniform(.27,.53)+Vector((.085,0,0))+d*.06
        card(leaf,12+i%2,base,axis,radial(i*1.83)*rng.uniform(.27,.47))
    mesh = save("Aftergrass",[(leaf,FOL)],lod).data
    layer = mesh.uv_layers.new(name="Piece",do_init=False)
    for face in mesh.polygons:
        for i in face.loop_indices:
            layer.data[i].uv = (.85+.09*sin(face.index),4.27+.54*max(0,mesh.vertices[mesh.loops[i].vertex_index].co.z))
    mesh.uv_layers.active_index = 0
    mesh.uv_layers[0].active_render = True


def leaves(ob,dry):
    mesh = ob.data
    layer = mesh.uv_layers.get("Piece") or mesh.uv_layers.new(name="Piece",do_init=False)
    for face in mesh.polygons:
        if mesh.materials[face.material_index].name==FOL:
            for i in face.loop_indices:
                layer.data[i].uv = (.77+.065*sin(face.index),4+dry)
    mesh.uv_layers.active_index = 0
    mesh.uv_layers[0].active_render = True


def hedge(lod):
    wood,leaf = Part(),Part()
    if lod is None:
        wood.loft([[(x,y,h) for x,y in ((-1,-.28),(1,-.28),(1,.28),(-1,.28))] for h in (-.14,1.08)])
    else:
        rng = Random(380)
        for i in range(6):
            base = Vector((-.87+i*.344,.07*sin(i*7),-.106))
            fork = base+Vector((.11,.04,.57))
            crown = fork+Vector((.14*sin(i),-.11,.61+.11*cos(i*4)))
            if lod<2:
                wood.rod([base,fork,crown],[.046,.028,.009],5)
            for k in range([13,7,3][lod]):
                d = radial(k*2.39+i)
                a = fork.lerp(crown,(k+.2)/[13,7,3][lod])
                branch = d*rng.uniform(.18,.37)+UP*rng.uniform(.12,.29)
                if not lod:
                    segment(wood,a,a+branch,.013,.004)
                    segment(wood,a+branch*.53,a+branch*.81+UP*.19,.007,.002)
                card(leaf,(k+i)%2,a-d*.1-UP*.17,branch+UP*(.24+.09*lod),
                     UP.cross(d)*(.57+.14*lod),.065 if not lod else 0)
            card(leaf,i%2,base+UP*.14,UP*.69+radial(i)*.19,radial(i*2.63)*.65)
    ob = save("ThornHedge",[(wood,BARK),(leaf,FOL)],lod)
    if lod is not None:
        leaves(ob,.16)


def orache(lod):
    stem,leaf = Part(),Part()
    for i in range(4 if not lod else 2):
        axis = UP*(.56+.16*sin(i*7))+radial(i*2.39)*.19
        base = -UP*.032
        if not lod:
            segment(stem,base,axis,.009,.003)
        for j in range(8 if not lod else 5):
            d = radial(j*2.39+i)
            size = .19-.014*j
            card(leaf,14,base+axis*(.13+.104*j),d*size+UP*.086,UP.cross(d)*size*.94)
        card(leaf,13,axis*.78,axis*.43,radial(i+1)*.067)
    leaves(save("Orache",[(stem,BARK),(leaf,FOL)],lod),.11)


def muck(lod):
    heap,straw = Part(),Part()
    rng = Random(151321)
    n = [19,12,7][lod]
    heap.loft([[Vector((.94*cos(tau*i/n),.71*sin(tau*i/n),0))*rng.uniform(.83,1.07)*radius
                +UP*(height+rng.uniform(-.054,.054)) for i in range(n)]
               for height,radius in [(-.09,1),(.12,.91),(.31,.67),(.46,.29)]])
    for i in range([103,26,0][lod]):
        d = radial(i*2.39)
        length = rng.uniform(.14,.83)
        a = d*length+UP*(.51-length*.51)
        straw.rod([a,a+d*.085+UP*.021,a+d*.17+UP.cross(d)*rng.uniform(-.1,.1)-UP*.047],
                  [.009,.007,.003],3)
    save("Midden",[(heap,EARTH),(straw,STRAW)],lod)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.name = "03_Game"
    for mat in [*SWATCH,STRAW]:
        bpy.data.materials.new(mat).diffuse_color = (*SWATCH.get(mat,(.55,.47,.36)),1)
    for name in ["Rails","BrushPatch","Withies","Paling","Wicket"]:
        for lod in (None,0,1,2):
            fence(name,lod)
    for lod in (None,0,1,2):
        hedge(lod)
    for lod in (0,1):
        orache(lod)
    for lod in range(3):
        muck(lod)
        hay(lod)
        grass(lod)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(sys.argv[-1])/"Orchards.blend"),compress=True)


main()
