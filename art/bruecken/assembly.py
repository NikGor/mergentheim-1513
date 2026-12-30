"""Одна автономная взрыв-схема. Выноски попадают в проекции деталей сохранённого Blender."""
import json
import sys
import base64
import struct
import zlib
from pathlib import Path
import numpy as np
from sheets import Page,INK,RUST,SEA,PAPER,LIGHT
from layout import L

work,dest=map(Path,sys.argv[1:3])
photos=work/'plates'
cameras=json.loads((photos/'views.json').read_text())
meshes={name[:2]:v for name,v in json.loads((work/'geometry.json').read_text()).items()}
g=Page('04','Как держится переправа','Взрыв-схема   /   от подошвы к проезду',2740,2140)
g.out[0]=g.out[0].replace('<svg ', '<svg xmlns:xlink="http://www.w3.org/1999/xlink" ')
views={}


def pack_png(path):
    """Сохранить пиксели и профиль цвета. Исключить служебные подписи Blender с путём файла."""
    data=path.read_bytes()
    buf=data[:8]
    stream=[]
    pos=8
    while pos<len(data):
        size,kind=struct.unpack_from('>I4s',data,pos)
        end=pos+12+size
        if kind==b'IDAT':
            stream.append(data[pos+8:end-4])
        elif kind==b'IEND':
            block=b'IDAT'+zlib.compress(zlib.decompress(b''.join(stream)),9)
            buf+=struct.pack('>I',len(block)-4)+block+struct.pack('>I',zlib.crc32(block))
            buf+=data[pos:end]
        elif kind in (b'IHDR',b'cICP',b'iCCP',b'sRGB',b'gAMA',b'cHRM'):
            buf+=data[pos:end]
        pos=end
    return base64.b64encode(buf).decode('ascii')


def plate(key,x,y,w):
    cam=cameras[key]
    h=w*cam['height']/cam['width']
    data=pack_png(photos/(key+'.png'))
    views[key]=(x+w/2,y+h/2,max(w,h)/cam['scale'])
    g.out.append(f'<image x="{x}" y="{y}" width="{w}" height="{h}" xlink:href="data:image/png;base64,{data}"/>')
    return h


def project(key,point):
    x,y,f=views[key]
    c=cameras[key]
    a,b,_=np.array(c['matrix'])@point-c['center']
    return x+a*f,y-b*f


def center(key,name):
    return project(key,np.array(meshes[key][name]['v']).mean(0))


def lead(key,name,x,y,color=RUST):
    a,b=center(key,name)
    sign=1 if a>x else -1
    pts=[(x,y),(x+18*sign,y),(a-32*sign,b),(a,b)]
    g.path(pts,stroke=PAPER,width=4.5)
    g.path(pts,stroke=color,width=1.6)
    g.dot(a,b,PAPER,6.6)
    g.dot(a,b,color,4.6)


def caption(x,y,num,title,lines,color=RUST):
    g.rect(x,y-24,44,33,color)
    g.text(x+22,y,num,19,PAPER,'middle',True)
    g.text(x+61,y,title,22,INK,bold=True)
    for i,txt in enumerate(lines):
        g.text(x,y+40+30*i,txt,20)


def heading(x,y,text):
    g.text(x,y,text,23,INK,bold=True)


plate('01',59,138,1434)
g.text(67,196,'TAUBERBRÜCKE    /    ОТ ГОРОДА К ЧАСОВНЕ',17,SEA,bold=True)
g.text(72,473,'Въезд 17 м',19,bold=True)
g.text(1183,453,'Дальний устой',18,INK,bold=True)
lead('01','Abutment1',1320,429)
g.paragraph(1536,205,'Июль 1513 года',[
    'Мост стоит с XIV века. Ворота у часовни', 'закрывают дальний выход с 1510 года.',
    'Вода, берег и грунт сняты для осмотра.'],size=21)
g.paragraph(1536,356,'Как читать разборку',[
    'Большой вид показывает третий пролёт.', 'Зелёные детали справа нужны на стройке.',
    'Цифры дают порядок работ. Разнесение', 'служит для обзора и не задаёт путь груза.'],SEA,20)
