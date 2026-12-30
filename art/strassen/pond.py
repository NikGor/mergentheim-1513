"""Wette. Только выемка, покрытые водоводы и въезд. Вода пруда и южные колья у gruen."""
import json
import numpy as np
from layout import HERE, OUTLINES, LAND
from water import (WETTE,WETTE_H,WETTE_FLOOR,WETTE_IN,WETTE_OUT,WETTE_HALF,station_vectors,
                   WEST,profiles,DRAINS)
from runoff import CACHE

CUT=[(-28.5,140.),(-15.9,140.),(-12.9,155.8),(-28.5,155.8),(-28.5,140.)]


def ducts():
    """Два лёгких короба засыпаны. Отметки полок считаны по сечению дна."""
    for name,line in [('Supply',WETTE_IN),('Spill',WETTE_OUT)]:
        axis=np.array(line)
        vectors=list(station_vectors(axis[:,:2]))
        for i,(p,q) in enumerate(zip(axis,axis[1:])):
            for role,u,v,lo,hi in [('Bed',-.185,.185,-.045,0),('Cheek',-.185,-WETTE_HALF,0,.108),
                                    ('Cheek',WETTE_HALF,.185,0,.108),('Board',-.185,.185,.108,.150)]:
                corners=[]
                for pt,n in [(p,vectors[i]),(q,vectors[i+1])]:
                    for d in (u,v) if pt is p else (v,u):
                        corners.append([*(pt[:2]+n*d),pt[2]])
                yield name,role,np.asarray(corners),lo,hi


def workshop(parts):
    # При косом стыке плоскости меняют наклон вдоль шва. Разбить по полкам
    # сразу и ложе и крышку, чтобы диагонали их граней совпали с опорами.
    for name,role,pts,lo,hi in ducts():
        if role=='Cheek':
            parts.put(name,role,pts[:,:2],pts[:,2]+lo,pts[:,2]+hi,'PondCheek')
            continue
        a,b,c,d=pts
        t=(.185-WETTE_HALF)/.37
        for u,v,zone in ((0,t,'Seat'),(t,1-t,'Free'),(1-t,1,'Seat')):
            corners=np.array([a+(b-a)*u,a+(b-a)*v,d+(c-d)*v,d+(c-d)*u])
            xy,h=corners[:,:2],corners[:,2]
            if role=='Bed':
                parts.put(name,'Soil',xy,h-.235,h+lo)
            parts.put(name,role,xy,h+lo,h+hi,'Pond'+(zone if role=='Board' else 'Bed'))


