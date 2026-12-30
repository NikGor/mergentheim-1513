"""Переносные и придорожные вещи за стенами. Blender Z вверх, вид от города по +Y."""
import sys
from pathlib import Path
from math import sin, cos, pi, tau, atan2, hypot
import bpy
from mathutils import Vector

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from game_mesh import asset, OAK, IRON, STONE, ROPE, CLOTH, COLORS
from parts import rx, ry, loft

TILE, LIME, SHAKE = 'MAT_Tile', 'MAT_Lime', 'MAT_Shingle'
COLORS[SHAKE] = '827769'
BOTH = (-1, 1)


def weather(p, n):
    # Дождь выбелил верхние грани. У земли и под крышей остаётся тёмное дерево.
    return min(.98, .73 + .18*n.z + .08*sin(4*p.x + p.z)), .19 if p.z < .3 else .04


def timber(m, a, b, w, depth=None):
    a, b = Vector(a), Vector(b)
    m.box((a+b)/2, (w, depth or w, (b-a).length), rot=(b-a).to_track_quat('Z','Y').to_matrix())


def gable(m, x, y, z, width, length, rise):
    angle = atan2(rise, width/2)
    for s in BOTH:
        m.box((x+s*width/4, y, z+rise/2), (hypot(width/2,rise), length,.094),
              TILE, ry(s*angle), grain=1)
        if m.lod < 2:
            for d in BOTH:
                timber(m, (x,y+d*(length/2-.055),z+rise-.064),
                       (x+s*width/2,y+d*(length/2-.055),z-.066),.105)
            m.box((x+s*width/2,y,z-.045),(.073,length,.125))
    if m.lod < 2:
        for i in range(9 if not m.lod else 1):
            step = length/(9 if not m.lod else 1)
            m.bar((x,y-length/2+i*step,z+rise),(x,y-length/2+(i+1)*step,z+rise),.089,TILE,8)


def keeper(m):
    # Одно закрытое помещение. Широкая дверь обращена к подходу со стороны моста.
    x, y = 5.26, .92
    if m.lod < 0:
        m.box((x,y,1.22),(2.6,3.04,2.85))
        return
    if not m.lod:
        for i in range(5):
            for d in BOTH:
                m.box((x+(i-2)*.516,y+1.399*d,.046),(.512,.268,.512),STONE,wet=.46,tone=.82+.079*sin(i*3))
                m.box((x+1.165*d,y+(i-2)*.506,.046),(.26,.502,.512),STONE,wet=.47,tone=.83+.076*cos(i))
    else:
        m.box((x,y,.046),(2.59,3.06,.512),STONE if m.lod==1 else OAK)
    m.box((x,y,1.32),(2.36,2.86,2.085),LIME)
    m.add(loft([[(x-1.18,d,2.35),(x+1.18,d,2.35),(x,d,3.57)] for d in (y-1.43,y+1.43)]),LIME,0)
    gable(m,x,y,2.113,3.175,3.66,1.544)
    if m.lod == 2:
        for d in BOTH:
            m.box((x+1.18*d,y,1.32),(.151,.161,2.176))
            m.box((x,y+1.43*d,2.303),(2.49,.147,.165))
    if m.lod==2:
        m.box((x-.48,y-1.46,1.233),(.864,.089,1.86))
        return
    for s in BOTH:
        for z in (.35,2.305):
            m.box((x+1.185*s,y,z),(.149,3.01,.16))
            m.box((x,y+1.437*s,z),(2.34,.151,.16))
        for d in BOTH:
            m.box((x+1.18*s,y+d*1.43,1.32),(.162,.168,2.16))
            timber(m,(x+1.182*s,y+d*1.35,.431),(x+1.182*s,y+d*.49,1.271),.114)
            timber(m,(x+1.159*d,y+s*1.435,2.383),(x,y+s*1.435,3.47),.119)
        m.box((x,y+s*1.43,2.9),(.14,.156,1.18))
        # Смотровое оконце за скользящим ставнем.
        for offs in (-.46,.46):
            m.box((x+1.184*s,y+offs,1.315),(.15,.128,1.83))
        for z in (1.245,1.951):
            m.box((x+1.19*s,y,z),(.19,2.755,.106))
        m.box((x+1.193*s,y,1.6),(.037,.82,.6),tone=.69,soot=.91)
        for j in range(4):
            m.box((x+1.268*s,y+.161+.159*j,1.6),(.056,.155,.699),tone=.81+.05*j)
        for j in range(3):
            m.box((x+1.24*s,y-.34+.167*j,1.6),(.042,.041,.65))
    for d in (-.99,.028):
        m.box((x+d,y-1.44,1.32),(.137,.155,1.83))
    timber(m,(x+.125,y-1.44,.433),(x+1.09,y-1.44,2.208),.14)
    timber(m,(x-1.12,y+1.445,.432),(x+1.108,y+1.445,2.2),.135)
    for j in range(6):
        m.box((x-.844+.146*j,y-1.461,1.327),(.143,.056,1.805),tone=.75+.103*sin(2*j))
    m.box((x-.48,y-1.62,.054),(1.17,.477,.31),STONE)
    if not m.lod:
        for z in (.694,1.927):
            m.box((x-.815,y-1.509,z),(.412,.026,.057),IRON)
            for u in (-.941,-.762,-.636):
                m.bar((x+u,y-1.53,z),(x+u,y-1.503,z),.015,IRON)
        m.ring((x-.152,y-1.532,1.166),.042,.056,.017,IRON,12,rx(pi/2))
        m.box((x-.152,y-1.502,1.207),(.072,.048,.054),IRON)