g.rule(62,524,2078,524,INK,2)
g.rule(1311,558,1311,2029)
heading(62,582,'ОТ БЫКА P2 ДО БЫКА P3')
g.text(1264,581,'Вид с верховья   /   опоры под проездом',18,LIGHT,'end')
plate('05',490,612,753)
for a in (2,3):
    # Оси только в белых промежутках, чтобы не перечёркивать кладку.
    for h1,h2 in [(-11.5,-10.25),(-8.14,-7),(-4.3,-1.7),(1.2,3.8),(8.2,10.6),(11.35,13.3)]:
        g.path([project('05',(0,a*L/5,h)) for h in (h1,h2)],stroke=LIGHT,width=1.2,dash='6 5')


def main_label(y,num,title,lines,name):
    caption(65,y,num,title,lines)
    lead('05',name,439,y+19)


main_label(720,'07','Парапет и карман',[
    'На уступе над остриём человек', 'может пропустить воз. Стенка', 'возвращается к кромке у быка.'], 'P2_Breast')
main_label(899,'07','Скат и выпуск',[
    'От середины вода уходит к краям.', 'Внизу парапета оставлен проём.', 'Лоток выносит струю за щёку.'], 'S3_SpoutE')
main_label(1080,'06','Щёки и забутовка',[
    'Боковые стенки держат камень.', 'Пазухи заполняют слоями, следя', 'за равномерной нагрузкой.'], 'S3_HaunchW')
main_label(1285,'05','Свод',[
    'От двух пят кладку поднимают', 'по кружалам к замку. Показаны', 'два пояса клиньев и сердцевина.', 'Красным выделен замок.'], 'S3_E05')
main_label(1505,'03','Бык и ледорез',[
    'Тяжёлое тело стоит на цоколе.', 'Поток первым встречает нос.', 'Верх выступа можно переложить', 'отдельно от тела.'], 'P2_Nose')
main_label(1712,'02','Ростверк',[
    'На обрезанные головы ложатся', 'брусья, затем поперечины.', 'Сверху широкий ряд камня.'], 'P2_Tie3')
main_label(1901,'02','Сваи',[
    'Бабой копра дерево загоняют', 'в дно. Длина погружения в грунт', 'здесь задана условно.'], 'P2_Pile11')

heading(1356,582,'ДВА МОМЕНТА СТРОЙКИ')
plate('03',1355,629,360)
caption(1742,676,'01','Котлован',[
    'У второй опоры сомкнули', 'ограждение, обвязали', 'поясами, отчерпали воду.', 'Внутри уже видны брусья', 'первого основания.'],SEA)
g.rule(1356,948,2078,948)
caption(1359,1005,'04','Кружала и рабочий помост',[
    'Настил для каменщиков стоит на своих сваях.',
    'Под кружалами пары клиньев. Их отпустят после',
    'замыкания и выдержки свода. Смотрим с низовья.'],SEA)
plate('04',1419,1115,520)
g.text(2051,1387,'клинья',18,SEA,'end',True)
lead('04','Wedge1_2b',1960,1380,SEA)
g.rule(1356,1556,2078,1556)
plate('07',1355,1590,232)
caption(1629,1657,'08','Thorhäuslein',[
    'Опоры несут обвязку, затяжки', 'удерживают стропила попарно.',
    'Створки навешивают у въезда.', 'Домик значительно моложе моста.'])
g.paragraph(1629,1879,'Связь у северного угла',[
    'У часовни оставлен подход с юга.', 'Кровля и запор здесь условны.',
    'Створки сужают проход.'],SEA,19)
g.rule(62,2078,2078,2078,INK,2)
heading(62,2133,'НАД СУХИМ РВОМ У HADERTOR')
g.text(2077,2133,'Steg_04   /   15,33 м между торцами',19,LIGHT,'end')
plate('06',480,2172,556)
caption(64,2215,'03','Доски и перила',[
    'Поперечные доски сменяют', 'по одной. Стойки ограждения', 'крепятся с наружной стороны.'])
lead('06','Board26',419,2252)
caption(64,2387,'02','Прогоны',[
    'По ходу колёс уложено пять', 'линий балок. Концы делят', 'насадку над рядом стоек.'])
lead('06','Girder2_0',419,2411)
caption(64,2554,'01','Опоры',[
    'Береговые лежни и две рамы.', 'Косые связи удерживают стойки', 'поперёк и вдоль движения.'])
lead('06','B1_PostE',419,2575)
g.rule(1092,2172,1092,2633)
plate('02',1166,2178,707)
g.text(1612,2620,'В сборе   /   ширина доски поперёк дороги 4,30 м',19,INK,'middle',True)
g.save(dest,'assembly','Сцены 01–07 в Bruecken.blend     •     Оси и детали в масштабе внутри каждого вида     •     Источники и оговорки в памятке')
