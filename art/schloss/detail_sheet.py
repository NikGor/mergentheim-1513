"""Листы сравнения с одинаковыми камерами. Вход — две съёмки detail.gd."""
from pathlib import Path
import sys
from PIL import Image,ImageFont,ImageDraw

ROOT=Path(__file__).resolve().parents[2]
BG="#f8f6ef"
INK="#26393b"


def text(page,x,y,label,size=24,color=INK,bold=False):
    font=ImageFont.truetype("DejaVuSans"+("-Bold" if bold else "")+".ttf",size)
    ImageDraw.Draw(page).text((x,y),label,font=font,fill=color)


def save(page,path):
    for quality in range(94,59,-3):
        page.save(path,quality=quality,optimize=True)
        if path.stat().st_size<600000:
            return
    raise ValueError(path)


def compare(folder,name,items,title):
    page=Image.new("RGB",(2132,1520),BG)
    ImageDraw.Draw(page).rectangle([0,0,page.width,91],INK)
    text(page,33,20,title,39,BG,True)
    for j,key in enumerate(["before","after"]):
        x=32+1043*j
        text(page,x,109,["До","После"][j]+"    /    Godot 4.8",28,"#225950",True)
        for i,(shot,caption) in enumerate(items):
            y=162+671*i
            with Image.open(folder/key/(shot+".jpg")) as view:
                page.paste(view.resize((1024,576),Image.Resampling.LANCZOS),(x,y))
            text(page,x,y+591,caption[j],22)
    save(page,folder/name)


if __name__=="__main__":
    folder=Path(sys.argv[1])
    compare(folder,"35-ufer.jpg",[
        ("shore",["От берега, точка кадра 26. Боковое солнце.","Та же точка. Под известью открывается одна кладка."]),
        ("seam",["С 3 м. У северного шва торцы плит выступали до 61 мм.","С 3 м. Бут выходит из постели на 0–14 мм, известь до 16 мм."])],
        "Западное крыло    /    От берега к северному шву")
    compare(folder,"36-fenster.jpg",[
        ("window",["Двойная кромка справа. Прежний отлив выступал на 100–130 мм.","Косяк и перемычка вровень. Отлив со скосом и капельником."]),
        ("foot",["Разрывы между камнями. На скосе швы меняли направление.","Целая постель, раствор и общая развёртка через скос."])],
        "Западное крыло    /    Окно и цоколь с 3 м, боковое солнце")
