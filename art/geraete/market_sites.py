"""Рынок. Высоты берём из выпуска, проходы из плана и ведомости домов."""
from pathlib import Path
from math import sin, cos, radians
import json
import sys
import numpy as np
import shapely as sh
from handwerk_sites import ROOT, SITES, Model, axes
from plan import read_plan
from routes import GATES, roads, corridor
from access import sweep

# Товар и инвентарь у восьми мест. Колея остаётся на мостовой.
GROUPS = {
    'cloth': [('NetBale',-6.04,-17.83,96,.86), ('Chest',-6.39,-13.68,76,1),
              ('Sack',-5.8,-13.98,68,.93), ('Bench',-4.96,-15.58,83,1),
              ('Wood',-7.9,-15.27,94,.95), ('Trestle',-7.37,-17.91,87,.95),
              ('Sack',-5.2,-17.35,67,1), ('Pail',-5.83,-12.85,62,1)],
    'fish': [('HenCrate',14.38,-12.24,-80,1), ('Willow',13.39,-12.42,25,.89),
             ('Barrel',14.35,-16.56,-8,.9), ('Pail',13.49,-13.08,9,1.1),
             ('Bench',18.67,-12.97,-9,1), ('Trestle',13.24,-15.21,-92,.95),
             ('Sack',17.71,-14.24,-20,1), ('Spill',9.49,-5.65,-12,1)],
    'bread': [('Willow',19.12,-14.05,0,1), ('Sack',19.13,-17.14,72,1),
              ('Sack',19.2,-17.62,64,.87)],
    'meat': [('HandScale',23.24,-39.27,-89,1), ('Barrel',22.47,-36.41,12,.89)],
    'spicer': [('Chest',-6.55,11.22,93,1), ('Sack',-5.95,11.47,103,.91)],
    'pots': [('PotMat',-6.6,6.83,96,1), ('Willow',-6.58,5.48,3,.84)],
    'greens': [('Peas',-6.28,8.94,81,1), ('Willow',-6.41,10.22,32,.91), ('Bench',-7.59,8.8,86,.95),
               ('Sack',-5.8,6.07,42,.96), ('Barrel',-7.72,6.21,64,.85),
               ('Pail',-5.34,8.43,43,1), ('Wood',-7.6,12.17,89,.87)],
    'unload': [('BarrelCart',11.24,5.08,-90,1), ('Barrel',11.13,3.54,16,1),
               ('Barrel',10.34,3.68,9,.94), ('SawBench',13.67,4.68,-90,1),
               ('Manger',11.38,8.85,-84,1), ('Rail',10.79,8.84,-84,.66),
               ('Dung',10.02,9.12,-82,.71), ('Sack',12.46,4.54,16,.91)],
}
# Ширина, глубина и смещение габарита относительно начала модели.
NEW = {'Willow':(.56,.56,0,0),'Pail':(.33,.33,0,0),'Spill':(.33,.33,0,0),
       'HenCrate':(.81,.59,0,0),'PotMat':(1.86,1.15,0,0),'Peas':(1.11,.8,0,0),
       'HandScale':(1.36,.74,0,0),'SawBench':(1.92,1.31,0,.25)}


def bands():
    plan=read_plan()
    by={e['id']:e for layer in plan.values() for e in layer if e['id']}
    zones={}
    for key,points in list(roads(plan).items())+[(k,corridor(k,by)) for k in GATES]:
        # Весь кузов между соседними положениями через 10 см.
        if key in GATES:
            zones[key]=sh.union_all(sweep(points,True)[1])
            continue
        if sh.LineString(points).distance(sh.Point(0,0))>80:
            zones[key]=sh.LineString(points).buffer(4)
            continue
        p,body=sweep(points)
        zones[key]=sh.union_all(body[(abs(p[:-1,0])<40)&(abs(p[:-1,1])<55)])
    city=json.loads((ROOT/'art/haeuser/stadt.json').read_text())
    ways=city['passages']+list(city['drives'].values())
    ways+=[b['door'] for b in city['buildings'] if b.get('door')]
    ways+=[w['approach'] for w in city['wells'] if w.get('approach')]
    zones['doors']=sh.union_all([sh.LineString(w['path']).buffer(w['width']/2) for w in ways if len(w['path'])>1])
    zones['well']=sh.Point(12,-6).buffer(2)
    for r in plan['L72']:
        if r['id'] in ('stadtbach-west','stadtbach-east'):
            zones[r['id']]=sh.LineString(r['subs'][0][0]).buffer(.45)
    z=np.arange(-30,70,.1)
    main=np.interp(z,[-30,-14,0,13,39,69],[6,4,.3,-1,-.6,.45])+.15*np.sin(.43*z)
    side=-10.52+.28*np.sin(.22*z)+.045*z-1.14*np.exp(-((z+11)/10)**2)
    zones['tracks']=sh.union_all([sh.LineString(np.column_stack((x,z))).buffer(1.2) for x in (main,side)]+
                                 [sh.LineString([(22,-7.36),(8,-9.08)]).buffer(1.2)])
    return zones


