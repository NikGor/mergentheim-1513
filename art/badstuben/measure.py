"""Проверка 3D из повторно открытых Blender-сцен. Без --source читает выгрузку build.py."""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path
import sys
import numpy as np
from shapely import MultiPoint, Polygon, LineString, Point, union_all, constrained_delaunay_triangles
from layout import ROOT, BATHS, POND_WALK, WAGON
from shell import parts
from art.rathaus.measure import overlap
from art.stadtmodell.plan import read_plan
from art.stadtmodell.land import Land
from art.strassen.water import WEST, WETTE, WETTE_H, profiles

EPS=.00002


def collisions(vertices):
    """Поиск объёмных пересечений выпуклых призм. Касания отделены допуском на Blender float."""
    names=list(vertices)
    lo=np.stack([q.min(axis=0) for q in vertices.values()])
    hi=np.stack([q.max(axis=0) for q in vertices.values()])
    found=defaultdict(list)
    def blocks(name):
        # Невыпуклая каменная пазуха. Разбить по границам клина до теста разделяющей оси.
        v=vertices[name]
        if not name.startswith("Haunch_"):
            return [v]
        p=Polygon(v[:len(v)//2][:,[0,2]])
        return [np.array([(x,y,z) for y in (v[:,1].min(),v[:,1].max()) for x,z in list(tri.exterior.coords)[:3]])
                for tri in constrained_delaunay_triangles(p).geoms]

    for i,a in enumerate(names):
        candidates=np.nonzero(((hi[i]-lo[:i]>EPS)&(hi[:i]-lo[i]>EPS)).all(axis=1))[0]
        for j in candidates:
            b=names[j]
            depth=max(overlap(x,y) for x in blocks(a) for y in blocks(b))
            if depth>EPS:
                kind=tuple(sorted(q.split('_')[0] for q in [a,b]))
                found[kind].append((a,b,float(depth)))
    for kind,hits in sorted(found.items()):
        depths=[1000*v for _,_,v in hits]
        print('SAT',*kind,len(hits),'%.2f…%.2f mm'%(min(depths),max(depths)),*hits[0][:2])
    return sum(map(len,found.values()))


def support(vertices):
    ends=defaultdict(list)
    for key,v in vertices.items():
        z=round(v[:,2].max(),5)
        face=MultiPoint(v[abs(v[:,2]-z)<EPS,:2]).convex_hull
        if face.area>EPS:
            ends[z].append((key,face))
    gaps=defaultdict(list)
    for key,v in vertices.items():
        z=round(v[:,2].min(),5)
        foot=MultiPoint(v[abs(v[:,2]-z)<EPS,:2]).convex_hull
        if z<=0 or foot.area<EPS or key.startswith(('GableBrace','Stiff','Head','Brace','Carriage','Tread','Arch','Rib')):
            continue
        if not any(poly.intersection(foot).area>EPS for height in ends if abs(height-z)<EPS for _,poly in ends[height]):
            gaps[key.split('_')[0]].append(key)
    for kind,group in gaps.items():
        print('NO_HORIZONTAL_BED',kind,len(group),group[0])
    # Особые детали на боковых шипах и клинья проверяются отдельно.
    return gaps


def survey(b,plan):
    poly=Polygon(next(e for e in plan['L70'] if e['id']==b.plan)['subs'][0][0])
    other=union_all([Polygon(e['subs'][0][0]) for e in plan['L50']])
    def strip(x0,x1,y0,y1):
        return Polygon([b.world(x,y) for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]])
    w=b.width/2
    body=strip(-w,w,0,b.depth)
    cap=strip(-w-.33,w+.33,-.43,b.depth+.43)
    assert poly.buffer(.00001).covers(body) and other.disjoint(cap)
    print('SITE plan, walls, edges to neighbour m²/m',round(poly.area,3),round(body.area,3),round(cap.distance(other),3))
    pond=Polygon(WETTE)
    land=Land(ROOT/'art/stadtmodell/gelaende.npz',plan)
    if b.upper:
        walk=LineString(POND_WALK).buffer(.47)
        assert walk.disjoint(body) and walk.disjoint(pond)
        way=LineString(WAGON)
        print('WETTE gate path margins house, pond, west lane to house', *[round(k,3) for k in [
            walk.distance(body),walk.distance(pond),way.distance(body)-1.825]])
        assert way.distance(body)>1.825
        assert pond.disjoint(cap) and abs(WETTE_H-.875)<EPS
    for name,(x,width,sill,head) in zip(('main','fire'),[b.main,b.service]):
        step=b.world(x,0.)
        print('DOOR',name, [round(k,6) for k in step], 'H',b.origin[2]+sill, 'w',width,
              'h',round(head-sill,3),'grade mm', round((b.origin[2]+sill-land.boden([step])[0])*1000,1))
        assert not strip(x-.35,x+.35,-1.45,0).intersects(other)
    water=LineString(WEST)
    bed=np.interp(b.intake[1],np.asarray(WEST)[::-1,1],profiles(land)[1][::-1])
    path=LineString([b.world(b.service[0],-.45),b.intake])
    dirty=LineString([b.world(x,y) for x,y,z in b.drain()])
    grades=[(p[2]-q[2])/math.dist(p[:2],q[:2]) for p,q in zip(b.drain(),b.drain()[1:])]
    assert path.disjoint(other) and dirty.distance(water)>.5 and dirty.distance(pond)>1 and min(grades)>.005
    print('WATER bed, carry, lift to service, min slope %, out to stream/pond',*[round(k,3) for k in
          [bed,path.length,b.origin[2]+b.service[2]-bed-.144,100*min(grades),dirty.distance(water),dirty.distance(pond)]])
    print('DRAIN', [round(v,5) for v in b.world(*b.drain()[-1][:2])])


def details(b,vertices):
    def extent(key):
        v=vertices[key]
        return v.min(0),v.max(0)
    print('FEED free at oven mouth',round((extent('Hearth')[0][1] if b.upper else b.width/2-extent('Hearth')[1][0])-b.wall,3))
    print('SMOKE sealed throat mm',round((extent('HoodTop')[1][2]-extent('HoodTop')[0][2])*1000,3))
    print('FLOOR longest raw beam',round(extent('Spine')[1][0 if b.upper else 1]-extent('Spine')[0][0 if b.upper else 1],3))
    print('CONTACT arch to stones mm',round(1000*(extent('StoneBed')[0][2]-extent('Rib0_4')[1][2]),3))
    r=extent('Flue_0')[1][2]
    print('FLUE above roof',round(r-(b.peak()-b.slope*(b.span/2-b.stove[1]-.37)),3))
    margin=(b.frames[6]-b.frames[4]-.18-.74)/2
    print('FLUE side to wood m',round(margin,3))
    print('TIES max gap m',round(2*(b.frames[1]-b.frames[0]),3))
    if b.upper:
        a,c=extent('Joist_23')
        tread=max(extent(f'Tread_{i:02}')[1][2] for i in range(20) if extent(f'Tread_{i:02}')[0][0]<c[0]-EPS)
        print('STAIR head clear, remaining to upper wall',round(a[2]-tread,3),round(b.width/2-b.wall-extent('Tread_19')[1][0],3))
        print('SILL above joists mm',round((extent('Rail_0_0')[0][2]-extent('Joist_0')[1][2])*1000,1))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    parser.add_argument('--source',action='store_true',help='Ранняя проверка проекта до запуска Blender')
    args=parser.parse_args()
    plan=read_plan()
    for b in BATHS:
        v=({p.key:np.array(p.vertices,dtype=float) for p in parts(b)} if args.source else
           {k:np.asarray(p) for k,p in json.loads((args.folder/(b.key+'.json')).read_text()).items()})
        print(b.key,len(v))
        survey(b,plan)
        print('INTERSECTIONS',collisions(v))
        support(v)
        details(b,v)


if __name__=='__main__':
    main()
