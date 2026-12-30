"""Полноразмерные рабочие образцы. Не добавляются к игровым мешам."""
from dataclasses import replace
from math import hypot, sin, cos, pi
from frame import *
from exterior import rod


def worksite(parts):
    # Передняя рама лежит на подкладках наружной стороной вверх.
    for i,x in enumerate(X):
        yield box('Layout','Bearer'+str(i),x-.12,x+.12,-3.9,-1.03,0,.12,BOARD)
    for p in parts:
        if p.group=='02_Hall' and p.name.startswith(('F','0F')):
            yield replace(p,group='Layout',name='Flat_'+p.name,points=[(x,-1.12-z,.32-y) for x,y,z in p.points],
                          faces=[f[::-1] for f in p.faces])
    for i,x in enumerate(X):
        for j in range(i+1):
            u = x-.07+j*.022
            for z in (2.47,2.54):
                yield box('Layout',f'Mark{i}_{j}_{z}',u,u+.006,-1.12-z-.032,-1.12-z,.32,.322,DARK)


def cellar():
    # Съёмный щит лежит на двух выборках в обрамлении, отдельно от досок пола.
    for x in (-1.52,-.389):
        yield box('Hatch',f'Lip{x}',x,x+.039,3.45,4.67,-.085,-.04,OAK)
    for j in range(6):
        x = HATCH[0]+j*.195
        yield box('Hatch',f'Hatch{j}',x,x+.195,3.45,4.67,-.04,0,BOARD,axis=1,bevel=.004)
    for y in (3.60,4.48):
        yield box('Hatch','Cleat'+str(y),-1.48,-.39,y,y+.056,-.109,-.04,OAK)
    for x in (-2.52,-1.6):
        y = 1.90
        for z,r,r2 in [(-2.36,.295,.355),(-1.91,.355,.295)]:
            p = rod('Barrels',f'Cask{x}_{z}',(x,y,z),(x,y,z+.45),r,BOARD,16)
            p.points[16:] = [(x+(a-x)*r2/r,y+(b-y)*r2/r,c) for a,b,c in p.points[16:]]
            yield p
        for z,r in [(-2.29,.315),(-2.09,.34),(-1.80,.352),(-1.59,.322)]:
            yield rod('Barrels',f'Hoop{x}_{z}',(x,y,z),(x,y,z+.036),r,OAK,16)
    for y in (1.03,2.73):
        yield box('Barrels','Rack'+str(y),-3.1,-.28,y,y+.1,-2.36,-2.28,BOARD)
    # Глиняный колпак поднимается к стенной отдушине, открытая сторона к кухне.
    yield box('Hearth','Table',-2.20,-1.09,10.48,11.66,-.16,.65,STONE)
    for x in (-2.24,-1.15):
        yield box('Hearth','Cheek'+str(x),x,x+.1,10.51,11.66,.65,1.94,STONE)
    yield box('Hearth','Breast',-2.24,-1.05,10.51,10.62,1.73,1.94,STONE)
    yield panel('Hearth','Hood',[(10.51,1.94),(11.66,2.38),(11.66,2.46),(10.51,2.02)],-2.24,-1.05,LIME,True)
    for x in (-2.24,-1.15):
        yield panel('Hearth','Return'+str(x),[(10.51,1.94),(11.66,1.94),(11.66,2.38)],x,x+.10,LIME,True)


def wattle():
    # Нижнее поле залa под окном. Сердцевина показана на части длины.
    l,r = -.84,.32
    yield box('Wattle','Sill',l,r,0,.2,.16,.34)
    yield box('Wattle','Rail',l,r,0,.2,.78,.92)
    for j in range(7):
        x = -.76+j*.166
        yield rod('Wattle',f'Stake{j}',(x,.1,.325),(x,.1,.796),.014,OAK,12)
    # На каждом вертикальном стержне прут имеет горизонтальную касательную.
    for row in range(13):
        z = .376+row*.031
        pts = [(-.76+i*.166/8,.10+(-1)**row*.020*cos(pi*i/8),z) for i in range(-3,52)]
        # Единая трубка, без несвязанных торцов между участками.
        ring = [(cos(j*pi/3)*.006,sin(j*pi/3)*.006) for j in range(6)]
        vs = [(x,y+dy,z+dz) for x,y,z in pts for dy,dz in ring]
        n = len(vs)
        fs = [[5,4,3,2,1,0],list(range(n-6,n))]
        for i in range(0,n-6,6):
            for j in range(6):
                a,b = i+j,i+(j+1)%6
                fs.append([a,b,b+6,a+6])
        yield Part('Wattle','Withe'+str(row),vs,fs,BOARD,(1,0,0))
    yield box('Wattle','Body',l,-.49,.018,.182,.34,.78,BOARD)
    yield box('Wattle','Skin',l,-.60,.006,.018,.34,.78,LIME)
    yield box('Wattle','Back',l,-.49,.182,.194,.34,.78,LIME)


