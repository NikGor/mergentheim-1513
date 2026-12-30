"""Листы с привязкой к сохранённым сетям и координатам камер."""
from pathlib import Path
import json
import sys
import cairo
from paper import Sheet, PAPER, INK, MUTED, HAIR, PALE, TEAL, RED, GOLD, OCHRE
from spec import BACK, FRONT

TEMP=Path(sys.argv[1])
PALETTE={'support':'638F98','pin':'C34720','hub':'B9743E','iron':'36474F','rim':'DFB268',
         'spoke':'D5924A','board':'C79763','bow':'277C79','cloth':'CEC5AE'}


def cut(s,rows,origin,k,ghost=False,select=lambda name:True):
    x,y=origin
    for ob in rows:
        if not select(ob['id']):
            continue
        c=s.c
        c.save()
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        for pts in ob['paths']:
            c.move_to(x+k*pts[0][0],y-k*pts[0][1])
            for px,py in pts[1:-1]:
                c.line_to(x+k*px,y-k*py)
            c.close_path()
        edge=TEAL if ob['role']=='cloth' else INK
        s.shape('E9E8DF' if ghost else PALETTE[ob['role']], 'ADBBB8' if ghost else edge,
                .85 if ghost else 1.65)
        c.restore()


def sections():
    rows=json.loads((TEMP/'cuts.json').read_text())
    s=Sheet('02','Сечения собранного воза','По треугольникам Blender  ·  отметки в метрах',2760,1910)
    s.rule(60,246,1620,'А–А    Вдоль рамы  /  Y ≈ 0')
    s.rule(1805,246,895,'Б–Б    По передней оси  /  X ≈ +1,12')
    k=246
    ax,bx,y=581,2242,1035
    x=lambda w: ax+w*k
    z=lambda w: y-w*k
    for lo,hi in ((80,1719),(1815,2678)):
        for t in (0,.59,1.075,1.341,2.075):
            s.line([(lo,z(t)),(hi,z(t))],HAIR,1.6 if t else 3,dash=(12,7) if t else ())
    for q in (BACK,FRONT):
        s.line([(x(q),z(1.0)),(x(q),z(-.11))],MUTED,1,dash=(14,5,3,5))
    s.line([(bx,z(2.84)),(bx,z(-.11))],MUTED,1,dash=(14,5,3,5))
    cut(s,rows['C'],(ax,y),k,True,lambda id:'Near' in id)
    cut(s,rows['A'],(ax,y),k)
    cut(s,rows['B'],(bx,y),k)
    for t,label in ((2.075,'+2,075'),(1.341,'+1,341'),(1.075,'+1,075'),(.59,'+0,590'),(0,'0,000')):
        s.text(2675,z(t)-8,label,22,MUTED,'right')
    s.dim(x(BACK),x(FRONT),1080,'2,240')
    s.dim(bx-1.03*k,bx+1.03*k,1080,'2,060')
    s.text(637,460,'Открытая корзина',28,TEAL,'mid',True)
    s.line([(427,450),(x(-1.55),z(2.055))],TEAL,2)
    s.text(628,539,'Груз через настил передаёт вес',25,MUTED,'mid')
    s.text(628,580,'на поперечины, слеги и оси.',25,MUTED,'mid')
    s.text(1152,545,'Плетение',31,INK,bold=True,serif=True)
    s.text(1152,591,'Прутья огибают стойки.',24,MUTED)
    s.text(1152,627,'Два обода стягивают плетень.',24,MUTED)
    s.line([(1130,539),(1045,539),(x(1.54),z(2.055))],TEAL,2)
    s.circle(x(1.54),z(2.055),5,TEAL)
    s.text(1138,751,'Дышло',30,INK,bold=True,serif=True)
    s.line([(1242,768),(1286,z(.618))],TEAL,2)
    s.text(1920,500,'Обод',23,TEAL,'right',True)
    s.line([(1933,492),(2020,492),(bx-k*.626,z(2.05))],TEAL,2)
    s.text(1835,702,'Жердь',23,GOLD,bold=True)
    s.line([(1907,695),(bx-k*.56,z(1.40))],GOLD,2)
    s.circle(bx-k*.79,z(.59),58,None,RED,2)
    s.tag(bx-k*.79-60,z(.59)-47,'1')
    s.circle(bx,z(.73),79,None,RED,2)
    s.tag(bx+61,z(.73)+63,'2')
    s.rule(60,1176,1180,'1    Ступица и чека')
    s.rule(1330,1176,1370,'2    Путь шкворня')
    # Обе врезки — фрагменты того же сечения Б, без изменения посадки.
    for left,right,origin,scale in [(60,724,(1405,2300),1270),(1330,2080,(1701,2104),816)]:
        s.c.save()
        s.c.rectangle(left,1222,right-left,525)
        s.c.clip()
        cut(s,rows['B'],origin,scale)
        s.c.restore()
    def note(x,y,title,body):
        s.text(x,y,title,30,INK,bold=True,serif=True)
        for i,t in enumerate(body):
            s.text(x,y+47+i*35,t,23,MUTED)
    note(766,1301,'Железо снаружи',[
          'Сначала снять чеку и шайбу.',
          'Колесо сходит наружу целиком.',
          'Шейка Ø100, отверстие Ø104 мм.'])
    note(766,1535,'Проверка хода',[
          'До шайбы остаётся 2 мм.',
          'Чеку вынуть вверх и только',
          'потом снять шайбу.'])
    note(2110,1301,'Сверху вниз',[
          'Продольный брус, поперечина,',
          'сменный пятник, поворотная',
          'подушка, передняя ось.'])
    note(2110,1535,'Разборка',[
          'Снять чеку, нижнюю шайбу',
          'и среднюю доску. Вытянуть',
          'шкворень вверх на 509 мм.'])
    s.save('sections','Светлым показана проекция среза колёс на А–А. Красным выделены съёмные детали. Узлы внизу увеличены.')


