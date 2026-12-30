"""Малые конструкции на одном монтажном листе, в каждой коллекции местный ноль."""
from math import cos, sin, tau, pi, sqrt, radians, atan
import bpy
from parts import block, box, beam, loft, cylinder, part, moved, tube, circles, rx, ry, rz
from spec import CHANNEL, BANK, DECKS, THICK, FALL


def barrel(group):
    # Радиус клёпки на каждом уровне. Внутренний ряд отступает на толщину стенки.
    count=18
    profile=[(0,.255),(.042,.264),(.068,.27),(.16,.29),(.30,.315),(.45,.324),
             (.60,.315),(.74,.29),(.832,.27),(.858,.264),(.90,.255)]
    half=pi/count
    rows=[]
    for a in (-half,-half/2,0,half/2,half):
        # Продольные пазы под верхнее и нижнее днища.
        wall=profile+[(.90,.231),(.858,.240),(.858,.251),(.832,.251),(.832,.246)]+[
            (z,r-.024) for z,r in profile[3:-3][::-1]]+[
            (.068,.246),(.068,.251),(.042,.251),(.042,.240),(0,.231)]
        rows.append([(r*cos(a),r*sin(a),z) for z,r in wall])
    for j in range(count):
        part(group,f'Barrel_Stave_{j:02}','board',loft(rows),rot=rz(j*tau/count),key='Stave')
    for j,z in enumerate((.055,.845)):
        part(group,'Barrel_Head_'+str(j),'rim',cylinder(.251,.026,72),(0,0,z),key='Head')
    for j,z in enumerate((.090,.124,.224,.676,.776,.810)):
        def radius(level):
            for (a,ra),(b,rb) in zip(profile,profile[1:]):
                if a<=level<=b:
                    return ra+(rb-ra)*(level-a)/(b-a)
        r0,r1=radius(z-.012),radius(z+.012)
        rings=[(-.012,r0),(-.012,r0+.012),(.012,r1+.012),(.012,r1)]
        part(group,'Barrel_Hoop_'+str(j),'hub',loft(circles(rings,72),True),(0,0,z))


def rope(turns=7,segments=32,n=7):
    """Спираль с непрерывным спуском в точке касания барабана."""
    rows=[]
    for j in range(turns*segments+1):
        a=tau*j/segments
        x=(j/segments-turns)*.020
        rows.append([(x+.009*cos(tau*k/n),-(.115+.009*sin(tau*k/n))*cos(a),
                      1.53-(.115+.009*sin(tau*k/n))*sin(a)) for k in range(n)])
    rows.append([(x,y,.838) for x,y,z in rows[-1]])
    return loft(rows)


def well(group):
    # Горловина под типовой радиус места 0,90 м. Кладка обозначена объёмом.
    part(group,'Well_Curb','outline',tube(.36,.485,.76,16),(0,0,.38))
    part(group,'Well_Cap','stand',tube(.35,.510,.10,16),(0,0,.81))
    for sign in (-1,1):
        x=sign*.584
        post=loft([[(a*u/2,b*v/2,z) for a,b in ((1,1),(-1,1),(-1,-1),(1,-1))]
                   for z,u,v in ((.035,.056,.09),(.124,.056,.09),(.124,.12,.17),(1.75,.12,.17))])
        part(group,'Well_Post_'+str(sign),'support',post,(x,0,0),key='WellPost',
             holes=[moved(cylinder(.045,.30),(0,0,1.53),ry(pi/2))])
        box(group,'Well_Foot_'+str(sign),'hub',(x,0,.062),(.171,.62,.124),
            holes=[moved(block(.058,.092,.13),(0,0,.034))])
        for d in (-1,1):
            beam(group,f'Well_Brace_{sign}_{d}','board',(x,d*.27,.124),
                 (x,d*.085,.44),.068,.068)
    beam(group,'Well_Axle','hub',(-.69,0,1.53),(.735,0,1.53),.043,n=32)
    part(group,'Well_Drum','board',tube(.043,.106,1.01,36),(0,0,1.53),ry(pi/2))
    box(group,'Well_Crank','hub',(.698,0,1.39),(.07,.08,.36),
        holes=[moved(cylinder(.044,.12),(0,0,.14),ry(pi/2))])
    beam(group,'Well_Grip','pin',(.733,0,1.25),(.842,0,1.25),.025)
    part(group,'Well_Rope','rope',rope())
    part(group,'Well_Pail','board',loft(circles([(0,.093),(.215,.12),(.215,.106),(.015,.081)],24),True),
         (0,-.115,.50))
    part(group,'Well_Bottom','hub',cylinder(.086,.015,24),(0,-.115,.508))
    for j,z in enumerate((.543,.676)):
        part(group,'Well_PailBand_'+str(j),'iron',tube(.098+j*.017,.106+j*.017,.019,24),
             (0,-.115,z))
    for side in (-1,1):
        beam(group,'Well_Handle_'+str(side),'iron',(side*.12,-.115,.703),(0,-.115,.838),.006)


