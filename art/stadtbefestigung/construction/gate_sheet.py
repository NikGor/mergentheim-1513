"""Сборка листа 66 в рабочей папке. Оригиналы не меняются, вырезки строго ×3."""
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

out = Path(sys.argv[1])
sources = Path(__file__).resolve().parents[3] / 'archiv/quellen/steinbau'
paper = '#f7f4ed'
dark = '#1c3031'
ink = '#365157'
rust = '#993b21'
rule = '#b7bcb5'
sheet = Image.new('RGB',(3310,3015),paper)
pen = ImageDraw.Draw(sheet)


def text(x,y,line,size=30,color=dark,font='Sans'):
    face = ImageFont.truetype('DejaVu'+font+'.ttf',size)
    pen.text((x,y),line,font=face,fill=color,anchor='lt')


def crop(x,y,file,left,top,w,h):
    with Image.open(sources / (file+'.jpg')) as src:
        box = src.crop((left,top,left+w,top+h))
        sheet.paste(box.resize((3*w,3*h),Image.Resampling.BICUBIC),(x,y))


def model(x,y,tag):
    with Image.open(out/(tag+'.png')) as im:
        sheet.paste(im,(x,y))


def title(x,y,name,side,dimensions):
    text(x,y,name,47,dark,'Serif-Bold')
    text(x,y+64,side,28,rust,'Sans-Bold')
    text(x,y+107,dimensions,29,ink)


def note(x,y,row1,row2):
    text(x,y,row1,30,dark,'Sans-Bold')
    text(x,y+47,row2,29,ink)


L = 'engraving'
M = 'De_Merian_Frankoniae_081'
text(52,42,'66',69,rust,'Serif-Bold')
text(200,40,'Четыре въезда в Мергентхайм',69,dark,'Serif-Bold')
text(2647,51,'ИЮЛЬ 1513    /    ПРОБА ФОРМ',31,rust,'Sans-Bold')
text(55,140,'Слева — гравюра XVII века, фрагмент ×3. Справа — макет с той же стороны. Рост человека 1,75 м. Размеры в метрах, высоты от городского порога.',32,ink)
pen.line((55,202,3255,202),rule,3)
title(55,239,'Oberes Tor','ЮГ  /  LABW    ·    со стороны поля','6,60 × 9,00    ·    карниз 17,15    ·    конёк 22,20    ·    проезд 3,24')
title(1685,239,'Burggassentor','ЮГ  /  LABW    ·    вдоль моста к воротам','6,80 × 9,00    ·    карниз 15,60    ·    конёк 21,60    ·    проезд 3,24')
crop(55,402,L,1127,1349,239,405)
model(785,402,'O0')
crop(1685,402,L,3146,1332,223,405)
model(2367,402,'B0')
note(55,1647,'Стены двора 6,00 и 6,40. Внешняя арка смещена на 2,85 м.','Из-за стены виден шатёр. Справа от внешних ворот — сторожка.')
note(1685,1647,'Передний блок 7,80 × 4,50. Верх зубцов 8,35.','От зубцов через ров идёт мост. Дальний домик условный.')
pen.line((55,1762,3255,1762),rule,3)
title(55,1796,'Mühlwehrtor','ЗАПАД  /  Мериан    ·    с поля','8,50 × 8,00    ·    карниз 15,50    ·    конёк 20,80    ·    проезд 3,10')
title(1685,1796,'Hadertor','ЗАПАД  /  Мериан    ·    вид на щипец','6,40 × 7,00    ·    карниз 17,40    ·    конёк 22,60    ·    проезд 3,10')
crop(55,1955,M,1139,1590,166,270)
model(566,1955,'M0')
crop(1685,1955,M,700,1392,171,208)
model(2211,1955,'H0')
model(2760,1955,'H1')
text(2760,1860,'СЕВЕР  /  проба въезда',28,rust,'Sans-Bold')
text(2760,1903,'Мост и шлагбаум',29,ink)
text(1145,1799,'Двор сверху',36,dark,'Serif-Bold')
text(1145,1861,'OBERES TOR',28,rust,'Sans-Bold')
text(1145,1903,'Поле внизу',29,ink)
model(1145,1955,'O1')
text(1145,2470,'Изгиб настила требует',28,ink)
text(1145,2513,'расширить мост и оставить',28,ink)
text(1145,2556,'у сада место для поворота.',28,ink)
text(1685,2618,'Конёк вдоль стены, короткая полувальма.',29,dark,'Sans-Bold')
text(1685,2665,'Низ у Мериана скрыт. Въезд условный.',29,ink)
note(55,2804,'Передние ворота под одним скатом.','Наверху — два креста, две пары окон и одно слуховое окно.')
note(1685,2804,'К полю обращена длинная сторона крыши.','Верхний пост чуть выступает за каменный ствол.')
pen.line((55,2907,3255,2907),rule,3)
text(55,2942,'LABW  ·  Landesarchiv Baden-Württemberg, Staatsarchiv Ludwigsburg EL 228 a II Nr 63 Bild 1  ·  CC BY 3.0     /     Matthäus Merian, Topographia Franconiae, 1656  ·  Public Domain',26,ink)
for quality in range(92,59,-3):
    path = out/'66-form.jpg'
    sheet.save(path,quality=quality,optimize=True)
    if path.stat().st_size <= 600000:
        break
print(path.name, quality, path.stat().st_size)
