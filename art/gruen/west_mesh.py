"""Дополнение к Gruen.blend. Изображения служат только ориентиром, атлас общий."""
from pathlib import Path
import sys
import random

import bpy
from mathutils import Vector
from math import sin, tau

sys.dont_write_bytecode = True
sys.path.insert(0,str(Path(__file__).parent))
from game_mesh import (UP, Part, radial, tree, rng, SEED, TreeParts, grow, mound, card,
                       save, segment, SWATCH, EARTH, BARK, FOL)

WORK = Path(sys.argv[-1])
STONE, CLOTH = "MAT_Rubble","MAT_Sackcloth"
rnd = random.Random(SEED).uniform


def summer(obj):
    """Piece, полоса 4 общей библиотеки. В центре кроны меньше прямого света."""
    mesh = obj.data
    layer = mesh.uv_layers.get("Piece") or mesh.uv_layers.new(name="Piece",do_init=False)
    for poly in mesh.polygons:
        material = mesh.materials[poly.material_index].name
        x,y,z = poly.center
        if material=="MAT_Rubble":
            for j in poly.loop_indices:
                mesh.color_attributes["Wear"].data[j].color = (.32,.08,.54 if z<.28 else .2,.89)
        if material!=FOL:
            continue
        if obj.name.startswith("SM_Hay_"):
            dry = min(.97,.31+z*1.25+.21*sin(33*x))
            gain = .77+.08*sin(y*31)
        elif any(k in obj.name for k in ("Burdock","Plantain","Dandelion","Nettle")):
            dry,gain = .19,.84
        else:
            dry = .19+.07*(1+sin(x*15+y*31))
            gain = min(1.21,.69+.14*(x*x+y*y)+.06*max(0,z-4))
        for j in poly.loop_indices:
            layer.data[j].uv = (gain,4+dry)
    mesh.uv_layers.active_index = 0
    mesh.uv_layers[0].active_render = True
    mesh.update()


def orchard():
    # Груша сужается к вершине, у ореха сильнее нижние плечи и шире развилка.
    for i,(name,width,height,taper) in enumerate([("Pear",.93,1.52,.36),("Plum",.91,1.1,.08),
                                                  ("Walnut",1.3,1.55,-.05),
                                                  ("Pippin",1.,1.,0.),("Russet",1.,1.,0.),
                                                  ("Linden",1.52,1.84,.22)]):
        rng.seed(SEED+(71+i if i<3 else 11*(i-3)))
        skeleton = TreeParts()
        tree(skeleton,False,i%3)
        grow(name,skeleton.parts,False,orchard=True)
        for obj in bpy.data.collections["Kit_"+name].objects:
            for v in obj.data.vertices:
                x,y,z = v.co
                scale = width*(1-taper*max(0,z-2)/4)
                v.co = x*scale,y*scale,z*height
            obj.data.update()


def box(p,x,y,z,a,b,h):
    p.loft([[(x+i*a,y+j*b,k) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]] for k in (z,z+h)])


def rubble():
    # Слой известняка, расколотые углы и отвал камней. Торец смотрит по +X.
    for name in ("GardenEnd","GardenWall"):
        end = name=="GardenEnd"
        for lod in (None,0,1,2):
            stone,wood,leaves = Part(),Part(),Part()
            if lod is None:
                box(stone,0,0,-.12,.9,.12,.81)
            else:
                def rock(x,y,z,a,b,h):
                    corners = [(-1,-.7),(-.74,-1),(.85,-1),(1,-.6),(1,.81),(.62,1),(-.84,1),(-1,.58)]
                    stone.loft([[(x+i*a*rnd(.89,1.04),y+j*b*rnd(.84,1.04),k+rnd(-.014,.014))
                                 for i,j in corners] for k in (z,z+h)])
                for row in range(5):
                    n = 5+row%2
                    count = max(1,n-row) if end else n
                    for j in range(count):
                        if lod==2 and j:
                            continue
                        x = -.9+(.9*count if lod==2 else (j+.5)*1.8)/n
                        rock(x,rnd(-.015,.015),-.12+.165*row,
                             .9*(count if lod==2 else 1)/n,rnd(.101,.13),rnd(.158,.191))
                if end:
                    if lod!=2:
                        for j in range(11 if lod==0 else 6):
                            rock(rnd(.14,.81),rnd(-.19,.19),rnd(-.04,.05),rnd(.08,.14),.09,rnd(.09,.2))
                    for j in range(3 if lod==2 else 7):
                        base = Vector((.45,.12,-.04))
                        d = radial(j*2.39)
                        shoot = d*rnd(.21,.41)+UP*rnd(.64,1.32)
                        segment(wood,base,base+shoot,.019,.004,3)
                        for k in range(2 if lod==2 else 5):
                            side = radial(k*2.4+j)
                            card(leaves,j%2,base+shoot*(.32+k*.16),UP*.26+side*.31,UP.cross(side)*.43)
            save(name,[(stone,STONE),(wood,BARK),(leaves,FOL)],lod)