def stall(group):
    # Щит поднимается внутрь верхнего проёма. Пальцы вставляются снаружи до установки рамы.
    for side in (-1,1):
        box(group,'Stall_Jamb_'+str(side),'support',(side*.864,.048,1.12),(.128,.216,2.24),
            holes=[moved(cylinder(.014,.22), (0,-.072,-.165),ry(pi/2))])
    box(group,'Stall_Sill','hub',(0,.10,.858),(1.60,.14,.136))
    box(group,'Stall_Lintel','hub',(0,.10,2.173),(1.6,.16,.134))
    for j in range(5):
        sockets=[moved(cylinder(.014,.149),(d*.757,.086,0),ry(pi/2)) for d in (-1,1)] if j==0 else []
        box(group,'Stall_Leaf_'+str(j),'board',(0,-.110-.236*j,.955),(1.590,.235,.044),holes=sockets)
    for side in (-1,1):
        box(group,'Stall_Cleat_'+str(side),'hub',(side*.665,-.585,.906),(.070,1.04,.054))
        beam(group,'Stall_Pin_'+str(side),'pin',(side*.700,-.024,.955),(side*.938,-.024,.955),.013)
        beam(group,'Stall_Strut_'+str(side),'bow',(side*.861,-.05,.395),
             (side*.665,-.999,.879),.053,.066)


def bench(group):
    box(group,'Bench_Seat','board',(0,0,.442),(1.68,.37,.056))
    for sign in (-1,1):
        box(group,'Bench_End_'+str(sign),'hub',(.638*sign,0,.207),(.062,.32,.414))
    box(group,'Bench_Rail','support',(0,0,.198),(1.214,.062,.105))


def ladder(group):
    # Упор задаёт плоскость стены только у вершины.
    a=radians(12)
    length=2.76
    for side in (-1,1):
        box(group,'Ladder_Stile_'+str(side),'board',(side*.235,0,length*cos(a)/2+.008),
            (.069,.077,length),rx(-a),holes=[moved(cylinder(.025,.092,16),
            (0,0,.273+i*.278-length/2),ry(pi/2)) for i in range(9)])
    for i in range(9):
        z=.273+i*.278
        beam(group,f'Ladder_Rung_{i}', 'hub',(-.264,(z-length/2)*sin(a),z*cos(a)+.008),
             (.264,(z-length/2)*sin(a),z*cos(a)+.008),.024)
    box(group,'Ladder_Stop','outline',(0,.389577,2.613),(.77,.13,.225))


def firewood(group):
    r=.079
    for j in (-1,1):
        box(group,'Wood_Sleeper_'+str(j),'support',(0,j*.184,.042),(1.725,.09,.084))
        box(group,'Wood_Check_'+str(j),'hub',(j*.82,0,.356),(.056,.068,.712))
    for row in range(5):
        n=10-row
        for j in range(n):
            x=(j-(n-1)/2)*r*2
            z=.084+r+sqrt(3)*r*row
            beam(group,f'Wood_Billet_{row}_{j}','board',(x,-.285,z),(x,.285,z),r,n=12)


def trough(group):
    profile=[(-.19,.12),(.19,.12),(.27,.53),(.205,.53),(.146,.19),(-.146,.19),(-.205,.53),(-.27,.53)]
    part(group,'Trough_Shell','board',loft([[(x,y,z) for y,z in profile] for x in (-.87,.87)]))
    for side in (-1,1):
        p=[(-.19,.12),(.19,.12),(.27,.53),(-.27,.53)]
        part(group,'Trough_End_'+str(side),'hub',loft([[(x,y,z) for y,z in p] for x in (-.024,.024)]),
             (side*.894,0,0),key='EndPlate')
        box(group,'Trough_Foot_'+str(side),'support',(side*.597,0,.06),(.123,.645,.12))


def crossing(group, width, ident):
    # Настил вдоль X поперёк жёлоба, чистая улица на Z=0.
    count=round(width/.2)
    span=CHANNEL+2*BANK
    for k in range(count):
        box(group,f'{ident}_Board_{k:02}','board',(0,(k+.5)*width/count-width/2,-THICK/2),
            (span,width/count-.004,THICK))
    for side in (-1,1):
        x=side*(CHANNEL/2-.035)
        box(group,f'{ident}_Cleat_{side}','support',(x,0,-THICK-.024),(.062,width-.018,.048))
        for j in range(count):
            beam(group,f'{ident}_Peg_{side}_{j:02}','pin',(x,(j+.5)*width/count-width/2,-THICK-.042),
                 (x,(j+.5)*width/count-width/2,0),.009,n=8)


def build():
    items=[
        ('01_Barrel',barrel,(-.30,-1.23,0)),
        ('02_Well',well,(-3.17,.92,0)),
        ('03_Stall',stall,(.62,1.57,0)),
        ('04_Bench',bench,(1.64,-1.0,0)),
        ('05_Ladder',ladder,(-1.30,1.03,0)),
        ('06_Wood',firewood,(-3.18,-.93,0)),
        ('07_Trough',trough,(-1.72,-1.61,0)),
        ('08_Walk',lambda g: crossing(g,DECKS[0],'Walk'),(2.46,1.14,0)),
        ('09_Cart',lambda g: crossing(g,DECKS[1],'Cart'),(4.0,0,0)),
    ]
    for group,fn,at in items:
        fn(group)
        root=bpy.data.objects.new('BASE_'+group,None)
        root.empty_display_size=.10
        root.location=at
        if group in ('08_Walk','09_Cart'):
            root.rotation_euler.x=-atan(FALL)
            root['clear_width']=CHANNEL
            root['bearing']=BANK
            root['width']=DECKS[int(group=='09_Cart')]
            root['use']='top flush with approach, lower supports in cheek rebates'

        bpy.context.scene.collection.objects.link(root)
        for o in bpy.data.collections[group].objects:
            o.parent=root
