"""Проверка второй разборки по данным inspect_scene.py. Единицы отчёта — метры и градусы."""
from collections import Counter
import math
from pathlib import Path
import sys
import numpy as np
from contacts import EPS, intersections, first_hit, scenes
from layout import L, WATER, SITES, HEAD, deck, site_to_map
from site_data import GROUND, line, terrain

RADIUS, EYE = .31, 1.65
CART, LENGTH, LOAD = 2.060, 6.288, 2.668   # Оба кузова. Высота с прежним запасом под груз.


def table(label, *values):
    def show(v):
        if isinstance(v, (float, np.floating)):
            return f'{v:.5f}'
        return str(v)
    print(label, ' '.join(map(show, values)))


def width(obj, axis=0):
    return obj.high[axis] - obj.low[axis]


def middle(obj, axis):
    return (obj.low[axis] + obj.high[axis]) / 2


def overlap(a, b):
    return np.minimum(a.high, b.high)-np.maximum(a.low, b.low)


def footprint(obj):
    a,b = obj.low[:2]
    c,d = obj.high[:2]
    return np.array([[a,b],[a,d],[c,d],[c,b]])


def gate(T):
    leaf=T['LeafE']
    reach,half,pivot=width(leaf,1),width(leaf)/2,middle(leaf,0)
    # Внутренний угол описывает большую окружность. Проверить минимум между 0 и 90°.
    least=2*(pivot-math.hypot(reach,half))
    assert least>.024-EPS
    table('Створки, межосевое, длина, минимум, притвор',2*pivot,reach,least,2*(pivot-reach))
    assert max(math.hypot(reach*7.5/8+.020,HEAD),math.hypot(1.38,.05))<reach
    table('Проход до досок, полос и заклёпок',2*leaf.low[0],2*(leaf.low[0]-.012),2*(pivot-HEAD))
    for side in 'WE':
        jam=T['Jamb'+side]
        seat=overlap(T['Header'],jam)
        assert np.allclose(seat,[.28,.32,0],atol=EPS)
        assert abs(overlap(T['Foot'+side],T['Threshold'])[0])<EPS
        assert abs(overlap(T['Hinge'+side+'0'],T['Leaf'+side])[0])<EPS
    table('Глубина постели перемычки, высота над грузом',seat[0],
          T['Header'].low[2]-T['Threshold'].high[2]-LOAD)
    # Стена заканчивается на фактической грани часовни. Перед ней открыта западная сторона.
    link=T['ChapelLink']
    assert abs(overlap(link,T['JambE'])[0])<EPS
    a,b=line('T','st-wolfgang')[-2:]
    for x,y,z in link.p:
        if x>2.721:
            assert abs(a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])-x)<EPS
    assert link.low[1]>67.9
    table('Подход у западной стены до перемычки',link.low[0],link.high[0],link.low[1]-b[1])
    for i in [2,3]:
        refuge=T[f'P{i}_Layby']
        assert width(refuge,1)>2*RADIUS
        assert refuge.high[0]-2*RADIUS>CART/2
        table(f'Карман P{i}, до воза, до щеки',refuge.high[0]-2*RADIUS-CART/2,width(refuge,1)/2-RADIUS)


def drainage(T):
    for i in range(1,6):
        for side in 'WE':
            p=f'S{i}_'
            lintel=T[p+'Lintel'+side]
            for j in ('0','1'):
                seat=overlap(lintel,T[p+'Seat'+side+j])
                assert np.allclose(seat,[.40,.20,0],atol=EPS)
            spout=T[p+'Spout'+side]
            sign=1 if side=='E' else -1
            outlet=face(spout,0,sign*2.125)[:,2].max()
            assert abs(spout.high[2]-outlet-.045)<EPS
            assert abs(lintel.low[2]-spout.high[2]-.22)<EPS
    for side,pos,sign in [('S',0.,-1),('N',L,1)]:
        ramp=T['Ramp'+side]
        for j,x in enumerate((-1.425,1.425)):
            edge=face(ramp,0,x)
            z=edge[abs(edge[:,1]-pos)<EPS,2].max()
            assert abs(z-deck(pos,x))<EPS
            outer=edge[abs(edge[:,1]-pos)>EPS,2].max()
            wing=T['Wing'+side+str(j)]
            assert z>outer and abs(width(ramp,1)-width(wing,1)-.32)<EPS
            table('Сброс '+side+str(j)+' падение до конца, свободный выход',z-outer,.32)
    table('Все десять лотков, падение, опирание плит, высота проёма',.045,.20,.22)


def construction(C,F,T):
    for j in (0,1):
        for k in (-1,1):
            rake=F[f'Raker{j}_{k}']
            for row in [F[f'Yoke{j}'],F['Head0' if k==-1 else 'Head4']]:
                touch=overlap(row,rake)
                assert abs(touch[2])<EPS and min(touch[:2])>.14
        for l in range(3):
            key=f'{l}_{j}'
            if 'HeelCap'+key in F:
                assert abs(overlap(F['HeelCap'+key],F['Cantilever'+key])[2])<EPS
    for i in range(3):
        for j in range(24):
            seam=F[f'Rib{i}_{j}'].high[1]
            sister=F[f'Sister{i}_{j+1}']
            assert sister.low[1]+EPS<seam<sister.high[1]-EPS
    assert not any(n.endswith(('W12','E12','Web12')) for n in F)
    assert max(abs(T[f'S3_E{i:02}'].low[2]-F[f'Shutter{i}'].low[2]-.085) for i in range(25)) < EPS
    table('Швы, перекрытые вторым поясом',72)
    table('Высота замка снизу и сверху над поднятой площадкой',
          T['S3_W12'].low[2]-F['HighDeck2'].high[2],T['S3_W12'].high[2]-F['HighDeck2'].high[2])
    for key,p in T.items():
        if '_Pile' in key and not key.endswith('_Toe'):
            bearing=overlap(p,T[key[:3]+'Sill'+key[-2]])
            assert min(bearing[:2])>0 and abs(bearing[2])<EPS
    assert C['FenceE0'].high[2]>WATER
    table('Борт над водой',C['FenceE0'].high[2]-WATER)


