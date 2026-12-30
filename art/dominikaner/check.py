"""Аудит по сохранённой сетке, данные проектных размеров не заменяют измерения."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'kirchen'))
import setting as c
from study_measure import run, U,V,H
from math import atan2, degrees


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

    for trusses,skin in [('05_Trusses','06_NaveRoof'),('09_InnerRoof','10_ConventRoof')]:
        tiles=np.concatenate([triangles(part) for key,part in s.items.items()
                              if part['group']==skin and part['role']=='cover'
                              and not key.startswith(('Bell','Dormer'))])
        extent=tiles[:,:,[0,2]].reshape(-1,2)
        origin=extent.min(axis=0)-.61*step
        shape=np.ceil((extent.max(axis=0)-origin)/step).astype(int)+1
        roof=np.full(shape,-np.inf)
        wood=np.full_like(roof,-np.inf)
        for tri in tiles:
            project(tri,roof,step,origin)
        for part in s.items.values():
            if part['group']==trusses:
                for tri in triangles(part):
                    project(tri,wood,step,origin)
        rays=np.isfinite(roof)
        hits=np.count_nonzero(rays & (wood>roof+.0005))
        print('Roof rays',skin,rays.sum(),'exposed',hits)
        assert rays.any() and not hits,skin


def joints(s):
    """Проверка на просвет. Над линией нижнего конька лежит ендова,
    а между каждой парой разноуровневых скатов — торец трапезной."""
    n=0
    for side in (-1,1):
        for i in range(120):
            u=(i+.5)/120
            x=14.955+side*3.86*u
            lo=-24.2-(12.12-c.KITCHEN_EAVE)*6.165/(13.89-c.KITCHEN_EAVE)*(1-u)
            for k in range(20):
                v=lo+(-24.2-lo)*(k+.5)/20
                z=s.at('Valley'+str(side),x,v)[1]
                assert abs(z-(12.25-3.87*u))<.001,(x,v,z)
                n+=1
            v=-30.365+side*u*6.165
            bottom=s.at('Kitchen'+str(side),19.43,v)[1]
            top=s.at('Ref'+str(side),19.54,v)[0]
            for k in range(20):
                h=bottom+(top-bottom)*(k+.5)/20
                name='RefGable0' if h>c.HALL_EAVE else 'RefReturn0'
                start,end=s.at(name,v,h,U)
                assert start<=19.511 and end>=19.74
                n+=1
    print('Joints',n,'open',0)


def inspect(s):
    roof_rays(s)
    joints(s)
    check=s.check
    a=s.span
    gap=s.gap
    check('Подбой','Lining4 от затяжки R5_Tie, по H',gap('Lining4','R5_Tie'),
          'Поднять подбой до низа балок и подвесить обрешётку.')
    check('Узел конька','Верх двух ног R5_Foot, V',gap('R5_Foot-1','R5_Foot1',V),
          'Свести обе ноги на стыке, выбрать вполдерева и забить нагель.')
    check('Скат зала','Лицевая кромка под HallSkin1 на U 7,04 / V 7,35',
          s.at('HallSkin1',7.04,7.35)[0]-s.at('R5_Foot1',7.04,7.35)[1],
          'Разметить выпуск от верхней кромки ноги и учесть латы.',.052)
    check('Ригель','Конец R5_Collar к скату, U 7,04 / H 17,32',
          s.at('R5_Foot1',7.04,17.32,V)[0]-s.at('R5_Collar',7.04,17.32,V)[1],
          'Удлинить ригель до плеча врубки в стропильную ногу.')
    check('Восточное плечо','Плоская кромка Arch_00_Pier у V −7,8 против N_End',
          a('Arch_00_Pier')[1]-a('N_End')[1],
          'Срезать выступающие боковые плечи по наклонному краю кровли.')
    check('Переход крыш','Между HallSkin1 и Chancel1 вдоль U',
          gap('HallSkin1','Chancel1',U),'Оставить толщину щипца между скатами.',.88)
    check('Звонница','Sanctus_Sole над верхом Chancel1',gap('Chancel1','Sanctus_Sole'),
          'Добавить продольные балки под звон, пропустить через кровлю с воротником.')
    check('Свод','Верх поля Cell3_0_Web к нижней отметке P14_Tie',
          gap('Cell3_0_Web','P14_Tie'),'Сохранить зазор над кладкой.',.30,'≥')
    # На каждом углу два торца под 45°. Сравниваем сечение поперёк шва,
    # габаритные прямоугольники обеих частей здесь совпадают.
    check('Галерея','Торцы Arc0_00_Pier и Arc3_End на V −11,96 / H 3,45',
          s.at('Arc0_00_Pier',-11.96,3.45,U)[0]-s.at('Arc3_End',-11.96,3.45,U)[1],
          'Свести обе постели на биссектрисе.')
    x,y,_=min(s.items['Valley1']['pts'],key=lambda p:p[1])
    check('Ендова','Вершина примыкания западного конька к кухне',
          a('Valley1')[1]-s.at('Kitchen1',x,y)[1],
          'Привести верх к принимающему скату.')
    check('Балка настила','Торец Floor0_10 к стене CloisterWall0_End, вдоль U',
          a('Floor0_10',U)[1]-a('CloisterWall0_End',U)[1],
          'Проверить место внутренней опоры и направить настил до оси аркады.',.13,'≥')
    check('Западная стена','WingPantry_End по V к Wing1_00_Pier',
          gap('Wing1_00_Pier','WingPantry_End',V),'Довести стену до торца, перевязать угол.')
    check('Север конвента','Wing0_00_Pier по V к S_02_Pier',
          gap('Wing0_00_Pier','S_02_Pier',V),'Продлить до сплошной кладки зала.')
    check('Дверь садовника','Порог между косяками Wing2_03 над DGM1',
          a('Wing2_03_L_Jamb')[0]-s.site.height(47.,-20.4),
          'Поднять восточный порог и дать ступени с внутренней стороны.',.06,'≥')
    check('Западная калитка','Поперечник Wing0_02 в свету, по V',
          gap('Wing0_02_R_Jamb','Wing0_02_L_Jamb',V),'Оставить тачке полосу.',1.22,'≥')
    check('Выход на восток','Разрыв между GardenLeft и GardenRight вдоль линии ограды',
          s.footprint('GardenLeft').distance(s.footprint('GardenRight')),
          'Развести столбы с учётом створки и ширины тачки.',1.22,'≥')
    check('Кружало','Лесной настил Plank0 и верх опорного бруса Rail0',
          gap('Rail0','Plank0'),'Сохранить касание.')
    check('Монтаж','Низ Form1_0 относительно верха Header1',gap('Header1','Form1_0'),
          'Подрезать клин под положение пяты.')
    check('Сад','Нижний край первого прясла у восточных гряд, глубина',
          s.site.height(47.,-35.71)-a('Enclosure0')[0],'Сохранить заглубление.',1.5,'≥')
    # Непосредственные измерения света, без ширины и высоты обрамления.
    datum=float(s.site.foot)
    left=a('FrontLight_L_Jamb',V)[0]
    right=a('FrontLight_R_Jamb',V)[1]
    apex=min(z for x,y,z in s.items['FrontLight_L_Arch']['pts'] if abs(y-left/2-right/2)<.0001)
    for label,value,reference in [
        ('Ось окна к северу',(left+right)/2,.21),
        ('Ширина окна',left-right,2.50),
        ('Подоконник',datum+a('FrontLight_L_Jamb')[0],7.92),
        ('Вершина света',datum+apex,16.67),
        ('Порог',datum+a('Front_00_L_Jamb')[0],2.7),
        ('Верх двери',datum+a('Tympanum')[0],5.49),
        ('Карниз',datum+a('N_End')[1],14.85),
        ('Щипец',datum+a('WestGable')[1],23.97)]:
        check('Запад',label,value,'Повторить сверку с листом 04.',reference)
    skin=a('HallSkin1')
    angle=degrees(atan2(skin[1]-skin[0]-.13,a('HallSkin1',V)[1]))
    assert abs(angle-47)<.01,angle
    assert len([k for k in s.items if k.startswith('BellFace') and k.endswith('_2')])==8
    check('Игла','От гребня до вершины восьмерика без креста',
          a('BellFace0_2')[1]-a('Chancel1')[1],
          'Сохранить высоту не меньше подъёма ската хора.',a('Chancel1')[1]-a('C0_End')[1],'≥')
    check('Хор','Превышение конька над залом',a('Chancel1')[1]-a('HallSkin1')[1],
          'Оставить видимый из-за зала щипец.',1.,'≥')
    for key in ('West','Kitchen','Ref','East'):
        print('Ridge',key,round(a(key+'1')[1],3))
    assert len([k for k in s.items if k.startswith('Cell') and k.endswith('_Key')])==5
    assert len([k for k in s.items if k.startswith('R') and k.endswith('_Tie')])==24


if __name__=='__main__':run(c,inspect)