def tiles():
    # Правый скат. Координаты s вдоль стропил, t по нормали, U вдоль латы.
    scale = hypot(1,PITCH)
    def loc(s,t):
        return (3.10+(-s+PITCH*t)/scale,RIDGE-3.10*PITCH+(PITCH*s+t)/scale)
    for j,y in enumerate((.56,1.26,1.96)):
        yield panel('RoofTest','Rafter'+str(j),[loc(-.2,-.20),loc(1.34,-.20),loc(1.34,0),loc(-.2,0)],
                    y-.08,y+.08,OAK,grain=(-1,PITCH))
    for j in range(5):
        h = .38+.145*j
        yield panel('RoofTest','Batten'+str(j),[loc(h-.038,0),loc(h,0),loc(h,.05),loc(h-.038,.05)],.4,2.20,BOARD)
        for k in range(9+j%2):
            c = .50+.2*k-.1*(j%2)
            a,b = max(.40,c-.099),min(2.2,c+.099)
            # У носа дуга со стрелкой 30 мм. Низ плитки опирается на предыдущий ряд.
            arc = [(b-(b-a)*i/8,h-.33-.03*sin(i*pi/8)) for i in range(9)]
            plan = [(a,h+.014),(b,h+.014)]+arc
            ring = []
            for y,s in plan:
                x,z = loc(s,.05+(h-s)*.014/.145)
                ring.append((x,y,z))
            yield extrusion('RoofTest',f'Tile{j}_{k}',ring,(PITCH*.014/scale,0,.014/scale),TILE,(0,1,0))
            cy = (a+b)/2
            yield panel('RoofTest',f'Nib{j}_{k}',[loc(h,.02),loc(h+.012,.02),loc(h+.012,.04884),loc(h,.05)],cy-.025,cy+.025,TILE)
    yield panel('RoofTest','Starter',[loc(.03,0),loc(.07,0),loc(.07,.07993),loc(.03,.08379)],.40,2.20,BOARD)


def mortise():
    # Передняя стойка x=-0.94 и выборка в брусе. Финальное сверление в Blender.
    yield box('Joint','Beam',-1.47,-.41,0,.20,.16,.34)
    yield box('Joint','Upright',-1.04,-.84,0,.20,.34,.89)
    yield box('Joint','Tongue',-1.,-.88,.07,.13,.24,.34)
    yield rod('Joint','Peg',(-.94,-.012,.29),(-.94,.205,.29),.010,BOARD,16)
    yield box('Cutters','Socket',-1.0003,-.8797,.0697,.1303,.23,.35)
    yield rod('Cutters','Drill',(-.94,-.1,.29),(-.94,.30,.29),.01005,IRON,16)


def guides():
    # Координаты соседей после обратного поворота квартала. Зацепить поворот легко
    # даже при свободном фасаде, поэтому проверяются оба конца.
    for name,l,r,a,b,h in [('Corn',-12.894,-4.325,.02,11.52,6.296),('Rush',4.011,10.836,.054,11.25,6.066),
                            ('Barn',2.24,7.71,14.80,25.19,3.8)]:
        yield box('Site',name,l,r,a,b,-.2,h,STONE)
    for i,(l,r) in enumerate(((0,D),(-.24,D))):
        yield box('Volume',f'Storey{i}',-3.62,3.62,l,r,(0,2.96)[i],(2.96,5.78)[i],LIME)
    yield panel('Volume','Roof',[(-3.55,5.78),(3.55,5.78),(0,RIDGE)],-.24,D,TILE)
    yield box('Site','Walk',.73,1.59,.27,11.59,0,1.78,BOARD)
    yield box('Site','Turn',-1.37,1.59,3.54,4.40,.12,2.01,BOARD)
    yield rod('Site','Walker',(1.16,-1.34,.011),(1.16,-1.34,1.791),.31,DARK,12)
    yield rod('Site','Eye',(1.16,-1.025,1.661),(1.16,-.73,1.661),.022,IRON,8)
    for x,z0,z1 in ((-3.75,.0149,.0009),(3.72,.0018,-.0156)):
        yield panel('Site',f'Runoff{x}',[(0,z0-.06),(D,z1-.06),(D,z1),(0,z0)],x-.041,x+.041,STONE,True)


def heel():
    # Деталь с Y=1,26 снята в тех же координатах, что её затяжка.
    yield box('Heel','Tie',2.62,3.62,1.17,1.35,5.54,5.78)
    yield panel('Heel','Foot',[(INNER,FOOT),(OUTER,FOOT),(OUTER-.8,FOOT+.8*PITCH),(INNER-.8,FOOT+.8*PITCH)],
                1.18,1.34,grain=(-1,PITCH))
    yield box('Heel','Tenon',3.36,3.48,1.23,1.29,5.68,5.78)
    yield box('Cutters','FootSocket',3.3597,3.4803,1.2297,1.2903,5.67,5.80)


def staging():
    for x in (-3,0,3):
        for y in (-1.83,-.75):
            yield box('Stage',f'Pole{x}_{y}',x-.055,x+.055,y-.055,y+.055,-.02,3.54,BOARD)
        yield box('Stage',f'Ledger{x}',x-.14,x-.055,-1.92,-.65,1.88,2,BOARD)
    for j in range(4):
        yield box('Stage',f'Plank{j}',-3.38,3.38,-1.77+j*.24,-1.54+j*.24,2,2.05,BOARD)
    for i,x in enumerate((-3,0)):
        yield panel('Stage','Diagonal'+str(i),[(x,.21),(x,.34),(x+3,1.98),(x+3,1.85)],-1.95,-1.885,BOARD,grain=(3,1.64))