def shore(m,ground,border):
    import shapely as geo
    from stadtaufbau.geometry import Surface
    basin=geo.Polygon(WETTE)
    assert basin.is_valid
    wall=geo.Polygon(OUTLINES['block-16'])
    margin=basin.distance(wall)-.72
    assert margin>3.65
    frame=geo.Polygon(CUT)
    outline=border(ground,frame)
    m.bind(outline)
    ring=np.asarray(WETTE)
    center=np.array([-21.25,148.15])
    direction=ring-center
    direction/=np.linalg.norm(direction,axis=1)[:,None]
    # Южный шпунт и обрыв, пологий спуск лошадей с запада. Самая высокая бровка к северу.
    base=ring-direction*np.array([1.,.72,.80,.72,.105,.105,2.14])[:,None]
    wet=ring+direction*np.array([.50,.52,.56,.52,.36,.33,.72])[:,None]
    top=np.array([1.028,1.055,1.073,1.128,1.121,1.092,.948])
    regions=[list(zip(*base.T,[WETTE_FLOOR]*7)),list(zip(*ring.T,[WETTE_H]*7)),list(zip(*wet.T,top))]
    for region in regions:
        m.bind(region)
    def fill(shape,damp):
        for tri in geo.get_parts(geo.constrained_delaunay_triangles(shape)):
            pts=[(x,z,m.h[round(x,6),round(z,6)]) for x,z in tri.exterior.coords[:3]]
            m.pair(pts,'Earth','Earth',[(.47,0,damp if h<=1.125 else .31,.42) for x,z,h in pts])
    fill(geo.Polygon(base),1)
    for i,(a,b) in enumerate(zip(regions,regions[1:])):
        for j in range(len(ring)):
            pts=[a[j-1],a[j],b[j],b[j-1]]
            m.pair(pts,'Earth','Earth',[(.53,0,e,.53) for e in [1,1,.73 if i else 1,.73 if i else 1]])
    fill(geo.Polygon([q[:2] for q in outline],[wet]),.37)
    terrain=Surface(np.array([tri[:,:3][:,[0,2,1]] for tri,_ in m.data['COL']]))
    # Сетка земли и крышек общая. Под крышками в учебном разрезе есть
    # полость и каменные щеки. Для ходовой поверхности оставляем только верх.
    lids=[points+[0.,0.,hi] for _,role,points,_,hi in ducts() if role=='Board']
    covers=Surface(np.array([tri[[0,1,2],:][:,[0,2,1]] for q in lids
                             for tri in (q[:3],q[[0,2,3]])]))
    # У кромки оставляем открытым устье. Сплошная крышка до самой
    # ватерлинии подняла бы весь соседний отрезок берега к верху крышки.
    reveal=basin.buffer(.11,join_style='mitre')
    lids=[cell for g in covers.polygons for cell in geo.get_parts(g.difference(reveal))]
    deck=geo.union_all(lids)
    stamps=[]
    # Тёмные вмятины на подходе, два неровных следа на каждой стороне шага.
    for j,(x,z) in enumerate([(-27.6,147.45),(-27.17,147.85),(-26.64,147.58),(-26.33,147.87),
                              (-25.99,147.69),(-25.66,148.09),(-25.26,147.82),(-25.13,148.19)]):
        a=.13*np.sin(3*j)
        mat=np.array([[a*.18,.177],[.155,-a*.18]])
        foot=geo.Polygon((np.asarray([(0,0),(1,0),(1,1),(0,1)])-.5)@mat.T+[x,z])
        stamps.append((foot,[x,z],np.linalg.inv(mat)))
    lines=geo.union_all(geo.boundary(np.concatenate([terrain.polygons,lids,
                                                    [f[0] for f in stamps]])))
    m.data.clear()
    m.counts.clear()
    for part in geo.get_parts(geo.polygonize(geo.get_parts(lines))):
        if part.area<1e-8:
            continue
        board=deck.covers(part.representative_point())
        for tri in geo.get_parts(geo.constrained_delaunay_triangles(part)):
            pts=[]
            for x,z in tri.exterior.coords[:3]:
                h=(covers if deck.distance(geo.Point(x,z))<1e-6 else terrain).height([x,z])
                pts.append((x,z,h))
            if board:
                m.pair(pts,'Board','Oak_Old',(.32,0,.66,.72))
            else:
                m.pair(pts,'Earth','Earth',[(.47,0,max(.16,min(1,1.05-basin.distance(geo.Point(x,z)))),.46)
                                           for x,z,h in pts])
                for foot,stamp_center,inv in stamps:
                    if foot.covers(tri.representative_point()):
                        pos=np.array(pts)
                        pos[:,2]+=.003
                        uv=(pos[:,:2]-stamp_center)@inv.T+.5
                        tex=[.7578125,.0078125]+.234375*np.clip(uv,0,1)
                        m.add('Sign',pos,'Earth',uv=tex)
    terrain=Surface(np.array([tri[:,:3].astype(np.float32)[:,[0,2,1]] for tri,_ in m.data['COL']]))
    assert len(geo.union_all(terrain.polygons).interiors)==0
    mismatch=max(abs(terrain.height(p)-WETTE_H) for a,b in zip(ring,np.roll(ring,1,axis=0))
                 for p in np.linspace(a,b,101))
    print("Wette 707 shore samples, max error mm",round(mismatch*1000,4))
    assert mismatch<.01 and abs(terrain.height(center)-WETTE_FLOOR)<.01
    h=profiles(LAND)[1]
    near=[np.interp(z,[132,156],h[[3,2]]) for z in (153,142)]
    assert near[0]+.07>WETTE_H>WETTE_OUT[-1][2]>near[1]+.144
    assert all(geo.LineString(d).distance(basin)>50 for d in DRAINS)
    print('Wette area',basin.area,'passable west',margin,'north lip',min(top[:2])-WETTE_H,
          'south run',np.linalg.norm(ring[4]-base[4]),'connections',near)
    data=dict(id='wette_bed',asset='wette',blend='art/strassen/strassen.blend',
              kind='street',status='trial',scene='06_Wette',cut=CUT,
              probes=[[-21.25,148.15],[-26.92,147.78],[-24.90,148.20],wet[0].tolist()])
    (HERE/'wette.json').write_text(json.dumps(data,indent=2)+'\n')
    m.save('pond')
