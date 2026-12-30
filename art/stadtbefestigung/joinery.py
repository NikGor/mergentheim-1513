"""Железо, створки, каморка и профиль мостовой. Оси петель совпадают с началами подвижных узлов."""
import math

import bpy
from mathutils import Matrix

from mesh import Batch, X, Y, Z, V, CUT, OAK, NEW, BOARD, IRON, BLACK, TILE, STONE, frame

PIVOT = 1.80
PIN = .53
CATCH = 1.39
STROKE = .41
JOINTS = (PIN, 1.97, 3.08)


def stud(b, x, y, z, s=-1, radius=.033):
    b.rod((x, y, z), (x, y+.026*s, z), radius, IRON, 4, radius*.59)


def pivot_line(depth):
    return depth - 1.19


def hinge(b, fixed, z, lod):
    if lod:
        b.rod((0, 0, z-.07), (0, 0, z+.07), .064)
        b.box((.024, 1.48), (-.093, -.061), (z-.073, z+.073), IRON)
        return
    # Крюк замурован сбоку. Его вертикальный палец остаётся внутри трубки при повороте.
    fixed.box((-.395, .026), (-.043, .043), (z-.176, z-.093), IRON)
    fixed.box((-.36, -.316), (-.115, .115), (z-.302, z+.11), IRON)
    fixed.rod((0, 0, z-.18), (0, 0, z+.129), .031, IRON, 12)
    fixed.rod((0, 0, z+.126), (0, 0, z+.164), .043, IRON, 10, .018)
    b.eye((0, 0, z), .062, .037, .18, Z, 14)
    b.box((.024, .106), (-.091, -.035), (z-.066, z+.066), IRON)
    b.profile([(.07,z-.071), (.225,z-.084), (1.29,z-.041), (1.4,z-.083),
               (1.55,z), (1.4,z+.083), (1.29,z+.041), (.225,z+.084), (.07,z+.071)],
              (-.098, -.069), IRON)
    for u in (.17, .46, .78, 1.085, 1.404):
        stud(b, u, -.097, z)
        stud(b, u, .144, z, 1, .035)
    for s in (-1, 1):
        a = (1.09, -.081, z)
        for u, dz in ((1.24, .135), (1.43, .189), (1.51, .133)):
            p = (u, -.081, z+s*dz)
            b.beam(a, p, .025, .04, IRON, Y)
            a = p
        b.eye((1.472, -.082, z+s*.127), .05, .025, .024, Y, 8, IRON)


