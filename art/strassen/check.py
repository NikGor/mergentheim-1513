"""Проверка плана, мест входа и проходов. Читаем данные check_blend.py.
Нужны numpy и shapely 2.1 из окружения подготовки земли.
"""
import sys
import json
from math import cos, dist
sys.dont_write_bytecode=True
import numpy as np
from shapely import (Polygon, Point, LineString, box, union_all, orient_polygons)
from shapely.ops import nearest_points
from layout import (HERE, OUTLINES, PLAN, HOUSES, BATHS, MOUTH, START, END, STATIONS,
                    STEP, ROWS, ZW, ZE, BANK, CROSS, CROSSINGS, LAND, doors,
                    road, market, RESERVES)
from surface import faces, perimeter, base_model, ROOT
from water import (ROUTES, HALF, profiles, STEG_NEAR, STEG_FAR, DRAINS,
                   WEST, EAST, APSE, OUTLET, drain_profiles, outlets)
from clearance import wagon, corner, straight, RADIUS, pond_lane
from runoff import CACHE, load

WALKER=.31
MARKER=.65


def paths():
    lane=Polygon([(x,road(x)[0][0]) for x in STATIONS]+[(x,road(x)[-1][0]) for x in reversed(STATIONS)])
    square=Polygon([(market(z)[0][0],z) for z in ROWS]+[(market(z)[-1][0],z) for z in reversed(ROWS)])
    free=lane.union(square)
    obstacles=[]
    for x,spans in CROSSINGS.items():
        opening=box(x-HALF,51,x+HALF,80)
        for a,b in spans:
            opening=opening.difference(box(x-BANK,a,x+BANK,b))
        obstacles.append(opening)
    return free,free.difference(union_all(obstacles)).difference(Point(CROSS).buffer(MARKER))


def placement():
    data=json.loads((HERE/'placement.json').read_text())
    area=Polygon(data['cut'])
    assert area.is_valid and area.equals(perimeter())
    assert data['scene']=='04_Game' and data['kind']=='street'
    h=list(faces(base_model()))
    assert data['sills']==[[*p['center'],p['floor']] for p in h]
    print('cut',area.area,'m², perimeter',area.length,'m')
    probes=np.loadtxt(CACHE/'edge.csv',delimiter=',')
    assert abs(probes[:,3].sum()-area.length)<.001 and np.abs(probes[:,2]).max()<.01


def side_channels(obs):
    clean=union_all([LineString(r).buffer(BANK,join_style='mitre') for r in ROUTES])
    runs=[]
    for path,beds in zip(DRAINS,drain_profiles(LAND)):
        line=LineString(path)
        receiver=Point(path[-1]).buffer(.28)
        strip=line.buffer(.18,join_style='mitre').union(receiver)
        assert not any(strip.intersects(x) for x in [*runs,clean,*obs.values()])
        runs.append(strip)
        fall=[1000*(h-g)/dist(p,q) for p,q,h,g in zip(path,path[1:],beds,beds[1:])]
        assert min(fall)>2.99
        print('drain',path[0],path[-1],'end',round(beds[-1],5),'run',round(line.length,4),
              'min ‰',round(min(fall),4),'separation',round(strip.distance(clean),4))
    apse=LineString(APSE)
    for q in (Point(.7,138.3),Point(.2,138),apse):
        d=q.distance(clean)
        print('passage',q.bounds,round(d,5),'after walker',round(d-2*WALKER,5))
        assert d>1.0



