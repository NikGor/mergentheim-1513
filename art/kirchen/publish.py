"""Подписи и полоса сборки поверх кадров из render.py. Нужен Pillow."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode=True
from draw import PAPER, MARK, INK, CHOIR, STONE, FAINT, MUTED, ANNA_INK, WOOD

SOURCE, OUT=map(Path,sys.argv[1:3])
FONT='DejaVuSans'


def plain(name):
    im=Image.open(SOURCE/(name+'.png')).convert('RGBA')
    base=Image.new('RGB',im.size,PAPER)
    base.paste(im,mask=im.getchannel('A'))
    return base


def jpg(im,name):
    f=OUT/(name+'.jpg')
    for quality in range(94,71,-2):
        im.save(f,quality=quality,optimize=True)
        if f.stat().st_size<=600000:return
    raise ValueError(f)


def label(x,y,t,size,color=INK,bold=False,anchor='lm'):
    f=ImageFont.truetype(FONT+('-Bold' if bold else '')+'.ttf',size)
    pen.text((x,y),t,color,font=f,anchor=anchor)


def marker(x,y,i):
    col=MARK if i=='Л' else CHOIR if int(i)<5 else ANNA_INK if int(i)>13 else INK
    pen.ellipse((x-22,y-22,x+22,y+22),fill=col,outline=PAPER,width=2)
    label(x,y,i,21,PAPER,True,'mm')


plate=Image.new('RGB',(2750,2330),PAPER)
pen=ImageDraw.Draw(plate)
label(66,57,'04   /   ST. JOHANNES    •    MERGENTHEIM    /    ИЮЛЬ 1513',24,CHOIR,True)
label(63,132,'Как собирали церковь',60,INK,True)
label(2680,125,'Остов   /   разнесение по назначению частей   /   кадр 61',28,MUTED,False,'rm')
pen.line((64,194,2686,194),fill=INK,width=3)
plate.paste(plain('explode'),(36,196))
pen.line((2058,253,2058,2212),fill=FAINT,width=2)
# Координаты меток на проекции 2000 x 2060. Тела на кадре 61 не меняют масштаб.
tags={
 '01':[(322,1031)], '02':[(937,768)], '03':[(659,760)],'04':[(659,610),(660,527),(664,431),(666,334)],
 '05':[(385,895)], '06':[(359,762)],'07':[(92,805),(279,660),(43,602),(161,585)],
 '08':[(365,533)], '09':[(351,451)],'10':[(348,338),(176,340)],
 '11':[(70,450),(645,272)],'12':[(342,212)], '13':[(174,85),(487,72),(58,209),(651,198)],
 '14':[(939,618),(893,550)], '15':[(932,446),(935,334)],'16':[(690,924),(878,907)],
 'Л':[(81,956),(551,655)]}
for no,points in tags.items():
    for x,y in points:marker(36+round(2060*x/1180),196+round(2060*y/1180),no)
items=[
 ('01','Подошвы','Под стены, столбы и башню'),
 ('02','Четыре яруса','Общая опора с хором'),
 ('03','Хор и устои','Пяты напротив контрфорсов'),
 ('04','Свод и крыша хора','Рёбра, поля, стропила, скат'),
 ('05','Столбы','База, ствол и импост'),
 ('06','Продольные арки','Клинья на кружалах'),
 ('07','Стены и щипцы','Два входа с юга, один с севера'),
 ('08','Верхний свет','Окна над низкими скатами'),
 ('09','Мауэрлаты','Опора затяжек, подшивка снизу'),
 ('10','Стропильные пары','С востока 8 + 19 + 1 у щипца'),
 ('11','Боковые нефы','Балки, стропила и потолок'),
 ('12','Обрешётка','Связывает соседние пары'),
 ('13','Покрытие','Верхние скаты и два нижних'),
 ('14','Надстройка 1445','Два яруса и рама звона'),
 ('15','Шатёр C','Четыре грани на квадрате'),
 ('16','Св. Анна, 1498','Пристройка и продление ската'),
 ('Л','Временные опоры','Кружала под арку и леса у стены')]
for j,(n,title,caption) in enumerate(items):
    y=277+112*j
    marker(2122,y,n)
    label(2167,y,title,30,INK,True)
    label(2167,y+43,caption,24,MUTED)
pen.line((64,2229,2686,2229),fill=FAINT,width=2)
label(67,2278,'От основания вверх  /  внутри этапов порядок условен. Красным — временные опоры. Траектории разнесения нужны для осмотра.',25,MUTED)
label(2685,2278,'Blender 5.3.1     •     1 → 61',25,INK,True,'rm')
jpg(plate,'exploded')
for key in ['whole','south','roof','bell']:
    jpg(plain(key),key)
