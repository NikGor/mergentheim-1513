"""Игровые уровни в отдельной сцене. Авторская сборка нужна для измерения и смены профиля."""
import math
from math import tau,pi,sin,cos
import json

import bpy
from mathutils import Vector as V, Matrix

from surface import Batch,root,X,Y,Z,OAK,FRESH,WOOD,IRON,STONE,LIME,TILE,DARK,WATER,GROUND
from houses import envelope
import build as B
import layout as L


def anchor(obj,key,position):
    # Имена Blender общие для всех сцен, игровому якорю оставляем точное имя.
    other=bpy.data.objects.get(key)
    if other:
        other.name="REF_"+key
    point=bpy.data.objects.new(key,None)
    point.location=position
    obj.users_collection[0].objects.link(point)
    point.parent=obj


def wheel(b):
    # Слой свежего дуба зарезервирован вращающемуся узлу даже после слияния в GLB.
    level=b.level
    origin=V((L.WX,L.WY,L.WZ))
    if level==0:
        for obj in bpy.data.scenes["01_Mill"].objects:
            if obj.type!="MESH":
                continue
            if obj["order"]==6 or obj.name.endswith("Journal_0"):
                b.copy(obj,FRESH,damp=.48,axis_local=X if any(s in obj.name for s in ("Hub","Journal","Float")) else None)
        b.box((-1.27,L.WY,L.WZ),(3.42,.38,.38),FRESH,damp=.44)
        return
    b.cylinder((-3.52,L.WY,L.WZ),(.44,L.WY,L.WZ),.19,FRESH,10)
    for k in (-1,1):
        p=origin+k*.58*X
        count=24 if level==1 else 12
        if level==1:
            b.cylinder(p-X*.126,p+X*.126,.34,FRESH,10)
        for j in range(count):
            rot=Matrix.Rotation(tau*j/count,3,"X")
            chord=2*1.595*math.tan(pi/count)
            b.box(p+rot@Z*1.595,(.144,chord,.20),FRESH,rot)
            if j%(count//4)==0:
                b.box(p,(.099,.14,3.04),FRESH,Matrix.Rotation(tau*j/(2*count),3,"X"))
    for j in range(24 if level==1 else 12):
        rot=Matrix.Rotation(tau*j/(24 if level==1 else 12),3,"X")
        b.box(origin+rot@Z*1.815,(1.56,.048,.25),FRESH,rot,damp=.56)


def exposed(b):
    # Источник мельничной машины остановлен на нулевой фазе. Жернова, венец и цевки не выбираются.
    lod=b.level
    if lod==2:
        for x in (-5.25,.78):
            b.box((x,3.,-2.6),(.63,1.1,5.1),OAK)
        b.box((L.WX,.5,L.BED),(1.82,19,.17),OAK)
        return
    for ob in bpy.data.scenes["01_Mill"].objects:
        if ob.type!="MESH":
            continue
        name=ob.name.split("_",2)[-1]
        g=ob["order"]
        if g==1 and not lod and name.startswith("Pillar_0"):
            x,y,z=ob.location
            lo,hi=z-ob.dimensions.z/2,z+ob.dimensions.z/2
            n=math.ceil((hi-lo)/.27)
            for i in range(n):
                t=(hi-lo)/n
                d=b.rng.uniform(-.017,.017)
                p=V((x,y,lo+(i+.5)*t))
                w=.622+d
                a=.697-d
                b.box(p,(w,a,t-.006),"Ashlar",age=.66,damp=.54 if p.z<-3.1 else .18)
                if -4.1<p.z<-3.47:
                    b.transfer(13,(x,y-.5*a-.003,p.z),.49*X,.265*Z)
            continue
        if g in (1,9):
            if lod==1 and (name.startswith(("Joist","Packing","Hatch")) or name.startswith("Pillar_1")):
                continue
            b.copy(ob,STONE if g==1 else OAK)
        elif g==2:
            if lod==1 and name.startswith(("Punt","RaceTie")):
                continue
            b.copy(ob,STONE if name.startswith(("Punt","Weir","Bypass")) else OAK,damp=.76)
        elif g==3:
            is_lift=ob.parent and ob.parent.name=="GATE_Lift"
            b.copy(ob,WOOD if is_lift else OAK,damp=.69)
        elif g==4 and name.endswith("_0") and not name.startswith("Foot"):
            b.copy(ob,STONE if name.startswith("Pier") else OAK)
        elif name=="Jaw_0_1":
            b.copy(ob,OAK)
    # Правая опора в фасаде двигателя воспринимает вторую цапфу до стены.
    b.box((.68,3.1,-3.645),(.52,.63,2.67),STONE)
    b.box((.68,3.1,-2.27),(.51,.63,.08),OAK)
    b.box((.77,3.10,-1.28),(.19,3.2,2.06),OAK)
    # Настил толщиной 40 мм опирается на верх балок. Над рабочим пролётом
    # остаётся съёмная часть до среднего ряда. Подкладки лежат в зазорах.
    for x1,x2 in ((-12.,-4.02),(4.02,12.)):
        b.box(((x1+x2)/2,2.82,-.020),(x2-x1,5.13,.04),OAK)
    b.box((0.,8.18,-.020),(24.,5.13,.04),OAK)
    if lod==1:
        return
    for j in range(4):
        # Доски на невысоких прокладках у глухого участка над берегом.
        for k in range(3):
            b.box((9.95,-.70+k*.22,.15+j*.077),(3.13-j*.053,.21,.076),OAK,age=.22)
    for x in (8.75,11.02):
        b.box((x,-.48,.036),( .17,.72,.15),OAK)
    for k in range(4):
        p=V((3.45,-1.03+k*.285,.105))
        b.cylinder(p,p+X*(2.08+k*.179),.136,"Bark",12)
    # Лежни над откосом под брёвнами. Левый конец примыкает к береговому быку.
    for x in (3.65,5.26):
        b.box((x,-.55,-.127),(.215,1.3,.19),OAK)
        b.box((x,-.88,-1.97),(.25,.25,3.555),OAK,damp=.6)
    for x,y,z in [(5.9,-1.2,.65),(6.37,-.75,.78),(6.5,-1.34,.57)]:
        # Холст провисает между перевязью и набивкой. Горловину собирают в складки.
        rings=[(-.033,.176),(.02,.224),(.19,.254),(.52,.245),(.707,.208),(.83,.105),(.89,.049),(.972,.089),(1.,.092)]
        pts=[]
        steps=17
        for k,(h,r) in enumerate(rings):
            for i in range(steps):
                t=tau*i/steps
                f=r*(1.+.037*sin(3*t+x)+(.14 if k>4 else .04)*cos(t*6+x)+.015*sin(y+t*7))
                pts.append((x+f*cos(t)+.073*h*h,y+.82*f*sin(t)-.021*h,h*z+(.023*sin(t*4+x) if k==8 else 0)))
        faces=[]
        for j in range(len(rings)-1):
            for i in range(steps):
                a=j*steps+i
                c=j*steps+(i+1)%steps
                faces.append((a,c,c+steps,a+steps))
        faces.extend([tuple(range(steps-1,-1,-1)),tuple(range(len(pts)-steps,len(pts)))])
        b.add(pts,faces,"Clay",Z,.72)
        tie=V((x+.056,y-.019,.89*z))
        b.cylinder(tie-Z*.012,tie+Z*.012,.065,OAK,12)
        b.beam(tie-Y*.048,tie-Y*.16-Z*.18,.014,.014,OAK)
        b.beam(tie-Y*.053,tie-Y*.12-Z*.156-X*.048,.013,.013,OAK)
    # Нагельные головы на концах балок, кровельные подкосы у рабочей двери.
    for x in L.XROWS:
        for z in (2.43,5.18):
            b.cylinder((x,-.14,z),(x,-.125,z),.025,OAK,8)
    for x in (6.14,8.86):
        b.beam((x,-.12,1.8),(x,-.82,2.26),.11,.095,OAK)
    b.beam((5.79,-.85,2.33),(9.21,-.85,2.33),.13,.14,OAK)
    b.prism([(5.76,-1,2.33),(9.24,-1,2.33),(9.24,-.02,2.68),(5.76,-.02,2.68)],Z*.067,OAK)
    # Выступающий ряд над дверью. Видна тень каждого концa и подбой из дуба.
    for j in range(5):
        row=V((5.75,-1.052+j*.204,2.411+.073*j))
        for i in range(16+j%2):
            left=max(0.,(i-.5*(j%2))*.219)
            right=min(3.50,(i+1-.5*(j%2))*.219)
            p=row+Y*b.rng.uniform(-.015,.009)
            b.prism([p+X*(left+.012),p+X*(right-.012),
                     p+X*right+Y*.018,p+X*right+Y*.238+Z*.056,
                     p+X*left+Y*.238+Z*.056,p+X*left+Y*.018],.023*Z,TILE)
    # Разъёмные полосы на створках, петли, кольцо с неполностью круглой дужкой.
    for sign in (-1,1):
        for z in (.46,1.79):
            x=7.5+sign*1.17
            length=1.027 if z<.5 else .876
            def peg(dx,dz):
                return V((x-sign*dx,-.024,z+dz))
            b.prism([peg(.01,-.052),peg(.01,.052),peg(length-.15,.032),
                     peg(length,.001),peg(length-.096,-.029)],-.031*Y,IRON)
            b.cylinder(peg(0,-.093),peg(0,.098),.032,IRON)
            for dx in (.036,.229,.483,length-.13):
                a=peg(dx,0.)-.029*Y
                b.cylinder(a,a-Y*.024,.022,IRON,7,r2=.011)
    plate=V((7.724,-.046,1.08))
    b.box(plate,(.137,.034,.198),IRON)
    b.cylinder(plate,plate-Y*.097,.022,IRON)
    for i in range(13):
        def loop(k):
            t=tau*k/13
            return plate+X*.082*cos(t)-Y*(.067-.018*sin(t))+Z*(.097*sin(t)-.089)
        b.cylinder(loop(i),loop(i+1),.012,IRON,6)
    for j in range(6):
        x=6.294+(j+.50)*.402
        b.box((x,-.185,.016),(.396,b.rng.uniform(.38,.466),b.rng.uniform(.079,.114)),"Ashlar",age=.85)
    for i in range(28):
        x=b.rng.uniform(8.67,11.07)
        p=V((x,b.rng.uniform(-1.07,-.897),b.rng.uniform(-.009,.008)))
        b.beam(p,p+V((b.rng.uniform(-.14,.24),.036,.01)),.019,.008,OAK)


def building(scene,mill):
    name="Pfaffenmuehle" if mill else "Engineer"
    origin=root(scene,name,V() if mill else V((33,0,0)))
    anchor(origin,"ANCHOR_pfaffenmuehle" if mill else "ANCHOR_place__engineer",(7.5 if mill else 0,0,0))
    for lod in range(3):
        b=Batch(name,lod,origin,wet=mill)
        envelope(b,mill)
        if mill:
            exposed(b)
            rotor=Batch(name,lod,origin,"Rotor",True)
            wheel(rotor)
            rotor.finish()
        b.finish()
    c=Batch(name,0,origin,collision=True)
    if mill:
        c.box((0,5.5,4.4),(24,11,8.96))
        for x in (-8.4,6.35):
            c.box((x,5.5,-2.565),(7.2 if x<0 else 11.3,11,4.97))
        c.box((L.WX,L.WY,L.WZ),(1.61,3.89,3.89))
        c.box((L.WX,L.GATE,-2.62),(1.98,.49,3.41))
        c.box((5.15,-.71,.295),(3.75,1.42,.59))
        c.box((9.95,-.47,.215),(3.20,.95,.43))
    else:
        for s in (-1,1):
            c.box((s*2.783,5.67,3.81),(2.834,11.34,10.72))
        c.box((0,5.67,5.90),(2.732,11.34,6.54))
    c.finish()
    if mill:
        # Порог над сушей. Центр колеса по-прежнему в той же точке плана.
        for item in origin.users_collection[0].objects:
            if item.type=="MESH":
                item.data.transform(Matrix.Translation(-L.DOOR_X*X))
            elif item.name.startswith("ANCHOR_"):
                item.location.x-=L.DOOR_X


def bore_details(b):
    for y in (-1.88,-1.51,-1.07):
        b.transfer(14,(-.63,y,.021),1.01*X,.81*Y)
    # Круглая стружка у горловины, выведенная из сверла. Короткие щепки у упора.
    for k in range(22):
        p=V((b.rng.uniform(-.37,.34),b.rng.uniform(-2.01,-1.62),.022))
        u=Matrix.Rotation(b.rng.random()*tau,3,"Z")@X
        v=Z.cross(u)
        r=b.rng.uniform(.012,.035)
        pts=[]
        for j in range(9):
            t=tau*j/7
            center=p+r*((1.+.18*j)*cos(t)*u+(1.+sin(t))*Z+.30*j*v)
            ridge=center+.0023*(cos(t)*u+sin(t)*Z)
            pts.extend([center-.012*v,center+.012*v,ridge])
        # Треугольное поперечное сечение тонкой стружки даёт две рабочие
        # стороны без совпадающих многоугольников, удаляемых экспортёром.
        faces=[(j*3+s,j*3+(s+1)%3,(j+1)*3+(s+1)%3,(j+1)*3+s)
               for j in range(8) for s in range(3)]
        b.add(pts,faces,FRESH,u,.11)
    for k in range(25):
        p=V((b.rng.uniform(-.76,.39),b.rng.uniform(-2.02,-1.28),.018))
        b.beam(p,p+V((b.rng.uniform(-.13,.14),.037,.003)),b.rng.uniform(.008,.025),.006,FRESH)
    # Стяжки вокруг торца трубы и деревянные клинья в козлах.
    for j in range(16):
        t=tau*j/16
        b.box((.142*cos(t),-1.715,.94+.142*sin(t)),(.007,.032,.057),IRON,Matrix.Rotation(-t,3,"Y"))
    for y in (-1.35,1.32):
        for s in (-1,1):
            b.prism([(s*.245,y-.16,.816),(s*.095,y-.16,.816),(s*.17,y-.16,.886)],.32*Y,OAK)


def winch_details(b):
    # Канат касательно уходит с четырёх витков на барабане к неподвижному блоку.
    phi=math.atan2(1.36,.76)+math.acos(-.015/math.hypot(.76,1.36))
    vertices=[]
    for i in range(69):
        t=phi+i*tau/17
        radial=V((0,cos(t),sin(t)))
        center=V((-.025*i/17,-.625,.98))+.157*radial
        for sign,side in ((1,1),(-1,1),(-1,-1),(1,-1)):
            vertices.append(center+.009*(sign*X+side*radial))
    faces=[(j*4+k,j*4+(k+1)%4,(j+1)*4+(k+1)%4,(j+1)*4+k) for j in range(68) for k in range(4)]
    # Одна развёртка по четырём виткам. Шов лежит вдоль ребра.
    step=tau*.157/17
    for i,face in enumerate(faces):
        j,k=divmod(i,4)
        b.coords[len(b.fc)+i]=[(u*step,v*.018) for u,v in ((j,k),(j,k+1),(j+1,k+1),(j+1,k))]
    b.add(vertices,faces,"Rope",Y)
    for x in (-.6,.6):
        for z in (.213,1.73,2.68):
            p=V((x,.045,z))
            b.cylinder(p,p-Y*.043,.038,OAK,7,r2=.028)
        b.box((x,-.625,.903),(.215,.267,.044),IRON)
    for j in range(8):
        t=tau*j/8
        b.box((1.12,-.625+.029*cos(t),1.408+.029*sin(t)),(.201,.015,.027),FRESH,Matrix.Rotation(t,3,"X"))


def trades(scene,boring):
    name="PipeBench" if boring else "BlockWinch"
    origin=root(scene,name,V((27 if boring else 39,-7,0)))
    shift=V((0,-4.8,0) if boring else (-2.34,-4.655,0))
    g=14 if boring else 15
    for lod in range(3):
        b=Batch(name,lod,origin)
        if not lod:
            for o in bpy.data.scenes["04_Tools"].objects:
                if o.type!="MESH" or o["order"]!=g:
                    continue
                tag=o.name.split("_")[2]
                m=IRON if tag in ("Spoon","Auger","BarrelPin","SheavePin","Crank") else (
                    FRESH if tag in ("Pipe","Blank","Barrel","Handgrip","Grip") else (
                    "Rope" if tag=="Rope" else OAK))
                b.copy(o,m,shift,axis_local=Z if tag=="Rope" else Y if tag in ("Pipe","Blank","Spoon","Auger") else None)
        elif boring:
            for y in (-1.35,1.32):
                b.box((0,y,.40),(.91,.18,.80),OAK)
            if lod==1:
                for i,x in enumerate((0,.885,1.175)):
                    z=.94 if i==0 else .29
                    b.cylinder((x,-1.8,z),(x,1.8,z),.14,FRESH,10)
                    b.cylinder((x,-1.81,z),(x,-1.8,z),.038,DARK,8)
                b.box((0,-2.85,.94),(.05,2.1,.05),IRON)
                b.box((0,-3.9,.94),(.08,.08,.78),OAK)
                for y in (-1.30,1.30):
                    b.box((1.,y,.075),(.62,.24,.15),OAK)
            else:
                b.cylinder((0,-1.8,.94),(0,1.8,.94),.14,FRESH,6)
                b.box((1,0,.24),(.48,3.60,.28),OAK)
        else:
            for s in (-1,1):
                b.box((s*.60,.135,1.31),(.18,.18,2.62),OAK)
            b.box((0,.135,2.71),(1.56,.25,.18),OAK)
            b.cylinder((-.65,-.625,.98),(.65,-.625,.98),.16,FRESH,8)
            if lod==1:
                for s in (-1,1):
                    b.box((s*.60,0,.065),(.20,2.55,.13),OAK)
                    for sign in (-1,1):
                        b.beam((s*.60,sign*1.05,.13),(s*.60,.135,1.88),.12,.12,OAK)
                b.cylinder((-.06,.135,2.34),(.06,.135,2.34),.16,FRESH,10)
                b.beam((0,-.78,1.02),(0,.0,2.43),.034,.034,"Rope")
                b.box((0,.302,1.50),(.033,.033,1.71),"Rope")
        if not lod:
            if boring:
                bore_details(b)
            else:
                winch_details(b)
        item=b.finish()
        assert item["triangles"]<=(3000,700,80)[lod]
    c=Batch(name,0,origin,collision=True)
    if boring:
        c.box((0,0,.535),(1.16,3.60,1.07))
        c.box((.995,0,.22),(.64,3.60,.44))
        c.box((0,-2.85,.94),(.12,2.1,.21))
    else:
        c.box((.14,0,1.40),(1.91,2.56,2.80))
    c.finish()


def game_scene(path):
    from streams import reaches
    data=json.loads(path.read_text())
    for name in ("01_Mill","03_Workshop","05_Stadtbach"):
        B.active=bpy.data.scenes[name]
        bpy.context.window.scene=B.active
        B.active.frame_set(1)
        bpy.context.view_layer.update()
    sc=B.scene("08_Game")
    bpy.context.window.scene=sc
    for flag in (True,False):
        building(sc,flag)
        trades(sc,flag)
    reaches(sc,data)
    for col in sc.collection.children:
        col.hide_viewport=col.name!="Game_Pfaffenmuehle"
        col.hide_render=col.hide_viewport
    B.camera(sc,(0,3.3,3.15),(10,-20,7),34,1.40)
    return sc
