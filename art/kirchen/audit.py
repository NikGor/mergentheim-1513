"""Проверка снятого остова, без чтения расчётных размеров из сборщика.

Прямой запуск выдаёт замеры в миллиметрах, --strict возвращает 1 при
открытых дефектах. Коды соответствуют inspection.md. См. также cuts.py.
"""
import argparse
from collections import defaultdict
from functools import lru_cache
import json
from math import hypot
from pathlib import Path
import sys

sys.dont_write_bytecode = True
from cuts import cut

U, V, H = 0, 1, 2
EPS = .001
PLAYER = .62


def edges(c):
    return zip(c, c[1:]+c[:1])


def side(a, b, p):
    return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])


def distance(a, b, p):
    dx, dy = b[0]-a[0], b[1]-a[1]
    x, y = p[0]-a[0], p[1]-a[1]
    t = max(0., min(1., (x*dx+y*dy)/max(1e-14, dx*dx+dy*dy)))
    return hypot(x-dx*t, y-dy*t)


def separation(a, b, c, d):
    if side(a, b, c)*side(a, b, d) < 0 and side(c, d, a)*side(c, d, b) < 0:
        return 0.
    return min(distance(a,b,c), distance(a,b,d), distance(c,d,a), distance(c,d,b))


def edge_gap(poly, other):
    """Расстояние между контурами в срезе. Не определяет вложенность."""
    return min(separation(a,b,c,d) for a,b in edges(poly) for c,d in edges(other))


def overlap(x, y):
    """Пересечение двух отрезков на одной оси. Минус означает просвет."""
    return min(x[1], y[1]) - max(x[0], y[0])


def center(interval):
    return sum(interval)/2


