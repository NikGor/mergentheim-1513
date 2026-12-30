"""Вёрстка технических листов из собственных ракурсов Blender Workbench."""
from pathlib import Path
import sys
import subprocess
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

SRC=Path(sys.argv[1])
OUT=Path(__file__).resolve().parent/"views"
BASE="#f9f8f2"
INK="#20333a"
MUTED="#506269"
SEA="#237586"
RUST="#af4829"
RULE="#bfcac6"


@lru_cache(maxsize=32)
def face(size, weight):
    family="DejaVu Serif" if weight=="title" else "DejaVu Sans"
    if weight:
        family+=":style=Bold"
    font=subprocess.check_output(["fc-match","-f","%{file}",family], text=True)
    return ImageFont.truetype(font,size)


def paper(w,h):
    global sheet,pen
    sheet=Image.new("RGB",(w,h),BASE)
    pen=ImageDraw.Draw(sheet)


def word(x,y,msg,size=28,c=INK,b="",align="la"):
    pen.text((x,y),msg,font=face(size,b),fill=c,anchor=align)


def image(no,x,y,w):
    raw=Image.open(SRC/f"{no}.png").convert("RGBA")
    raw=raw.resize((w,round(w*raw.height/raw.width)),Image.Resampling.LANCZOS)
    sheet.paste(raw,(x,y),raw)
    return lambda u,v:(round(x+w*u),round(y+raw.height*v))


def line(points,ink=RULE,w=2):
    pen.line(points,fill=ink,width=w,joint="curve")


def number(x,y,n,c=RUST,r=26):
    pen.ellipse((x-r,y-r,x+r,y+r),fill=c,outline=BASE,width=3)
    word(x,y-1,f"{n:02}",round(.88*r),BASE,"b","mm")


def pin(where,n,u,v,tx,ty,clr=RUST):
    x,y=where(u,v)
    line([(x,y),(tx,ty)],BASE,5)
    line([(x,y),(tx,ty)],clr,3)
    pen.ellipse((x-6,y-6,x+6,y+6),fill=clr,outline=BASE,width=2)
    number(tx,ty,n,clr)


def save(name):
    for quality in (93,90,87,84,81,78):
        path=OUT/(name+".jpg")
        sheet.save(path,quality=quality,subsampling=0,optimize=True)
        if path.stat().st_size<595_000:
            break
    print(name, sheet.size, quality, path.stat().st_size)