def yard():
    rubble()
    posts, cloth = Part(),Part()
    for x in [-1.57,1.57]:
        segment(posts,Vector((x,0,-.14)),Vector((x,.03,2)),.053,.035,6)
    def line(x):
        return Vector((x,.03,1.72+.08*x*x))
    posts.rod([line(i*1.57/12) for i in range(-12,13)],[.009]*25,4)
    for center,drop in [(-1.,1.16),(-.04,.74),(.89,1.35)]:
        for i in range(14):
            def hem(j,t):
                x = center+.054*(j-7)
                return line(x)+Vector((.04*t,.032*sin(30*x)+.12*t*t,.018-drop*t))
            face = cloth.verts([hem(i,0),hem(i,1),hem(i+1,1),hem(i+1,0)])
            cloth.f.extend([face,cloth.verts([cloth.v[j] for j in face[::-1]])])
    save("Linen",[(posts,BARK),(cloth,CLOTH)],0)


def bush(name):
    for lod in [0,1]:
        leaves, wood = Part(),Part()
        for i in range(9 if name=="Elder" else 5):
            d = radial(i*2.39)
            base = d*.07-UP*.04
            length = rnd(1.3,2.1) if name=="Elder" else rnd(.47,.91)
            shoot = (UP+d*.39)*length
            if name=="Elder":
                segment(wood,base,base+shoot,.033,.007)
            for k in range(6 if lod==0 else 3):
                side = radial(k*2.4+i)
                card(leaves,i%2 if name=="Elder" else 15,base+shoot*(.13+.14*k),
                     (.18*UP+side*.24)*length,UP.cross(side)*.31*length)
        save(name,[(wood,BARK),(leaves,FOL)],lod)


def pea(wood, leaves, tie, lod):
    """Тонкие парные листочки, верхушки тянутся к перевязи на жерди."""
    if lod<2:
        segment(wood,Vector((0,-1.,1.43)),Vector((0,1.,1.43)),.018,.012)
    for i in range(6):
        y = .35*(i-2.5)
        for row in (-1,1):
            foot = Vector((row*.32,y,.09))
            shoot = Vector((-.358*row,0,1.5))
            if lod<2:
                segment(wood,foot,foot+shoot,.019,.009)
            if not lod and row==1:
                knot = Vector((0,y,1.43))
                segment(tie,knot-UP*.023,knot+UP*.019,.035,.038,5)
            if lod:
                for j in range(5 if lod==1 else 2):
                    d = radial(j*2.4+i)
                    card(leaves,15,foot+shoot*j/(5 if lod==1 else 2),
                         shoot*(.32 if lod==1 else .61)+d*.12,UP.cross(d)*.31)
                continue
            # По обе стороны стебля по два листочка. Короткий усик у верхней пары.
            for j in range(10):
                start = foot+shoot*(.03+j*.087)
                d = radial(2.4*j+i)
                side = UP.cross(d)
                stem = d*.144+UP*.076
                segment(wood,start,start+stem,.003,.0015,3)
                for k in (-1,1):
                    for step in (.32,.74):
                        card(leaves,14,start+stem*step,side*k*.134+UP*.049+d*.04,d*.127)
                if j%2==0:
                    card(leaves,15,start,UP*.32+d*.17,side*.26)
                if j%3==1:
                    tip = start+stem
                    wood.rod([tip,tip+UP*.055,tip+UP*.074+d*.04,tip+UP*.049+d*.048],.0016,3)


def bloom(part, top, petals, reach, rise):
    for j in range(petals):
        v = radial(j*tau/petals)
        w = UP.cross(v)*(reach*3.35/petals)
        tip = top+v*reach+UP*(rise+.005*sin(j*13.4))
        face = part.verts([top,tip-w,tip+v*.009,tip+w])
        part.f.extend([face,part.verts([part.v[i] for i in face[::-1]])])