def face(obj,axis,v):
    return obj.p[np.abs(obj.p[:,axis]-v)<EPS]


def river(T):
    stream = line('T','tauber')
    i = np.flatnonzero((stream[:-1,0] < 0) & (stream[1:,0] >= 0))[0]
    dx,dy = stream[i+1]-stream[i]
    angle = math.atan2(dy,dx)
    nose = T['P2_Nose']
    table('Русло   угол к оси быка, снос на длине выступа вдоль Y',
          math.degrees(angle),width(nose)*math.tan(angle))
    for k in range(1,6):
        # В каждом секторе W первые две вершины следуют по низу свода. Проверка порядка и непрерывности.
        pairs = np.array([T[f'S{k}_W{i:02}'].p[:2,1:] for i in range(25)])
        assert np.allclose(pairs[:-1,1],pairs[1:,0],rtol=0,atol=EPS)
        inside = np.vstack([pairs[:,0],pairs[-1,1]])
        assert np.all(np.diff(inside[:,0])>0)
        s = np.linspace(*inside[[0,-1],0],501)
        h = np.interp(s,inside[:,0],inside[:,1])
        sides = []
        for x in (-T['S1_WallE0'].high[0],0,T['S1_WallE0'].high[0]):
            actual = terrain('T',s,x)
            # Эскизная площадь между постоянной водой и сводом. Рост берега отнимает часть этой площади.
            view = np.maximum(0,h-np.maximum(actual,WATER))
            sides.append((view[:-1]+view[1:]).sum()/(h[:-1]+h[1:]-2*WATER).sum()*100)
        table(f'S{k}   видимое отверстие, % от эскиза на западе, в оси, на востоке',*sides)
    for k in range(1,5):
        n = T[f'P{k}_Nose']
        x,y = n.high[0],middle(n,1)
        p = site_to_map('T',x,y)
        z = terrain('T',[y],x)[0]
        table(f'P{k}   среда под остриём, высота кончика над поверхностью макета',
              GROUND.art([p])[0] or 'Ufer', n.high[2]-z)


def sight(T):
    # От ближайшего к воде допустимого положения глаза в каждом поперечнике.
    atwall = T['S1_WallE0'].low[0]-RADIUS
    for i in range(1,5):
        n = T[f'P{i}_Nose']
        y0 = middle(n,1)
        target = np.array([n.high[0],y0,n.high[2]])
        for label,x in [('ось',0.),('у ограды',atwall)]:
            rays = [(x,y,deck(y,x)+EYE) for y in np.linspace(y0-8,y0+8,33)]
            blocks = Counter(first_hit(T,origin,target) for origin in rays)
            table(f'P{i}   {label}   видно острие / всего, чаще всего закрывает',
                  blocks[None],len(rays),blocks.most_common(1)[0][0])
        if i in (2,3):
            place = T[f'P{i}_Layby']
            eye = (place.high[0]-RADIUS, y0, place.high[2]+EYE)
            block = first_hit(T,eye,target)
            curb = T[f'P{i}_Breast']
            # Продолжение луча через верхнюю наружную кромку. Стоя у ограды, ниже не видно.
            bound = eye[2]+(curb.high[2]-eye[2])*(target[0]-eye[0])/(curb.high[0]-eye[0])
            table(f'P{i}   из кармана закрывает, острие ниже луча на', block,bound-target[2])
    x = 1.04
    blockers = [first_hit(T,(x,y,deck(y,x)+EYE),(3.3,24.5,-3.6)) for y in np.linspace(20,29,6)]
    table('Шесть ракурсов проходки на P2', *blockers)
    # Положительный контроль. Смотрим с неперекрытого берега перед часовней.
    bank = np.array([8.,59.,terrain('T',[59],8)[0]+EYE])
    for i in [2,3,4]:
        n = T[f'P{i}_Nose']
        target = np.array([n.high[0],middle(n,1),n.high[2]])
        ray = bank+np.outer(np.linspace(0,1,151),target-bank)
        ground = GROUND.hoehe([site_to_map('T',x,y) for x,y,z in ray])-SITES['T'][3]
        gap = (ray[:,2]-ground).min()
        table(f'Вид с берега P{i}   преграда и запас над рельефом',first_hit(T,bank,target),gap)


def main(path):
    s = scenes(path)
    T,H,C,F = (s[k] for k in ('01','02','03','04'))
    for key in ('01','02','03','04'):
        hits = intersections(s[key])
        table('Сцена '+key+'   пары с проникновением',len(hits), 'наибольшая глубина',max(hits.values(),default=0))
        assert not hits,hits
    gate(T)
    construction(C,F,T)
    river(T)
    drainage(T)
    sight(T)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