def service_access(obs):
    """Искать места, где грязную канавку или приёмник нужно перекрыть."""
    for pts in DRAINS:
        rim=Point(pts[-1]).buffer(.28)
        gap,key=min((rim.distance(obj),name) for name,obj in obs.items())
        print('cleanout',pts[-1],'gap',round(gap,4),key,
              'flush lid' if gap<2*WALKER+.30 else 'serviceable')
        assert gap>0
    for branch,z,span,key in RESERVES:
        line=np.asarray(branch,float)
        i=np.searchsorted(-line[:,1],-z)
        t=line[i]-line[i-1]
        t/=np.linalg.norm(t)
        n=np.array([-t[1],t[0]])
        c=np.array([np.interp(z,line[::-1,1],line[::-1,0]),z])
        plank=Polygon([c+t*d*span/2+n*s*BANK for d,s in [(-1,-1),(-1,1),(1,1),(1,-1)]])
        gap=min(plank.distance(obj) for obj in obs.values())
        waste=min(plank.distance(LineString(r))-.18 for r in DRAINS)
        print('crossing',key,'gap',round(gap,3),'to waste',round(waste,3))
        assert gap>WALKER and waste>WALKER
    lane=LineString(OUTLINES['kronenhof-einfahrt'])
    fresh=lane.intersection(LineString(EAST))
    dirty=lane.intersection(LineString(DRAINS[-1]))
    assert fresh.geom_type==dirty.geom_type=='Point'
    # Единая полоса для колёс возможна при двух независимых каналах.
    # Измеряем по пути от края щеки до начала грязного лотка.
    banks=lane.intersection(LineString(EAST).buffer(BANK,join_style='mitre'))
    gutter=lane.intersection(LineString(DRAINS[-1]).buffer(.18,join_style='mitre'))
    clearance=banks.distance(gutter)
    print('Kronenhof clean, dirty',fresh,dirty,'earth between',round(clearance,4))
    assert clearance>.65


def gates():
    """Проверка всей площади под углом съезда по реальным косым торцам."""
    from art.bruecken.layout import map_to_site, SITES, ramp
    a,b,_,_=ramp('H',False)
    low=SITES['H'][3]-.62
    # Две оценки. А — проекция на ось ветви, как у сборщика моста.
    # Б — косые станции деталей, у конца сегмента они расходятся с нормалью.
    pipe=LineString([map_to_site('H',p) for p in OUTLET[-3:]])
    center=LineString(pipe.coords[:2])
    for name,x0,x1 in [('RampS',-2.15,2.15),('WingS0',-2.32,-2.15)]:
        region=box(x0,a,x1,b)
        footprint=region.intersection(pipe.buffer(BANK,join_style='mitre'))
        first=min(center.project(Point(v)) for v in footprint.exterior.coords)
        height=np.interp(first,[0,center.length],profiles(LAND)[3][-3:-1])
        print(name,'projected overhead mm',round((low-height-.36)*1000,3))
        assert low-height-.36>.10
    for name,p,q,h,g,n,m in outlets(LAND):
        if name!='HaderGate':
            continue
        def strip(t):
            return [(1-t)*(p+d*n)+t*(q+d*m) for d in (-BANK,BANK)]
        for node,width in [('RampS',2.15),('WingS0',2.32)]:
            region=box(-width,a,2.15 if node=='RampS' else -2.15,b)
            def band(t):
                return Polygon([map_to_site('H',v) for v in strip(0)+strip(t)[::-1]])
            if not region.intersects(band(1.)):
                continue
            # Первый контакт при убывающем дне — наименьший вертикальный запас.
            lo,hi=0.,1.
            for _ in range(40):
                mid=(lo+hi)/2
                if region.intersects(band(mid)):
                    hi=mid
                else:
                    lo=mid
            top=h+(g-h)*lo+.36
            print(node,'crossing m²',round(band(1.).intersection(region).area,6),
                  'minimum overhead mm',round((low-top)*1000,3))
            assert low>=top