def barrier(m):
    m.weather = weather
    keeper(m)
    for s in BOTH:
        x = 2.26*s
        m.box((x,0,.472),(.248,.265,1.33))
        if m.lod < 0:
            continue
        for d in BOTH:
            timber(m,(x,d*.071,1.09),(x+.014*d,d*.177,1.655+.038*d),.109)
        if not m.lod:
            for j in range(5):
                m.bar((x+.167*cos(j*1.26),.17*sin(j*1.26),-.095),
                      (x+.18*cos(j*1.26),.18*sin(j*1.26),.129+.036*sin(j*4)),.108,STONE,5)
    # Жердь отклонена от вертикали на 17 градусов. Её длины хватает до второй вилки.
    axis = Vector((-sin(.295),0,cos(.295)))
    pin = Vector((2.26,0,1.343))
    a,b = pin-.991*axis,pin+4.793*axis
    if m.lod < 0:
        timber(m,a,b,.146)
        m.box((2.507,0,.544),(.49,.856,.464))
        return
    m.bar(a,b,.078,OAK,9 if not m.lod else 5)
    m.bar((2.26,-.254,1.343),(2.26,.254,1.343),.043,IRON if not m.lod else OAK)
    for j in range(7 if m.lod==0 else 1):
        angle = j*tau/6
        off = .157 if j<6 and not m.lod else 0
        x,z = 2.509+off*cos(angle),.532+off*sin(angle)
        m.bar((x,-.418-.019*sin(j),z),(x,.404+.046*cos(j),z),
              .079 if not m.lod else .218,OAK,8,tone=.74+.086*sin(3*j))
    if not m.lod:
        for d in BOTH:
            m.ring((2.509,.239*d,.532),.221,.243,.053,ROPE,14,rx(pi/2))
            m.cord([(2.277,.239*d,.536),(2.394,.074*d,.921),(2.497,.038*d,.931),
                    (2.746,.239*d,.532)],.019,6)
            m.ring((2.26,.189*d,1.343),.043,.068,.035,IRON,9,rx(pi/2))