def matrix(angle):
    return axes([sin(radians(angle)),cos(radians(angle))])


def arrange(assets,out):
    base=ROOT/'art/geraete'
    geo=assets/'city'
    rows={}
    profiles={}
    for path in [base/'placement.json',base/'handwerk.json',base.parent/'strassen/dinge/placement.json']:
        for row in json.loads(path.read_text())['items']:
            profiles[row['asset']]=row
    floors={}
    zones=bands()
    nearby={}
    errors=[]
    def test(name,center,rot,bounds):
        w,d,u,v=bounds
        poly=sh.Polygon([center+rot@[u+a*w/2,v+b*d/2] for a,b in [(1,1),(-1,1),(-1,-1),(1,-1)]])
        gap,key=min((p.distance(poly),k) for k,p in zones.items() if not p.is_empty)
        print(name,center,round(gap,3),key)
        if gap<.005:
            errors.append((name,center,key))
        for k,p in nearby.items():
            if poly.intersects(p):
                errors.append((name,center,k))
        nearby[name+str(center)]=poly
    for name,_,_,x,z,a,*box in SITES[:5]:
        test(name,np.array([x,z]),matrix(a),box)
    terrain={}
    for group,things in GROUPS.items():
        key='hadergasse' if group=='meat' else 'marktplatz'
        if key not in floors:
            model=Model(geo/(key+'.glb'))
            floors[key]=model.floor(next(n for n in model.nodes if n.startswith('COL_')),True)
        floor=floors[key]
        for name,x,z,a,scale in things:
            center=np.array([x,z])
            rot=matrix(a)
            if name in NEW:
                scene='Markt'
                source='art/geraete/Markt.blend'
                box=NEW[name]
            else:
                r=profiles[name]
                scene,source=r['scene'],r['source']
                if name in ('BarrelCart','NetBale'):
                    box=next(s[6:] for s in SITES if s[0]==name)
                else:
                    model=Model(geo/(r['id']+'.glb'))
                    lo,hi=model.bounds('SM_'+name+'_LOD0')
                    box=[(hi-lo)[0],(hi-lo)[2],(hi+lo)[0]/2,(hi+lo)[2]/2]
            test(name,center,rot,np.array(box)*scale)
            h=floor.height(center)
            if name=='BarrelCart':
                h=min(floor.height(center+rot@[u,v]) for u in (-.564,.564) for v in (-.728,.728))
            if name in NEW and name not in ("Willow","Pail"):
                # Только точки под сором и следами. В Blender интерполируется высота в метрах.
                sample={}
                for u in range(-39,40):
                    for v in range(-36,37):
                        try:
                            sample[f'{u},{v}']=round(floor.height(center+rot@[u/10,v/10])-h,5)
                        except ValueError:
                            pass
                terrain[name]=sample
            row=rows.setdefault(name,dict(id='markt_'+name.lower(),asset=name,kind='prop',scene=scene,
                                source=source,status='trial' if name=='Peas' else 'accepted',distance=54 if name=='BarrelCart' else 40,points=[]))
            row['points'].append(dict(at=[x,z,round(h,5)],angle=a,scale=scale))
    for name,p in nearby.items():
        dist=min(p.distance(other) for other in nearby.values() if other is not p)
        if dist>1.5 and not name.startswith('Spill'):
            errors.append((name,'isolated',dist))
    if errors:
        raise ValueError(errors)
    (out/'heights.json').write_text(json.dumps(terrain))
    (out/'market.json').write_text('{"items": [\n  '+',\n  '.join(json.dumps(r) for r in rows.values())+'\n]}\n')


if __name__=='__main__':
    arrange(*map(Path,sys.argv[1:]))
