"""Измерить имеющиеся детали и место в расчётной системе до вращения на карте."""
from pathlib import Path
import math
import sys
import json
import numpy as np
from frame import House, HERE, SIGNS

sys.path.insert(0,str(HERE.parent/'strassen'))
from layout import LAND


def survey(h):
    x=np.asarray(h.data['outline'],dtype=float)
    u=x[1]-x[0]
    u=u/np.linalg.norm(u)
    rot=np.array([u,[u[1],-u[0]]])
    origin=x[:2].mean(0)
    return origin,rot


def delta(h,a,b):
    low,high=h.members[a].bounds()
    c,d=h.members[b].bounds()
    return np.minimum(high,d)-np.maximum(low,c)


def opening(h,a,b,axis=0):
    return h.members[b].bounds()[0][axis]-h.members[a].bounds()[1][axis]


def report(h):
    parts=h.members
    origin,rot=survey(h)
    floor=LAND.boden([origin])[0]
    print(h.key,'floor at facade',np.round(origin,3),round(float(floor),4),'members',len(parts))
    def note(key,*nums):
        print(f'{key:21}',*(f'{x*1000:.2f}' for x in nums),'mm')
    if h.gate:
        lo,hi=h.gate
        note('passage and gap',hi-lo,(hi-lo-2.06)/2)
        path=(np.asarray(h.data['drive']['path'])-origin)@rot.T
        trace=[np.interp(y,path[:,1],path[:,0]) for y in np.linspace(0,h.d,124)]
        note('front rear along path',trace[0],trace[-1],min(min(t-lo,hi-t) for t in trace)-1.03)
        ds=[(l,y) for l in (lo,hi) for y in (0,h.d)]
        note('grade',*list(LAND.boden(np.asarray(ds)@rot+origin)-floor))
    for k in ('Foot0','Foot1'):
        a,b=parts[k].bounds()
        z=LAND.boden([origin+(a[:2]+b[:2])*.5@rot])[0]
        note(k+' ground',a[2]+floor-z,b[2]+floor-z)
    # Обе плоскости прямоугольной балки навеса, интерполяция по нижнему ребру.
    ys,zs=zip(*sorted((y,z) for x,y,z in parts['CanRafter0'].mesh[0][:4]))
    for k in ('CanPlate','CanBack'):
        l,r=parts[k].bounds()
        samples=np.array([l[1],(l[1]+r[1])/2,r[1]])
        height=np.interp(samples,ys[1::2] if zs[0]>zs[1] else ys[::2],
                         zs[1::2] if zs[0]>zs[1] else zs[::2])
        top=np.interp(samples,[l[1],r[1]],[parts[k].mesh[0][q][2] for q in (3,2)])
        note(k+' gap',*(height-top))
    note('foot brace ends',-min(v[2]-h.top for v in parts['GableBrace0_-1'].mesh[0]),
         delta(h,'GableBrace0_-1','GablePost0')[0])
    idx=0 if h.smith else 3
    if 'Collar%02d'%idx in parts:
        note('collar and center',*delta(h,'GablePost0','Collar%02d'%idx))
    note('apex gap',h.ridge-.078*math.tan(h.pitch)-parts['GablePost0'].bounds()[1][2])
    if h.smith:
        note('front plinth',*delta(h,'StoneFront00','ForgeBed'))
        note('base setback',opening(h,'StoneFront00','Side2',1))
        note('coping corners',*delta(h,'Coping0','Coping2'))
        note('stack clearances',opening(h,'Joist00','Chimney0',1),
             opening(h,'Chimney0','Joist01',1),opening(h,'FlueBridge0','Chimney0'))
        note('furnace base',*delta(h,'ForgeBed','StoneL'))
        note('arch to wood',2.89-parts['Gate0Arch06'].bounds()[1][2])
        note('flue width, depth',opening(h,'Chimney0','Chimney1'),opening(h,'Chimney2','Chimney3',1))
        note('brace and support',parts['CanBrace0'].bounds()[1][2]-2.12)
        note('anvil clearance',opening(h,'Anvil','FireJamb0',1))
        note('board widths',(2.02-1.40),2.96-2.02)
    # Прямоугольник лестницы открыт только если полные балки не пересекают его.
    first,last=h.stair_y
    cross=[key for key,v in parts.items() if key.startswith('Joist')
           and first<v.bounds()[0][1] and last>v.bounds()[1][1] and v.bounds()[0][0]<h.stair_x[1] and v.bounds()[1][0]>h.stair_x[0]]
    print('stair conflict',cross)
    note('stair opening',last-first,h.stair_x[1]-h.stair_x[0])
    items=json.loads((HERE.parent/'geraete/placement.json').read_text())['items']
    for b in items:
        for point in b['points']:
            if point.get('place')!='place.'+h.trade:continue
            u,v=(np.asarray(point['at'][:2])-origin)@rot.T
            radius=point.get('scale',1.)*{'Bench':.84,'SpareWheel':.62,'FireBarrel':.324}.get(b['asset'],0.)
            if radius and h.gate:
                note('prop '+b['asset'],u,v,max(u-radius-h.gate[1],h.gate[0]-u-radius))


if __name__=='__main__':
    for name in sys.argv[1:] or SIGNS:report(House(name))