def kitchen(wood, leaves, poppy, dill, gold, boards, lod):
    for row in (-1,1):
        if not lod:
            box(boards,.556*row,0,-.045,.019,1.155,.205)
            for y in (-.94,.94):
                box(boards,.583*row,y,-.066,.015,.033,.271)
        for i in range(6):
            base = Vector((.224*row+.061*sin(7*i),.35*(i-2.5)+.047*sin(12*i),.133))
            h = rnd(.25,.42) if row<0 else rnd(.57,.84)
            for j in range((9,4,1)[lod]):
                side = radial(j*2.4+i)
                if row<0:
                    card(leaves,14,base,UP*h*.72+side*.16,UP.cross(side)*.22)
                else:
                    card(leaves,12 if j%2 else 15,base,UP*h*(.41+.22*sin(j*4))+side*.22,UP.cross(side)*.29)
            if lod==2:
                continue
            for n in range(1 if lod else 3):
                top = base+UP*(h-.071*n)+radial(1.7*i+n*2.3)*.125
                segment(wood,base,top,.005,.002,3)
                if row>0 and not lod:
                    for m in range(3):
                        d = radial(2.4*m+n)
                        card(leaves,12,base.lerp(top,.22+.18*m),d*.16+UP*.11,UP.cross(d)*.15)
                if row<0:
                    bloom(gold if not lod else dill,top,12 if not lod else 6,.037,.014)
                elif (i+n)%2:
                    for j in range(8):
                        v = radial(j*tau/8)
                        tip = top+v*.096+UP*.06
                        segment(wood,top,tip,.002,.001,3)
                        bloom(dill,tip,3,.013,.008)
                else:
                    bloom(poppy,top,5,.051,.041)
                    segment(wood,top,top+UP*.028,.011,.008,4)


def beds(name):
    for lod in (None,0,1,2):
        soil = mound() if lod==0 else Part()
        if lod!=0:
            box(soil,0,0,-.06,.53,1.12,.2)
        parts = [(soil,EARTH)]
        if lod is not None:
            wood, leaves, flowers, dill, gold, boards = [Part() for _ in range(6)]
            if name=="Pulse":
                pea(wood,leaves,dill,lod)
            else:
                kitchen(wood,leaves,flowers,dill,gold,boards,lod)
            parts.extend([(wood,BARK),(leaves,FOL),(flowers,"MAT_Tile"),(dill,"MAT_Straw"),
                          (gold,"MAT_Horn"),(boards,"MAT_Oak_Old")])
        save(name,parts,lod)


def herbs():
    for name in ("Hay","Burdock","Plantain","Dandelion"):
        for lod in (0,1):
            leaf,seed = Part(),Part()
            if name=="Hay":
                for j in range(12 if not lod else 4):
                    d = radial(j*2.39)
                    base = d*rnd(.03,.24)-UP*.018
                    laid = j%3==0
                    height = rnd(.065,.14) if laid else rnd(.18,.38)
                    axis = UP*height+d*(.29 if laid else rnd(.04,.14))
                    card(leaf,12+j%2,base,axis,radial(j*1.77)*rnd(.17,.31))
                if not lod:
                    for j in range(7):
                        d = radial(j*2.39)
                        base = d*.07-UP*.012
                        bend = base+d*.08+UP*rnd(.09,.22)
                        seed.rod([base,bend,bend+d*.16+UP*rnd(-.07,.15)],[.004,.003,.001],3)
            else:
                size = {"Plantain":.15,"Burdock":.36,"Dandelion":.13}[name]
                for j in range(9 if lod==0 else 5):
                    d = radial(j*2.39)
                    reach = size*rnd(.69,1.14)
                    axis = (d+UP*rnd(.26,1.13))*reach
                    card(leaf,14 if name!="Dandelion" else 15,UP*.009,axis,UP.cross(d)*size*.87,.019)
                if name!="Burdock":
                    for j in range(3):
                        head = radial(j*2.3)*.07+UP*rnd(.15,.26)
                        segment(seed,-UP*.01,head,.003,.002,3)
                        if name=="Plantain":
                            segment(seed,head,head+UP*.065,.006,.003,4)
                        else:
                            segment(seed,head,head+UP*.014,.007,.023,7)
            save(name,[(leaf,FOL),(seed,"MAT_Straw")],lod)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.name = "03_Game"
    for mat in [*SWATCH,STONE,CLOTH,"MAT_Tile","MAT_Straw","MAT_Horn"]:
        bpy.data.materials.new(mat).diffuse_color = (*SWATCH.get(mat,(.55,.47,.36)),1)
    orchard()
    yard()
    bush("Elder")
    bush("Nettle")
    beds("Pulse")
    beds("Herbs")
    herbs()
    for obj in bpy.context.scene.objects:
        if obj.name.startswith("SM_") and not obj.name.startswith(("SM_Herbs_","SM_Pulse_","SM_Linen_")):
            summer(obj)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(WORK/"West.blend"),compress=True)


main()