def leaf(side, depth, lod, lift=0., asset="Hadertor"):
    """side=-1 левая, +1 правая. У обеих местное u идёт от пяты к середине."""
    pivot = V((side*PIVOT, pivot_line(depth), PIN))
    matrix = frame((pivot.x, pivot.y, 0)) @ Matrix.Diagonal((-side, 1, 1, 1))
    b = Batch(asset+'_' + ('Left' if side < 0 else 'Right'), 'Mechanism', matrix)
    fixed = Batch(b.name + 'Hooks', asset, matrix)
    a, c = .073, PIVOT-.010
    def top(u):
        return 2.85 + math.sqrt(max(.37**2, 1.635**2 - (PIVOT-u)**2))
    n = (10, 7, 5)[lod]
    for i in range(n):
        p, q = a+i*(c-a)/n, a+(i+1)*(c-a)/n
        # Смежные доски стыкуются кромками. На лице небольшая фаска.
        d = 0
        edge = [(p, .035), (q, .035), (q, .144-d), (q-d, .144), (p+d, .144), (p, .144-d)]
        if not d:
            edge = [edge[k] for k in (0, 1, 2, 5)]
        b.solid([(x, y, .087+lift) for x,y in edge], [(x, y, top(p)+(top(q)-top(p))*(x-p)/(q-p)) for x,y in edge],
                NEW if side==1 and i==1 and not lod else OAK, Z, .52+.052*(i%5))
    if side < 0 and not lod:
        # Притворная рейка перекрывает свет в шве. У соседней обвязки остаётся 10 мм.
        b.box((PIVOT-.045, PIVOT+.018), (-.018,.004), (.089+lift,4.464), OAK, Z)
        b.box((PIVOT-.045, PIVOT-.018), (.004,.007), (.089+lift,4.464), OAK, Z)
    # Вторая обшивка закрывает швы. Клёпки проходят сквозь обе стороны.
    if not lod:
        for i in range(10):
            p, q = a+i*(c-a)/10, a+(i+1)*(c-a)/10
            b.profile([(p+.002, .092+lift), (q-.002, .092+lift), (q-.002, top(q)), (p+.002, top(p))],
                      (.006, .035), OAK, Z, .54+.031*(i%6))
        for i in range(6):
            u = a + (i+.5)*(c-a)/6
            for z in (.22+lift, 1.19, 2.55, 3.66, 4.12):
                if z < top(u) - .08:
                    stud(b, u, .144, z, 1, .025)
    if lod < 2:
        for z in JOINTS:
            b.box((a+.012, c-.018), (-.069, .006 if not lod else .035), (z-.106, z+.106), OAK, X)
            hinge(b, fixed, z, lod)
        for zl, zh in ((PIN, CATCH), (CATCH, JOINTS[1]), (JOINTS[1], JOINTS[2])):
            b.beam((.166,-.032,zl+.118), (c-.106,-.032,zh-.118), .065, .134, OAK, Y)
        b.box((.086, c-.016), (-.069, .006 if not lod else .035), (CATCH-.126, CATCH+.126), OAK, X)
        # Три скобы слева принимают подвижную полосу. Справа две ответные.
        for dist in ((.108, .535, .755) if side < 0 else (.105, .202)):
            u = PIVOT-dist
            for s in (-1, 1):
                b.box((u-.031,u+.031), (-.146,-.069), (CATCH+s*.065-.013, CATCH+s*.065+.013), IRON)
            b.box((u-.031,u+.031), (-.157,-.139), (CATCH-.078, CATCH+.078), IRON)
        if not lod:
            b.eye((1.49, -.09, 1.12), .098, .075, .027, Y)
            b.rod((1.49, .022, 1.201), (1.49, -.123, 1.201), .027)
            # Уличная обвязка и накладка на низу торца.
            for z, h in ((.135+lift,.086), (2.861,.08)):
                b.box((a, c), (.144, .162), (z-h/2, z+h/2), IRON)
            for i in range(1, n):
                p, q = a+i*(c-a)/n, a+(i+1)*(c-a)/n
                if i == n-1:
                    q -= .009  # запас под поворот наружного ребра накладки
                b.beam((p,.152,top(p)-.08), (q,.152,top(q)-.08), .021, .07, IRON, Y)
    if not lod:
        # Неподвижный упор за полотном. При открывании край уходит от него в город.
        fixed.box((.10,.23),(.172,.431),(.06,3.15),OAK,Z)
        for z in JOINTS:
            fixed.box((.078,.25),(.171,.21),(z-.071,z+.071),IRON)
    if fixed.pts:
        fixed.finish()
    ob = b.finish(pivot)
    ob['joint'] = 'hinge'
    for f, value in ((1, 1), (12, 1), (52, 0), (99, 0), (139, 1), (150, 1)):
        ob.rotation_euler.z = side * value * math.pi/2
        ob.keyframe_insert(data_path='rotation_euler', index=2, frame=f)
    if side < 0 and lod < 2:
        z = CATCH
        bar = Batch(asset+'_Bolt', 'Mechanism')
        bar.box((-1.03, .27), (-.132, -.082), (z-.046, z+.046), IRON, X, .33)
        bar.box((-.953, -.90), (-.208,-.13), (z-.023, z+.023), IRON)
        bar.rod((-.929,-.196,z-.087), (-.929,-.196,z+.087), .023)
        bolt = bar.finish()
        bolt.parent = ob
        bolt['joint'] = 'slider'
        for f, offset in ((1, -STROKE), (56, -STROKE), (69, 0), (82, 0), (95, -STROKE), (150,-STROKE)):
            bolt.location = (PIVOT+offset, 0, -PIN)
            bolt.keyframe_insert(data_path='location', frame=f)
    return ob


