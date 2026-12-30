"""Лист с фасадами и путями из параметров отдельного макета."""
from pathlib import Path
import math
import sys
from PIL import Image, ImageDraw, ImageFont
from gate_form import DEPTH, EAVES, TOP, FRONT, BACK, STAIRS, HUT, WATCH

folder=Path(sys.argv[1])
root=Path(__file__).resolve().parents[2]
ink="#1b3439"
sea="#006c70"
red="#b74528"
faint="#99a9a4"
paper="#faf9f1"
stone="#e3dfd1"
img=Image.new("RGB",(2200,1510),paper)
d=ImageDraw.Draw(img)

def text(p,s,sz=24,col=ink,bold=False,anchor="la"):
    font=ImageFont.truetype("DejaVuSans"+("-Bold" if bold else "")+".ttf",sz)
    d.text(p,s,font=font,fill=col,anchor=anchor)
def line(pts,col=ink,width=3):
    d.line(pts,fill=col,width=width,joint="curve")
def arrow(pts,col=sea,width=5):
    line(pts,col,width)
    (a,b),(x,y)=pts[-2:]
    theta=math.atan2(y-b,x-a)
    d.polygon([(x,y),*((x-18*math.cos(theta+j),y-18*math.sin(theta+j)) for j in (-.43,.43))],fill=col)
