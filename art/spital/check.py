"""Проверка двора, двух кровель и малой звонницы по прочитанному .blend."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'kirchen'))
import setting as c
from study_measure import run, U,V,H
from shapely import LineString, Point


def roof_rays(s):
    """Проверяем дерево под основной кровлей до экспорта, на треугольниках остова."""
    import numpy as np
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'stadtbefestigung/construction'))
    from roof_rays import project

    # Перестановка U,H,V для вертикальной оси, принятой в проекторе GLB.
    step=.035
    def triangles(part):
        points=np.asarray(part['pts'])[:,[U,H,V]]
        return points[np.asarray(part['tri'])]

    for trusses,skin in [('09_Pairs','10_Roof'),('08_ChapelRoof','08_ChapelRoof')]:
        tiles=np.concatenate([triangles(part) for part in s.items.values()
                              if part['group']==skin and part['role']=='cover'])
        extent=tiles[:,:,[0,2]].reshape(-1,2)
        origin=extent.min(axis=0)-.61*step
        shape=np.ceil((extent.max(axis=0)-origin)/step).astype(int)+1
        roof=np.full(shape,-np.inf)
        wood=np.full_like(roof,-np.inf)
        for tri in tiles:
            project(tri,roof,step,origin)
        for part in s.items.values():
            if part['group']==trusses and part['role'] in ('fir','oak'):
                for tri in triangles(part):
                    project(tri,wood,step,origin)
        rays=np.isfinite(roof)
        hits=np.count_nonzero(rays & (wood>roof+.0005))
        print('Roof rays',skin,rays.sum(),'exposed',hits)
        assert rays.any() and not hits,skin


def inspect(s):
    check=s.check
    a=s.span
    gap=s.gap
    roof_rays(s)
    check('Северная дверь','Yard_07 между косяками',gap('Yard_07_L_Jamb','Yard_07_R_Jamb',U),
          'Сохранить широкий вход.',1.30,'≥')
    check('Доски пола','Deck1 на NorthBeam4 по H',gap('NorthBeam4','Deck1'),
          'Опустить настил до верха балок.')
    check('Плоскость щипца','Северный щипец против начала North1 по U',
          a('NorthGable0Peak',U)[0]-a('North1',U)[0],'Сохранить вынос не меньше 0,18 м.',.18,'≥')
    for key in ('North','South'):
        for j in (0,1):
            t=key+'Gable'+str(j)
            points=[p for suffix in ('Peak','Side1','Side-1') for p in s.items[t+suffix]['pts']]
            cover=s.footprint(key+'1').union(s.footprint(key+'-1')).convex_hull
            clearance=min(cover.boundary.distance(Point(x,y)) if cover.covers(Point(x,y)) else -1
                          for x,y,z in points)
            check('Кромка ската',t+' под кровлей, минимум по вершинам',clearance,
                  'Вынести свес по направлению щипца.',.17,'≥')
    check('Выпуск затяжки','Конец North0R к карнизу по V',
          a('Market_End',V)[1]-a('North0R_Tie',V)[1],'Оставить каменную щеку не менее 0,12 м.',.12,'≥')
    check('Западная ограда','Ограда уходит ниже обоих карнизов',a('South1')[0]-a('Coping1')[1],
          'Не переносить верхнюю связь 1696–98 годов.',2.6,'≥')
    check('Два объёма','Разрыв между наружными плоскостями двух западных торцов',
          s.footprint('Back_End').distance(s.footprint('Corner_00_Pier')),
          'Сохранить двор между палатами.',11.,'≥')
    check('Южный зал','Стойка Post0 к продольной балке Girder0',gap('Post0','Girder0'),
          'Совместить стойку с низом прогона.')
    check('Длина прогонов','Худший участок между стыками по U',
          max(a(k,U)[1]-a(k,U)[0] for k in s.items if k.startswith('Girder')),
          'Разбить на длины поновления над стойками.',11.,'≤')
    check('Переход к южному крылу','Corner_End к ChurchSide_00_Pier, ближайшие края в плане',
          s.footprint('Corner_End').distance(s.footprint('ChurchSide_00_Pier')),
          'Замкнуть острый угол с перевязкой рядов.')
    check('Постель звонницы','BellFoot1 на поперечине BellBase2',
          gap('BellBase2','BellFoot1'),'Поставить поперечины под звонницей.')
    check('Открытая клетка','От верха нижней обвязки до низа верхней',
          gap('BellRail1_0','BellRail1_1'),'Клетку оставить открытой.',1.38,'≥')
    check('Игла','Превышение над коньком северного зала',
          a('BellSkin0_1')[1]-a('North1')[1],'Проверить с запада рядом с гравюрой.',3.,'≥')
    check('Малая пара','Выпуск южного конца CapR4_Tie под CapCover-1 на U 18,416 и V −13,84',
          s.at('CapCover-1',18.416,-13.84)[0]-s.at('CapR4_Tie',18.416,-13.84)[1],
          'Посадить пяту глубже и вывести покрытие над деревом.',.05,'≥')
    check('Малая дверь','Порог Threshold1 и начало откоса Ch1_01_L_Jamb по H',
          gap('Threshold1','Ch1_01_L_Jamb'),'Снять выступ порога и дать заплечики.')
    check('Путь у капеллы','Между Threshold1 и Yard_04_Apron по V',
          gap('Threshold1','Yard_04_Apron',V),'Оставить место для носилок.',1.48,'≥')
    check('Скамья','Под Support0 и Support1 обе постели',
          max(abs(gap(f'Support{i}','Rest')) for i in range(2)),'Сохранить два опирания.')
    path=LineString([(41.,-10.0),(30.,-10.45),(24.66,-9.41),(24.66,-8.60)])
    clearance=min(s.footprint(k).distance(path) for k,o in s.items.items() if o['role'] in ('masonry','cut','oak')
                  and a(k)[0]<1.82 and a(k)[1]>.08)
    check('Вход из Ledermarkt','Свободная полоса по оси восточного подхода, радиус',
          clearance,'Сохранить проход без восточного корпуса.',.31,'≥')


if __name__=='__main__':run(c,inspect)
