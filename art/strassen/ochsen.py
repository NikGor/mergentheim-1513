"""Ochsengasse. Профиль по оси L65, опоры по id паспорта и по полу GLB."""
import json
import os
import numpy as np
import shapely as geo
import surface
from surface import Mesh, Model, HERE, ROOT, border
from stadtaufbau.geometry import Surface

WORK = surface.CACHE / 'ochsen'
CITY = json.loads((ROOT/'art/haeuser/stadt.json').read_text())
DRIVE = CITY['drives']['ochsengasse-13']
LANE = np.array(json.loads((ROOT/'art/stadtmodell/lanes.json').read_text())['streets']['12'])[::-1]
A, B = (-118, -96) if os.getenv('PILOT') else (-150, -35)
R = np.random.default_rng(15130719)


def puddles():
    for x in [*np.arange(A+2,B-1,4.76),-109,-106.5,-111.1]:
        if A+2<x<B-3:
            yield x,axis(x)-1.82+.07*np.sin(x*.65)


def axis(x):
    return np.interp(x, *LANE.T)


def doors(base, area):
    tags = {v.get('extras', {}).get('plot_id'): k for k,v in base.nodes.items()}
    for b in CITY['buildings']:
        x,z = b['door']['path'][0]
        if b['street_card']==12 and area.contains(geo.Point(x,z)) and abs(z-axis(x))<12:
            yield b['id'], x,z,base.pose(tags[b['id']])[0][2]
    for name,p in [('ochsengasse-13',[-110.482,59.889]), ('ochsengasse-13',DRIVE['side'][-1]),
                   ('berlichingen',[-43.99,64.202])]:
        if area.contains(geo.Point(p)):
            yield name,*p,base.pose('SM_'+name)[0][2]


def sample(layer, points):
    """Барицентрические высоты для пачки точек плана."""
    i,j = layer.tree.query(geo.points(points), predicate='intersects')
    t = layer.triangles[j]
    uv = t[:,1:,:]-t[:,:1,:]
    delta = points[i] - t[:,0][:,[0,2]]
    weights = np.linalg.solve(uv[:,:,[0,2]].transpose(0,2,1),delta[...,None])[...,0]
    result = np.full(len(points),np.nan)
    result[i] = t[:,0,1]+(weights*uv[:,:,1]).sum(1)
    assert np.isfinite(result).all()
    return result


