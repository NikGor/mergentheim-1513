"""Лист согласования из того же обмера и двух дневных кадров временной пробы."""
from pathlib import Path
import math
import sys
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from wing_form import YEARS,NAMES,EAVES,RIDGES,LUCARNES,LIGHTS
from layout import Model,ROOT

w=Path(sys.argv[1])
shots=w/"shots"
data=json.loads((w/"wing.json").read_text())
cuts=data["cuts"]

# Меры проверяются по координатам в выгруженном GLB, отдельно от таблицы автора.
model=Model(w/"wing.glb")
mats={model.data["materials"][b["material"]]["name"]:model.array(b["attributes"]["POSITION"])
      for b in model.batches("SM_WestStudy_LOD0")}
profiles=[]
for row in LIGHTS:
    for x,z,b,h in row:
        if b<=.25:
            continue
        def depth(key):
            v=mats["MAT_"+key]
            sub=v[(abs(v[:,0]-x)<b/2+.121)&(v[:,1]>z-.121)&(v[:,1]<z+h+.121)]
            return round(float(-sub[:,2].max()*1000))
        profiles.append(tuple(depth(name) for name in ("Limestone","Oak_Old","Glass")))
print("Сечение окон, мм",profiles)
assert len(profiles)==10 and set(profiles)=={(0,55,109)}

ink="#1d3539"
sea="#0e6c6d"
rust="#994626"
paper="#faf9f2"
rule="#b4bdb4"
scale=22.65
im=Image.new("RGB",(2190,1660),paper)
d=ImageDraw.Draw(im)
def text(x,y,s,size=24,color=ink,strong=False,anchor="la"):
    f=ImageFont.truetype("DejaVuSans"+("-Bold" if strong else "")+".ttf",size)
    d.text((x,y),s,font=f,anchor=anchor,fill=color)
def line(a,b,col=ink,width=2):
    d.line([a,b],col,width)
def pt(x,h):
    return round(786+x*scale),round(844-h*scale)
def poly(p,fill,border=ink):
    d.polygon([pt(*q) for q in p],fill,outline=border,width=2)
def rect(l,b,r,t,fill,out=ink):
    poly([(l,b),(r,b),(r,t),(l,t)],fill,out)
def dec(n):
    return f"{n:.2f}".replace(".",",")

text(47,30,"Bläserturm   /   Пять домов у старой стены",51,ink,True)
text(2139,48,"ЗАПАД   ·   ИЮЛЬ 1513   /   ФОРМА 19",25,sea,True,"ra")
line((49,110),(2141,110))
text(53,138,"I    ВИД С ГОРОДА    /    61,93 м",25,sea,True)
text(53,186,"Слева север. Отметки от пола +2,47 м.",22)
text(53,220,"Разделы, высоты и места проёмов — C.",22)
text(53,254,"Годы работ и назначение комнат — F.",22)
for z in [0,5,10,15,20]:
    y=pt(0,z)[1]
    line((80,y),(1505,y),rule,1)
    text(66,y,str(z),19,sea,False,"rm")
for i,(l,r,H,R) in enumerate(zip(cuts,cuts[1:],EAVES,RIDGES)):
    if i==3:
        H=23.45
        R=30.50
    rect(l,0,r,H,["#ece0ca","#e0d1b6","#efe3d2","#f3e8d8","#f2e7d2","#e9dbc5"][i])
    roof=[(l-.12,H),(r+.12,H)]
    if i==3:
        roof+=[((r+l)/2,R)]
    else:
        if i!=5:
            roof.append((r,R))
        if i!=0:
            roof.append((l,R))
    poly(roof,"#b67655")
    rect(l-.11,H-.082,r+.11,H+.04,ink)
    if i==3:
        for h,b,t in [(12.42,.235,1.46),(15.99,.23,1.32),(19.34,.27,1.22),(21.82,.52,.71)]:
            rect((l+r-b)*.5,h,(l+r+b)*.5,h+t,ink)
    for x,h,b,t in LIGHTS[i]:
        rect(x-b/2,h,x+b/2,h+t,ink)
        if b>1:
            line(pt(x,h),pt(x,h+t),paper,2)
            line(pt(x-b/2,h+.63*t),pt(x+b/2,h+.63*t),paper,2)
    for idx,x in LUCARNES:
        if i==idx:
            rect(x-.5,H+1.1,x+.5,H+2.10,ink)
            poly([(x-.68,H+2.02),(x+.68,H+2.02),(x,H+2.95)],"#bb7855")
    line(pt(l,0),pt(l,-3.3),rule)
    mid=pt((l+r)*.5,0)[0]
    text(mid,865,str(YEARS[i]),26,rust,True,"ma")
    text(mid,903,NAMES[i],20,ink,False,"ma")
