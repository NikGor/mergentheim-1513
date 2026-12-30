"""Листы плана и сечений. Запускать обычным Python с numpy."""
import sys
sys.dont_write_bytecode = True
from layout import (LAND, PLAN, MOUTH, STATIONS, CROSS, PALETTE,
                    ZW, ZE, AXIS, CROSSINGS, ROWS, CUT_A, CUT_B, MARKET_KIND, ROAD_KIND,
                    RESERVES, PATCH, BANK, layers, channel, road, market, at, doors)
from water import ROUTES, profiles, datum, WETTE, DRAINS, WETTE_IN, WETTE_OUT
from sheet import Sheet, PAPER, INK, SOFT, RULE, BLUE, WATER, RUST


def num(x, n=2):
    return f'{x:.{n}f}'.replace('.',',').replace('-','−')


def city(d, project, box, detailed):
    xmin,zmin,xmax,zmax = box
    for layer in ('L40', 'L50', 'L70', 'L60'):
        for data in PLAN[layer]:
            v = data['subs'][0][0]
            key = data['id']
            if len(v)<3 or key == 'stadtflaeche':
                continue
            xs,zs = zip(*v)
            if min(xs)>xmax or max(xs)<xmin or min(zs)>zmax or max(zs)<zmin:
                continue
            path = [project(x,z) for x,z in v]
            if layer=='L60' and len(path)>6:
                d.line(path,INK,2)
            else:
                col = {'L40':'#ede7d7','L50':'#ded6c6','L60':'#8c6f5f','L70':'#bca694'}[layer]
                d.poly(path,'#c7d2c0' if key=='kirchhof' else col,
                       '#aa9e89' if detailed else 'none',.85)
                if layer=='L50' and detailed and len(data['subs'])>1:
                    d.line([project(*p) for p in data['subs'][1][0]],'#b4aa9a',1.25)