def bleaching(m):
    # Полотна на отлогой траве у Таубера. Направление основы вдоль длинной кромки.
    m.weather = weather
    if m.lod < 0:
        m.box((-2.34,-1.47,.128),(.54,.54,.42))
        return
    for j in range(4):
        x0 = (j-1.5)*1.28
        rows = []
        n = (26,9,3)[m.lod]
        for k in range(n+1):
            y = (k/n-.5)*(4.61+.39*cos(j*3))+.18*sin(5*j)
            x = x0+.053*sin(1.38*y+j)
            def point(u):
                a = x+u
                z = .019+.0092*a+.003*y+.014*sin(4*y+j)**8
                return a, y, z+.009*cos(8*u+j)
            rows.append([point(u) for u in (-.489,-.237,.094,.48)])
        # Замкнутый профиль удерживает нормали на одной стороне у каждого сгиба.
        hem = [row + [(a,b,h-.004) for a,b,h in reversed(row)] for row in rows]
        m.add(loft(hem),CLOTH,1,wet=.18+.065*j,age=.086)
        if not m.lod:
            for row in (rows[0],rows[-1]):
                for a,b,h in (row[0],row[-1]):
                    m.bar((a,b,h-.12),(a+.013,b,h+.081),.017)
    m.lathe((-2.34,-1.47,0),[(-.052,.212),(.341,.259),(.341,.234),(.076,.195)],OAK,12)
    if m.lod<2:
        for z,r in ((.075,.231),(.287,.256)):
            m.ring((-2.34,-1.47,z),r-.012,r+.004,.028,IRON,12)


def wheel(m, x, y):
    center = Vector((x,y,.354))
    if m.lod == 2:
        m.bar((x-.06,y,.354),(x+.06,y,.354),.354,OAK,8)
        return
    m.ring(center,.282,.354,.086,OAK,18 if not m.lod else 10,ry(pi/2),tone=.78)
    m.bar((x-.107,y,.354),(x+.107,y,.354),.089,OAK,9,tone=.77)
    for j in range(4):
        offset = Vector((0,.295*sin(pi*j/4),.295*cos(pi*j/4)))
        timber(m,center-offset,center+offset,.039)
    if not m.lod:
        m.ring(center,.349,.36,.078,IRON,20,ry(pi/2))
        m.bar((x-.131,y,.354),(x+.131,y,.354),.025,IRON)


def crossbow(m, x, y, z, tilt):
    # Ложе висит на петле за тетиву, концы дуги обращены вниз.
    def at(u, v, h):
        return Vector((x,y,z)) + ry(tilt) @ Vector((u,v,h))
    timber(m,at(0,0,-.743),at(0,0,.066),.064,.053)
    for s in BOTH:
        stem = at(0,0,0)
        for j in range(1,5):
            tip = at(s*.107*j,0,-.009*j*j)
            timber(m,stem,tip,.037-.003*j,.035)
            stem = tip
        if not m.lod:
            m.bar(tip,at(0,-.027,-.281),.004,ROPE,4)
            m.bar(at(.035*s,0,.01),at(.038*s,.026,.162),.009,IRON,5)
    if not m.lod:
        m.bar(at(-.038,.026,.162),at(.038,.026,.162),.009,IRON)
        m.bar(at(0,-.027,-.269),at(0,-.091,-.413),.009,IRON)
        m.box(at(0,0,-.035),(.078,.074,.06),IRON,ry(tilt))


