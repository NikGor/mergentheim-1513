"""Разбивка остатка L40 по видам работы. Приоритеты C, для расчёта партии."""
import numpy as np
import shapely as geo
from layout import OUTLINES, RESERVES
from water import ROUTES, EAST, WEST, WETTE
from surface import perimeter
from pond import CUT
from upper import CUT as UPPER


def partition():
    for key,points in zip(('inlet','west','east','outlet'),ROUTES):
        assert np.allclose(points,OUTLINES['stadtbach-'+key],rtol=0,atol=.001),key
    assert geo.Polygon(WETTE).equals(geo.Polygon(OUTLINES['stadt-wette']))
    blocks=geo.union_all([geo.Polygon(ring) for k,ring in OUTLINES.items() if k.startswith('block-')])
    city=geo.Polygon(OUTLINES['stadtflaeche']).difference(blocks)
    remain=city
    result={}
    def take(name,area):
        nonlocal remain
        result[name]=remain.intersection(area)
        remain=remain.difference(area)

    take('sample',geo.union_all([perimeter(),geo.Polygon(CUT),geo.Polygon(UPPER)]))
    gates=['oberes-tor','burggassentor','muehlwehrtor','hadertor']
    take('gate',geo.union_all([geo.Polygon(OUTLINES[k]).buffer(3.) for k in gates]))
    entry=geo.LineString(OUTLINES['kronenhof-einfahrt']).intersection(geo.LineString(EAST))
    print('Kronenhof',entry)
    crossings=[entry.buffer(2.6)]
    for line,z,length,name in RESERVES:
        crosses=geo.LineString(line).intersection(geo.LineString([(-100.,z),(100.,z)]))
        assert crosses.geom_type=='Point', name
        crossings.append(crosses.buffer(length/2+.6))
    # Ochsengasse учтена в sample. Остальные пересечения — задел на будущие настилы.
    take('crossing',geo.union_all(crossings))
    take('water',geo.union_all([geo.LineString(path).buffer(.8) for path in ROUTES]))
    markets=geo.Polygon(WEST+list(reversed(EAST))).intersection(geo.box(-28,-17,24,138))
    take('market',markets)
    # Открытие диском оценивает местную ширину. Связность проезда проверяется отдельно.
    take('lane',remain.buffer(-1.825).buffer(1.825))
    result['edge']=remain
    whole=geo.union_all(list(result.values()))
    assert whole.symmetric_difference(city).area<.001
    assert abs(sum(s.area for s in result.values())-whole.area)<.001
    return city,result


if __name__=='__main__':
    city,work=partition()
    print('L40 free',round(city.area,4))
    for k,s in work.items():
        print(k,round(s.area,3),'m²',round(100*s.area/city.area,2),'%')