def plan():
    d=Sheet('01','Из переулка на рынок',
            'Вид сверху. Север вверху, x растёт на восток, z на юг. Штрих показывает путь воза. Бордовые метки обозначают пробные пороги C.')
    def f(x,z):
        return 52+(x+101)*14,188+(z-45)*14
    d.clip('plan',52,188,1696,546)
    city(d,f,(-102,44,21,85),True)
    lane = [(x, road(x)[0][0]) for x in STATIONS]+[(x,road(x)[-1][0]) for x in STATIONS[::-1]]
    square = [(market(z)[0][0],z) for z in ROWS]+[(market(z)[-1][0],z) for z in ROWS[::-1]]
    d.poly([f(*p) for p in lane],'#dfc398',SOFT)
    d.poly([f(*p) for p in square],'#ddd9ce',SOFT)
    for k in (0,-1):
        a,b = (k,k+1) if k==0 else (-2,-1)
        band = [(x,road(x)[a][0]) for x in STATIONS]+[(x,road(x)[b][0]) for x in STATIONS[::-1]]
        d.poly([f(*p) for p in band],'#efdcba',SOFT,.7)
    for i in [3,9]:
        d.line([f(x,road(x)[i][0]) for x in STATIONS],'#a77b51',3.9)
    d.line([f(x,z) for x,z in AXIS],BLUE,4.48)
    for idx in (3,9,14):
        d.line([f(market(z)[idx][0],z) for z in ROWS],BLUE,4.48)
    for x,intervals in CROSSINGS.items():
        d.line([f(x,80),f(x,51)],INK,13.44)
        d.line([f(x,80),f(x,51)],'#54a4ab',8.4)
        for z in (60,78):
            d.line([f(x,z),f(x,z-2)],INK,2.4,arrow=True)
        for a,b in intervals:
            d.rect(*f(x-BANK,a),13.44,(b-a)*14,PALETTE['Board'],INK)
    for i,side,x,z,e,h in doors():
        dx,dz=(14,4) if side in 'NS' else (4,14)
        a,b=f(x,z)
        d.rect(a-dx/2,b-dz/2,dx,dz,PALETTE['Sill'])
    a,b=f(*CROSS)
    d.dot(a,b,13,PAPER,RUST,1.8)
    d.line([(a-8,b),(a+8,b)],RUST,3)
    d.line([(a,b-8),(a,b+8)],RUST,3)
    d.text(a-16,b-20,'1382',17,RUST,'middle',True)
    d.line([f(*p) for p in AXIS]+[f(11,70.25)],INK,1.9,'9 6',True)
    for x in [-95,-35,MOUTH]:
        d.line([f(x,road(x)[0][0]),f(x,78.5)],SOFT,1,'4 4')
        d.text(*f(x,80.25),'x '+num(x,0 if x!=MOUTH else 1),16,INK,'middle')
    d.dim(f(-95,0)[0],f(-35,0)[0],f(0,77.9)[1],'60,00 м по x')
    d.dim(f(-35,0)[0],f(MOUTH,0)[0],f(0,77.9)[1],'13,90 м')
    for x,z in [(CUT_A,56),(CUT_A,70)]:
        d.dot(*f(x,z),14,RUST)
        d.text(f(x,z)[0],f(x,z)[1]+6,'А',17,PAPER,'middle',True)
    d.line([f(CUT_A,57),f(CUT_A,69)],RUST,2,'4 3')
    d.line([f(-20, CUT_B),f(-12, CUT_B)],RUST,2.5)
    for x in (-20.75,-11.25):
        d.dot(*f(x,CUT_B),11,RUST)
        d.text(f(x,CUT_B)[0],f(x,CUT_B)[1]+5,'Б',14,PAPER,'middle',True)
    d.rect(*f(PATCH[0],PATCH[2]),(PATCH[1]-PATCH[0])*14,(PATCH[3]-PATCH[2])*14,'none',RUST,2)
    d.text(*f(-76,51),'Ochsengasse',23,INK,'middle',True)
    d.text(*f(-43.8,58.4),'Двор',18,INK,'middle',True)
    d.text(*f(-43.8,60),'Berlichingen',17,INK,'middle')
    d.text(*f(-5.4,64),'Markt',23,INK,'middle',True)
    for x in (ZW,ZE):
        d.text(*f(x,49.75),'x '+num(x,1),16,WATER,'middle',True)
    d.line([f(-98,51),f(-98,47.5)],INK,2.7,arrow=True)
    d.text(*f(-96.9,48.6),'С',18,INK,'start',True)
    d.close()
    d.rect(52,188,1696,546,'none',RULE)
    for i,(label,col) in enumerate([('Грунт, гравий','#dfc398'),('Мощение C','#d5d0c4'),('Грязный лоток',BLUE),
                                    ('Ручей B',WATER),('Переезд C',PALETTE['Board']),('Порог C',PALETTE['Sill'])]):
        x=54+i*245
        d.rect(x,761,27,13,col)
        d.text(x+38,774,label,18)
    d.line([(1560,774),(1700,774)],INK,3)
    d.text(1630,764,'10 м',16,INK,'middle')
    d.note(52,843,'01   Свободная середина',
           'Ширина по z падает от '+num(road(-95)[-1][0]-road(-95)[0][0])+' м до 4,30 м.',
           'Из них два края по 0,90 м остаются пешим.',
           'Лоток в оси и колеи по обе стороны.',
           'Устье по плану восточнее x −35.')
    d.note(629,843,'02   Два разных потока',
           'Грязь с дороги уходит к x −17,50.',
           'Водотоки у домов идут на север.',
           'Съёмный настил для воза длиной 4 м',
           'вдоль русла. Мостки у дверей по 1,20 м.')
    d.note(1210,843,'03   Что оставлено свободным',
           'Под крест 1382 года резерв у (−4, 57).',
           'На Б–Б красная рамка выделяет узел',
           'для разборки на листе 04. Имена домов',
           'показывают место, без поздних фасадов.')
    d.save('plan','L40, L50, L70  •  Участок по плану города. Камень на площади, пороги и открытые желоба — гипотеза C.')