def thresholds():
    # Новые грани башни и каморка не совпадают с прежним квадрантом L60.
    path=ROOT/'art/stadtbefestigung/construction/towers.json'
    if path.exists():
        spec=json.loads(path.read_text())
        gates=spec['gates']
        for gate in gates:
            assert Polygon(gate['outline']).hausdorff_distance(Polygon(OUTLINES[gate['id']]))<.05
        g=next(t for t in gates if t['id']=='hadertor')
        p,q=map(np.asarray,(g['city'],g['field']))
        run=q-p
        assert abs(np.linalg.norm(run)-7.)<.001
        n=np.array([-run[1],run[0]])/np.linalg.norm(run)
        arm=LineString([q+n*4,q-n*4])
        axis=LineString(OUTLET[-3:])
        strip=axis.buffer(BANK,join_style='mitre')
        section=arm.intersection(strip)
        offset=strip.distance(Polygon(g['keeper']['outline']))
        assert .96<section.length<1.10 and offset>2.8
        print('Hadertor field opening',section,'distance to keeper',round(offset,4))
    source=LineString(WEST)
    for k,(tangent,entries) in BATHS.items():
        normal=np.array([-tangent[1],tangent[0]])
        assert abs(np.linalg.norm(normal)-1)<1e-5
        for x,z,h,width in entries:
            nose=np.array([x,z])+.20*normal
            sill=LineString([nose-.5*width*np.array(tangent),nose+.5*width*np.array(tangent)])
            assert sill.distance(source)>BANK+2*WALKER
            print(k,'sill',x,z,'width',width,'apron',round(h-STEP,4),
                  'bank beyond bevel',round(sill.distance(source)-BANK,4))
    # Главный вход верхней бани и западная щека, на том же Z.
    x,z,h,width=BATHS['obere-badstube'][1][0]
    _,station,span,_=next(q for q in RESERVES if q[3]=='Badsteg')
    invert=np.interp(station,[b for a,b in WEST][::-1],profiles(LAND)[1][::-1])
    assert abs(z-station)+WALKER<span/2
    print('Badsteg bank h',round(invert+.36,6),'rise to apron mm',round((h-STEP-invert-.36)*1000,2))


def geometry():
    area=Polygon(OUTLINES['stadtflaeche'])
    blocks={k:Polygon(v) for k,v in OUTLINES.items() if k.startswith('block-')}
    print('streets m2',area.difference(union_all(list(blocks.values()))).area)
    others={q['id']:Polygon(q['subs'][0][0]) for q in PLAN['L70'] if q['id'] and len(q['subs'][0][0])>3}
    others.update({str(k):Polygon(v) for k,v in HOUSES.items()})
    obs=blocks|others|{'kirchhof':Polygon(OUTLINES['kirchhof'])}
    for path,beds in zip(ROUTES,profiles(LAND)):
        line=LineString(path)
        band=line.buffer(BANK,join_style='mitre')
        clearance=min((band.distance(o),key) for key,o in obs.items())
        rises=[(a-b)/dist(p,q)*1000 for p,q,a,b in zip(path,path[1:],beds,beds[1:])]
        print('branch',round(line.length,3),'nearest',clearance,'fall range ‰',round(min(rises),3),round(max(rises),3))
        assert all(not band.intersects(o) for o in obs.values())
        if clearance[0]<.90:
            print('narrow edge',[(round(a.x,3),round(a.y,3)) for a in nearest_points(band,obs[clearance[1]])])
    side_channels(obs)
    service_access(obs)
    gates()
    thresholds()
    for k,i in [(0,2),(-1,-3)]:
        q=ROUTES[k][i]
        print('gate',q,'grade',LAND.boden([q])[0],'bed',profiles(LAND)[k][i])
    free,walk=paths()
    inter=free.intersection(blocks['block-13'])
    print('overlap block-13 m2',round(inter.area,7))
    for branch,z,span,name in RESERVES:
        x=np.interp(z,*zip(*[(b,a) for a,b in reversed(branch)]))
        print(name,round(x,3),z,span)
    print('cut width at x',[(x,round(road(x)[-1][0]-road(x)[0][0],4)) for x in [START,END,MOUTH]])
    print('cut area without doors',free.area,'sampled walkable',walk.area)
    reserved=Point(CROSS).buffer(MARKER)
    print('reserve nearest central rill',-1.85-.18-reserved.bounds[2])
    for axis in (ZW,ZE):
        print('channel',axis,'board area',sum(b-a for a,b in CROSSINGS[axis])*2*BANK)


def door_audit():
    entries=json.loads((CACHE/'houses.json').read_text())
    boxes={q['name']:q for q in entries}
    area=perimeter()
    base=base_model()
    for f in faces(base):
        i=f['id']
        b=boxes[f'SM_Haus_{i:03}' if i else 'SM_berlichingen']
        assert abs(b['base']-f['floor'])<.0001, 'обновите GLB серого города'
        assert area.covers(LineString(f['face']))
    assert STEP<=.09
    print('door apron',len(list(faces(base))),'sills, rise',STEP,'m')


