"""Два пробных фасада. Из корня: python3 -B art/rathaus/form_review.py НОВАЯ_ПАПКА."""
import json
from math import dist, sqrt
from pathlib import Path
import shutil
import sys
from review import ROOT, HERE, blender, engine, run

PHOTOS=ROOT/"archiv/quellen/rathaus/foto"
# Низ слева и справа, верх справа и слева в копии 960 px. Высоту
# восстанавливаем из сторон на фото до загрузки модели.
FRONTS=[
    (4,[(109,1308),(763,1295),(752,606),(109,602)],10.214,20.48,"0248"),
    (8,[(123,1270),(703,1258),(682,481),(121,500)],8.34,18.88,"0250"),
]


def rectify(w):
    for n,pts,width,span,filename in FRONTS:
        a,b,c,d=pts
        h=width*(dist(a,d)+dist(b,c))/(2*sqrt(dist(a,b)*dist(c,d)))
        print(n,h)
        k=1440/span
        corners=[(-width/2,0),(width/2,0),(width/2,h),(-width/2,h)]
        arg=" ".join(f"{x},{y} {450+l*k},{1440-(z+.74)*k}" for (x,y),(l,z) in zip(pts,corners))
        run("convert",next(PHOTOS.glob("*"+filename+".jpg")),"-virtual-pixel","background",
            "-background","#f0ede7","-define","distort:viewport=900x1440+0+0",
            "-distort","Perspective",arg,"+repage",w/f"ref{n}.png")


def capture(w):
    p=w/"probe"
    p.mkdir()
    light=ROOT/"art/light"
    for f in ("day.tscn","summer.tres"):
        shutil.copy(light/f,p)
    config=(light/"preview.cfg").read_text().replace("1920","900").replace("1080","1440")
    (p/"project.godot").write_text("\n".join(s for s in config.splitlines() if "run/main_scene" not in s))
    blender("form",p)
    run("art/materials/run.sh","install",p)
    godot=engine()
    run("tools/heavy.sh",godot,"--headless","--path",p,"--import")
    shutil.copy(HERE/"form.gd",p)
    lines=(ROOT/"docs/handoffs/tasks/rathaus.md").read_text().splitlines()
    rows=[json.loads(s) for s in lines if s.startswith('{"id":')]
    (p/"age.json").write_text(json.dumps({row["asset"]:row["house_age"] for row in rows}))
    run("tools/gpu.sh","timeout","90s","env","__NV_PRIME_RENDER_OFFLOAD=1",
        "__VK_LAYER_NV_optimus=NVIDIA_only","python3","tools/spielreife/display.py",godot,
        "--disable-vsync","--path",p,"--script","res://form.gd","--",w)


# Центры проёмов по двум этажам выправленного снимка, пиксели из 900.
AXES={4:(203,334,458,582,700),8:(214,338,456,582,702)}


# Границы рам на выправленном снимке № 4, слева направо.
# Каждый прямоугольник задан в пикселях от левого верхнего угла кадра.
CONTOURS=(
    ((174,946,232,1046),(305,946,362,1045),(431,946,487,1045),
     (556,944,610,1042),(672,942,727,1040)),
    ((173,685,231,784),(304,684,362,783),(430,684,486,783),
     (553,684,609,783),(673,684,730,783)),
)


def cloth_table(svg,label,ink):
    from form import Survey
    # Наружная граница столярного проёма по двум косякам, до скоса кромок.
    model=Survey("Tuchhaus")
    shop=model.facade()
    jambs=[]
    for part in shop.pieces:
        if part.solid.key!="jamb":
            continue
        xs,ys,zs=zip(*part.solid.vertices)
        if min(ys)<.01 and model.floors[0]<min(zs)<model.floors[-1]:
            jambs.append((min(xs),max(xs),min(zs),max(zs)))
    assert len(jambs)==14
    scale=1440/20.48
    def height(y):
        return (1440-y)/scale-.74
    cols=[]
    for left,right in zip(jambs[::2],jambs[1::2]):
        mid=(left[0]+right[1])/2
        k=int(left[2]>model.floors[1])
        j=next(i for i,(l,r) in enumerate(zip(model.axes,model.axes[1:])) if l<mid<r)
        x,y,u,v=CONTOURS[k][j]
        delta=(mid-((x+u)/2-450)/scale,left[2]-height(v),left[3]-height(y))
        assert max(map(abs,delta[:2]))<=.20
        print("Tuchhaus",k+1,j+1,delta)
        cols.append((k,j,delta))
    label(64,2118,"Модель минус фото, м   /   вправо и вверх со знаком плюс",38,ink,700)
    label(64,2183,"Допуск оси и низа ±0,20 м   ·   Обмер по наружной границе рамы",32)
    svg.append('<rect x="64" y="2218" width="1828" height="62" fill="#dbe4dc"/>')
    for row,text in enumerate(("Поле","Ось","Низ","Верх")):
        label(84,2261+62*row,text,34,ink,700)
    for i,(k,j,delta) in enumerate(cols):
        x=336+i*216+(40 if k else 0)
        label(x,2261,("Жил. " if not k else "Верх. ")+("I","II","III","IV","V")[j],32,ink,700)
        for row,d in enumerate(delta):
            number="0,00" if abs(d)<.005 else f"{d:+.2f}".replace(".",",").replace("-","−")
            label(x,2323+62*row,number,34)