def keeper(lod,asset="Keeper",mirror=False):
    from masonry import opening
    from setting import ROOM
    from stonework import rubble
    a,c,y0,y1=ROOM
    place=frame((0,y0,0))
    if mirror:
        place=place@Matrix.Diagonal((-1,1,1,1))
    b = Batch(asset+'_Room', asset, place)
    holes=[(2.95,.97,.102,2.16,'entry'),(4.38,.68,1.08,1.98,'cell')]
    b.box((a,c), (2.24,2.56), (-1.59,3.54),STONE)
    # Отдельная каморка. Кладка под всей рамой, кроме отверстия двери.
    for l,r in ((a,2.465),(3.435,c)):
        b.box((l,r),(0,.32),(-1.59,.42),STONE)
        b.box((l,r),(0,.20),(.42,.60),OAK,X)
    # Силовой косяк и венец, ригели под окном и над ним.
    def front(l,r,z,h,key=OAK):
        b.box((l,r),(.004 if key=='Lime' else 0,.20),(z,h),key)
    for l,r in [(a,2.465),(3.435,3.635),(3.86,4.04),(4.72,4.90),(5.20,c)]:
        front(l,r,.60,2.40)
    for l,r in [(3.635,3.86),(4.90,5.20)]:
        front(l,r,.60,1.08,'Lime')
        front(l,r,1.08,1.25)
        front(l,r,1.25,2.40,'Lime')
    front(4.04,4.72,.60,.92,'Lime')
    front(4.04,4.72,.92,1.08)
    front(4.04,4.72,1.98,2.15)
    front(4.04,4.72,2.15,2.40,'Lime')
    front(2.465,3.435,2.16,2.40)
    front(a,c,2.40,2.60)
    # Боковые поля разделены стойкой и двумя врезанными раскосами.
    for sign,x in ((1,a),(-1,c)):
        b.box(sorted((x,x+.30*sign)),(.32,2.24),(-1.59,.42),STONE)
        def panel_side(shape,key):
            dy,dz=max(q[0] for q in shape)-min(q[0] for q in shape),max(q[1] for q in shape)-min(q[1] for q in shape)
            direction=Y if dy>dz else Z
            if dy>.7 and dz>1:
                direction=V((0,shape[1][0]-shape[0][0],shape[1][1]-shape[0][1])).normalized()
            b.solid(*[[(x+sign*d,y,z) for y,z in shape] for d in (.004 if key=='Lime' else 0,.20)],key,
                    direction if key==OAK else None)
        def rail(y):
            return 2.40+.384*(y-.20)
        def post(l,r):
            panel_side([(l,.60),(r,.60),(r,rail(r)),(l,rail(l))],OAK)
        panel_side([(.20,.42),(2.24,.42),(2.24,.60),(.20,.60)],OAK)
        panel_side([(.20,rail(.2)),(2.24,rail(2.24)),(2.24,rail(2.24)+.20),(.20,2.60)],OAK)
        post(1.05,1.23)
        post(2.04,2.24)
        for l,r in ((.20,1.05),(1.23,2.04)):
            if l<1:
                l,r=r,l
            panel_side([(l,.60),(r,.60),(r,rail(r)-.34),(l,.84)],'Lime')
            panel_side([(l,.84),(r,rail(r)-.34),(r,rail(r)),(l,1.18)],OAK)
            panel_side([(l,1.18),(r,rail(r)),(l,rail(l))],'Lime')
    if lod < 2:
        opening(b,holes[1],lod)
    else:
        b.box((4.04,4.72),(.10,.14),(1.08,1.98),OAK)
    b.box((a+.20,c-.20),(.20,2.24),(-.21,.102),STONE)
    b.box((a+.20,c-.20),(.20,2.24),(2.44,2.55),OAK)
    if not lod:
        rubble(b,3.6,c,-.045,[.207,.13,.128],17,back=.21)
    b.box((2.31, 3.59), (-.39, .32), (-.115, .123), CUT)
    for x in (2.3, 3.435):
        b.box((x,x+.165), (0,.20), (.113,.42),CUT)
    door = Batch(asset+'_Wicket', 'Mechanism', place)
    n = 6 if not lod else 1
    for i in range(n):
        door.box((2.483+.156*6*i/n, 2.483+.156*6*(i+1)/n-.006), (.081,.162), (.14,2.14), OAK, Z, .58+.03*i)
    if lod < 2:
        for z in (.47, 1.83):
            door.box((2.466, 3.25), (.046, .085), (z-.026,z+.026), IRON)
            door.eye((2.476,.052,z),.029,.017,.106,Z,8)
            b.rod((2.476,.052,z-.113),(2.476,.052,z+.071),.013)
            b.rod((2.41,.052,z-.08),(2.477,.052,z-.08),.018)
            for i in range(4):
                stud(door,2.59+.197*i,.045,z,radius=.016)
        door.box((3.17, 3.345), (.052,.081), (.91, 1.22), IRON)
        door.eye((3.256, .007, 1.06), .065, .049, .019, Y)
        door.rod((3.256, .06, 1.118), (3.256, -.018, 1.118), .018)
    # Подбой закрывает швы досок. Притвор по периметру принимает полотно.
    door.box((2.483,3.414),(.162,.183),(.14,2.14),OAK,X)
    for l,r in ((2.465,2.51),(3.39,3.435)):
        b.box((l,r),(.183,.20),(.123,2.16),OAK,Z)
    for lo,hi in ((.123,.164),(2.12,2.16)):
        b.box((2.51,3.39),(.183,.20),(lo,hi),OAK,X)
    door.finish((-2.476 if mirror else 2.476, y0+.052, .47))
    # Односкатная крыша на двух лежнях. Стропильные ноги пролетают над комнатой.
    b.solid(*[[(x,2.56,3.65),(x,-.59,2.44),(x,-.59,2.55),(x,2.56,3.76)] for x in (1.96,5.63)],TILE)
    # Покрытие сверху, доска снизу, независимо от порядка обхода сечения.
    for i in range(-4,0):
        if max(b.pts[j].z-.384*b.pts[j].y for j in b.faces[i]) < 2.70:
            b.tags[i]=(BOARD,X,.58)
    if not lod:
        for i in range(23):
            x=1.96+i*3.67/23
            lip=-.59-b.rng.uniform(.012,.048)
            def tile(u,v):
                return [(u,y,2.55+.384*(y+.59)+v) for y in (lip,-.33)]
            b.solid(*[tile(u,-.031)+tile(u,.009)[::-1] for u in (x,x+.157)],TILE)
    if lod<2:
        b.box((2.02,5.59),(-.53,-.44),(2.32,2.475),OAK)
        b.box((a,c),(.04,.21),(2.60,2.67),OAK)
        b.box((a,c),(2.31,2.51),(3.43,3.56),OAK)
        for i in range(7):
            x=2.09+.568*i
            b.beam((x,-.55,2.385),(x,2.53,3.57),.11,.14)
        for i in range(12):
            y=-.52+.27*i
            z=2.39+.384*(y+.59)
            b.box((1.99,5.60),(y,y+.046),(z,z+.05),OAK)
        b.box((3.8, 4.95), (-.52,.007), (.908,.981), OAK)
        for x in (3.96,4.78):
            b.beam((x,-.012,.56),(x,-.441,.918),.098,.097)
    if not lod:
        # Доска со счётными зарубками и пиктограммой колеса. Суммы сбора источники не дают.
        for i in range(4):
            b.box((3.895,4.91), (-.131,-.073), (2.114+i*.089,2.199+i*.089), BOARD, X)
        b.eye((4.083,-.144,2.295),.132,.104,.022,Y,12)
        for i in range(4):
            d = V((math.cos(i*math.pi/4), 0, math.sin(i*math.pi/4)))*.115
            center = V((4.083,-.156,2.295))
            b.beam(center-d, center+d, .016,.017,IRON,Y)
        for i in range(6):
            x = 4.364 + .078*i
            b.beam((x,-.138,2.217),(x+.035,-.138,2.378),.012,.021,IRON,Y)
        for x in (3.933, 4.862):
            b.box((x-.019,x+.019), (-.119,.01), (2.11,2.485), OAK)
        b.rod((3.71,-.196,1.916), (3.71,-.355,1.916), .021)
        b.eye((3.71,-.29,1.834), .10, .086, .019, Y, 14)
        for i in range(3):
            x, y = 3.66+i*.05, -.293-i*.016
            u = x+(i-1)*.063
            cap = 1.524 + .025*i
            b.eye((x,y,1.71+abs(i-1)*.018),.046,.029,.017,Y,10)
            b.rod((x,y,1.68), (u,y,cap), .013)
            b.box((u-.008,u+.054), (y-.01,y+.01), (cap+.006, cap+.048), IRON)
            b.box((u+.038,u+.054), (y-.01,y+.01), (cap-.004, cap+.005), IRON)
    if not lod:
        b.box((3.84,5.19),(-.45,-.09),(.39,.46),OAK,X)
        for x in (4.,5.03):
            b.box((x-.052,x+.052),(-.39,-.15),(-.15,.39),OAK,Z)
    b.finish()


def road_z(x, y):
    """Пологая корона, два пониженных лотка и расчётный уклон к полю для габарита."""
    return -.006*y - .024*min(1, abs(x)/1.30)


def road(depth, lod, asset='Hadertor'):
    b = Batch(asset+'_Guards', asset)
    # Мощение и дно Stadtbach принадлежат улицам, в этой сцене их нет.
    for sign in (-1,1):
        # Колесоотбойники вынесены из светового проёма по обеим сторонам.
        for y, t in ((-.36,-1), (depth+.36,1)):
            def ring(z, inner, outer, front, back):
                return [(sign*x, y+t*u, z) for x,u in ((inner,-back),(inner,front*.51),
                        (inner+.113, front),(outer-.083,front),(outer,front*.65),(outer,-back))]
            b.solid(ring(-.159, 1.555,2.071,.30,.243), ring(.56,1.66,2.018,.209,.242), CUT)
            b.solid(ring(.56,1.66,2.018,.209,.242), ring(.665,1.74,1.96,.14,.212), CUT)
    b.finish()
