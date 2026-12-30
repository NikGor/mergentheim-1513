"""Средняя часть подъезда Oberes Tor. Вне полосы 1,20 м настил держат мосты."""
import json
import numpy as np
import shapely as geo
from layout import HERE
from art.bruecken.layout import site_to_map, BRIDGES, SITES
from water import INLET

# Местные оси мостов. Отрицательный y обращён в город, x растёт на запад.
DEPTH=BRIDGES['O'].near[0]
TOP=SITES['O'][3]
LIP=2.620
WIDTH=.60
PLANKS=8


def loc(x,y):
    return site_to_map('O',x,y)


def deck(y):
    return TOP+(TOP-LIP)*y/DEPTH


CUT=[loc(u,v) for u,v in [(-2.75,-3.45),(2.75,-3.45),(2.75,2.65),(-2.75,2.65),(-2.75,-3.45)]]


def insert(m,ground,border):
    """За краем доски грунт опускается под короб мельниц до склона рва."""
    assert np.linalg.norm(np.subtract(loc(0,0),INLET[0]))<1e-5
    assert np.linalg.norm(np.subtract(loc(0,-DEPTH),INLET[1]))<.001
    shell=geo.Polygon(CUT)
    outer=border(ground,shell)
    m.bind(outer)
    apron=np.linspace(-DEPTH,0.,PLANKS+1)
    xs=[-2.27,-2.10,-.635,-WIDTH,WIDTH,.635,2.10,2.27]

    def base(u,v):
        x,z=loc(u,v)
        h=ground.height([x,z])
        # Непосредственно под щитами съезда. К краю рва снять бугор над
        # деревянным подводом, дно которого у моста имеет толщину 80 мм.
        if v>0 and abs(u)<=WIDTH:
            h=min(h,2.229)
        elif v>=-DEPTH:
            if abs(u)<=WIDTH:
                h=deck(v)
            elif v==-DEPTH and abs(u)<=BRIDGES['O'].half:
                # На тыльном торце крылья моста имеют поперечный уклон.
                # Не уводить туда скрытую часть насыпи ниже ходовой грани.
                _,a,b=BRIDGES['O'].near
                h=(a+b)*.5+u*(b-a)/(2*BRIDGES['O'].half)
            elif v==0 and abs(u)==.635:
                h=2.58
            elif v>=0:
                h=min(h,TOP-.165)
            elif abs(u)==.635:
                h=deck(v)-.036
            else:
                h=min(h,deck(v)-.06 if v>-DEPTH else h-.004)
        return x,z,h

    def section(y,forward=False):
        pts=[base(x,y) for x in xs]
        if forward:
            for j in (3,4):
                pts[j]=(*pts[j][:2],2.239)
        return pts

    # Общие деления фаски и откоса. Т-стык на длинном косом ребре после
    # float32 оставляет микроскопическую щель и даёт внутренний контур.
    cuts=[y for a,b in zip(apron,apron[1:]) for y in (a,a+.012,b-.012)]
    ys=[-2.70,*cuts,0.,.42,1.30,1.90,2.35]
    rows=[section(y) for y in ys]
    fore=section(0.,True)
    inner=rows[0]+[r[-1] for r in rows[1:-1]]+rows[-1][::-1]+[r[0] for r in rows[-2:0:-1]]
    m.bind(inner)
    zone=geo.Polygon([v[:2] for v in outer],[[v[:2] for v in inner]])
    for part in geo.get_parts(geo.constrained_delaunay_triangles(zone)):
        q=[(x,z,m.h[round(x,6),round(z,6)]) for x,z in part.exterior.coords[:3]]
        m.pair(q,'Earth',wear=(.38,0,.32,.49))
    for k,(a,b) in enumerate(zip(rows,rows[1:])):
        if ys[k]==0:
            a=fore
        for j in range(len(xs)-1):
            q=[a[j],a[j+1],b[j+1],b[j]]
            if 1<=k<=len(cuts) and j==3:
                m.add('COL',q,'Board')
                # Волокно поперёк горловины, швы с уклоном к обеим граням.
                y,t=ys[k:k+2]
                board=(k-1)//3+1
                corners=[(x,v) for x,v in [(-WIDTH,y),(WIDTH,y),(WIDTH,t),(-WIDTH,t)]]
                m.add('Oak_Old',[(*loc(x,v),deck(v)-(.006 if v in apron[1:-1] else 0)) for x,v in corners],
                      'Board',(.48,0,.22,.52),corners,(.81+.08*(board%4),2+(board*.319)%1))
            else:
                m.pair(q,'Earth',wear=(.42,0,.60 if ys[k]>=0 else .22,.55))
    # Срез к открытому коробу. Отвесные грани не участвуют в проверке площади.
    def face(x0,x1,h0,h1,mat,role):
        pts=[(*loc(x,0),h) for x,h in ((x0,h0),(x1,h0),(x1,h1),(x0,h1))]
        m.add(mat,pts,role,(.48,0,.47,.51),[(x,h) for x,h in ((x0,h0),(x1,h0),(x1,h1),(x0,h1))])
    face(-WIDTH,WIDTH,TOP-.10,TOP,'Oak_Old','Board')
    face(-WIDTH,WIDTH,2.239,2.348726,'Limestone','Bed')
    for s in (-1,1):
        a,b=sorted([.30*s,WIDTH*s])
        face(a,b,2.348726,TOP-.10,'Limestone','Cheek')
        # Два малых треугольника, где торец плахи встречается с насыпью.
        pts=[(*loc(WIDTH*s,0),h) for h in (2.239,TOP)]+[base(.635*s,0)]
        m.add('Earth',pts if s>0 else pts[::-1],'Earth',(.48,0,.40,.55))
    data=dict(id='oberes_deck',asset='upperdeck',blend='art/strassen/strassen.blend',kind='street',
              status='trial',scene='07_Upper',cut=CUT,
              probes=[loc(x,y) for x,y in [(0,-.52),(-.55,-1.49),(.55,-1.49),(0,-2.15)]])
    (HERE/'upper.json').write_text(json.dumps(data,indent=2)+'\n')
    m.save('upperdeck')