def sections():
    d=Sheet('02','Дорога, лоток и переезд',
            'Разрезы по координатам плана. Числа над сечениями — отметки h в метрах от нуля макета. Шкала высоты увеличена только на А–А.',1250)
    d.text(52,203,'А–А    /    Переулок при x −65    ·    слева север    ·    высота × 2,5',24,INK,bold=True)
    d.text(52,696,'Б–Б    /    Западная ветвь при z 68,75    ·    слева запад    ·    обе оси в одном масштабе',24,INK,bold=True)
    def cut(q,roles,x0,x1,scale,sy,y0,ref,second=False):
        X=lambda u: 70+(u-x0)*scale
        Y=lambda h: y0-(h-ref)*sy
        bottom=Y(ref-.35 if not second else ref-.735)
        d.clip('cut'+str(int(second)),70,y0-122,(x1-x0)*scale,bottom-y0+122)
        for (u,l),(v,r),kind in zip(q,q[1:],roles):
            if v<=x0 or u>=x1:
                continue
            if kind=='Channel':
                for role,a,b,low,high in channel(CUT_B,ZW):
                    d.rect(X(a),Y(high),(b-a)*scale,(high-low)*sy,PALETTE[role],INK,1.4)
                continue
            for role,lo,hi in layers(kind):
                d.poly([(X(u),Y(l-lo)),(X(v),Y(r-lo)),(X(v),Y(r-hi)),(X(u),Y(l-hi))], PALETTE[role],INK,.9)
        d.close()
        if not second:
            d.dim(X(x0),X(x0+.9),263,'0,90')
            d.dim(X(x0+.9),X(x1-.9),263,'5,18 м между полосами')
            d.dim(X(x1-.9),X(x1),263,'0,90')
            d.dim(X(q[3][0]),X(q[9][0]),315,'колея 1,58')
            for i in [0,3,6,9,12]:
                v,h=q[i]
                d.line([(X(v),Y(h)-4),(X(v),Y(h)-36)],SOFT)
                d.text(X(v),Y(h)-45,'+'+num(h,3),17,INK,'middle' if i in (3,6,9) else ('end' if i else 'start'),True)
            for u,dx in [(x0+1.25,1.0),(x1-1.25,-1)]:
                d.line([(X(u),Y(at(q,u)) -20),(X(u+dx),Y(at(q,u+dx))-20)],INK,2,arrow=True)
                d.text(X(u+dx/2),Y(at(q,u))-34,'2 %',18,INK,'middle',True)
            d.text(X(63.05),bottom+30,'Средний лоток 0,32 м    /    врезка 24 мм',18,BLUE,'middle',True)
            d.note(1340,276,'Край у дома',
                   'Скос порога на 32 мм.',
                   'Сухая полоса без ступени',
                   'к проезду. Колея ниже на 2 мм.')
            d.note(1340,449,'Под колесом',
                   '70 мм уплотнённого верха,',
                   '130 мм мелкого гравия.',
                   'Срез грунта условный.')
        else:
            d.dim(X(ZW-BANK),X(ZW+BANK),767,'0,96')
            d.dim(X(-17.66),X(-17.34),767,'0,32')
            for u,h in [(-18.10,at(q,-18.10)),(-17.5,at(q,-17.5)),(ZW,datum(CUT_B)+.012),(-15.06, at(q,-15.06))]:
                d.line([(X(u),Y(h)-2),(X(u),Y(h)-40)],SOFT)
                d.text(X(u),Y(h)-48,'+'+num(h,3),17,INK,'middle',True)
            d.dim(X(ZW-.30),X(ZW+.30),Y(ref-.21),'0,60')
            d.text(X(ZW),Y(ref-.298),'h '+num(ref-.348,3),16,INK,'middle')
            d.text(X(-17.5),bottom+32,'Лоток для грязной воды',18,BLUE,'middle',True)
            d.text(X(ZW),bottom+32,'Дно ручья',18,WATER,'middle',True)
            d.note(1340,761,'Разобрать сверху',
                   'Плаха 100 мм. Концы на 180 мм',
                   'лежат на камне с каждой стороны.',
                   'Просвет под доской 260 мм.',
                   'Открытый участок глубже на 100 мм.')
            d.note(1340,939,'Под мостовой',
                   'Камень 140, песок 60, гравий 160 мм.',
                   'В лотке плита 95 на песке 60 мм.',
                   'Щека держит боковую засыпку.',
                   'Старые уровни улицы неизвестны.')
    q=road(CUT_A)
    cut(q,ROAD_KIND,q[0][0],q[-1][0],173,432.5,445,q[6][1])
    d.line([(52,649),(1748,649)],RULE)
    cut(market(CUT_B),MARKET_KIND,-18.4,-14.65,324,324,850,datum(CUT_B),True)
    for j,(k,t) in enumerate([('Soil','Грунт'),('Gravel','Гравий'),('Bedding','Песок'),('Paving','Камень'),
                              ('Rill','Лоток'),('Bed','Дно'),('Cheek','Щека'),('Board','Плаха')]):
        x=55+j*213
        d.rect(x,1144,25,14,PALETTE[k])
        d.text(x+34,1158,t,18)
    d.save('sections','C  •  Сечения по узлам остова. А–А по z, Б–Б по x. Размеры в метрах, если не указано иное.')