def assembly():
    paper(2520,1990)
    word(75,44,"МЕРГЕНТХАЙМ     /     ИЮЛЬ 1513     •     КОНСТРУКТИВНАЯ ПРОБА",25,RUST,"b")
    word(2440,44,"ВОДА   /   06",25,MUTED,"b","ra")
    word(70,87,"Pfaffenmühle    /    Порядок сборки",67,INK,"title")
    line([(75,198),(2445,198)],INK)
    word(76,226,"Корпус над каналом",34,INK,"b")
    word(1285,226,"Узел привода",34,INK,"b")
    word(2440,242,"Увеличенный фрагмент",24,MUTED,"","ra")
    line([(1230,229),(1230,1810)])
    h=image(6,70,287,1110)
    d=image(7,1280,302,1150)
    pin(h,12,.525,.189,784,335)
    pin(h,11,.74,.46,1160,761)
    pin(h,9,.785,.65,1160,1115)
    pin(h,1,.767,.78,1148,1490)
    pin(h,13,.074,.384,101,723,SEA)
    pin(d,2,.453,.73,1897,1072,SEA)
    pin(d,3,.301,.515,1418,679,SEA)
    pin(d,4,.86,.608,2398,853)
    pin(d,5,.527,.382,1916,478)
    pin(d,6,.355,.245,1505,396)
    pin(d,7,.718,.47,1987,874)
    pin(d,8,.793,.281,2366,543)
    pin(d,10,.79,.055,2366,345)
    line([(1280,1189),(2440,1189)])
    word(1285,1214,"Последовательность монтажа",30,INK,"b")
    order=[
        ("Устои","Заложить опоры"),("Жёлоб","Настелить дно и борта"),
        ("Щит","Опустить в пазы"),("Опоры вала","Вывести в один уровень"),
        ("Вал","Надеть ступицы до укладки"),("Колесо","Собрать ободы и лопасти"),
        ("Венец","Подогнать зубья"),("Цевки","Провернуть вручную"),
        ("Балки","Перекрыть канал"),("Жернова","Уложить над веретеном"),
        ("Рамы","Связать этажи"),("Крыша","Сомкнуть пары стропил")]
    for j,(noun,action) in enumerate(order):
        x=1311+583*(j//6)
        y=1310+(j%6)*92
        number(x,y,j+1,SEA if j in (1,2) else RUST,24)
        word(x+43,y-33,noun,28,INK,"b")
        word(x+43,y+3,action,24,MUTED)
    number(105,1736,13,SEA)
    word(153,1706,"Временные леса и блок",29,INK,"b")
    word(153,1749,"Снять после установки связей и подъёма тяжёлых деталей.",23,MUTED)
    line([(75,1837),(2440,1837)],INK)
    word(75,1863,"24 лопасти     •     72 зуба     •     8 цевок     •     1 оборот вала даёт 9 оборотов бегуна",29,INK,"b")
    word(75,1921,"Место засвидетельствовано в 1386 году. Конструкция C. Зерновой привод F. Смещения служат обзору, порядок проверяется отдельно.",23,MUTED)
    save("assembly")


def assembled():
    paper(2320,1550)
    word(70,40,"PFAFFENMÜHLE     /     ОСТОВ И УЧЕБНЫЙ ПРИВОД",24,RUST,"b")
    word(2250,40,"ВОДА   /   07",24,MUTED,"b","ra")
    word(67,83,"От воды до жернова",64,INK,"title")
    line([(70,183),(2250,183)],INK)
    image(1,63,269,1020)
    image(2,1060,210,1210)
    word(73,1041,"01    Два этажа над отводом Таубера",30,INK,"b")
    word(1157,1041,"02    Контрольный ход механизма",30,INK,"b")
    for x,rows in ((73,("Габарит серого макета 24 × 11 м. Нижний край", "колеса уходит ниже пола на 4,24 м. Открытый", "пролёт виден с дороги к мосту.")),
                   (1157,("В Blender выбери 02_Drive и запусти воспроизведение.", "Кадры 1–288 дают один оборот вала за 6 секунд.", "Ход задан осям. Зазор зубьев см. на листе 10."))):
        for j,t in enumerate(rows):
            word(x,1105+j*47,t,27,MUTED)
    line([(70,1294),(2245,1294)])
    for i,(noun,desc,c) in enumerate((("Вода","Жёлоб и щит",SEA),("Колесо","10 об/мин",RUST),("Венец","72 зуба",RUST),("Цевочная шестерня","8 цевок",INK),("Бегун","90 об/мин",INK))):
        x=73+(0,400,815,1190,1820)[i]
        word(x,1349,noun,32,c,"b")
        word(x,1409,desc,29,MUTED)
        if i!=4:
            word(x+(310,319,279,535)[i],1367,"→",43,MUTED)
    save("mill")


def engineering():
    paper(2320,1590)
    word(70,40,"ДВОР У MÜHLWEHRTOR     /     ПРЕДЛОЖЕНИЕ C",24,RUST,"b")
    word(2250,40,"ВОДА   /   08",24,MUTED,"b","ra")
    word(67,83,"Инженер и два рукава рынка",64,INK,"title")
    line([(70,183),(2250,183)],INK)
    image(3,60,243,810)
    image(4,1010,190,1150)
    image(5,907,890,962)
    word(73,952,"Мастерская   /   Mühlwehrgasse",31,INK,"b")
    for j,t in enumerate(("В доме проверяли выход сверла.", "В игре обе машины стоят во дворе.", "Путь ствола через соседние ворота", "проверен в 387 положениях.")):
        word(75,1027+j*47,t,27,MUTED)
    word(75,1290,"Забор воды   /   Stadtbach",31,SEA,"b")
    for j,t in enumerate(("Ящик с решёткой перед трубой и делитель", "с двумя щитами стоят в разных местах.", "Их взаимное положение здесь условно.")):
        word(75,1366+j*47,t,27,MUTED)
    word(1047,875,"Станина и ворот",27,INK,"b")
    word(1887,1060,"Два щита",26,SEA,"b")
    word(1887,1107,"у развилки",26,MUTED)
    word(1887,1332,"Два звена",26,SEA,"b")
    word(1887,1379,"трубы",26,MUTED)
    save("workshop")


if __name__=="__main__":
    assembly()
    assembled()
    engineering()
