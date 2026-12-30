"""Разбивка D44 без Blender. Путь и дёрн повторяют треугольники игровой земли."""
import json
import math
from pathlib import Path
import sys

import numpy as np
import shapely as sh

from zwinger_plan import ROOT, gate, survey

sys.path.insert(0, str(ROOT / 'tools'))
from stadtaufbau.geometry import Model, unit, weights

SOURCE = 'art/stadtbefestigung/Zwinger.blend'


def pavement(ground, area, transform, lift):
    """Точно обрезаем покрытие у переломов земли, без второй коллизии."""
    pieces = []
    for i in sorted(ground.tree.query(area, predicate='intersects')):
        patch = ground.polygons[i].intersection(area)
        if patch.area < .00001:
            continue
        tri = ground.triangles[i]
        for face in sh.get_parts(sh.constrained_delaunay_triangles(patch)):
            if face.area < .00001:
                continue
            points = np.asarray(sh.orient_polygons(face, exterior_cw=True).exterior.coords[:3])
            height = [weights(tri, q) @ tri[:, 1]+lift for q in points]
            pieces.append(transform(points, height))
    return pieces


def center(s):
    """Калитка, изгиб у первой грядки, тропа постепенно уходит за излом."""
    return 3.21 + .23*math.sin(s*.42) + .17*math.sin(s*.16) + .28*math.exp(-((s-6)/2)**2)


def split(axis, gate_frame):
    turns = np.diff(axis, axis=0)
    normals = np.array([[t[1], -t[0]] for t in map(unit, turns)])
    west = -gate_frame[1]
    cuts = [west / (west @ normals[0])]
    for a,b in zip(normals,normals[1:]):
        cuts.append((a+b)/(1+a@b))
    cuts.append(normals[-1])
    for i,(p,q) in enumerate(zip(axis,axis[1:])):
        # Одна прямолинейная секция соответствует одной ориентированной коробке.
        n = math.ceil(np.linalg.norm(q-p)/32)
        for j in range(n):
            yield (p+(q-p)*j/n, p+(q-p)*(j+1)/n,
                   cuts[i] if j == 0 else normals[i],
                   cuts[i+1] if j+1 == n else normals[i],
                   i == len(turns)-2 and j+1 == n, i == len(turns)-1)