def water():
    d=Sheet('03','От южных ворот к северным',
            'B — направление по Ba 20 и Zeller, рис. 13. C — линия на плане 1513 года, профили, слияние, сечение и прохождение под проездом.',1240)
    f=lambda x,z:(300+x*2.08, 700+z*2.08)
    d.clip('town',52,187,492,959)
    city(d,f,(-120,-249,121,215),False)
    for branch in ROUTES:
        d.line([f(*q) for q in branch],WATER,4)
        for a,b in zip(branch,branch[1:]):
            if a[1] in (156,144,80,0,3,-78,-85,-173,-95,-106):
                d.line([f(*a),f((a[0]+b[0])/2,(a[1]+b[1])/2)],INK,2.1,arrow=True)
    for branch,z,_,_ in RESERVES:
        x=at([(b,a) for a,b in reversed(branch)],z)
        d.rect(f(x,z)[0]-6,f(x,z)[1]-4,12,8,RUST)
    d.poly([f(*q) for q in WETTE],WATER,INK,.8)
    for branch in DRAINS:
        d.line([f(*q) for q in branch],RUST,2)
    for branch in (WETTE_IN,WETTE_OUT):
        d.line([f(*q[:2]) for q in branch],WATER,2)
    d.text(*f(-30,150),'Wette',16,INK,'end',True)
    d.rect(*f(-95,51),107*2.08,29*2.08,'none',RUST,2)
    for x,z,label,X,Y in [(45,-231.5,'Hadertor',83,224), (-19,-143,'Слияние',74,361),
                          (25,-85,'St. Johannes',382,509),(-25.43,-33,'Mühlwehr',68,601),
                          (16.53,-5,'Burg',416,655),(-16,70.25,'Проба',95,831),
                          (-9.25,182,'Разделение',64,1032),(-10,190.5,'Oberes Tor',370,1127)]:
        a,b=f(x,z)
        d.line([(a,b),(X+46,Y-5)],INK,1)
        d.dot(a,b,3.8,RUST)
        d.rect(X-5,Y-19,len(label)*11.8+8,26,PAPER)
        d.text(X,Y,label,17,INK,bold=True)
    d.close()
    d.rect(52,187,492,959,'none',RULE)
    d.text(54,1168,'Север вверху',16,SOFT)
    d.line([(378,1161),(482,1161)],INK,3)
    d.text(494,1167,'50 м',16,SOFT)
    X=lambda z: 670+(197-z)*2.33
    Y=lambda h: 483-h*78
    d.text(603,216,'Сечение по ходу воды    /    проекция на z, м',24,INK,bold=True)
    for h in (2,1,0,-1):
        d.line([(655,Y(h)),(1710,Y(h))],RULE)
        d.text(642,Y(h)+5,'h '+num(h,0),16,SOFT,'end')
    beds=profiles(LAND)
    for i,(branch,heights) in enumerate(zip(ROUTES,beds)):
        ground=LAND.boden(branch)
        for field,col in ((ground,'#84634c'),(heights,WATER)):
            d.line([(X(z),Y(q)) for (x,z),q in zip(branch,field)],col,3,
                   '8 6' if i==2 else '')
    for z,label in [(190.5,'Юг'),(70.25,'Ochsengasse'),(-74,'Церковь'),(-143,'Слияние'),(-231.5,'Север')]:
        d.line([(X(z),261),(X(z),650)],SOFT,1,'4 6')
        d.text(X(z),684,label,17,INK,'middle',True)
        d.text(X(z),708,'z '+num(z,2 if z==70.25 else 1),16,SOFT,'middle')
    for x,col,label,dash in [(914,'#84634c','Земля в узлах DGM',''),(1237,WATER,'Дно, запад',''),(1466,WATER,'Дно, восток','8 5')]:
        d.line([(x,265),(x+50,265)],col,4,dash)
        d.text(x+64,271,label,17,INK)
    d.text(600,783,'Под башней    /    в осях ворот',24,INK,bold=True)
    for x,t in [(605,'Центр (x, z)'),(925,'Земля'),(1070,'Дно'),(1225,'Под плахой'),(1430,'Перепад')]:
        d.text(x,834,t,17,SOFT,bold=True)
    for k,j in [(0,2),(3,-3)]:
        x,z=ROUTES[k][j]
        h=LAND.boden([(x,z)])[0]
        bed=beds[k][j]
        y=873 if not k else 915
        for a,t in [(605,f'({num(x,0)}  /  {num(z,1)})'),(925,num(h,3)),(1070,num(bed,3)),
                    (1225,num(bed+.26,3)),(1430,'земля 3,470 м' if not k else 'дно '+num(beds[0][2]-bed,3)+' м')]:
            d.text(a,y,t,20,WATER if a==1070 else INK,bold=a==1070)
    d.line([(603,940),(1748,940)],RULE)
    d.note(603,985,'Вход и выпуск',
           'Под настилом по 0,60 × 0,26 м в свету.',
           'Нужны съём и доступ к решёткам.',
           'У моста сбоку, торец дна на −2,083 м.',
           'Минимальное падение дна задано 1,5 ‰.')
    d.note(1170,985,'Предел расчёта',
           'Излив в ров C. Подпор пока не проверен.',
           'Сечение не доказывает расход ручья.',
           'Через Burggasse и Mühlwehrgasse показан',
           'резерв проезда, по 4 м вдоль русла.')
    d.save('water','Центры ворот по L60. Рабочая высота относительно 206,004 м. Схема Zeller относится к городу около 1200 года.')


if __name__ == '__main__':
    plan()
    sections()
    water()
