"""Посадка в городе и водоводы. Читаем GLB и извлечённые тела, без правки рельефа."""
import sys
import json
from pathlib import Path
import numpy as np
from shapely import LineString,Polygon,MultiPoint,Point
from layout import (ROOT,SITES,BRIDGES,GATE,EXIT_Z,GATE_Z,GATE_FALL,OUTLET,DITCH_IN,site_to_map,
                    map_to_site,ramp)
from delivery import SCENES,rows
from contacts import scenes,EPS,intersections
from timber import girders
sys.path[:0]=[str(ROOT/'tools/stadtaufbau'),str(ROOT/'art/stadtmodell')]
from geometry import Model,Surface


def water(data):
    h=data['02']
    axis=[map_to_site('H',p) for p in (*OUTLET,DITCH_IN)]
    inside=LineString(axis[:3]).buffer(.48,cap_style='flat',join_style='mitre')
    chute=LineString(axis[2:]).buffer(.60,cap_style='flat')
    water=LineString([axis[-1],map_to_site('H',(30,DITCH_IN[1]))]).buffer(.4)
    gap={}
    for n,obj in h.items():
        plan=MultiPoint(obj.p[:,:2]).convex_hull
        if plan.intersects(inside):
            assert n in ('RampS','WingS0'),n
            patch=plan.intersection(inside)
            station=LineString(axis[:2])
            length=min(station.project(Point(q)) for q in patch.exterior.coords)
            z=np.interp(length,[0,station.length],[p[2] for p in OUTLET[:2]])
            gap[n]=obj.low[2]+SITES['H'][3]-z-.36
        if obj.low[2]<-.80-EPS:
            for label,strip in [('жёлоб',chute),('струя',water)]:
                gap[label]=min(gap.get(label,100),plan.distance(strip))
    print('Hadertor, запас до крышки по вертикали и до полос водотоков в плане',
          {n:round(x,4) for n,x in gap.items()})
    assert min(gap.values())>0 and 'WingS0' in gap
    # Жёлоб тянется за внешний съезд. Входящая крышка со стороны города у улиц.
    o=data['09']
    channel=LineString([map_to_site('O',p) for p in [(-10.6,197),(-12,218)]])
    over,side=100,100
    for n,obj in o.items():
        if obj.low[1]<-EPS and obj.high[1]<=EPS:
            continue
        plan=MultiPoint(obj.p[:,:2]).convex_hull
        free=plan.distance(channel)-.55
        if free<0:
            z=2.349+.0015485*obj.high[1]+.25
            over=min(over,obj.low[2]+SITES['O'][3]-z)
        else:
            side=min(side,free)
    print('Oberes Tor, над бортом, от козел до постели',round(over,5),round(side,5))
    assert over>.07 and side>.04


def repairs(key,deck):
    spec=BRIDGES[key]
    hits=intersections(deck)
    assert not hits,hits
    boards=sorted((p for p in deck.values() if p.name.startswith('Board')),key=lambda p:p.low[1])
    assert len(boards)==spec.count
    gaps=[b.low[1]-a.high[1] for a,b in zip(boards,boards[1:])]
    assert all(abs(q-.008)<EPS for q in gaps)
    rails=[p for p in deck.values() if p.name.startswith(('Rail','Hand','Lap','Knee'))]
    clear=min(abs(p.p[:,0]).min()-spec.half for p in rails)
    assert clear>.01999
    for p in boards:
        assert abs(np.ptp(p.p[:,0])-spec.half*2)<EPS
        # Вертикальная протяжка всей доски после извлечения гвоздей.
        for q in rails:
            assert (np.minimum(p.high,q.high)-np.maximum(p.low,q.low))[:2].min()<EPS
    for i,y in enumerate(spec.bents[1:-1],1):
        for side in 'WE':
            post=deck[f'RailPost{side}{2*i}']
            for j in range(2):
                lap=deck[f'Lap{side}{i}_{j}']
                assert abs(post.low[1]-lap.low[1])<EPS and abs(post.high[1]-lap.high[1])<EPS
        for j,x in enumerate(girders(key)):
            cap=deck[f'B{i}_Cap'+(str(int(x>0)) if key=='O' else '')]
            for t in (i-1,i):
                girder=deck[f'Girder{j}_{t}']
                bearing=min(cap.high[1],girder.high[1])-max(cap.low[1],girder.low[1])
                assert abs(bearing-.2)<EPS
    for n,p in deck.items():
        if n.startswith('Brace'):
            for y in (p.low[1],p.high[1]):
                end=p.p[abs(p.p[:,1]-y)<EPS]
                seats=[q for m,q in deck.items() if '_Post' in m and
                       min(abs(y-q.low[1]),abs(y-q.high[1]))<EPS and
                       q.low[0]<=p.low[0] and q.high[0]>=p.high[0]]
                assert len(seats)==1 and abs(np.ptp(end[:,0])-.14)<EPS and abs(np.ptp(end[:,2])-.24)<EPS
    print(spec.asset,len(boards),'снимаются, по краям',round(clear,3),'м, швы 8 мм, опирание 200 мм')


