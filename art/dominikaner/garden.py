"""Дернина по фактическим треугольникам города. Вывод для shell.py вне проекта."""
from math import cos,radians,sin
from pathlib import Path
from random import Random
import json
import sys
import numpy as np
import shapely as geo
import setting as c

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'gruen'))
from plant import Model,MODEL,Surface,submesh,patch


def lawn():
    # Следы идут от калитки до сеней, с поворотами к каждой гряде.
    # Разрывы оставлены и возле стволов, и по нижней кромке плетня.
    rng=Random(151307)
    def path(line,width):
        chain=geo.LineString(line)
        points=[chain.interpolate(k/chain.length,normalized=True) for k in np.arange(0,chain.length,.51)]
        points.append(geo.Point(line[-1]))
        rough=geo.LineString([(p.x+rng.uniform(-.135,.135),p.y+rng.uniform(-.11,.11)) for p in points])
        return rough.buffer(width,quad_segs=2)
    routes=[path([(46,-20.4),(50.5,-20.4),(52,-19.81),(83,-19.85),
                  (85.5,-18.96),(90,-15.58),(97,-11.85),(101,-11.89)],.83),
            path([(51,-23.9),(51.91,-14),(51.68,-7),(47,-5.5)],.67)]
    for x in (62.85,73.85,84.82):routes.append(path([(x,-24),(x,-7.2)],.55))
    for y in (-15.44,-11.08,-6.76,-24.12):routes.append(path([(51,y),(85,y)],.55))
    for x,y,r,d in c.BEDS:routes.append(geo.box(x,y,r,d).buffer(.09,quad_segs=2))
    for x,y in c.TREES:routes.append(geo.Point(x,y).buffer(rng.uniform(.31,.77),quad_segs=4))
    boundary=geo.Polygon(c.GARDEN[:4]+[(47,9.62)]).buffer(-.18,join_style='mitre')
    # В северо-западном углу сохраняем свободную полосу у контрфорсов.
    boundary=boundary.difference(geo.box(40,-5.06,56.15,7.44))
    sod=boundary.difference(geo.union_all(routes)).buffer(-.09).buffer(.09).simplify(.037)
    return sod


def main(folder):
    a=radians(c.ANGLE)
    axis=np.array([[cos(a),-sin(a)],[-sin(a),-cos(a)]])
    def town(u,v):
        x,z=c.WEST+axis@[u,v]
        return [round(float(x),6),round(float(z),6)]
    model=Model(MODEL)
    raw=np.concatenate(list(submesh(model,'SM_Boden_Stadt',town(66,-12),49)))
    raw[:,:,[0,2]]=(raw[:,:,[0,2]]-c.WEST)@axis
    raw[:,:,1]-=c.DATUM
    ground=Surface(raw)
    sod=lawn()
    triangles=[]
    for i in sorted(ground.tree.query(sod,predicate='intersects')):
        part=sod.intersection(ground.polygons[i])
        if part.area<1e-5:continue
        vs=patch(ground,part)
        for k in range(0,len(vs),3):
            p,q,r=vs[k:k+3]
            cross=(q[0]-p[0])*(r[1]-p[1])-(r[0]-p[0])*(q[1]-p[1])
            if abs(cross)>.0001:triangles.append([p,q,r] if cross>0 else [p,r,q])
    assert 400<sod.area<1800
    folder.joinpath('sod.json').write_text(json.dumps(triangles))
    # Садовник поставляет готовые LOD и июльский оттенок. При смене грунта
    # пересчитываем координаты от поверхности, а проходы вычитаем до посева.
    grass={name:[] for name in ('Hay','Plantain','Burdock','Dandelion','Nettle')}
    rng=Random(1312)
    border=geo.Polygon(c.GARDEN[:4]+[(47,9.62)]).boundary
    geo.prepare(sod)
    for k in range(1530):
        u,v=rng.uniform(47.2,99.55),rng.uniform(-35.6,10.45)
        if not geo.contains_xy(sod,u,v):continue
        edge=border.distance(geo.Point(u,v))<1.46
        if not edge and rng.random()<.36:continue
        angle=rng.uniform(-180,180)
        for j in range(rng.randint(3,6)):
            x,y=rng.gauss(u,.215),rng.gauss(v,.215)
            if not geo.contains_xy(sod,x,y):continue
            key='Hay' if rng.random()<.90 else rng.choice(('Plantain','Burdock','Dandelion','Nettle'))
            scale=rng.uniform(.49,1.1) if edge else rng.uniform(.16 if key=='Hay' else .42,.71)
            yaw=round((angle+j*114+rng.uniform(-29,29))%360-180,1)
            grass[key].append(town(x,y)+[round(float(ground.height((x,y)))+c.DATUM,5),yaw,round(scale,3)])
    print('Grass m²',round(sod.area,1),'triangles',len(triangles),{k:len(v) for k,v in grass.items()})
    city=json.loads((HERE/'city.json').read_text())
    generated={'friary_'+name.lower() for name in grass}
    rows=[row for row in city['items'] if row['id'] not in generated]
    chunks=[json.dumps(row,indent=2) for row in rows]
    for key,points in grass.items():
        row=dict(id='friary_'+key.lower(),source='art/gruen/West.blend',asset=key,kind='prop',
                 scene='03_Game',status='accepted',collision=False,distance=19)
        assert points
        lines=[json.dumps(points[i:i+5],separators=(',',':'))[1:-1] for i in range(0,len(points),5)]
        chunks.append(json.dumps(row,indent=2)[:-2]+',\n  "points": [\n    '+',\n    '.join(lines)+'\n  ]\n}')
    content=',\n'.join('    '+entry.replace('\n','\n    ') for entry in chunks)
    (folder/'city.json').write_text('{\n  "items": [\n'+content+'\n  ]\n}\n')
    # Точки утвари по двум концам лежня или ножкам. Утопить верхнюю опору
    # в грунт, чтобы не висел на склоне нижний конец.
    surface=model.floor('SM_Boden_Stadt')
    for asset,points in [('Wood',[(9.70,-34.53,.825),(9.67,-32.74,.81)]),
                         ('FireBarrel',[(9.71,-28.68,.22)]),('Trough',[(9.55,-26.91,.598)])]:
        for x,y,reach in points:
            feet=[surface.height(town(x,y+side*reach)) for side in (-1,1)]
            print(asset,town(x,y)+[round(float(min(feet))-.004,5)],'slope mm',round(abs(feet[0]-feet[1])*1000,1))
    print('Chopping block',float(surface.height(town(8.06,-32.64)))-c.DATUM)


if __name__=='__main__':main(Path(sys.argv[-1]))