def picture(filename,x,y,w,h):
    pic=Image.open(filename).convert("RGB")
    pic.thumbnail((w,h),Image.Resampling.LANCZOS)
    img.paste(pic,(x+(w-pic.width)//2,y+(h-pic.height)//2))

text((52,30),"Schloßthor   /   Смена у моста Ордена",52,ink,True)
text((2146,46),"ИЮЛЬ 1513     •     ГИПОТЕЗА C     /     16",26,red,True,"ra")
text((54,111),"Каменный ствол 8,70 × 10,36 м    ·    карниз +14,18    ·    конёк +20,69    ·    порог ±0,00    ·    проезд 3,60 м    ·    ход 10,37 м только на севере",26)
line([(54,167),(2145,167)])
for x,title in [(55,"01   АНАЛОГ"),(535,"02   С МОСТА   /   ГЛАЗ 1,65 М"),(1124,"03   ГОРОД"),(1650,"04   ДВОР")]:
    text((x,189),title,25,sea,True)
picture(root/"archiv/quellen/steinbau/foto/02-jakob-feld.jpg",54,232,438,670)
picture(folder/"guard.png",516,231,515,672)
text((55,909),"Jakobstor   /   Röttingen   XIII–XIV",23,ink,True)
text((538,909),"11 м перед порогом    ·    Cycles",23,ink,True)

def facade(cx,back):
    def xy(x,z): return (cx+(-x if back else x)*29,891-z*29)
    def rect(l,r,b,t,fill=None,c=ink,width=3):
        x,y=xy(l,t);X,Y=xy(r,b)
        d.rectangle((min(x,X),y,max(x,X),Y),fill,c,width)
    def poly(pts,c=ink,w=3): line([xy(*p) for p in pts],c,w)
    rect(-4.35,4.35,0,EAVES,stone)
    poly([(-4.58,EAVES),(-1.12,TOP),(1.12,TOP),(4.58,EAVES),(-4.58,EAVES)])
    poly([(-8,0),(8,0)])
    poly([(-1.8,0)]+[(1.8*math.cos(t*math.pi/48),2.86+1.8*math.sin(t*math.pi/48)) for t in range(48,-1,-1)]+[(1.8,0)])
    for k in (-1,1):
        for h in (4.70,5.89) if k<0 else (4.55,):
            poly([(k*4.35,h),(k*8,h)])
            for j in range(7):
                poly([(-k*(4.35+j*.51),h),(-k*(4.61+j*.51),h)],red,2)
    if back:
        l,r=HUT[:2]
        rect(l,r,0,2.95,stone)
        rect(-5.81,-4.88,0,2.08,ink)
        rect(-r,-l,0,2.95,None,red,2)
        rect(4.88,5.81,0,2.08,None,red,2)
    else:
        a,b,z,h=WATCH
        for sign in (-1,1):
            c=red if sign<0 else ink
            l,r=sorted([a*sign,b*sign])
            rect(l,r,z,h,stone if sign>0 else None,c,2)
            rect(l-.11,r+.11,h,h+.91,None,c,2)
            for x in (l+.24,r-.24): rect(x-.16,x+.16,4.71,z,stone if sign>0 else None,c,2)
    holes=BACK if back else FRONT
    for j,(x,z,w,h) in enumerate(holes):
        rect(x-w/2,x+w/2,z,z+h,ink)
        rect(-x-w/2,-x+w/2,z,z+h,None,red,2)
        u,v=xy(x,z+h*.5)
        dest=cx+(-1 if u<cx else 1)*197
        line([(u,v),(dest,v-27)],sea,2)
        text((dest,v-46),("АБ" if back else "12")[j],26,sea,True,"mm")
    text((cx,868),"3,60",19,ink,True,"mm")
facade(1357,False)
facade(1899,True)
text((1113,910),"Красным дано отражение проёмов, выноса и стыков.",24,red)
line([(54,971),(2145,971)],faint,2)

def plan(cx,upper):
    def point(x,y): return (cx+20*x,1063+y*20)
    def rect(l,r,a,b,color=stone):
        d.rectangle((*point(l,a),*point(r,b)),color,ink,2)
    def route(pts,c=sea):arrow([point(*p) for p in pts],c)
    rect(-14.73,-4.35,4.57,5.77)
    rect(4.35,7.85,4.57,5.77)
    rect(-4.35,4.35,0,DEPTH)
    if not upper:
        rect(-2.40,2.40,-1.45,0)
        rect(*HUT)
        rect(*STAIRS)
        for i in range(12):
            x=STAIRS[0]+i*.47
            line([point(x,5.99),point(x,6.98)],ink,1)
        rect(-2.12,2.12,.67,DEPTH-.67,paper)
        rect(-1.8,1.8,0,DEPTH,paper)
        for k in (-1,1):rect(k*1.922-.074,k*1.922+.074,1.02,2.93,ink)
        route([(0,-1.45),(0,12.8)],red)
        route([(-5.31,9.08),(-5.31,11.44),(-14.33,11.44),(-14.33,6.46),(-7.63,6.46),(-7.63,5.16)])
        route([(-5.31,11.44),(-1.55,11.44),(-1.55,6.11)])
        text(point(-10,9.2),"24",19,sea,True,"mm")
        text(point(-10,2.9),"СЕВЕР",16,ink,True,"mm")
    else:
        rect(-3.55,3.55,.8,DEPTH-.8,paper)
        rect(-4.35,-3.36,4.82,5.73,paper)
        rect(-3.46,-1.32,-1.13,.8)
        route([(-7.63,6.46),(-7.63,5.18),(-2.87,5.18),(-2.87,3.04),(-2.1,2.43),(-2.1,-.76)])
        route([(-2.87,3.04),(-.57,3.04),(2.59,8.52),(2.59,1.72),(1.42,.43)])
        route([(-2.87,5.18),(-2.52,9.84)])
        route([(2.59,8.52),(.95,9.84)])
        for j,(x,y) in enumerate([(-2.1,-1.86),(1.42,-.8),(-2.52,11.38),(.95,11.38)]):
            text(point(x,y),"12АБ"[j],19,sea,True,"mm")
plan(365,False)
plan(895,True)
text((54,985),"I    ДВОР  →  ПОРОГ  /  ЛЕСТНИЦА",22,sea,True)
text((580,985),"II    ХОД  →  ПОСТЫ",22,sea,True)
text((56,1340),"Сверху мост. Красный путь воза свободен при раскрытых створках.",24,ink)
text((56,1376),"Смена выходит из каморки к засову или на 24 ступени до хода +4,70.",24,ink)
for j,(lead,body) in enumerate([
    ("1","Ближний пост +6,00. Щель 18 × 71 см над северным краем моста."),
    ("2","Верх +9,80. Свет 44 × 48 см в сторону дальнего подхода."),
    ("А","58 × 81 см над каморкой. Свет у входа с хода и первой лестницы."),
    ("Б","53 × 88 см на повороте верхнего поста. Сигнал в орденский двор.")]):
    text((1107,1009+62*j),lead,28,sea,True)
    text((1152,1012+62*j),body,24)
text((1108,1277),"Арка и конёк на оси. Северный вынос на двух опорах смотрит",24)
text((1108,1313),"вдоль настила. С противоположного края виден подход из города.",24)
text((1108,1349),"Смена попадает наверх и при закрытых створках.",24)
line([(54,1435),(2145,1435)],faint,2)
text((54,1456),"02   Jakobstor 493   /   Tilman2007   ·   Wikimedia Commons   ·   CC BY-SA 4.0      |      Схема и пробная форма, без материалов     /     28.12.2026",22,ink)
img.save(folder/"16-wache.jpg",quality=90,subsampling=0)