def build(out):
    data,_ = survey()
    assert min(data['reserve'].values()) > .7 and min(data['strip'].values()) >= 4
    axis = np.array(data['xzh'])[:,:2]
    base = Model(ROOT/'game/assets/stadt.glb').floor('SM_Boden_Stadt')
    rng = np.random.default_rng(15130719)
    gate_o,frame = gate('gate_south')
    sections,rows,track = [],[],[]
    clearance=[(gate_o+np.array([[-10.6,4.7],[-4.7,4.7],[-4.7,6.83],[-10.6,6.83]])@frame).tolist()]
    station = 0.
    for index,(p,q,start,end,stop,back) in enumerate(split(axis,frame)):
        length = np.linalg.norm(q-p)
        t = unit(q-p)
        basis = np.array([t,[t[1],-t[0]]])
        angle = math.degrees(math.atan2(-t[1],t[0]))
        h0 = base.height((p+q)*.5)
        name = f'Zwinger{index+1:02d}'
        origin = [*((p+q)*.5),h0]
        rows.append(dict(id=f'zwinger_{index+1:02d}',asset=name,kind='prop',source=SOURCE,
                         status='trial',distance=660,collision=True,points=[[*origin,angle,1.]]))

        def local(points,heights):
            return np.c_[(points-origin[:2])@basis.T, np.array(heights)-h0].tolist()

        def point(u,y):
            return p+(q-p)*u + (start*(1-u)+end*u)*y

        def floor(x,y):
            return base.height(origin[:2]+[x,y]@basis)-h0

        heights = [[length*(u-.5),base.height(point(u,0))-h0]
                   for u in np.linspace(0,1,1+math.ceil(length/.45))]
        section = dict(name=name, L=length, s=station, heights=heights,
                       cuts=[float(start@t),float(end@t)], stop=stop, back=back,
                       soil=[], path=[], weeds=[])
        clearance.append([pt.tolist() for pt in (
            p-.14*t-.72*basis[1],q+.14*t-.72*basis[1],
            q+.14*t+(.71 if back else 6.04)*basis[1],p-.14*t+(.71 if back else 6.04)*basis[1])])
        if not back:
            # Перед поперечной стеной дорожка сходит на нет, земля продолжается до её лица.
            def strip(u,y):
                a = p+start*y
                b = q-.37*t+basis[1]*y if stop else q+end*y
                return a+u*(b-a)
            # Между засеянными берегами мостов дёрн клочьями сходит на откос.
            def reach(s):
                taper = max(0.,min(1.,(s-9.)/8.,(250.-s)/10.))
                return -1.59-(1.32+.25*math.sin(s*.53)+.09*math.sin(s*1.27))*taper
            outer = [strip(u,reach(station+length*u))
                     for u in np.linspace(0,1,1+math.ceil(length/.73))]
            verge = sh.Polygon([*outer,strip(1,5.94),strip(0,5.94)])
            section['soil'] = pavement(base,verge,local,.011)
            left,right = [],[]
            for u in np.linspace(0,1,math.ceil(length/.43)+1):
                s = station+u*length
                mid = center(s)
                width = .51+.084*math.sin(s*1.61)+.061*math.sin(s*.53)
                if stop:
                    width *= min(1., (1-u)*2.1+.02)
                for side,bank in ((-1,left),(1,right)):
                    ragged = 0. if u in (0,1) else rng.uniform(-.094,.094)
                    bank.append(strip(u,mid+side*(width+ragged)))
                if not stop or u < .65:
                    track.append(strip(u,mid).tolist())
            section['path'] = pavement(base,sh.Polygon(left+right[::-1]),local,.021)
            if index == 0:
                # Стандартная грядка из Gruen, длинная ось вдоль стены.
                bed = strip(6/length,1.58)
                bed_row = next(r for r in json.loads((ROOT/'art/gruen/city.json').read_text())['items']
                               if r['asset']=='Bed')
                rows.append(dict(bed_row,id='zwinger_beet',status='trial',
                                 points=[[*bed,base.height(bed),angle+90,1.]]))
            # Неравномерные куртины. Высокие карты только у подножия стен.
            for j in range(round(length*40)):
                u = rng.uniform(.002,.998)
                s = station+u*length
                y = rng.uniform(-1.54,5.86)
                if -.52 < y < .52 or abs(y-center(s)) < .66:
                    continue
                if 4.65 < s < 7.35 and .86 < y < 2.30:
                    continue
                patch = .48+.26*math.sin(1.37*s+.77*y)+.26*math.sin(3.13*y-.51*s)
                if rng.random() > patch+.26*(y>5.04 or y<.95):
                    continue
                pt = strip(u,y)
                x,y = (pt-origin[:2])@basis.T
                h = floor(x,y)
                nettle = y>5.15 and patch>.54
                size = rng.uniform(.24,.56)*(.58+patch*.65)
                if nettle:
                    size *= 1.52
                elif 1.6<y<4.2:
                    size *= .93
                cell = (9 if j%3 else 15) if nettle else int(rng.choice([7,12,12,13,13,8]))
                section['weeds'].append([x,y,h,size,cell,rng.uniform(0,math.tau)])
            # Одиночные пучки прикрывают край тропы. На откосе оба корня
            # каждой плоскости опускаются до своего треугольника грунта.
            for j in range(round(length*17)):
                u = rng.uniform(.002,.998)
                s = station+u*length
                if j%2:
                    y = center(s)+rng.choice([-1,1])*rng.uniform(.52,1.08)
                    size = rng.uniform(.21,.41)
                    az = rng.uniform(0,math.tau)
                else:
                    y = reach(s)+rng.uniform(-.09,.18) if j%4 else rng.uniform(reach(s),-.64)
                    size = rng.uniform(.33,.72)
                    az = rng.uniform(-.27,.27)
                x,y = (strip(u,y)-origin[:2])@basis.T
                dx,dy = .65*size*np.array([math.cos(az),math.sin(az)])
                roots = [floor(x-dx,y-dy),floor(x+dx,y+dy)]
                cell = int(rng.choice([7,12,12,13]))
                section['weeds'].append([x,y,roots,size,cell,az])
        sections.append(section)
        station += length
    # Маршрут идёт из двора за открытой створкой. Узкие места меряем одной капсулой.
    approach = [gate_o + [x,5.80]@frame for x in (-5.8,-8.4,-9.55,-10.25)]
    route = sh.LineString([*approach,*track[1:]])
    points = sh.get_coordinates(sh.line_interpolate_point(route,np.linspace(0,route.length,1+math.ceil(route.length/.05))))
    for row in json.loads((ROOT/'art/gruen/graben.json').read_text()):
        if row['asset'] in ('OberesBank','BurggassenBank'):
            rows.append(dict(row,status='trial',source=SOURCE))
    (out/'clearance.json').write_text(json.dumps(clearance))
    (out/'track.json').write_text(json.dumps([[*p,base.height(p)] for p in points]))
    (out/'strips.json').write_text(json.dumps(sections))
    (out/'zwinger.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('Путь',route.length,'м, ось',station,'м')
    for s in sections:
        print(s['name'],round(s['L'],3), *(len(s[k]) for k in ('soil','path','weeds')))


if __name__ == '__main__':
    folder = Path(sys.argv[1]).resolve()
    assert not folder.is_relative_to(ROOT)
    build(folder)