def pavilion(m):
    m.weather = weather
    if m.lod < 0:
        m.box((0,0,.32),(3.68,2.51,.64))
        for s in BOTH:
            for d in BOTH:
                m.box((1.57*s,1.116*d,1.71),(.166,.166,2.24))
        m.box((0,.476,.863),(2.97,.355,.49))
        return
    for d in BOTH:
        for s in BOTH:
            wheel(m,1.747*s,.87*d)
            m.box((1.57*s,1.116*d,1.76),(.16,.16,2.32))
            if m.lod<2:
                timber(m,(1.57*s,1.116*d,2.246),(.926*s,1.116*d,2.794),.109)
                timber(m,(1.57*s,1.116*d,2.28),(1.57*s,.604*d,2.8),.112)
        m.box((0,1.116*d,2.818),(3.65,.17,.178))
        m.box((1.57*d,0,2.818),(.166,2.71,.184))
        if m.lod < 2:
            m.box((0,.87*d,.354),(3.74,.146,.155))
            m.box((1.13*d,0,.499),(.152,2.461,.158))
            m.box((1.017*d,.476,.82),(.16,.28,.41))
    boards = 13 if not m.lod else 1
    for j in range(boards):
        m.box((0,2.45*((j+.5)/boards-.5),.611),(3.32,2.45/boards-.006,.072),tone=.89+.067*sin(j*4))
    m.box((0,.476,1.042),(2.96,.355,.085))
    if m.lod < 2:
        m.box((0,.856,2.49),(3.18,.098,.099))
        for s in BOTH:
            m.box((s*1.526,.856,2.659),(.083,.084,.359))
        for j in range(3):
            crossbow(m,(j-1)*.983,.811,2.364,(.123,-.034,-.164)[j])
    # Четыре ската и короткий конёк, как на листе 126.
    for s in BOTH:
        for end in (False,True):
            if end:
                panel = [(2.026*s,-1.56,2.756),(2.026*s,1.56,2.756),(.861*s,0,3.951)]
            else:
                panel = [(-2.026,1.56*s,2.756),(2.026,1.56*s,2.756),(.861,0,3.951),(-.861,0,3.951)]
            m.add(loft([panel,[(x,y,z-.084) for x,y,z in panel]]),SHAKE,int(end))
        if m.lod < 2:
            for d in BOTH:
                timber(m,(2.026*s,1.56*d,2.746),(.861*s,0,3.946),.066)
            m.box((0,s*1.551,2.684),(4.07,.062,.112))
            m.box((2.02*s,0,2.683),(.058,3.11,.116))
        m.bar((.844*s,0,3.83),(.844*s,0,4.58),.025,OAK,6)
        if not m.lod:
            m.bar((.844*s,0,4.561),(.844*s,0,4.611),.042,OAK,8)
        flutter = [[(.844*s+u,v,z) for z in (4.209+h,4.519+h-cut)]
                   for u,v,h,cut in [(0,0,0,0),(.108,.058,-.017,0),(.207,.053,-.036,0),(.348,-.012,-.018,.024),(.452,-.019,-.048,.074),(.569,.088,-.104,.094)]]
        if m.lod == 2:
            flutter = flutter[::2] + [flutter[-1]]
        for a,b in zip(flutter,flutter[1:]):
            m.add(loft([[(x,y+dy,z) for x,y,z in a+b[::-1]] for dy in (0,.007)]),CLOTH,0,age=.12)
    m.bar((-.938,0,3.946),(.938,0,3.946),.071,OAK,7)


