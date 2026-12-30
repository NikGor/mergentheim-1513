"""Проверка подходов и предложение по погосту. Запуск в среде tools/places.py."""
from pathlib import Path
import runpy
import sys

from shapely import LineString, Point, Polygon, MultiPoint, union_all

sys.dont_write_bytecode = True
from audit import H, PLAYER, Survey
from layout import ENTRY, FENCE, PLOTS, ROUTES, WATER
from survey import CITY, Land, read_plan, town

# Принятая координатором ось. Ширину учитываем с обеих сторон.
BYPASS = [FENCE[2][0], (19.45,-69.70), (19.45,-74.70), FENCE[2][-1]]


def yard(path):
    mesh = Survey(path)
    plan = read_plan()
    ground = Land(CITY/'gelaende.npz',plan)
    def layer(key):
        p = next(p for p in plan['L40']+plan['L70'] if p['id']==key)
        return Polygon(p['subs'][0][0]).buffer(0)

    def plan_cut(key,h):
        return union_all([Polygon([town(u,v) for u,v in ring]).buffer(0)
                          for ring in mesh.loop(key,h,H)])

    # Плоскость пересекает все габариты могил, базы и ограду.
    bodies = {k:plan_cut(k,.07) for k,item in mesh.items.items() if int(item['group'][:2])<=17}
    walls = {k:g for k,g in bodies.items() if k.startswith('Boundary')}
    graves = {k:MultiPoint([town(u,v) for u,v,h in item['pts']]).convex_hull
              for k,item in mesh.items.items() if k.startswith('Plot')}
    assert len(graves)==len(PLOTS)
    plate = union_all(list(graves.values()))
    assert plate.geom_type=="MultiPolygon" and len(plate.geoms)==len(PLOTS)
    whole = union_all([g for k,g in bodies.items() if not k.startswith(("Boundary","Plot","Marker","Cross"))])
    fence = union_all(list(walls.values()))
    zone = layer('kirchhof')
    print(f'Могил {len(graves)}, вне L40 {plate.difference(zone).area:.3f} м², '
          f'до церкви {plate.distance(whole):.3f} м, до Spital {plate.distance(layer("spital")):.3f} м')
    print(f'На H 0,07 храм за пределами L40 на {whole.difference(zone).area:.3f} м²')
    print('Пятна пересечения стен двора с храмом, м²',
          {k:round(p.intersection(whole).area,4) for k,p in walls.items() if p.intersects(whole)})

    roads = CITY.parent/'strassen'/'water.py'
    if roads.exists():
        data = runpy.run_path(str(roads))
        routes = [data[k] for k in ('WEST','EAST')]
        for old,route in zip(WATER,routes):
            if not any(route[i:i+len(old)]==old for i in range(len(route))):
                print('ВНИМАНИЕ. Оси дорог изменились, обновить лист 02.')
        margin = data['HALF']+data['CHEEK']
    else:
        print('Снимок осей и ширины 27.12.2026. Текущая трасса не сверена.')
        routes, margin = WATER, .48
    water = union_all([LineString(r) for r in routes]).buffer(margin)
    print(f'До жёлоба от храма {whole.distance(water):.3f} м, от стен {fence.distance(water):.3f} м')
    for start,ends in ROUTES+[((ENTRY,-10.30),[town(ENTRY,-22)])]:
        ln = LineString([town(*start)]+ends)
        room = [g.distance(ln)-PLAYER/2 for g in (whole,plate,fence,water)]
        print(f'После вычета радиуса до храма / могил / ограды / воды от {start} к {ends[-1]}',
              *(f'{x:.3f}' for x in room))
        assert min(room)>0

    # Параметры ограды одинаковы на глубине погоста и на высоте человека.
    new = LineString(BYPASS).buffer(.22,cap_style='flat',join_style='mitre')
    delta = max(Point(p).distance(zone) for p in new.exterior.coords)
    print(f'Обход у апсиды. До тела храма {new.distance(whole):.3f} м, '
          f'до жёлоба {new.distance(water):.3f} м. Вне L40 {new.difference(zone).area:.3f} м², '
          f'крайняя вершина в {delta:.3f} м от L40')
    p = town(ENTRY,-10.30)
    elevation = ground.boden([p])[0]
    print('Порог',p,'улица',town(ENTRY,-22),'нулевая отметка',ground.null,
          'земля',elevation,'порог с подъёмом C',elevation+.15)


if __name__=='__main__':
    yard(Path(sys.argv[1]))