def lid_edges(ground,col,visible,dest):
    """Oberes Tor. Согласованный настил улиц закрывает средние 1,20 м подъезда."""
    origin=SITES['O'][3]
    stations=np.linspace(-1.55,0,101)
    points=[(x,y,origin+.20*y/1.55) for y in stations for x in (-.60,.60)]
    delta=[s.height([x,-y],eps=.00002)+origin-z
           for x,y,z in points for s in (col,visible)]
    assert max(map(abs,delta))<.020
    before=[ground.height(site_to_map('O',x,y))-z for x,y,z in points]
    print('O, ступень к крышке улиц, мм',round(1000*max(map(abs,delta)),3),
          'выступ земли до выреза, мм',round(1000*max(before),3))
    site=dest/'sites.json'
    if not site.is_file() or 'cover' not in json.loads(site.read_text())['items']['O']:
        return
    street=Model(dest/'upperdeck.glb')
    samples=np.unique(np.r_[np.linspace(-1.55,-.001,156),np.linspace(-1.55,0,9)[:-1]])
    for key,side in (('COL_upperdeck',col),('SM_upperdeck_LOD0',visible)):
        cover=street.floor(key,walkable_only=True)
        def surface(x,y):
            return cover.height(site_to_map('O',x,y),.00001)
        # На общей линии верх земли скрывает фаску доски. Точки в 0,3 мм от
        # кромки берут разные поверхности даже после округления плана до float32.
        gap=[surface(s*(.6-d),y)-origin-side.height([s*(.6+d),-y],.00002)
             for y in samples for s in (-1,1) for d in (0.,.0003)]
        wheels=[surface(x,-1.551)-origin-side.height([x,1.549]) for x in (-.79,.79)]
        head=min(2.348726+.0015485*y-.08-surface(x,y)
                 for x in (-.376,0.,.376) for y in np.linspace(.002,2.60,130))
        print(key,'вдоль кромки, обе колеи, под лотком, мм',
              np.round(1000*np.array([min(gap),max(gap),*wheels,head]),3))
        assert max(map(abs,gap))<.020 and max(map(abs,wheels))<.002 and head>0


def verify_export(dest,timber_only=False):
    base=Model(ROOT/'game/assets/stadt.glb')
    ground=base.floor('SM_Boden_Stadt')
    names=set()
    for k,row in zip([*BRIDGES,'T','G'],rows()):
        if timber_only and k in ('T','G'):
            continue
        for ref in row['replaces']:
            assert ref not in names and ref in base.nodes,ref
            names.add(ref)
        model=Model(dest/(k+'.glb'))
        col=model.floor('COL_'+row['asset'])
        # У кромки могут нависать листья, сборка исключает их из промера дороги.
        visible=model.floor('SM_'+row['asset']+'_LOD0',walkable_only=True)
        if k=='G':
            col,visible=[Surface(s.triangles[s.triangles[:,:,1].max(1)<1.4]) for s in (col,visible)]
        if k=='O':
            lid_edges(ground,col,visible,dest)
        y0,y1=(0,5.44) if k=='G' else (ramp(k,False)[0],ramp(k,True)[1])
        half=BRIDGES[k].half if k in BRIDGES else (1.55 if k=='G' else 1.425)
        key='T' if k=='G' else k
        pos=GATE if k=='G' else 0
        origin=row['origin'][2]
        for j,y in enumerate((y0,y1)):
            def seam(x):
                plan=site_to_map(key,x,y+pos)
                height=ground.height(plan)
                if k=='T' and j==1:
                    height=origin+GATE_Z+GATE_FALL*x
                if k=='G' and j==0:
                    height=origin+GATE_FALL*x
                check=[s.height([x,-y],eps=.00002)+origin for s in (col,visible)]
                return [check[0]-height,check[1]-height,check[0]-check[1]]
            xs=np.linspace(-half+.003,half-.003,101)
            gaps=np.array([seam(x) for x in xs if not(k=='O' and not j and abs(x)<.601)])
            maxima=np.max(abs(gaps),axis=0)*1000
            print(k,'торец',j,'макс. мм COL, видимый, между ними',maxima.round(3))
            assert maxima.max()<20.0,(k,j,maxima)
        # Второй пол под мостом не должен проступать сквозь настил.
        gaps=[]
        ys=np.linspace(y0,y1,81) if k=='G' else np.linspace(y0+.10,y1-.10,121)
        xs=np.linspace(-half+.003,half-.003,41) if k=='G' else np.linspace(-half+.03,half-.03,7)
        for y in ys:
            for x in xs:
                if k=='O' and y<0 and abs(x)<.6:
                    continue
                gaps.append(col.height([x,-y])+origin-ground.height(site_to_map(key,x,y+pos)))
        print(k,'минимум над исходной землёй',round(min(gaps),4))
        assert min(gaps)>(0 if k=='G' else -.002)
    print('Замены без дублей',len(names))


if __name__=='__main__':
    data=scenes(sys.argv[1])
    for key in BRIDGES:
        repairs(key,data[SCENES[key]])
    water(data)
    if len(sys.argv)>2:
        verify_export(Path(sys.argv[2]),'--timber' in sys.argv)
