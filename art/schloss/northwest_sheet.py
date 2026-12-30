"""Лист 61. Камера у изгиба Burgstraße и сопоставление угла со дна рва."""
from pathlib import Path
import sys
from PIL import Image,ImageDraw
from core_sheet import label,photo,A,Q,GREEN,BG,INK,WHITE,ROOT,save


def sheet(work):
    page=Image.new("RGB",(2520,2580),BG)
    draw=ImageDraw.Draw(page)
    draw.rectangle((0,0,page.width,98),fill=INK)
    label(page,35,23,"61    /    Северо-западная башенка над рвом",45,WHITE,True)
    label(page,2483,38,"МЕРГЕНТХАЙМ     /     1513     ·     D43",27,"#e1bd8b",True,anchor="rt")
    label(page,35,132,"1    /    Мериан, 1656",31,GREEN,True)
    label(page,690,132,"На повороте Burgstraße     ·     X 131 м     /     высота глаз 1,65 м",31,GREEN,True)
    source=ROOT/"archiv/quellen/stadtansichten/mergentheim/mergentheim-1656-merian.jpg"
    photo(page,source,35,190,625,866,(2002,1311,2132,1491))
    photo(page,work/"burg131.jpg",690,190,1795,866,(0,0,1536,742))
    label(page,35,1085,"Вырезка из Margentheim, лист 081",27)
    label(page,690,1085,"Диаметр 7,19 м. От свеса до острия 11,6 м. Тёмная дранка с изломом у свеса — гипотеза.",27,INK,False,1790)
    for i,(name,caption) in enumerate((("before","До    /    у воды"),("street","После    /    тот же ракурс"),
                                        ("bridge","У моста к Schloßthor"))):
        x=35+824*i
        label(page,x,1164,caption,30,GREEN,True)
        photo(page,work/(name+".jpg"),x,1214,800,450)
    for i,(name,caption) in enumerate((("real","Образец    /    снимок 2026 года"),
                                       ("source","Та же сторона    /    в игре"),
                                       ("window","Два света с отливами"))):
        x=35+824*i
        label(page,x,1714,caption,30,GREEN,True)
        path=Q/"Graben_Tilman2007_2026.jpg" if name=="real" else work/(name+".jpg")
        photo(page,path,x,1765,800,450)
    label(page,35,2255,"Уступ у нынешнего сухого рва поздний. В пробе бут уходит под воду. Камень и высота осыпания извести условны.",30,INK,True,2445)
    label(page,35,2310,"На X 91 м башенку закрывают дома. За последним навесом она видна между воротами и западным крылом.",28)
    draw.line((35,2387,2485,2387),fill=GREEN,width=3)
    label(page,35,2423,"Левый нижний кадр — Tilman2007, Graben und Zwinger, 0004-Pano, 12.04.2026, Wikimedia Commons, CC BY-SA 4.0.",25)
    label(page,35,2474,"Вверху слева — Matthäus Merian, общественное достояние. Остальные кадры — Godot 4.8, Forward+, освещение листа 15.",25)
    label(page,35,2521,"Номер 1 по листу 59     /     места и датировка по D43     /     три уровня детализации и замкнутая коллизия",24,GREEN,True)
    for width in (2520,2280,2060,1860):
        try:
            save(page.resize((width,round(page.height*width/page.width)),Image.Resampling.LANCZOS),
                 work/"61-nordwest.jpg")
            return
        except ValueError:
            pass
    raise ValueError("61-nordwest.jpg")


if __name__=="__main__":
    sheet(Path(sys.argv[1]))