def mesh(base,area,sills):
    ground = base.floor('SM_Boden_Stadt')
    edge = np.array(border(ground,geo.segmentize(area,.60)))
    # Разные интервалы у колеса, у стены и в глубине двора.
    cloud = []
    for x in np.arange(A+.28,B-.15,.56):
        drift = .16*np.sin(x*.43)+.12*np.cos(x*.17)
        for t in [-2.7,-2.16,-1.99,-1.89,-1.75,-1.64,-1.47,-1.28,-1.02,-.88,-.77,-.63,-.43,0,.47,.65,.79,.91,1.08,1.46,1.99,2.52]:
            offset = drift if abs(t)<1.24 else .07*np.sin(x*.65)
            cloud.append([x,axis(x)+t+offset+R.uniform(-.015,.015)])
    for x in np.arange(A+.22,B-.1,.21):
        cloud.extend([[x,axis(x)-1.82+.07*np.sin(x*.65)+v] for v in [-.11,.11]])
    for step,lo,hi in [(.69,2.83,6.8),(1.6,7,32)]:
        for x in np.arange(A+.33,B,step):
            for d in np.arange(lo,hi,step):
                for sign in (-1,1):
                    cloud.append([x+R.uniform(-.21,.21),axis(x)+sign*d+R.uniform(-.18,.18)])
    a,b = np.array(DRIVE['path'])
    line = (b-a)/np.linalg.norm(b-a)
    across = np.array([-line[1],line[0]])
    for p in np.linspace(a-line,b+line,54):
        cloud.extend([p+across*t for t in [-1.12,-.78,-.59,0,.63,.79,1.1]])
    for u,v in puddles():
        for i in range(3):
            angle = np.arange(13)*2*np.pi/13
            r = R.uniform(.8,1.22,13)*(.42+i*.37)
            cloud.extend(np.c_[u+.59*r*np.cos(angle),v+r*(.11*np.cos(angle)+.28*np.sin(angle))])
        cloud.append([u,v])
    # Кромка нижней ступени и обе метки из O13_Detail.
    for u in np.linspace(.80,2.44,7):
        for v in [.07,.36,.62,.9,1.25]:
            cloud.append([-110.482-.988206*u+.153131*v,59.889-.153131*u-.988206*v])
    for _,x,z,h in sills:
        cloud.extend([[x+dx,z+dz] for dx in [-.48,0,.48] for dz in [-.36,0,.36]])
    points = np.array(cloud)[geo.contains_xy(area.buffer(-.095),*np.array(cloud).T)]
    # Исключить почти совпадающие вершины у точек дверей.
    i,j = geo.STRtree(geo.points(points)).query(geo.points(points),predicate='dwithin',distance=.028)
    points = np.delete(points,np.unique(i[i<j]),axis=0)
    x,z = points.T
    d = z-axis(x)
    wheel = abs(abs(d-.16*np.sin(x*.43)-.12*np.cos(x*.17))-.79)
    trough = abs(d+1.82-.07*np.sin(x*.65))
    rut = np.exp(-(wheel/.119)**2)*np.clip(.52+.39*np.sin(x*.91+d)+.26*np.cos(2.4*x-d),.05,1)
    lateral = (points-a)@across
    length = (points-a)@line
    rut += .78*np.exp(-((abs(lateral)-.79)/.16)**2)*np.clip(np.minimum(length+1,23-length),0,1)
    mud = np.exp(-(trough/.198)**2)
    raw = sample(ground,points)
    # Отвод к востоку. Глубина убывает перед стыком с нетронутой землёй.
    cx = np.arange(A,B+1)
    bed = sample(ground,np.c_[cx,axis(cx)-1.82])
    baseline = bed-np.minimum(.082,(B-cx)*.00255)
    for k in range(len(cx)-2,-1,-1):
        baseline[k] = max(baseline[k],baseline[k+1]+.00095)
    # У Berlichingen пол ниже исходной земли. Плавно опускаем лоток
    # до прохода у порога, оставляя последние метры для выхода к рынку.
    if B == -35:
        east = bed[-1]+(B-cx)*.00023
        baseline = np.minimum(baseline,east+np.maximum(0,-45-cx)*.005)
    low = np.interp(x,cx,baseline)
    rise = np.minimum(.081,.022+.012*trough)-.022*mud-.016*rut
    rise += (.005*np.sin(x*2+z)+R.uniform(-.004,.004,len(x)))*(1-mud)
    mix = np.clip((abs(d)-2.15)/2.65,0,1)
    noise = .45*np.sin(x*1.35+z*.44)+.26*np.cos(2.6*z-x)+.29*np.sin(.62*x-.9*z)
    h = (low+rise)*(1-mix)+(raw-.008+.007*noise)*mix
    h -= .012*rut*mix
    gutter = trough<.144
    h = np.where(gutter,low,h)
    h = raw+(h-raw)*np.minimum(1,np.minimum(x-A,B-x)/3)
    for key,u,v,floor in sills:
        r = np.hypot(x-u,z-v)
        if key=='berlichingen':
            h += (floor-.001-.0008*r-h)*np.clip((1.38-r)/.62,0,1)
        else:
            h += (floor-.004-.042*r-h)*np.clip((1.33-r)/.81,0,1)
    # Вход смещён от центра фасада. Пологая площадка перед первой ступенью.
    floor13 = next(f for key,_,_,f in sills if key=='ochsengasse-13')
    u = -(x+110.482)*.988206-(z-59.889)*.153131
    v = (x+110.482)*.153131-(z-59.889)*.988206
    apron = np.clip((1.36-abs(u-1.615))/.65,0,1)*np.clip((1.57-abs(v))/.82,0,1)
    h += (floor13-.005-.015*v-h)*apron
    h[gutter] = low[gutter]
    for u,v in puddles():
        r = np.hypot((x-u)/.72,(z-v-.17*(x-u))/.36)
        h += np.clip(1.5-1.6*r,0,1)*(low-.004+.002*r+R.uniform(-.001,.001,len(x))-h)
        mud += np.maximum(0,1.25-r)
    wet = np.clip(.12+.36*noise+.67*mud+.42*rut+R.uniform(-.11,.11,len(x)),0,1)
    wear = np.c_[np.clip(.24+.34*noise+.23*rut+.35*mud,0,1),np.zeros(len(x)),wet,.31+.45*wet]
    pos = np.vstack([np.c_[points,h],edge])
    wear = np.vstack([wear,np.tile([.12,0,.02,.1],(len(edge),1))])
    lookup = {tuple(p):i for i,p in enumerate(pos[:,:2])}
    faces = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(pos[:,:2])))
    faces = faces[geo.area(faces)>1e-8]
    indices = np.array([lookup[tuple(p)] for p in geo.get_coordinates(faces)]).reshape(-1,4)[:,:3]
    m = Mesh()
    for ids in indices:
        m.add('COL',pos[ids],'Earth')
    layer = Surface(pos[indices][:,:,[0,2,1]])
    assert abs(sum(geo.area(layer.polygons))-area.area)<.001
    print("base",len(indices))
    return m,layer


if __name__=='__main__':
    surface.CACHE = WORK
    base = surface.base_model()
    area = geo.Polygon([(x,round(.09*x+41 if side<0 else .08*x+94,3)) for x,side in [(A,-1),(B,-1),(B,1),(A,1)]])
    sills = list(doors(base,area))
    m,layer = mesh(base,area,sills)
    from finish import visible, decorate
    skin,walls,marks,stamp = visible(m,layer,area,sills,axis,CITY,sample)
    decorate(m,skin,area,walls,marks,stamp,axis,CITY)
    detail = Mesh()
    for key in ['Sign','Limestone','Straw','Oak_Fresh']:
        detail.data[key] = m.data.pop(key)
        detail.counts[key] = m.counts.pop(key)
    origin = [(A+B)/2,axis((A+B)/2),min(t[:,2].min() for rows in detail.data.values() for t,_ in rows)]
    for rows in detail.data.values():
        for tri,_ in rows:
            tri[:,:3] -= origin
    assert sum(m.counts.values())-m.counts['COL']+sum(detail.counts.values())<=60000
    detail.save('Spuren')
    m.save('ochsen')
    row = dict(id='ochsengasse',asset='Ochsengasse',blend='art/strassen/Ochsengasse.blend',
               kind='street',status='trial',scene='Ochsengasse',cut=list(area.exterior.coords),
               sills=[[x,z,h] for _,x,z,h in sills],probes=[[x,axis(x)] for x in range(A+1,B,5)])
    (HERE/'ochsen.json').write_text(json.dumps([row,dict(id='ochsengasse_spuren',asset='Spuren',scene='Spuren',
        blend=row['blend'],kind='prop',status='trial',collision=False,points=[origin],distance=240)],indent=2)+'\n')
    print(len(sills),'doors',area.area,'m²')
