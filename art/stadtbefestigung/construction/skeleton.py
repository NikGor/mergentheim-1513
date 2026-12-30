"""Учебный остов. Альтернативные узлы сечения, без декоративной оболочки и экспортных LOD."""
import math
from mathutils import Matrix, Vector as V

from audit import Piece
from mesh import Batch, frame

# Назначения, цвета схемы и сдвиг узлов по трём осям. Единица — метр.
PALETTE = dict(base='877B6C', bed='E7DFBE', face='CDB991', inside='D7CFB1', heart='928F7B',
               corner='C0834C', cut='DC985D', key='9E4627', beam='886042', board='BA8751',
               roof='814A3C', brace='915031', temp='408D88', flow='4686AA', iron='374A53',
               patch='C7AA62', new='8E9B6B', gap='333F44')
GROUPS = [
    ('Footing',(0,0,-1.7)), ('Face',(0,-2.8,0)), ('Heart',(0,0,.15)),
    ('Rear',(0,2.1,.3)), ('Bond',(-2.2,-1,.4)), ('Putlogs',(-1,-4,.8)),
    ('Centering',(0,-4,1)), ('Opening',(2.4,-2,1.3)), ('Deck',(0,0,2.3)),
    ('Access',(3,-1.3,2.5)), ('Frame',(0,0,4.6)), ('Cover',(0,0,6.8)),
    ('Drain',(3,0,-.8)), ('Rebuilt',(-1,-3.3,1.25))]
FOOT, FRONT, HEART, REAR, BOND, TEMP, FORM, OPEN, DECK, ACCESS, FRAME, ROOF, WATER, PATCH = range(len(GROUPS))


class Blocks(Batch):
    """Один остров на каждую заготовку, принадлежность к узлу сохраняется до публикации."""
    def __init__(self):
        super().__init__('Study','Study')
        self.pieces = []
        self.group = FOOT

    def add(self, pts, faces, key, grain=None, age=None):
        self.pieces.append(Piece([self.mat @ V(p) for p in pts], [list(f) for f in faces],
                                 key, self.group))

    def block(self, group, kind, x, y, z):
        self.group = group
        self.box(x,y,z,kind)
        return self.pieces[-1]

    def timber(self, group, kind, a, b, w=.14, h=.16):
        self.group = group
        self.beam(a,b,w,h,kind)


def cuts(left, right, pitch, odd):
    """Полкамня на торцах, в середине равный шаг."""
    n = max(1, round((right-left)/pitch))
    return [left]+[left+(right-left)*(i+.5*odd)/n for i in range(1-odd,n)]+[right]


def spans(values):
    return zip(values, values[1:])


def skip(left, right, holes):
    for l,r in sorted(holes):
        if l > left:
            yield left, min(l,right)
        left = max(left,r)
    if right > left:
        yield left,right


def scaffold(b, centers, y, z, depth, width=.12):
    """Поперечины проходят через оставленные гнёзда. Настил имеет две опоры и внутренний упор."""
    for x in centers:
        b.block(TEMP,'temp',(x-width/2,x+width/2),(y-1.10,y+depth+.32),(z,z+width))
        b.block(TEMP,'temp',(x-.055,x+.055),(y+depth+.045,y+depth+.14),(z-.19,z+.27))
    for k in range(4):
        b.block(TEMP,'temp',(centers[0]-.20,centers[-1]+.20),
                (y-1.04+k*.235,y-.814+k*.235),(z+width,z+width+.052))