for material,v,faces,lod,tag in data["parts"]:
    if material not in ("Mortar","Rubble") or len(v)>8 or max(q[2] for q in v)<=1.2:
        continue
    points=[pt(q[0],q[2]) for q in v if q[1]<.04]
    if len(points)>=3:
        d.polygon(points,"#b4a48d")
rect(-1.11,2.38,.49,4.34,"#ab9a80")
poly([(4.416,.05),(7.656,.05)]+[(6.036+1.62*math.cos(i*math.pi/28),2.5+1.67*math.sin(i*math.pi/28)) for i in range(29)],"#b0987a")
line((1536,141),(1536,935),rule)
text(1584,143,"II    ПЕРЕПАДЫ КРЫШ",25,sea,True)
for x,value in [(1584,"Работы F"),(1773,"Карниз"),(1980,"Конёк")]:
    text(x,205,value,22)
for i in range(6):
    y=251+i*50
    line((1584,y-8),(2135,y-8),rule,1)
    for x,s in [(1584,str(YEARS[i])),(1773,dec(EAVES[i] if i!=3 else 23.45)),
                (1980,dec(RIDGES[i] or 30.50))]:
        text(x,y,s,25,rust if x==1584 else ink,x==1584)
text(1584,569,"1476 — закладка проезда под башней.",23)
text(1584,608,"1509 — закрытие окна кладовой.",23)
text(1584,685,"III    ОКНО ЗАЛА    /    мм",25,sea,True)
for i,(label,n) in enumerate([("Каменный косяк",0),("Переплёт",55),("Стекло",109)]):
    y=744+i*48
    text(1584,y,label,23)
    line((1858,y+13),(1863+n*1.68,y+13),sea,9)
    text(2130,y,str(n),24,ink,True,"ra")
text(1584,902,"10 сечений по пробному GLB",21,sea)
line((49,952),(2141,952))
text(52,977,"ПЛОЩАДЬ    /    GODOT    /    ГЛАЗ 1,65 м",24,sea,True)
text(1115,977,"СЕГОДНЯ    /    ЮГО-ЗАПАД",24,sea,True)
text(1640,977,"ФОРМА    /    GODOT",24,sea,True)
def picture(path,x,width,portrait=False):
    v=Image.open(path).convert("RGB")
    if portrait:
        half=round(v.height*width/1130)
        v=v.crop((v.width//2-half,0,v.width//2+half,v.height))
    v.thumbnail((width,565),Image.Resampling.LANCZOS)
    im.paste(v,(x+(width-v.width)//2,1019+(565-v.height)//2))
picture(shots/"form_square.jpg",50,1035)
picture(ROOT/"archiv/quellen/schloss/foto/Kernschloss_Bad_Mergentheim_20260412_0001.jpg",1100,509)
picture(shots/"form_south.jpg",1620,521,True)
text(50,1609,"Каменная стена, три слуховых окна. Полная отделка после согласования.",20)
text(1110,1609,"Kernschloss 0001    /    Tilman2007    /    Wikimedia Commons    /    CC BY-SA 4.0",20)
im.save(w/"19-west.jpg",quality=89,subsampling=0)