def target(m):
    m.weather = weather
    if m.lod < 0:
        m.box((0,0,1.17),(2.54,.56,2.64))
        m.box((2.382,-.201,.94),(1.652,.624,2.21))
        m.box((3.064,.491,.94),(.31,1.09,2.21))
        return
    gable(m,0,0,2.194,3.15,1.813,.929)
    for s in BOTH:
        m.box((1.173*s,0,1.154),(.182,.192,2.654))
        if m.lod<2:
            timber(m,(1.173*s,0,1.846),(.732*s,0,2.347),.102)
            timber(m,(1.173*s,.84,-.13),(1.173*s,.03,1.183),.124)
            m.box((0,0,1.284+.456*s),(2.267,.101,.102))
    m.box((0,0,2.421),(2.66,.156,.186))
    m.bar((0,-.24,1.276),(0,-.048,1.276),.739,OAK,28 if not m.lod else 12,soot=.71,tone=.7)
    if m.lod < 2:
        m.bar((0,-.153,1.994),(0,-.153,2.378),.016,IRON)
        for d in BOTH:
            m.bar((1.173*d,-.132,1.74),(1.173*d,-.067,1.74),.036,IRON,7)
        for r in (.711,.384,.119):
            m.ring((0,-.247,1.276),r-.019,r,.017,OAK,24,rx(pi/2),tone=1.164)
        m.bar((0,-.27,1.276),(0,-.241,1.276),.064,OAK if m.lod else LIME,12)
        for j in range(18 if not m.lod else 0):
            r=.083+.416*sin(j*17)**2
            m.bar((r*cos(2.4*j),-.258,1.276+r*sin(2.4*j)),(r*cos(2.4*j),-.231,1.276+r*sin(2.4*j)),.014,IRON,5)
    # Щиток для показывающего, с возвратом кладки по торцу.
    rubble = 'MAT_Rubble'
    m.box((2.382,-.163,.904),(1.593,.501,2.13),rubble)
    m.box((3.064,.491,.916),(.31,1.09,2.17),rubble)
    if m.lod == 2:
        return
    from random import Random
    rng = Random(126)
    # Три крупных постелистых камня, мелкий забуток в швах и под дерниной.
    levels = [-.14,.42,.653,.867,1.362,1.589,1.764,2.015]
    for k,(lo,hi) in enumerate(zip(levels,levels[1:])):
        cuts = ([0,.73,1.65] if k == 0 else [0,.357,1.31,1.65] if k == 3 else
                [0,.31+rng.uniform(-.11,.1),.746+rng.uniform(-.16,.11),1.25+rng.uniform(-.12,.13),1.65])
        for a,b in zip(cuts,cuts[1:]):
            rings=[]
            for depth, inset in ((.108,.014),(-.443,0),(-rng.uniform(.503,.568),.037)):
                rings.append([(1.556+u+su*(inset+rng.uniform(-.014,.016)),depth,
                               h+sh*(inset+rng.uniform(-.017,.02))+.029*sin(7*u+3*h))
                              for u,su,h,sh in [(a,1,lo,1),(b,-1,lo,1),(b,-1,hi,-1),(a,1,hi,-1)]])
            m.add(loft(rings),rubble,0,wet=.14+.46*(k<2),age=rng.uniform(.26,.92))
        m.box((3.06,.57,(lo+hi)/2),(.345,.94,hi-lo-.008),rubble,wet=.43)
    for k in range(8):
        x=1.644+k*.213
        m.box((x,-.21,2.044+.044*sin(x*5)),(.249,.769+.055*sin(k),.149),'MAT_Grass',ry(.134*cos(k)),wet=.4)
        if not m.lod:
            for j in range(7):
                x0=x+rng.uniform(-.12,.12)
                m.bar((x0,-.565,2.063),(x0+.025,-.634,2.089+rng.uniform(-.148,.084)),.016,'MAT_Grass',4)


def rails(m):
    m.weather = weather
    if m.lod<0:
        m.box((1.5,0,.498),(3.,.13,1.27))
        return
    # Парные колышки удерживают концы жердей. На торцах у входа остаётся по одному.
    for x in (.064, 2.936):
        m.box((x,0,.544),(.092,.131,1.554),wet=.28)
    for j,h in enumerate((.488,1.053)):
        m.bar((-.031,-.084,h),(3.034,-.081,h+.013*(1-2*j)),.047,OAK,6 if not m.lod else 4)
        if not m.lod:
            for x in (.064, 2.936):
                m.bar((x,-.148,h),(x,.037,h),.012,IRON)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.name = 'Outskirts'
    for name,draw,at in MODELS:
        asset(name,at,draw,(15000,3000,450))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1],compress=True)


MODELS = [('TollBeam',barrier,(0,0,0)), ('Bleach',bleaching,(0,8,0)),
          ('ShootCart',pavilion,(0,15,0)), ('Mark',target,(0,24,0)), ('Rails',rails,(-6,16,0))]
if __name__ == "__main__":
    build()
