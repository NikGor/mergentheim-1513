"""Каков остаток работ и как узел у бани занимает свободное место L40."""
import numpy as np
import shapely as geo
from sheet import Sheet, INK, SOFT, RULE, BLUE, WATER, RUST, GREEN, PAPER
from classes import partition
from layout import OUTLINES
from draw import num, city
from water import WEST, WETTE, WETTE_IN, WETTE_OUT, WETTE_H, WETTE_FLOOR
from clearance import POND_WAY
from runoff import CACHE
from stadtaufbau.geometry import Surface


GROUPS=[
    ('sample','#b94d2f','Образец в L40'),
    ('gate','#674957','У ворот'),
    ('crossing','#c38426','Поперечные связи'),
    ('water',WATER,'Вдоль ручьёв'),
    ('market','#dcb466','Рынок'),
    ('lane','#b5c5a1','Широкая часть'),
    ('edge','#789175','Края и сужения')
]


def overview(d):
    region,groups=partition()
    d.text(52,211,'Разбивка остатка  /  L40',25,INK,bold=True)
    d.text(931,211,num(region.area,3)+' м²',24,INK,'end',True)
    def f(x,z):
        return 497+1.79*x,686+1.79*z
    d.poly([f(*q) for q in OUTLINES['stadtflaeche']],'#e8e2d5',RULE,1)
    for i,(tag,fill,label) in enumerate(GROUPS):
        for poly in geo.get_parts(groups[tag]):
            if poly.area<.02:
                continue
            path=''
            for ring in [poly.exterior,*poly.interiors]:
                path+='M'+' '.join('%.2f,%.2f'%f(*pt) for pt in ring.coords)+'Z'
            d.xml.append(f'<path d="{path}" fill-rule="evenodd" fill="{fill}" stroke="none"/>')
        x=54+443*(i//4)
        y=1092+39*(i%4)
        d.rect(x,y-17,21,21,fill)
        d.text(x+34,y,label,18,INK)
        d.text(x+384,y,num(groups[tag].area,2),18,INK,'end',True)
    # Граница L40 обрезает подъезд снаружи южных ворот.
    d.line([(894,303),(894,250)],INK,2,arrow=True)
    d.text(894,330,'N',17,INK,'middle',True)
    for x,z,label,X,Y in [(-16,70.25,'Переезд',202,770),(-22,148,'Wette',611,1004),(45,-231.5,'Hadertor',282,265)]:
        a,b=f(x,z)
        d.line([(a,b),(X,Y-7)],INK,1.3)
        d.dot(a,b,6,RUST,PAPER,2)
        dx=-7 if X<a else 7
        d.rect(X-120 if X<a else X,Y-22,120,28,PAPER)
        d.text(X+dx,Y,label,19,INK,'end' if X<a else 'start',True)
    d.line([(502,1197),(681,1197)],INK,3)
    d.text(700,1203,'100 м',18,SOFT)
    d.note(52,1270,'Резерв проезда 3,65 м',
           'В широкую часть входит область, куда помещается круг радиусом 1,825 м.',
           'Для колеса проверь траекторию. Между двумя пятнами может остаться узкий ход.')


def pond(d):
    d.text(996,211,'Верхняя баня  /  западный въезд',25,INK,bold=True)
    def f(x,z):
        return 999+(x+32)*35,264+(z-138.5)*35
    d.clip('bath',994,247,748,675)
    city(d,f,(-32,138,-10,158),True)
    lane=geo.LineString(POND_WAY)
    d.poly([f(*p) for p in lane.buffer(1.825,cap_style='flat').exterior.coords],'#d2dec4',GREEN)
    d.line([f(*p) for p in POND_WAY],GREEN,2,'10 5')
    d.line([f(*p) for p in WEST],INK,34)
    d.line([f(*p) for p in WEST],'#a0c9cb',21)
    d.poly([f(*p) for p in WETTE],'#a0c9cb',WATER,2)
    for channel in (WETTE_IN,WETTE_OUT):
        pts=[f(*p[:2]) for p in channel]
        d.line(pts,'#ab7846',13)
        d.line(pts,INK,2.4,arrow=True)
    d.line([f(*p) for p in WETTE[4:6]],'#674957',7)
    d.line([f(-25.9,154.65),f(-15.9,154.65)],INK,1.7,'6 4',True)
    d.text(*f(-20.9,155.43),'Проход у бани',17,INK,'middle',True)
    d.text(*f(-21.3,146.48),'Wette',24,WATER,'middle',True)
    d.text(*f(-21.3,147.44),'65,29 м²',18,WATER,'middle')
    d.text(*f(-21.8,157.21),'Obere Badstube',19,INK,'middle',True)
    d.text(*f(-21.5,141.98),'Перелив',18,RUST,'middle',True)
    d.text(*f(-16.8,151.32),'Подвод',17,RUST,'middle',True)
    d.line([f(-30,148.20),f(-13.5,148.20)],BLUE,1.8,'6 5')
    for x in (-30,-13.5):
        d.dot(*f(x,148.2),11,BLUE)
        d.text(*f(x,148.36),'В',14,PAPER,'middle',True)
    d.close()
    d.text(996,978,'В–В  /  рельеф по COL при z 148,20',22,INK,bold=True)
    with np.load(CACHE/'pond.npz') as data:
        land=Surface(data['COL'][:,:,:3][:,:,[0,2,1]])
    x=np.linspace(-28.5,-14.53,640)
    h=np.array([land.height([v,148.20]) for v in x])
    X=lambda u:1011+(u+28.5)*51
    Y=lambda v:1263-v*187
    pts=[(X(u),Y(v)) for u,v in zip(x,h)]
    d.poly([(X(x[0]),1263),*pts,(X(x[-1]),1263)],'#d9ba94',RULE,1)
    under=[p for p in pts if p[1]>=Y(WETTE_H)]
    d.poly(under,'#a0c9cb',WATER,1)
    d.line(pts,INK,2)
    d.text(1020,1023,'Запад',17,SOFT)
    d.text(X(-21.5),Y(WETTE_H)-12,'Вода +'+num(WETTE_H,3),17,WATER,'middle',True)
    d.text(X(-21.5),Y(WETTE_FLOOR)+31,'Дно +'+num(WETTE_FLOOR,3),17,INK,'middle',True)
    d.line([(X(-24.9),Y(.875)),(X(-24.9),Y(.26))],RUST,1,'4 3')
    d.text(X(-24.9),Y(.12),'Урез воды',16,RUST,'middle')
    d.text(1000,1302,'Спуск с запада. На южной стороне за досками резкий свал.',18,SOFT)
    d.text(1000,1329,'Разрез по вырезу земли. Высоты увеличены в 3,67 раза.',18,SOFT)


if __name__=='__main__':
    d=Sheet('','Где можно проехать и где нужен настил',
            'Рабочие контуры C. Север вверху. Семь классов делят землю между кварталами без повторного счёта. Справа измерения у пруда.',1436)
    d.line([(964,191),(964,1344)],RULE)
    overview(d)
    pond(d)
    d.save('district','Условные классы определяют порядок укладки. Карту датированных покрытий города они не заменяют.')