class Survey:
    def __init__(self, path):
        self.items = json.loads(path.read_text())
        self.bounds = {k:tuple((min(w),max(w)) for w in zip(*o['pts']))
                       for k,o in self.items.items()}
        self.faults = []

    def report(self, code, name, test, *values):
        if test:
            self.faults.append(code)
        print('!' if test else '+', code, name, ' / '.join(f'{v*1000:.1f}' for v in values), 'мм')

    @lru_cache(maxsize=4096)
    def loop(self, key, value, axis):
        return cut(self.items[key], value, axis)

    def at(self, key, a, b, axis=H):
        """Проткнуть одно тело прямой. Для пробы выбираем места с одним интервалом."""
        obj = self.items[key]
        i, j = sorted({U,V,H}-{axis})
        hits = []
        for face in obj['tri']:
            p, q, r = (obj['pts'][idx] for idx in face)
            u, v = q[i]-p[i], q[j]-p[j]
            x, y = r[i]-p[i], r[j]-p[j]
            det = u*y-v*x
            if abs(det) < 1e-10:
                continue
            t = ((a-p[i])*y-(b-p[j])*x)/det
            s = ((b-p[j])*u-(a-p[i])*v)/det
            if t >= -1e-7 and s >= -1e-7 and s+t < 1.0000001:
                hits.append(p[axis]+t*(q[axis]-p[axis])+s*(r[axis]-p[axis]))
        z = []
        for h in sorted(hits):
            if not z or h-z[-1] > 1e-5:
                z.append(h)
        if len(z) != 2:
            raise ValueError(f'{key}, ось {axis} через {a}, {b}: проверь положение среза {z}')
        return z

    def duplicates(self):
        same = defaultdict(list)
        for k,o in self.items.items():
            same[tuple(sorted(tuple(round(a,4) for a in v) for v in o['pts']))].append(k)
        both = [ks for ks in same.values() if len(ks)>1]
        height = sum(self.bounds[k][H][1]-self.bounds[k][H][0] for ks in both for k in ks[1:])
        self.report('01', f'Лишние опоры ({len(both)} пар), суммарная высота', bool(both), height)
        for keys in both:
            print('     ', ' = '.join(keys))

    def masonry(self):
        at, r = self.at, self.report
        depth = overlap(at('West_-1_Face',-4.65,8.9,U), at('S_Arc1_-1_Spandrel',-4.65,8.9,U))
        r('02','Западная арка в щипцовой стене',depth>EPS,depth)
        edge = overlap(at('S_Portal2_Threshold',15.95,-10.4),at('S_Foot',15.95,-10.4))
        r('03','Порог в ленте цоколя',edge>EPS,edge)
        # Середина плоского переплёта. Все части имеют одинаковую глубину.
        def dist(k, n, v):
            return min(edge_gap(a,b) for a in self.loop(k,v,V) for b in self.loop(n,v,V))
        head = 'S_Arc3_Upper1_Foil0'
        gaps = [dist(head,'S_Arc3_Upper'+j,-4.65) for j in ('-1_Foil0','1_Foil1','1_Head')]
        r('04','Трёхлистник, до второй половины / нижней лопасти / арки',max(gaps)>EPS,*gaps)
        bridges = []
        for j in range(2):
            seat=f'S_Window3_EyeSeat{j}'
            bridges += [min(dist(seat,f'S_Window3_Eye_{k}',-9.88) for k in range(4)),
                        dist(seat,f'S_Window3_Light{j}_{1-2*j}',-9.88)]
        r('05','Кольцо окна, обе постели до кольца и малой арки',max(bridges)>EPS,*bridges)
        seats = []
        for i in (0,2):
            key = f'S_Portal{i}'
            beam = at(key+'_Lintel',-9.88,2.77,U)
            for side in 'LR':
                jamb = key+'_'+side+'_Jamb'
                assert abs(self.bounds[jamb][H][1]-self.bounds[key+'_Lintel'][H][0])<EPS
                seats.append(overlap(beam,at(jamb,-9.88,2.60,U)))
        r('06','Опирание перемычек южных входов, по обе стороны',min(seats)<.15,*seats)

    def nave(self):
        at, bb, r = self.at, self.bounds, self.report
        ends, feet = [], []
        for i in range(1,29):
            tag = f'T{i:02}'
            tie = tag+'_Tie'
            for sign,code in [(-1,'S'),(1,'N')]:
                u = center(bb[tie][U])
                v = sign*(bb[tie][V][1]-.001)
                ends.append(at(code+'_HighCover',u,v)[0]-at(tie,u,v)[1])
                k = f'{tag}_{code}_Eave'
                x = center(bb[k+'Lap'][U])
                feet.append(max(overlap(bb[k][U],bb[tie][U]),
                                overlap(at(tie,x,sign*4.7499),at(k+'Lap',x,sign*4.7499))))
        r('07',f'Под покрытием, зазор над затяжками ({len(ends)} концов)',min(ends)<-EPS,min(ends))
        r('08',f'Кобылки в затяжках ({sum(h>EPS for h in feet)} концов)',max(feet)>EPS,max(feet))
        x = center(bb['S_Shed14'][U])
        shed = lambda v: at('S_Shed14',x,-v)[0]
        top = bb['S_ShedTop'][H][1]
        space = [shed(v)-top for v in (5.34,5.4699)]
        r('09','Верхняя опора нижнего ската, зазор внутри и у края',max(map(abs,space))>EPS,*space)
        bottom = bb['S_ShedSeat'][H][1]
        gaps = [shed(9.77)-bottom,shed(9.98)-bottom,shed(10.28)-at('S_Portal2_R_Haunch',x,-10.28)[1]]
        r('10','У карниза, просвет / зарез в брус / зарез в стену',max(map(abs,gaps))>EPS,*gaps)
        pos = bb['Tower4_W_Core'][U][0]
        hits = [bb[k][U][1]-pos for k in ('S_HighCover','East_Gable')]
        rim = [at('S_WestDrain2',u,-4.0099)[1] for u in (31.11,32.05)]
        runoff = rim[1]-rim[0]
        exit_drop = rim[0]-at('S_HighCover',31.09,-4.0099)[1]
        r('11','Скат и щипец за башней / падение к западу / выпуск',
          max(map(abs,hits))>EPS or min(runoff,exit_drop)<EPS,*hits,runoff,exit_drop)
        # Падение с верхней кромки до нижнего ската вне башни.
        drop = at('S_HighCover',16.4,-5.4599)[1]-at('S_LowCover',16.4,-5.4599)[1]
        r('К1','Свободный сброс по южной стороне в сечении А',drop<=0,drop)

    def east(self):
        at, bb, r = self.at, self.bounds, self.report
        g = max(abs(at(f'ChoirRafter{i}_-1',x,-3.78)[0]-at('ChoirLedger',x,-3.78)[1])
                for i in range(6) for x in [32.55+1.01*i])
        h = max(0,overlap(bb['ChoirRafter0_-1'][V],bb['Course3_1'][V]))
        fall = [at('ChoirEastDrain2',u,-4.0099)[1] for u in (31.81,37.99)]
        drop = fall[1]-at('ChoirCover1',38.01,-4.0099)[1]
        r('12','Опирание шести ног / зарез в пояс / падение на восток / выпуск',
          g>EPS or h>EPS or min(fall[0]-fall[1],drop)<EPS,g,h,fall[0]-fall[1],drop)
        d = max(abs(at(f'ChoirRafter{i}_{s}',x,s*5.2)[0]-at(f'ChoirTie{i}',x,s*5.2)[1])
                for i in range(13) for s in (-1,1) if s>0 or i>=6 for x in [32.55+1.01*i])
        r('13','Расхождение стропила и затяжки хора, 20 опор',d>EPS,d)
        air = at('ChoirTie7',39.62,.02)[0]-at('Bay1_3_Web',39.62,.02)[1]
        r('К2','Просвет над сводом в оси балки рядом со срезом Б',air<=0,air)
        seats, pockets, clear = [], [], []
        for i in range(6):
            key = f'BelfryTie{i}'
            u = center(bb[key][U])
            for j,side in enumerate('SN'):
                v = -10.0 if j==0 else -5.0
                seats.append(abs(at(key,u,v)[0]-max(at(k,u,v)[1] for k in bb
                    if k.startswith(f'Tower5_{side}_') and bb[k][U][0]<u<bb[k][U][1]
                    and abs(bb[k][H][1]-bb[key][H][0])<.001)))
                pockets.append(overlap(bb[key][V],bb[f'Tower5_{side}_Wall1'][V]))
                clear.append(overlap(bb[key][V],bb[f'Course5_{j}'][V]))
        r('14','Балки звона, отрыв / врезка в пояс / глубина 12 гнёзд',
          max(seats+clear)>EPS or min(pockets)<.30,max(seats),max(clear),min(pockets))
        joints = [abs(overlap(at(f'Belfry{i}_Post{j}',v,34.02,U),
                              at(f'Belfry{i}_Brace{j}',v,34.02,U))) for i,v in enumerate((-8.7,-6.3))
                  for j in (-1,1)]
        r('15','Сопряжение четырёх раскосов со стойками',max(joints)>EPS,max(joints))
        row = [at(f'BelfryTie{i}',-7.3,30.78,U) for i in range(6)]
        free = max(b[0]-a[1] for a,b in zip(row,row[1:]))
        r('16','Проём для подъёма / запас к капсуле',free<PLAYER,free,free-PLAYER)
        bearings, clearances = [], []
        for i,(sx,sy) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))):
            a = f'HelmRafter{i}'
            b = 'HelmTie0' if sx<0 else 'HelmTie6'
            bearings.append(abs(at(a,34.55+sx*3.3,-7.5+sy*3.3)[0]-bb[b][H][1]))
            for q in (3.3,2.,1.,.2):
                u,v = 34.55+sx*(q+.01), -7.5+sy*q
                clearances.append(at('HelmPlane'+('3' if sx<0 else '1'),u,v)[0]-at(a,u,v)[1])
        r('17','Четыре угла шатра, отрыв / просвет под обшивкой',
          max(bearings)>EPS or min(clearances)<-EPS,max(bearings),min(clearances))
        exts = [k for k in bb if k.startswith('Anna_Shed')]
        gaps, beds, feet = [], [], []
        for k in exts:
            u = center(bb[k][U])
            v = bb[k][V][1]
            gaps.append(abs(bb['S_Shed'+k[-2:]][V][0]-v))
            beds.append(min(v-bb['S_ShedSeat'][V][0],bb['S_ShedSeat'][V][1]-v))
            feet.append(abs(at(k,u,-13.90)[0]-bb['Anna1_Leaf'][H][1]))
        r('18',f'Анна, у {len(exts)} удлинений щель / заплечик до края бруса',
          max(gaps)>EPS or min(beds)<.10,max(gaps),min(beds))
        free = at('Anna_Cover',26.35,-13.9999)[0]-at('Anna1_Leaf',26.35,-13.9999)[1]
        r('19','Над стеной Анны до низа кровли / отрыв пят',free<EPS or max(feet)>EPS,free,max(feet))

    def outside(self):
        at, bb, r = self.at, self.bounds, self.report
        mast = at('CenterMast',15.933,-4.29)
        gap = at('Center1_1',15.933,-4.29)[0]-mast[1]
        collision = max(overlap(bb['CenterBrace1_1'][V],bb['Center1_1'][V]),0)
        r('20','Кружало, зазор над стойкой / заход раскоса в дугу',abs(gap)>EPS or collision>EPS,gap,collision)
        d = bb['S_Portal2_R_Haunch'][V][0]-max(v[V][1] for k,v in bb.items() if k.startswith('Plank3_'))
        delta = bb['S_Portal2_R_Haunch'][H][1]-bb['Plank3_3'][H][1]
        r('21','Настил до кладки / ниже её верха',d>PLAYER,d,delta)
        fence = [p for k in bb if k.startswith('Boundary2_') for p in self.loop(k,1.,H)]
        distances = [min(edge_gap(f,self.loop(f'Buttress{i}_Lower',1.,H)[0]) for f in fence)
                     for i in (2,3)]
        r('22','У апсиды, зазор у южного и северного устоев',min(distances)<PLAYER,*distances)
        # Косяки от земли до пяты вертикальны. Замер выше базы и на оси стены.
        widths = []
        for key,x,axis in [('S_Portal0',-9.88,U),('S_Portal2',-9.88,U),
                           ('N_Portal0',9.88,U),('Tower1_E',37.45,V)]:
            widths.append(at(key+'_R_Jamb',x,1.77,axis)[0]-at(key+'_L_Jamb',x,1.77,axis)[1])
        r('К3','В свету в плоскости откосов, юг I / юг II / север / башня',min(widths)<PLAYER,*widths)

    def buttresses(self):
        # Опоры и грани апсиды. Ближайшая поверхность ищется по всему контуру.
        distances = []
        for h,level in [(1.,'Lower'),(3.8,'Middle'),(9.1,'Upper')]:
            walls = [p for k,item in self.items.items() if item['group']=='03_Choir'
                     for p in self.loop(k,h,H)]
            for i in range(1,5):
                ring = self.loop(f'Buttress{i}_{level}',h,H)[0]
                distances.append(min(edge_gap(ring,p) for p in walls))
        self.report('23',f'Угловые контрфорсы, отрыв в {sum(d>EPS for d in distances)} срезах',
                    max(distances)>EPS,min(distances),max(distances))
        seam = [self.at(k,-2.,1.,U) for k in ('Choir3_Side1','Choir2_Side2')]
        self.report('24','Угловой шов двух стен апсиды',overlap(*seam)>EPS,overlap(*seam))

    def phase(self):
        # Проверяем выбранную ветвь из двух допускаемых обследованием.
        data, bb = self.items, self.bounds
        for i in range(1,29):
            tag = f'T{i:02}'
            tie = tag+'_Tie'
            assert data[tie]['role']=='fir'
            assert data[tie]['group']=='10_Trusses_'+('East' if i<=8 else 'West' if i<=27 else 'Gable')
            if i>1:
                assert center(bb[tie][U]) < center(bb[f'T{i-1:02}_Tie'][U])
            for side in 'SN':
                assert data[f'{tag}_{side}_Rafter']['role']=='fir'
                if i<28:
                    for part in ('_Collar',f'_{side}_Strut',f'_{side}_Cross'):
                        assert data[tag+part]['role']==('oak' if i<=8 else 'fir')
        low = bb['T27_N_Strut'][H][1]-bb['T28_N_Strut'][H][1]
        diag = bb['T27_N_Cross'][H][0]-bb['T28_N_Cross'][H][0]
        self.report('К4','У западного щипца ниже опора / диагональ',min(low,diag)<=0,low,diag)
        tower = sorted({k.split('_')[0] for k in data if k.startswith('Tower') and '_' in k})
        assert tower==[f'Tower{i}' for i in range(1,7)]
        print('  Шесть ярусов. Группы пар 8 + 19 + 1, породы первых 27 и положение особой сверены.')

    def inspect(self):
        for run in (self.duplicates,self.masonry,self.nave,self.east,self.outside,self.buttresses,self.phase):
            run()
        print(f'Открыто замечаний: {len(self.faults)}')
        return self.faults


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('geometry',type=Path)
    parser.add_argument('--strict',action='store_true')
    args = parser.parse_args()
    faults = Survey(args.geometry).inspect()
    sys.exit(1 if faults and args.strict else 0)