def render(s,name,x,y,w,h):
    tx,ty,k=s.image(TEMP/(name+'.png'),x,y,w,h)
    coords=json.loads((TEMP/(name+'.json')).read_text())
    def mark(label,key,dx,dy):
        a,b=coords[key]
        a,b=tx+a*k,ty+b*k
        s.line([(a,b),(a+dx,b+dy)],PAPER,5)
        s.line([(a,b),(a+dx,b+dy)],TEAL,2)
        s.circle(a,b,5,TEAL,PAPER,2)
        s.tag(a+dx,b+dy,label)
    return mark


def exploded():
    s=Sheet('03','Как собрать воз','Разнесённый остов  ·  307 деталей  ·  два разбора в одном файле',3370,2250)
    s.rule(60,243,1858,'I    От осей до плетня')
    s.rule(2000,243,1307,'II    Заднее колесо  /  диаметр 1,24 м')
    s.line([(1960,229),(1960,2116)],HAIR,2)
    mark=render(s,'Assembly',-22,283,1890,1850)
    for i,(name,dx,dy) in enumerate((
        ('RearAxle',-116,-39),('Kingpin',-88,30),('NearRear_Hub',-97,109),
        ('NearRear_Key',-32,-67),('Pole',10,-132),('Plank_3',48,83),
        ('PoleRail_-1',-103,-56),('Stake_18',-91,-28),('Weave_19',86,-101)),1):
        mark(str(i),'SM_02_Wagon_'+name,dx,dy)
    labels=[
        ('Две оси','Подвести козлы, положить оси.'),
        ('Шкворень','Связать передок с рамой.'),
        ('Колёса','Надвинуть на шейки осей.'),
        ('Шайбы и чеки','Запереть снаружи, убрать козлы.'),
        ('Дышло','Соединить с передней осью.'),
        ('Настил','Положить доски на поперечины.'),
        ('Жерди','Закрепить на наружных опорах.'),
        ('Стойки','Расставить между ободами.'),
        ('Плетень','Чередовать ряды на стойках.'),
    ]
    for j,(title,line) in enumerate(labels):
        y=402+j*141
        s.tag(1360,y-10,str(j+1))
        s.text(1403,y,title,33,INK,bold=True,serif=True)
        s.text(1403,y+42,line,24,MUTED)
    s.text(1420,1724,'Проверить ход с поперечинами.',24,RED,bold=True)
    s.text(1195,2082,'Козлы показаны только здесь.',23,MUTED)
    m=render(s,'Wheel',2040,284,1230,1204)
    for j,(name,dx,dy) in enumerate((('Hub',-20,84),('Spoke_02',-25,-91),
                                     ('Felloe_03',-78,-15),('Shoe_02',-83,3),
                                     ('Nail_01_3',-90,-10))):
        m('АБВГД'[j],'SM_03_Wagon_NearRear_'+name,dx,dy)
    for j,(id,title) in enumerate((('А','Ступица с двумя кольцами'),('Б','12 спиц с плечиками'),
                                   ('В','6 косяков, по две спицы'),('Г','6 железных шин'),
                                   ('Д','По четыре гвоздя на шину'))):
        x=2036+681*(j//3)
        y=1532+61*(j%3)
        s.tag(x,y-8,id)
        s.text(x+42,y,title,26,INK,bold=True)
    s.rule(2000,1754,1307,'III    Улика Q01  /  съёмная шина')
    s.image(TEMP/'Patch.png',1985,1832,780,253)
    s.text(2780,1864,'Два шва',32,RED,bold=True,serif=True)
    for j,sentence in enumerate(('На месте вставки видны','два косых шва. На схеме','сменная дуга выделена','красным. Это вымысел F.')):
        s.text(2780,1911+37*j,sentence,25,MUTED)
    s.save('exploded','В Blender кадр 1 показывает сборку, кадр 100 — разнос. Номера указывают порядок монтажа. Траектории на листе условны.')


def street():
    s=Sheet('04','Уличная утварь','Девять конструкций  ·  размеры в метрах  ·  реконструкция C',2800,1910)
    s.rule(60,241,1850,'I    Остов в одном масштабе')
    s.rule(1980,241,758,'II    Как поставить')
    m=render(s,'Street',20,272,1920,1150)
    items=[('Barrel_Head_1',78,100,'Бочка','18 клёпок, 6 обручей, два днища.'),
           ('Well_Crank',-65,-115,'Колодец','Горловина, опоры, вал, ворот и ведро.'),
           ('Stall_Leaf_3',-206,-33,'Прилавок-ставня','Нижняя створка лежит на подкосах.'),
           ('Bench_Seat',-55,109,'Скамья','Две щеки стянуты нижней связью.'),
           ('Ladder_Rung_3',-102,-13,'Лестница','Серым показан упор вместо стены.'),
           ('Wood_Billet_4_2',-146,-31,'Поленница','40 поленьев на двух лежнях.'),
           ('Trough_Shell',-42,134,'Корыто','Долблёный жёлоб на двух опорах.'),
           ('Walk_Board_02',115,-92,'Пеший мосток','6 досок, полоса прохода 1,20 м.'),
           ('Cart_Board_05',169,66,'Проезд через ручей','20 досок, полоса проезда 4,00 м.')]
    for j,(key,dx,dy,title,desc) in enumerate(items):
        m(str(j+1),'SM_'+key,dx,dy)
        y=345+126*j
        s.tag(2005,y-10,str(j+1))
        s.text(2052,y,title,30,INK,bold=True,serif=True)
        s.text(2052,y+41,desc,24,MUTED)
    s.rule(60,1451,2677,'III    Stadtbach  /  сечение поперёк жёлоба у Ochsengasse')
    # Размеры исходят из образца, камень внизу — только граница смежной задачи.
    from spec import CHANNEL,BANK,THICK
    k,x,y=602,526,1538
    for side in (-1,1):
        lo=x+k*(CHANNEL/2 if side==1 else -CHANNEL/2-BANK)
        s.rect(lo,y+THICK*k,k*BANK,(.36-THICK)*k,'D2C9B6',INK)
    s.rect(x-k*CHANNEL/2,y+THICK*k,k*CHANNEL,(.36-THICK)*k,PALE)
    s.rect(x-k*(CHANNEL/2+BANK),y,k*(CHANNEL+2*BANK),k*THICK,OCHRE,INK)
    for side in (-1,1):
        s.rect(x+(side*.265-.031)*k,y+THICK*k,.062*k,.048*k,TEAL,INK)
        s.rect(x+(side*.265-.007)*k,y,.014*k,(THICK+.043)*k,RED)
    s.dim(x-k*CHANNEL/2,x+k*CHANNEL/2,y+THICK*k+102,'0,60')
    s.dim(y+THICK*k,y+.36*k,888,'0,26',15,True)
    s.line([(90,y),(x-k*(CHANNEL/2+BANK),y)],INK,3)
    s.line([(x+k*(CHANNEL/2+BANK),y),(962,y)],INK,3)
    s.text(1037,1567,'Уличная отметка',31,INK,bold=True,serif=True)
    for j,line in enumerate(('Доска в выборке 100 мм опирается на камень по 180 мм.',
                             'Две планки под настилом удерживают его от сдвига.',
                             'От планки до камня 4 мм, до дна 212 мм.')):
        s.text(1037,1621+45*j,line,24,MUTED)
    s.text(2010,1567,'Привязка на плане',31,INK,bold=True,serif=True)
    for j,line in enumerate(('Два экземпляра проездного настила.','X = −16 и +7,6 м, Z = 70,25 м.','По ширине перепад 23 мм.')):
        s.text(2010,1621+45*j,line,24,MUTED)
    s.save('street','Серый цоколь колодца обозначает объём. Схема перехода дана без кладки, труб и заборных устройств.')


if __name__=='__main__':
    sections()
    exploded()
    street()