def sheets(w,only=None):
    from html import escape
    for n,name,height,labels in [
        (4,"Tuchhaus","10,21 м   /   19,35 м",[
            "Пять осей, полувальма и пологий перелом у свеса.",
            "Пилястры и фриз 1791 года, современная витрина.",
            "Без окна IV — очаг. Наверху II и IV — полки для сукна."]),
        (8,"Gewuerz","8,34 м   /   16,82 м",[
            "Крутой щипец, уступы этажей и пять оконных осей.",
            "Щипец около 1600 года, декор 1751 года, лавка 2004 года.",
            "Без окна V — лестница. Наверху I и IV — шкафы кладовой."])]:
        if only and n!=only:
            continue
        sheet_height=2580 if n==4 else 2180
        svg=[f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1960" height="{sheet_height}">',
             '<rect width="100%" height="100%" fill="#f3f0e9"/>']
        ink="#21665f"

        def label(x,y,t,k,c="#233733",bold=400):
            svg.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans" font-weight="{bold}" font-size="{k}" fill="{c}">{escape(t)}</text>')

        label(64,68,"ПЛОЩАДЬ   /   ОСИ ОКОН",29,ink,700)
        label(1140,68,"ШИРИНА   /   ВЕРХ КОНЬКА  В  МОДЕЛИ",29,ink,700)
        label(64,156,"Marktplatz "+str(n)+"   ·   "+name,70,"#233733",700)
        label(1140,154,height,55)
        for x,title,f in [(64,"04.01.2023   /   Поправка перспективы",f"ref{n}"),
                          (996,"Июль 1513   /   Проба формы в Godot, LOD0",name)]:
            label(x,227,title,35,ink)
            svg.append(f'<image x="{x}" y="260" width="900" height="1440" xlink:href="{(w/(f+".png")).as_uri()}"/>')
            top,base=(858,1374) if n==4 else (796,1346)
            for dx,roman in zip(AXES[n],["I","II","III","IV","V"]):
                for stroke,width in [("#fffbe7",4),("#00716d",2)]:
                    svg.append(f'<path d="M{x+dx},{top} V{base}" stroke="{stroke}" stroke-width="{width}" stroke-dasharray="17 6 3 6"/>')
                if n==4:
                    for floor in CONTOURS:
                        a,b,c,d=floor[AXES[n].index(dx)]
                        for stroke,width in [("#fffbe7",4),("#00716d",2)]:
                            svg.append(f'<rect x="{x+a}" y="{260+b}" width="{c-a}" height="{d-b}" fill="none" stroke="{stroke}" stroke-width="{width}"/>')
                svg.append(f'<circle cx="{x+dx}" cy="{top-19}" r="19" fill="#125953"/>')
                svg.append(f'<text x="{x+dx}" y="{top-12}" text-anchor="middle" font-family="DejaVu Sans" font-size="21" fill="white">{roman}</text>')
        label(64,1776,"Место окон по нынешним осям, C. Размер и число, F",42,ink,700)
        for j,(key,val) in enumerate(zip(["Совпало","Убрано, год","Гипотеза · F"],labels)):
            label(64,1865+76*j,key,38,ink,700)
            label(470,1865+76*j,val,38)
        if n==4:
            cloth_table(svg,label,ink)
        label(64,sheet_height-55,"Фото  ·  Tilman2007  /  Wikimedia Commons  /  CC BY-SA 4.0      •      Ракурс восстановлен приблизительно",29)
        (w/"leaf.svg").write_text("".join(svg)+"</svg>")
        run("tools/heavy.sh","inkscape",w/"leaf.svg","--export-filename="+str(w/"leaf.png"))
        run("convert",w/"leaf.png","-quality","77",w/f"form-{n}.jpg")
    if only!=4:
        run("convert",w/"console.png","-resize","660x1056","-quality","86",w/"console.jpg")


if __name__=="__main__":
    folder=Path(sys.argv[1]).resolve()
    folder.mkdir(parents=True)
    rectify(folder)
    capture(folder)
    sheets(folder)