def walk_audit():
    _,clear=paths()
    boxes=json.loads((CACHE/'houses.json').read_text())
    actual=union_all([Polygon(b['outline']) for b in boxes])
    inner=box(-94.5,50.,-22.,81.)
    foot=[]
    for side in (-1,1):
        border=0 if side==-1 else -1
        strip=LineString([(x,road(x)[border][0]-side*.45) for x in STATIONS])
        disk=strip.buffer(WALKER,cap_style='flat')
        foot.append(disk)
        loss=disk.intersection(inner).difference(clear)
        print('disk to actual boxes m',round(disk.distance(actual),5),'area inside boxes',disk.intersection(actual).area)
        print('narrowest at',[(round(p.x,3),round(p.y,3)) for p in nearest_points(strip,clear.boundary.intersection(inner))])
        print('corridor by L40 margin',strip.distance(clear.boundary.intersection(inner))-WALKER)
        print('pedestrian',side,'loss m²',round(loss.area,5),loss.bounds)
    for axis,spans in CROSSINGS.items():
        for lo,hi in spans:
            z=(lo+hi)*.5
            path=LineString([(axis-1.3,z),(axis+1.3,z)])
            print('cross',axis,z,'disk reserve',round(path.distance(clear.boundary)-WALKER,3))
    print('wagon',wagon.WIDTH,wagon.TRACK,wagon.BASE,'turn radius',RADIUS,
          'wheel to rut centers',wagon.HUB-.79)
    hull,wheels=straight()
    mouth=LineString([(MOUTH,68.1),(MOUTH,72.4)])
    print('straight swept overhang',hull.difference(clear).area,'wheels outside',
          [round(line.difference(clear).length,4) for line in wheels])
    print('cart at mouth',hull.intersection(mouth).bounds)
    print('cart to pedestrians',*[round(hull.distance(d),4) for d in foot])
    print('straight cart, inside margins',hull.distance(clear.boundary.intersection(box(-94,51,9,80))),
          'to houses',hull.distance(actual))
    for side in (-1,1):
        for start in [-20.,-19.5,-19.,-18.5,-18.,-17.,-16.]:
            hull,wheels=corner(start,side)
            if start==-17. and side==-1:
                assert not hull.difference(clear).area and hull.distance(clear.boundary)>.7
            print('turn',side,start,'loss m²',round(hull.difference(clear).area,4),
                  'margin',round(hull.distance(clear.boundary),4),
                  'wheel loss',*[round(line.difference(clear).length,4) for line in wheels])


def along():
    zz=road(MOUTH)[6][0]
    apron=market(zz)
    lip=apron[1][1]-apron[0][1]
    assert lip<0
    print('lip mm, rise %',lip*1000,lip/(apron[1][0]-MOUTH)*100)
    for k in (3,6,9):
        lows=[road(x)[k] for x in STATIONS]
        grade=[(h-g)/dist((x,z),(x1,z1))*1000 for (x,(z,h)),(x1,(z1,g)) in zip(
            zip(STATIONS,lows),zip(STATIONS[1:],lows[1:]))]
        print('longitudinal',k,min(grade),max(grade),'‰','mouth',lows[-1])
    r=road(-65)
    print('rut to crest mm',(r[4][1]-r[3][1])*1000,'transverse slope %',(r[4][1]-r[3][1])/.14*100)
    # Сравнение на шагах игрока при хождении, колея и обе полосы краёв.
    xs,zs,h,g,role,ids=load(25)
    for name in ('axis','north','south','track','south_track'):
        for speed in [1.65,5.2]:
            positions=[]
            for x in np.arange(-94.7,10.,speed/60):
                if x<MOUTH:
                    profile=road(x)
                    z=dict(axis=profile[6][0],north=profile[0][0]+.45,south=profile[-1][0]-.45,
                           track=profile[3][0],south_track=profile[9][0])[name]
                else:
                    z=dict(axis=70.25,north=68.55,south=71.95,track=69.52,south_track=70.98)[name]
                positions.append((x,z))
            points=np.array(positions)
            a,b=np.rint((points-[xs[0],zs[0]])/.025).astype(int).T
            values=h[b,a]
            jump=np.abs(np.diff(values))
            k=np.nanargmax(jump)
            print(name,speed,'max mm',round(float(jump[k])*1000,3),'at',points[k].round(3),'empty',np.isnan(values).sum())


if __name__=='__main__':
    placement()
    geometry()
    door_audit()
    walk_audit()
    along()
    pond_lane()