def arch(b, r, spring, width, run, n, falsework=False):
    """Два кружала, лежни, стойки, подкосы и доски под клинья. run — интервал вдоль Y."""
    for i in range(n):
        a,beta = math.pi*i/n, math.pi*(i+1)/n
        def wedge(u,v,kind):
            b.group = OPEN
            b.profile([(rad*math.cos(t),spring+rad*math.sin(t))
                       for t,rad in ((u,r),(u,r+width),(v,r+width),(v,r))],run,kind)
        gap = .008/r
        wedge(a,a+gap,'bed')
        wedge(a+gap,beta,'key' if i==n//2 else 'cut')
        if falsework:
            # Наружная поверхность доски касается плоской постели выбранного клина.
            b.group = FORM
            b.profile([(rad*math.cos(t),spring+rad*math.sin(t))
                       for t,rad in ((a,r-.065),(a,r),(beta,r),(beta,r-.065))],run,'temp')
    if not falsework:
        return
    for y in (run[0]+.13,run[1]-.13):
        b.block(FORM,'temp',(-r,r),(y-.11,y+.11),(0,.14))
        b.block(FORM,'temp',(-r,r),(y-.09,y+.09),(spring-.20,spring))
        for x in (-r*.76,0,r*.76):
            b.block(FORM,'temp',(x-.082,x+.082),(y-.082,y+.082),(.14,spring-.20))
        for s in (-1,1):
            b.timber(FORM,'temp',(0,y,.87),(s*r*.72,y,spring-.20),.11,.135)
            b.timber(FORM,'temp',(s*r*.72,y,spring),(0,y,spring+r-.14),.10,.14)
        for i in range(n):
            b.group = FORM
            b.profile([(rad*math.cos(k*math.pi/n),spring+rad*math.sin(k*math.pi/n))
                       for k,rad in ((i,r-.21),(i,r-.065),(i+1,r-.065),(i+1,r-.21))],
                      (y-.075,y+.075),'temp')


def wall_layers(b):
    # Прямая захватка. 18 рядов с двумя лицами. Основание погружено целиком.
    b.block(FOOT,'base',(-4.2,4.2),(-1.06,1.06),(-1.68,-.92))
    b.block(FOOT,'base',(-4.2,4.2),(-.93,.93),(-.92,-.42))
    b.block(FOOT,'base',(-4.2,4.2),(-.80,.80),(-.42,0))
    sockets = (-2.70,-.90,.90,2.70)
    for row in range(18):
        z = row*.25
        holes = [(x-.15,x+.15) for x in sockets] if row in (5,11) else []
        # Гнёзда перекрывает камень без вертикального шва над пустотой.
        for start,end in skip(-4.2,4.2,holes):
            b.block(HEART,'bed',(start,end),(-.80,.80),(z,z+.012))
            # Гнездо прерывает ряд, но шаг швов сохраняется от угла.
            # Перевязка на двух лицах разная. Над гнездом один целый блок
            # перекрывает отверстие даже там, где прежний шаг дал бы стык.
            edges = []
            for side in (0,1):
                marks = [x for x in cuts(-4.2,4.2,.60,(row+side)%2) if start+.19<x<end-.19]
                if row in (6,12):
                    marks = [x for x in marks if all(abs(x-u)>.20 for u in sockets)]
                edges.append([start]+marks+[end])
            beds = []
            for face,stops in enumerate(edges):
                layer = []
                for i,(l,r) in enumerate(spans(stops)):
                    depth = (.51 if (i+row)%4==0 else .36) if not face else (.49 if (i-row)%5==0 else .35)
                    edge = .80-depth if face else -.80+depth
                    layer.append((l,r,edge))
                    cross = (edge,.80) if face else (-.80,edge)
                    fresh = 2 <= row <= 7 and -2.95+.13*(row%3)<(l+r)/2<-1.02-.1*(row%2)
                    reset = 9<=row<=14 and .08 < (l+r)/2 < 2.48-.2*(row%2)
                    group = REAR if face else PATCH if fresh or reset else FRONT
                    color = 'inside' if face else 'patch' if fresh else 'new' if reset else 'face'
                    joint = .012 if i else 0
                    stone = b.block(group,color,(l+joint,r),cross,(z+.012,z+.25))
                    stone.course,stone.skin = row,face
                    if joint:
                        b.block(HEART,'bed',(l,l+joint),cross,(z+.012,z+.25))
                beds.append(layer)
            for l,r in spans(sorted(set(edges[0]+edges[1]))):
                cross = [next(u for a,c,u in side if a<(l+r)/2<c) for side in beds]
                b.block(HEART,'heart',(l,r),cross,(z+.012,z+.25))
        if holes:
            # Плита под пальцем и подкладки с боков оставляют 14 × 15 см в свету.
            for x in sockets:
                b.block(HEART,'cut',(x-.15,x+.15),(-.8,.8),(z,z+.10))
                for l,r in ((x-.15,x-.07),(x+.07,x+.15)):
                    b.block(HEART,'cut',(l,r),(-.8,.8),(z+.10,z+.25))
    scaffold(b,sockets,-.8,1.35,1.6)
    # Следующий ярус уже освобождён. Один проём намеренно показываем с пробкой.
    b.block(PATCH,'patch',(-2.77,-2.63),(-.8,-.52),(2.85,3.0))


def gallery(b,left,right,access=True):
    """Галерея над лентой 1,60. Разрыв перил только у лестницы. Оси y направлены в поле."""
    poles = [left+.12+(right-left-.24)*i/max(1,round((right-left)/2.05))
             for i in range(max(1,round((right-left)/2.05))+1)]
    for x in poles:
        b.block(DECK,'beam',(x-.095,x+.095),(-1.39,.68),(4.5,4.66))
        b.timber(DECK,'brace',(x,-.69,3.65),(x,-1.28,4.53),.14,.16)
        b.block(FRAME,'beam',(x-.085,x+.085),(-1.25,-1.09),(4.72,6.76))
        b.block(FRAME,'beam',(x-.085,x+.085),(-1.27,.69),(6.92,7.08))
        b.block(FRAME,'beam',(x-.07,x+.07),(-.29,-.15),(7.08,7.65))
    for a,c in spans([left]+[x for x in poles[1:-1]]+[right]):
        pad = .095
        lo = a+pad if a!=left else a+.215
        hi = c-pad if c!=right else c-.215
        b.block(REAR,'inside',(lo,hi),(.36,.8),(4.5,4.66))
        mid = (a+c)/2
        b.block(REAR,'inside',(a,c),(.36,.8),(4.66,5.76))
        for start,end in [(a,mid-.095),(mid+.095,c)]:
            b.block(REAR,'inside',(start,end),(.36,.8),(5.76,6.41))
        b.block(OPEN,'cut',(a,c),(.36,.8),(6.41,6.76))
        b.block(FRAME,'beam',(a,c),(.46,.69),(6.76,6.92))
        b.block(FRAME,'beam',(a,c),(-1.27,-1.07),(6.76,6.92))
        for u in (a,mid):
            for y in (-1.57,1.13):
                b.timber(FRAME,'beam',(u,y,6.61),(u,-.22,7.80),.11,.14)
    b.block(FRAME,'beam',(left,right),(-.295,-.145),(7.65,7.81))
    for k in range(8):
        y = -1.32+.21*k
        b.block(DECK,'board',(left,right),(y,y+.206),(4.66,4.72))
    for y in (-1.57,1.13):
        b.group = ROOF
        b.solid(*[[(x,y,6.70),(x,-.22,7.89),(x,-.22,8),(x,y,6.81)] for x in (left,right)],'roof')
        # Две наклонные кромки желоба, вода сбрасывается с одного торца.
        for dy in (-.062,.062):
            b.timber(WATER,'flow',(left,y+dy,6.535),(right,y+dy,6.595),.024,.12)
        b.timber(WATER,'flow',(left,y,6.481),(right,y,6.541),.10,.022)
    door = [(left+.36,left+1.50)] if access else []
    for a,c in skip(left,right,door):
        for z in (5.16,5.64):
            b.block(DECK,'board',(a,c),(-1.34,-1.25),(z,z+.10))
    if access:
        x = left+.93
        b.block(DECK,'beam',(x-.62,x+.62),(-1.43,-1.30),(4.50,4.66))
        for sign in (-1,1):
            xx = x+sign*.5
            b.timber(ACCESS,'beam',(xx,-4.32,.08),(xx,-1.31,4.62),.13,.19)
            b.timber(ACCESS,'board',(xx,-4.32,.98),(xx,-1.31,5.52),.08,.105)
            for t in (0,.5,1):
                y,z = -4.32+3.01*t,.08+4.54*t
                b.timber(ACCESS,'board',(xx,y,z),(xx,y,z+.9),.09,.09)
        for k in range(1,21):
            y,z = -4.32+3.01*k/21,4.72*k/21
            b.block(ACCESS,'board',(x-.51,x+.51),(y-.17,y+.02),(z-.056,z))
        b.block(FOOT,'cut',(x-.68,x+.68),(-4.60,-4.03),(-.29,.10))


def straight():
    b=Blocks()
    wall_layers(b)
    gallery(b,-4.2,4.2)
    return b.pieces


def ladder(b, x, y, lo, hi, reach):
    """Тетивы опираются у верхней кромки лазового проёма."""
    for side in (-1,1):
        a = x+side*.30
        b.timber(ACCESS,'beam',(a,y,lo),(a,y+reach,hi+.09),.085,.10)
    n = math.ceil((hi-lo)/.30)
    for k in range(1,n):
        u = k/n
        b.timber(ACCESS,'board',(x-.33,y+reach*u,lo+u*(hi-lo)),
                 (x+.33,y+reach*u,lo+u*(hi-lo)),.06,.065)


def diaphragm(b, width, depth, level, hatch, side_hatches=False):
    """Балки с выменом. Соседние целые балки и обвязка держат обрезанный конец у лаза."""
    x,y = width/2-.76,depth/2-.76
    n = math.ceil((x-.12)/.68)
    pitch = (x-.12)/n
    axes = [i*pitch for i in range(-n,n+1)]
    a,c = hatch
    cut = [-(n-2),n-2] if side_hatches else [0]
    openings = [((k-1)*pitch,(k+1)*pitch) for k in cut]
    for i,u in enumerate(axes):
        intervals = [(-y-.22,a-.16),(c+.16,y+.22)] if i-n in cut else [(-y-.22,y+.22)]
        for p,q in intervals:
            b.block(DECK,'beam',(u-.09,u+.09),(p,q),(level-.34,level-.06))
    for u,v in openings:
        for p,q in [(a-.16,a),(c,c+.16)]:
            b.block(DECK,'beam',(u+.09,v-.09),(p,q),(level-.34,level-.06))
        if side_hatches:
            ladder(b,(u+v)/2,a-.12,4.72,level,c-a+.13)
    for l,r,split in [(-y,a,False),(a,c,True),(c,y,False)]:
        for p,q in spans(cuts(l,r,.29,0)):
            for u,v in skip(-x,x,openings if split else []):
                b.block(DECK,'board',(u,v),(p,q-.004),(level-.06,level))
    for side in (-1,1):
        for u,v in skip(-x,x,[(a-.09,a+.09) for a in axes]):
            b.block(REAR,'inside',(u,v),sorted((side*y,side*(y+.23))),(level-.34,level-.06))


def cap(b, width, depth, height, rise):
    """Четыре накосных ноги и опирающиеся на них нарожники. Обрешётка показана поясами."""
    x,y = width/2-.38,depth/2-.38
    z = height-.24
    for sign in (-1,1):
        b.block(FRAME,'beam',(-x-.15,x+.15),(sign*y-.15,sign*y+.15),(z,z+.20))
        b.block(FRAME,'beam',(sign*x-.15,sign*x+.15),(-y+.15,y-.15),(z,z+.20))
    for u in (-x,0,x):
        b.block(FRAME,'beam',(u-.12,u+.12),(-y-.15,y+.15),(z+.20,z+.45))
    peak = V((0,0,height+rise-.19))
    b.block(FRAME,'beam',(-.14,.14),(-.14,.14),(z+.45,peak.z))
    for sign in (-1,1):
        b.timber(FRAME,'brace',(0,sign*y*.57,z+.45),(0,0,z+2.25),.15,.18)
    hoop = [V((sx*x,sy*y,z+.33)) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
    for a,c in zip(hoop,hoop[1:]+hoop[:1]):
        count = math.ceil((a-c).length/.88)
        b.timber(FRAME,'beam',a,peak,.21,.23)
        b.timber(FRAME,'beam',a.lerp(c,.5),peak,.16,.18)
        for k in range(1,count):
            t = k/count
            if abs(t-.5)<.01:
                continue
            b.timber(FRAME,'beam',a.lerp(c,t),(a if t<.5 else c).lerp(peak,2*min(t,1-t)),.12,.15)
        for t in (.11,.36,.61,.86):
            over = V((0,0,.115))
            b.timber(FRAME,'board',a.lerp(peak,t)+over,c.lerp(peak,t)+over,.10,.045)
        def toe(p):
            return V((math.copysign(width/2+.48,p.x),math.copysign(depth/2+.48,p.y),height-.22))
        b.group = ROOF
        for pts in ([a,c,peak],[toe(a),toe(c),c,a]):
            b.solid(*[[p+V((0,0,k)) for p in pts] for k in (.135,.19)],'roof')
        # Свободная капель. Сборный лоток у подножия на стороне города.
    b.timber(WATER,'flow',(-x-.87,-y-.86,-.10),(x+.87,-y-.86,-.23),.28,.085)
    for dy in (-.16,.16):
        b.timber(WATER,'cut',(-x-.87,-y-.86+dy,-.04),(x+.87,-y-.86+dy,-.17),.058,.18)


def wall_face(b, side, half, top, openings, band, gate, levels):
    """Обрезы угловых камней чередуются. Верх сжат в подъёмы кладки между опорами."""
    # Леса показаны на фасаде к городу в стороне от арки.
    sockets = [(-half+1.32,-half+2.52)] if gate else [(-1.5,0,1.5)]
    if not side:
        for sx in sockets[0]:
            openings.append((sx,.16,1.35,1.51,'socket'))
        scaffold(b,sockets[0],0,1.35,.76)
    heights = {0,top,band,1.35,1.51,.42,.84,1.26,1.68}
    for _,_,bot,head,kind in openings:
        heights.update((bot,head))
        if kind!='socket':
            heights.add(head+.22)
    if side%2==0:
        for level in levels:
            heights.update((level-.34,level-.06))
    marks = [q for q in sorted(heights) if 0<=q<=top]
    for lo,hi in spans(marks):
        n = max(1,round((hi-lo)/(.30 if lo<1.6 else 1.18)))
        for k in range(n):
            zz,hh = lo+(hi-lo)*k/n, lo+(hi-lo)*(k+1)/n
            holes = [(x-w/2,x+w/2) for x,w,a,c,_ in openings if zz>=a-.0001 and hh<=c+.0001]
            holes += [(x-w/2-.18,x+w/2+.18) for x,w,_,head,kind in openings
                      if kind!='socket' and zz>=head-.0001 and hh<=head+.2201]
            if gate and not side%2 and zz<band-.001:
                holes.append((-1.94,1.94))
            # Раскладка пятки балки на внутренней версте показана поясом на всю стену.
            bearing = (side%2==0 and any(zz>=level-.3401 and hh<=level-.0599 for level in levels))
            # Тычок в каждую смежную версту через ряд на первых 1,68 м.
            tooth = .24 if zz<1.68 and (int((zz+.001)/.42)+side)%2==0 else 0
            for a,c in skip(-half+.76+tooth,half-.76-tooth,holes):
                layers = [(FRONT,'face',0,.245),(HEART,'heart',.245,.53),(REAR,'inside',.53,.76)]
                for group,kind,p,q in layers:
                    if bearing and group==REAR:
                        continue
                    if zz < 1.6 and group!=HEART:
                        row = cuts(a,c,.63,(k+marks.index(lo))%2)
                    else:
                        row = [a,c]
                    for u,v in spans(row):
                        b.block(group,kind,(u,v),(p,q),(zz,hh))
    for x,w,_,head,kind in openings:
        if kind!='socket':
            b.block(OPEN,'cut',(x-w/2-.18,x+w/2+.18),(0,.76),(head,head+.22))


def towers(layout,gate):
    b = Blocks()
    w,d,h,rise = layout['gate' if gate else 'tower']
    x,y = w/2,d/2
    band = 6.20 if gate else 4.12
    levels = (7.12,10.26) if gate else (layout['twin'][1][1],7.77)
    for side, (cx,cy,half) in enumerate(((0,-y,x),(x,0,y),(0,y,x),(-x,0,y))):
        b.mat = frame((cx,cy,0),side*math.pi/2)
        for z,high,extra in [(-1.68,-.82,.26),(-.82,0,.12)]:
            edge = half+extra if not side%2 else half-.76-extra
            for a,c in skip(-edge,edge,[(-1.55,1.55)] if gate and not side%2 else []):
                b.block(FOOT,'base',(a,c),(-extra,.76+extra),(z,high))
        openings = []
        if gate and side in (1,3):
            loc,lev = layout['walks'][side]
            openings.append((loc,1.,lev,lev+1.97,'walk'))
        if not gate and side in (1,3):
            loc,lev = layout['twin'][1]
            if side==3:
                loc = -loc
            openings.append((loc,1.,lev,lev+1.97,'walk'))
        if side==0:
            openings.extend([(s*half*.43,.71,h-3.42,h-2.07,'look') for s in (-1,1)])
        if not side%2 and not gate:
            openings.append((-.90,.17,2.0,2.7,'slit'))
        if gate and not side%2:
            for s in (-1,1):
                for i in range(7):
                    b.block(OPEN,'cut',sorted((s*1.55,s*1.94)),(0,.76),(2.85*i/7,2.85*(i+1)/7))
            arch(b,1.55,2.85,.39,(0,.76),19,not side)
            # Нагрузка над клиньями. Внутренний край пазухи повторяет каждый шов арки.
            arc = [(-1.94*math.cos(i*math.pi/19),2.85+1.94*math.sin(i*math.pi/19)) for i in range(20)]
            b.group = HEART
            b.profile(arc+[(1.94,band),(-1.94,band)],(0,.76),'heart')
        wall_face(b,side,half,h-.24,openings,band,gate,levels)
        # Угол разбит по глубине и перевязан со второй гранью через ряд.
        for i in range(math.ceil((h-.24)/.42)):
            a = i*.42
            c = min(h-.24,a+.42)
            # Угол .76 x .76. Переворачиваем деление на каждом следующем ряду.
            if side!=0 and side!=2:
                break
            for s in (-1,1):
                for j in (0,1):
                    extra = .24 if i<4 else 0
                    l,r = (half-.76+j*.38,half-.38+j*.38) if i%2 else (half-.76-extra,half)
                    b.block(BOND,'corner',sorted((s*l,s*r)),(0,.76+extra) if i%2 else (j*.38,(j+1)*.38),(a,c))
    b.mat = Matrix.Identity(4)
    if gate:
        for sign in (-1,1):
            xx = sorted((sign*2.16,sign*2.72))
            b.block(FOOT,'base',(xx[0]-.20,xx[1]+.20),(-y+.76,y-.76),(-1.68,0))
            b.block(HEART,'heart',xx,(-y+.76,y-.76),(0,3.64))
            b.block(HEART,'heart',sorted((sign*2.56,sign*2.72)),(-y+.76,y-.76),(3.64,4.42))
            # Площадки выносят смену с отметки хода на уровень поверх свода.
            for k in range(9):
                v = -y+.90+k*(d-1.80)/8
                b.block(DECK,'beam',sorted((sign*2.59,sign*(x-.68))),(v-.09,v+.09),(4.42,4.66))
            for u,v in spans(cuts(2.72,x-.76,.26,0)):
                b.block(DECK,'board',sorted((sign*u,sign*v)),(-y+.76,y-.76),(4.66,4.72))
        for i in range(8):
            run = [-y+.76+(d-1.52)*k/8 for k in (i,i+1)]
            arch(b,2.16,3.64,.40,run,23,i==1)
    for i,level in enumerate(levels):
        start = (.10 if gate else -.02) if i==0 else -1.98
        diaphragm(b,w,d,level,(start,start+1.82),gate and i==0)
        if i>0 or not gate:
            ladder(b,0,start-.17,levels[0] if i else 0,level,1.965)
    cap(b,w,d,h,rise)
    # Фрагмент покрытого хода примыкает к боковой двери.
    for side in (1,3):
        pos,level = layout['walks'][side] if gate else layout['twin'][1]
        if gate and side==3:
            pos = -pos
        left,right = (0,2.25) if side==1 else (-2.25,0)
        b.mat = frame((x if side==1 else -x,pos+.46,level-4.72))
        b.block(FOOT,'base',(left,right),(-.8,.8),(-1.68,0))
        b.block(HEART,'heart',(left,right),(-.8,.8),(0,4.5))
        gallery(b,left,right,False)
    return b.pieces


def sluice():
    """Один и тот же свет на входе и на выходе. +Y здесь всегда вниз по течению."""
    b = Blocks()
    for sign in (-1,1):
        b.block(FOOT,'base',sorted((sign*.48,sign*1.72)),(-1,1),(-1.68,-1))
        b.block(HEART,'heart',sorted((sign*.64,sign*1.55)),(-.8,.8),(-1,.85))
        # Между двумя щеками оставлен паз шириной 80 мм для извлечения решётки.
        for p,q in ((-.80,-.69),(-.61,.80)):
            b.block(OPEN,'cut',sorted((sign*.35,sign*.64)),(p,q),(-1,-.15))
        b.block(OPEN,'cut',sorted((sign*.43,sign*.64)),(-.69,-.61),(-1,-.15))
    b.block(FOOT,'base',(-.48,.48),(-1.07,1.07),(-1.68,-1.00))
    b.group = WATER
    b.solid(*[[(x,y,h) for x,h in [(-.35,-1),(.35,-1),(.35,-.75-.020*y),(-.35,-.75-.020*y)]]
              for y in (-1.07,1.07)],'flow')
    arch(b,.35,-.15,.29,(-.8,.8),11)
    arc = [(-.64*math.cos(i*math.pi/11),-.15+.64*math.sin(i*math.pi/11)) for i in range(12)]
    b.group = HEART
    b.profile(arc+[(.64,.85),(-.64,.85)],(-.8,.8),'heart')
    # Кованая панель собирается на земле. В поперечные пазы вводится до замыкания арки.
    for i in range(-3,4):
        x=i*.094
        b.block(WATER,'iron',(x-.011,x+.011),(-.661,-.639),(-.720,-.164))
    for z in (-.68,-.215):
        b.block(WATER,'iron',(-.418,.418),(-.683,-.661),(z,z+.045))
    for x in (-.388,.388):
        b.block(WATER,'iron',(x-.032,x+.032),(-.68,-.62),(-.85,-.15))
    # Прижимы в доступных гнёздах со стороны русла и карман для расчистки.
    for s in (-1,1):
        b.block(WATER,'iron',sorted((s*.36,s*.412)),(-.85,-.64),(-.305,-.26))
        for x in (s*.59,s*1.14):
            b.block(TEMP,'temp',(x-.055,x+.055),(.94,1.06),(-2.01,-.74))
    for z in (-1.68,-1.44,-1.20):
        b.block(TEMP,'temp',(-1.72,1.72),(.89,.94),(z,z+.24))
    return b.pieces


def corner():
    """Наружный угол 90° и ступень фундамента. Перевязка на двух уровнях, опорная пята."""
    b = Blocks()
    for i,(l,r) in enumerate([(-4.2,-1.8),(-1.8,.6),(.6,2.2)]):
        b.block(FOOT,'base',(l,r),(-1.,1.),(-1.78+i*.26,-.78+i*.26))
        b.block(FOOT,'base',(l,r),(-.8,.8),(-.78+i*.26,0))
    b.block(FOOT,'base',(2.2,3.8),(-.8,3.8),(-1.26,0))
    for i in range(7):
        z=i*.26
        # Зубья входят попеременно в прямое поле и в возврат. Границу
        # внутреннего квадрата нельзя оставлять сквозным швом в семь рядов.
        cx,cy = (2.20,1.15) if i%2 else (1.85,.80)
        for sign in (0,1):
            y1,y2 = ((-.8,-.4),(.4,.8))[sign]
            for a,c in spans(cuts(-4.2,cx,.64,i%2)):
                b.block(REAR if sign else FRONT,'inside' if sign else 'face',(a,c),(y1,y2),(z,z+.26))
        b.block(HEART,'heart',(-4.2,cx),(-.40,.40),(z,z+.26))
        for x1,x2,color,group in ((2.20,2.60,'inside',REAR),(2.60,3.40,'heart',HEART),(3.40,3.80,'face',FRONT)):
            for a,c in spans(cuts(cy,3.8,.6,i%2)):
                b.block(group,color,(x1,x2),(a,c),(z,z+.26))
        for j in range(4):
            x1,x2 = (2.20+.40*j,2.60+.40*j) if i%2 else (cx,3.80)
            y1,y2 = (-.8,cy) if i%2 else (-.8+.40*j,-.40+.40*j)
            for a,c in spans(cuts(x1 if not i%2 else y1,x2 if not i%2 else y2,.80,j%2)):
                b.block(BOND,'corner',(x1,x2) if i%2 else (a,c),(a,c) if i%2 else (y1,y2),(z,z+.26))
    return b.pieces


def grille(south):
    """Развёртка вдоль русла. Ось +Y по воде, Z=0 на оси стены. Поворот см. в context.py."""
    b=Blocks()
    # Уклоны в створе из профиля strassen от 27.12, после переноса западнее рампы.
    up,down=(.047424694,.042903899) if south else (.0015,.059119531)
    def bed(y):
        return -y*(up if y<0 else down)
    def run(group,kind,x,left,right,z):
        b.group=group
        b.solid(*[[(a,y,bed(y)+h) for a,h in [(x[0],z[0]),(x[1],z[0]),(x[1],z[1]),(x[0],z[1])]]
                  for y in (left,right)],kind)
    for left,right in [(-1.6,0),(0,1.6)]:
        run(FOOT,'base',(-.48,.48),left,right,(-.42,-.18))
        run(WATER,'flow',(-.30,.30),left,right,(-.18,0))
        for sign in (-1,1):
            # В пазу боковые направляющие вынимаются вверх вместе с рамой.
            for l,r in skip(left,right,[(-.048,.048)]):
                run(OPEN,'cut',sorted((sign*.30,sign*.48)),l,r,(-.18,.26))
            for l,r in [(max(left,-.048),min(right,.048))]:
                run(OPEN,'cut',sorted((sign*.395,sign*.48)),l,r,(-.18,.26))
                run(OPEN,'cut',sorted((sign*.30,sign*.395)),l,r,(-.18,0))
            run(HEART,'heart',sorted((sign*.48,sign*.94)),left,right,(-.42,.36))
        for j in range(8):
            y=left+.2*j
            removable=-.21<y<.01
            run(ACCESS if removable else DECK,'new' if removable else 'board',
                (-.48,.48),y+.002,y+.198,(.26,.36))
    for sign in (-1,1):
        b.block(WATER,'iron',sorted((sign*.329,sign*.38)),(-.032,.032),(.003,.252))
    for j in range(-3,4):
        b.block(WATER,'iron',(j*.083-.009,j*.083+.009),(-.012,.012),(.011,.248))
    for z in (.018,.216):
        b.block(WATER,'iron',(-.34,.34),(.012,.030),(z,z+.024))
    return b.pieces


def campaign():
    """Две захватки. Старый обрез понижается по высоте. Зубья на лицах не совпадают."""
    b=Blocks()
    b.block(FOOT,'base',(-3,3),(-1.,1.),(-.82,0))
    for j in range(10):
        z=j*.25
        seam = .9-.3*(j//2)
        for face,(a,c) in enumerate(((-.8,-.4),(-.4,.4),(.4,.8))):
            joint = seam + (.24 if (j+face)%2 else -.24) + (face-1)*.15
            # Шов в глубине ломается и в плане, и по высоте.
            for later,(l,r) in enumerate(((-3,joint-.009),(joint+.009,3))):
                group = (PATCH if later else (FRONT,HEART,REAR)[face])
                kind = 'new' if later else ('face','heart','inside')[face]
                b.block(group,'bed',(l,r),(a,c),(z,z+.012))
                for i,(x1,x2) in enumerate(spans(cuts(l,r,.60,(j+face)%2))):
                    b.block(group,kind,(x1+.012 if i else x1,x2),(a,c),(z+.012,z+.25))
                    if i:
                        b.block(group,'bed',(x1,x1+.012),(a,c),(z+.012,z+.25))
            b.block(BOND,'key',(joint-.009,joint+.009),(a,c),(z,z+.25))
    return b.pieces
