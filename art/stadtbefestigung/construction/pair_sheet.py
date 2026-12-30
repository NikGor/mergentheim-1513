"""Лист 20. Без кадров строит только входной чертёж для генератора."""
from PIL import Image,ImageFont,ImageDraw,ImageOps
import math,sys,random
from pathlib import Path
w=Path(sys.argv[1])
root=Path(__file__).resolve().parents[3]
paper='#f6f1e6'
ink='#273333'
red='#a44524'
blue='#146b79'
def label(p,s,n=23,c=ink,bold=False):
    d.text(p,s,font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',n),fill=c)
def draw(i):
    global d
    im=Image.new('RGB',(480,855),paper)
    d=ImageDraw.Draw(im)
    rnd=random.Random(573)
    def line(v,c=ink,t=3):
        d.line([(240-26*x,593-26*z) for x,z in v],fill=c,width=t)
    def rect(a,b,h,k,c=ink):
        line([(a,h),(a,k),(b,k),(b,h),(a,h)],c,2)
    a,h,top=(3.4,15.6,21.6) if i else (3.3,15.8,20.85)
    if i:
        for j in range(50):
            z=j*h/50
            start=-a
            while start<a:
                end=min(a,start+rnd.uniform(.48,1))
                if end>a-.34: end=a
                if z>4.8 or min(abs(start),abs(end))>=2.1: rect(start,end,z,z+h/50,'#908678')
                start=end
    else:
        rect(-a,a,0,8.35)
        for s in (-1,1):
            line([(s*a,8.35),(s*(a-.16),8.65),(s*(a-.16),h)])
            for j in range(21):
                rect(s*a,s*(a-(.49 if j%2 else .82)),j*8.35/21,(j+1)*8.35/21)
    line([(-a,h),(a,h)])
    line([(-9,0),(9,0)])
    for s in (-1,1):
        line([(s*9,5.5),(s*a,5.5)])
        line([(s*a,0),(s*a,15.6)] if i else [(s*a,0),(s*a,8.35)])
        line([(s*a,h),(s*(a+.2),h),(s*.88 if i else 0,top),(0,top)])
        if i: line([(s*(a-.2),h),(s*.88,top)])
        for k in [0,.48]+([] if i else [.79]):
            r=1.62+k
            off=0 if i else .76
            line([(s*r,0)]+[(s*((r+off)*math.cos(t)-off),2.65+(r+off)*math.sin(t)) for t in [j*math.acos(off/(r+off))/20 for j in range(21)]])
    for x,z in ([(-1.64,9.3),(.55,13.4)] if i else [(1.74,6.4),(-1.17,11.65),(0,16.76)]):
        rect(x-.18,x+.18,z-.12,z+.86)
        line([(x,z),(x,z+.74)],ink,5)
    if i:
        rect(-1.86,1.86,6.3,7.92,red)
        for x in (-1.52,0,1.52): line([(x,5.02),(x,6.3)],red)
    label((5,5),'21,60 м' if i else '20,85 м',21)
    label((6,160 if i else 153),'15,60 м' if i else '15,80 м',21,red)
    label((106,602),('6,80' if i else '6,60')+' × 9 м   /   свет 3,24',20)
    for n in range(2):
        x=120+n*240
        hand=-1 if i else 1
        d.rectangle((x-63,648,x+63,810),outline=ink,width=11)
        if not n:
            d.rectangle((x-29,644,x+29,813),paper)
            d.line((x,820,x,639),red,5)
            d.polygon([(x-8,651),(x,636),(x+8,651)],red)
            d.line((x-21,815,x+21,815),red,3)
        u=x+hand*82
        d.line([(u,648),(u,704),(x+hand*(37 if n else 101),704)],blue,5)
        for j in range(8): d.line((u-10,648+j*7,u+10,648+j*7),blue,2)
        if n: d.line([(x+hand*37,704),(x,704),(x if i else x-31,800)],blue,4)
    label((25,827),'воз 2,40 м',19,red)
    label((251,827),'дозор → стена',19,blue)
    return im
plans=[draw(i) for i in range(2)]
pair=Image.new('RGB',(960,628),paper)
for i,p in enumerate(plans): pair.paste(p,(480*i,0))
pair.save(w/'pair.png')
if not (w/'B1.png').exists(): sys.exit()
target=Image.open(w/'target.png').convert('RGB')
sheet=Image.new('RGB',(2610,2140),paper)
d=ImageDraw.Draw(sheet)
d.rectangle((0,0,2610,85),ink)
label((30,18),'20    /    Ствол и проезд',38,paper,True)
label((1250,26),'Июль 1513     •     гипотеза C     /     свет 15     /     глаз 1,65 м     /     проём 3,24 м',27,paper)
cols=[30,492,1010,1456,1965]
for x,txt in zip(cols,['01    ОБРАЗЕЦ','02    GODOT   /   С МОСТА','03    ФАСАД   /   ПЛАНЫ','04    ЦЕЛЬ   /   ИИ','05    GODOT   /   ИЗ ГОРОДА']):
    label((x,104),txt,23,blue,True)
for i,(key,name,ref,caption,note) in enumerate([
    ('O','Oberes Tor     /     юг','G944','Wörnitztor  ·  Dinkelsbühl','Низ XIII в., повышение около 1400.    Стрела в два уступа.    Верх около 1600 исключён.'),
    ('B','Burggassentor     /     юго-восток','11-galgen-feld','Galgentor  ·  Rothenburg','Вероятно 1388.    Руст и полукруг.    Без передового укрепления 1620 и повышения XVIII в.')]):
    y=146+i*953
    d.line((30,y,2580,y),fill=blue,width=2)
    label((30,y+10),name,31,ink,True)
    label((850,y+14),note,25)
    top=y+60
    def put(im,x,width,height,offset=0):
        sheet.paste(ImageOps.fit(im,(width,height),Image.Resampling.LANCZOS),(x,top+offset))
    # У фото и у кадра одинаковая высота от дороги до конька, одинаковый масштаб обеих осей.
    def align(im,x,width,axis,peak,foot):
        k=695/(foot-peak)
        box=(axis-width/(2*k),peak-17/k,axis+width/(2*k),foot+36/k)
        sheet.paste(im.resize((width,748),Image.Resampling.LANCZOS,box=box),(x,top))
    photo=Image.open(root/'archiv/quellen/steinbau/foto'/f'{ref}.jpg')
    f=photo.height/720
    align(photo,cols[0],442,*[v*f for v in ((215,56,671) if i else (259,17,625))])
    field=Image.open(w/f'{key}0.png')
    align(field,cols[1],498,720,131 if i else 39,926 if i else 938)
    plan=plans[i].copy()
    pd=ImageDraw.Draw(plan)
    # Обводка видимой части лицевой грани. Невидимый низ ствола за двором выделен пунктиром.
    pts=([(135,398),(133,180),(126,159),(139,153),(135,111),(160,108),(210,56),
          (268,109),(291,114),(285,154),(305,161),(294,184),(294,345)] if i else
         [(183,625),(185,130),(205,96),(217,75),(235,51),(255,17),(276,45),(294,77),
          (310,120),(329,170),(343,625)])
    def proj(pt):
        x,z=pt
        k=26*(21.6/615 if i else 20.85/608)
        return (240+(x-(215 if i else 259))*k,593+(z-(671 if i else 625))*k)
    pd.line([proj(p) for p in pts],blue,5)
    if i:
        for x,z in (pts[0],pts[-1]):
            for h in range(z,671,17):
                pd.line([proj((x,h)),proj((x,h+8))],blue,3)
    sheet.paste(plan.resize((420,748),Image.Resampling.LANCZOS),(cols[2],top))
    put(target.crop((target.width*i//2+5,0,target.width*(i+1)//2-5,target.height)),cols[3],490,748)
    put(Image.open(w/f'{key}1.png'),cols[4],615,748)
    label((cols[0],top+758),caption,25,ink,True)
    label((cols[0],top+795),'Карниз / ширина  ≈ '+('3,0' if i else '3,1'),23,blue,True)
    label((cols[0],top+836),'© Tilman2007   ·   CC BY-SA '+('3.0' if i else '4.0'),20)
    label((cols[1],top+758),'Камень до карниза' if i else 'Уступ над старой кладкой',25,ink,True)
    label((cols[1],top+795),'15,60 / 6,80  =  2,29' if i else '15,80 / 6,60  =  2,39',24,red,True)
    label((cols[1],top+836),'Конёк 21,60 м   ·   вальма 52°' if i else 'Конёк 20,85 м   ·   скат 58°',22)
    label((cols[2],top+762),'Бирюзовый контур со снимка',22,blue,True)
    label((cols[2],top+799),'Пунктир за двором' if i else 'Чёрный контур проекта',22)
    label((cols[2],top+835),'На плане город сверху',21)
    label((cols[3],top+762),'Ряды 28–35 см, лицо 30–60 мм' if i else 'Крупный угол до уступа',22,ink,True)
    label((cols[3],top+801),'Справа два фрагмента Godot',22)
    label((cols[3],top+837),'кладка у арки и у земли',21)
    detail=Image.open(w/f'{key}3.png')
    put(detail.crop((374,106,905,342)),cols[4],302,132,753)
    put(detail.crop((366,617,897,853)),cols[4]+311,304,132,753)
d.rectangle((0,2053,2610,2140),ink)
label((30,2076),'Снимок и вид с моста совмещены по высоте от порога до конька.',25,paper,True)
label((1180,2076),'Оценка по фото приблизительна. У Galgentor низ ствола скрыт за передним двором.',24,paper)
for q in range(94,45,-2):
    out=w/'20-form.jpg'
    sheet.save(out,quality=q,optimize=True)
    if out.stat().st_size<600000: break
print(q,out.stat().st_size)
