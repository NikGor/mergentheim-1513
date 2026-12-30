"""Пара с Kernschloss 0001. Две проекции из одного центра, регистрация по лучам."""
import sys
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw,ImageFont
from layout import ROOT,C
from fotolinien import solve_camera,project,look_at

# Половинный размер исходного снимка. U от северного угла вдоль фасада,
# V в глубину, H от 206 NHN. Оценка низа стен у ограды 3,8 м, C.
control=np.array([[52,645,0,0,18.5],[450,373,61.93,0,18.5],
    [159,562,33.3,0,18.5],[198,539,40.7,0,18.5],
    [161,278,33.3,0,37.64],[202,214,40.7,0,37.64],[304,258,40.7,7,37.64],
    [450,780,61.93,0,3.8],[51,782,0,0,3.8]])
pix,xyz=control[:,:2],control[:,2:]
camera=solve_camera({"camera":{"eye":[84,-17,3.1],"target":[43,0,14],
                               "eye_weight":9,"shift":True}},[640,960],pix,xyz)
rot,eye,f,shift=camera
axis=np.r_[([320,480]-shift)/f,1]@rot
a,b=np.array(C["west"]["outline"][:2])
u=(b-a)/np.linalg.norm(b-a)
def world(p):
    x,y=a+p[:2]@np.array([u,[u[1],-u[0]]])
    return np.array([x,p[2],y])
target=eye+40*axis
print("Глаз, цель",world(eye),world(target))
assert np.linalg.norm(world(eye)-[180.507291,3.703548,28.273275])<.001
assert np.linalg.norm(world(target)-[191.508195,20.176897,-10.561821])<.001
err=np.linalg.norm(project(camera,xyz)[0]-pix,axis=1)
print("Снимок 640 × 960, средняя и наибольшая ошибки, px",err.mean(),err.max())
folder=Path(sys.argv[1])
photo=Image.open(ROOT/"archiv/quellen/schloss/foto/Kernschloss_Bad_Mergentheim_20260412_0001.jpg")
frame=Image.open(folder/"shots/survey_sun.jpg")
assert frame.size==(1536,864) and photo.size==(1280,1920)
# Тот же угол зрения с коррекцией вертикалей у фотографа. Без перемещения углов стен.
s=432/np.tan(np.radians(74/2))
film=np.array([[s,0,768],[0,s,432],[0,0,1]])
rays=np.array([[1/f,0,-shift[0]/f],[0,1/f,-shift[1]/f],[0,0,1]])
M=film@look_at(eye,target)@rot.T@rays
M/=M[2,2]
print("Границы кадра в Godot",project((look_at(eye,target),eye,s,[768,432]),
      eye+np.array([[0,0,1],[640,0,1],[0,960,1],[640,960,1]])@rays.T@rot)[0])
model=frame.transform((640,960),Image.Transform.PERSPECTIVE,M.ravel()[:8],Image.Resampling.BICUBIC)
page=Image.new("RGB",(1370,1218),"#f3f1ea")
draw=ImageDraw.Draw(page)
def label(x,y,txt,size,bold=False):
    draw.text((x,y),txt,font=ImageFont.truetype("DejaVuSans"+("-Bold" if bold else "")+".ttf",size),
              fill="#193935")
label(30,18,"Bläserturm   /   Западное крыло с юга",33,True)
label(30,72,"12.04.2026    ·    Kernschloss 0001",22,True)
label(700,72,"Июль 1513    ·    Godot, дневной свет",22,True)
for x,im in [(30,photo.resize((640,960),Image.Resampling.LANCZOS)),(700,model)]:
    page.paste(im,(x,112))
    for start,end,col in [((52,602),(51,791),"#008382"),((450,328),(450,789),"#008382"),
                          ((181,175),(178,790),"#ca480e"),((161,255),(159,774),"#e79b1c"),
                          ((202,186),(198,772),"#e79b1c"),((52,645),(450,373),"#008382")]:
        draw.line([(start[0]+x,start[1]+112),(end[0]+x,end[1]+112)],col,2)
label(30,1087,"Бирюза — углы и нынешний карниз крыла. Жёлтый — стыки, красный — ось башни.",21,True)
label(30,1123,"1542 — повышение башни. С 1568 — перестройка крыльев. Круглая лестница слева без даты, опущена C.",20)
label(30,1154,"Привязка по девяти точкам. Среднее отклонение %.1f px, максимум %.1f px на 640 × 960. Эти точки заданы."%
      (err.mean(),err.max()),18)
label(30,1181,"Фото Tilman2007, Wikimedia Commons, CC BY-SA 4.0. Снимок уменьшен. Разметка и сопоставление CC BY-SA 4.0.",17)
page.save(folder/"20-linien.jpg",quality=92,optimize=True)


def pair(name,title,frames):
    width=1248
    height=702
    page=Image.new("RGB",(width+52,2*height+202),"#f3f1ea")
    d=ImageDraw.Draw(page)
    d.text((26,17),title,fill="#183833",font=ImageFont.truetype("DejaVuSans-Bold.ttf",34))
    for j,(key,caption) in enumerate(frames):
        y=82+j*(height+60)
        view=Image.open(folder/"shots"/(key+".jpg"))
        page.paste(view.resize((width,height),Image.Resampling.LANCZOS),(26,y))
        d.text((26,y+height+9),caption,fill="#183833",font=ImageFont.truetype("DejaVuSans.ttf",21))
    page.save(folder/name,quality=90,optimize=True)


pair("23-kehlen.jpg","Стыки кровель   /   Вид со двора",[
    ("joint_north_sun","Север. Скат служебного дома примыкает к северному углу. Над ним щипец склада."),
    ("joint_south_sun","Юг. Слева палас, справа зал и тыльный скат у Bläserturm. Соседние корпуса пока простые.")])
pair("24-stein.jpg","Кладка ворот и окна зала   /   Боковой свет",[
    ("entry_sun","Schloßthor. Бут набран рядами разной высоты. Вынос над порогом и плита Ордена — C."),
    ("west_hall_sun","Три больших окна только у зала. Ширина проёма 1,21 м, глубина до стекла 109 мм — F.")])


def reveal():
    """План левого косяка первого окна зала по фактическим треугольникам GLB."""
    from layout import Model
    import shapely as sh
    asset=Model(folder/"game/assets/city/schloss.glb")
    sheet=Image.new("RGB",(1510,935),"#f3f1ea")
    d=ImageDraw.Draw(sheet)
    def title(x,y,text,size,strong=False):
        font=ImageFont.truetype("DejaVuSans"+("-Bold" if strong else "")+".ttf",size)
        d.text((x,y),text,fill="#183833",font=font)
    title(38,25,"Верхний зал   /   Четверть и переплёт",40,True)
    title(40,90,"Горизонтальный разрез GLB на 9,23 м от пола крыла. Ров сверху, комната внизу. Размеры в миллиметрах, F.",22)
    colors={"MAT_Limestone":"#c5ad89","MAT_Oak_Old":"#846143","MAT_Glass":"#55828a"}
    for lod in (0,1):
        left=42+lod*734
        top=253
        title(left,136,f"LOD{lod}",26,True)
        d.rectangle((left,top-76,left+443,top+567),fill="#faf9f4")
        # Масштаб два пикселя на миллиметр. Берём обе стороны каждой замкнутой детали.
        for batch in asset.batches(f"SM_SchlossWest_LOD{lod}"):
            key=asset.data["materials"][batch["material"]]["name"]
            if key not in colors:
                continue
            v=asset.array(batch["attributes"]["POSITION"]).astype(float)
            tri=v[asset.array(batch["indices"]).reshape(-1,3)]
            mask=(tri[:,:,1].min(1)<9.2332)&(tri[:,:,1].max(1)>9.2332)
            lines=[]
            for face in tri[mask]:
                points=[]
                for p,q in zip(face,np.roll(face,1,axis=0)):
                    if (p[1]-9.2332)*(q[1]-9.2332)<0:
                        pt=p+(q-p)*(9.2332-p[1])/(q[1]-p[1])
                        points.append((pt[0],-pt[2]))
                lines.append(sh.LineString(np.round(points,6)))
            for piece in sh.get_parts(sh.polygonize(lines)):
                g=piece&sh.box(12.64,-.037,12.86,.28)
                if g.area>1e-8:
                    outline=[(left+round((x-12.64)*2000),top+round(y*2000)) for x,y in g.exterior.coords]
                    d.polygon(outline,fill=colors[key],outline="#193935",width=2)
        for mm,name,x in [(-11,"косяк",12.71),(0,"стена",12.646),(36,"четверть",12.78),(55,"дуб",12.82),(109,"стекло",12.854)]:
            if mm==36 and lod:
                continue
            y=top+mm*2
            start=left+round((x-12.64)*2000)
            d.line([(start,y),(left+458,y)],fill="#a4481d",width=2)
            d.ellipse((start-4,y-4,start+4,y+4),fill="#a4481d")
            title(left+470,y-16-(12 if mm==-11 else 0),f"{mm}   {name}",22,True)
        title(left,839,"Четверть сохранена" if not lod else "Убран малый уступ, глубины сохранены",23,True)
    title(42,887,"У обоих уровней проверены 10 окон. Обмазка и основное тело стены скрыты для чтения профиля.",20)
    sheet.save(folder/"34-schnitt.jpg",quality=94,optimize=True)


reveal()

pair("33-sockel.jpg","Цоколь и открытые углы    /    Боковой свет",[
    ("foot_sun","Северный шов. Широкая подошва и скос C. Верх скоса от 155 до 523 мм над нулём крыла, F."),
    ("bond_sun","У сохранившихся углов открыты короткие отрезки перевязки. Выступ у северного шва 0–14 мм от постели, F.")])

page=Image.new("RGB",(2150,1440),"#f3f1ea")
draw=ImageDraw.Draw(page)
label(35,21,"Каменная рама    /    Западное крыло",38,True)
label(36,80,"Godot 4.8, свет листа 15. Камера поднята к окну. Глубины в миллиметрах от извести, F.",24)
for j,(key,caption) in enumerate([
    ("frame_sun","На солнце. Выступ камня 3–11 мм по десяти окнам."),
    ("frame_shadow","Та же точка в тени. Дуб на 55 мм вглубь, стекло на 109 мм."),
    ("frame_side_sun","Вдоль стены. Скос с капельником и вынос отлива на 35–49 мм."),
    ("blocked_sun","Закладка кладовой на 142 мм глубже стены. Бывшие ворота справа.")]):
    x,y=35+1050*(j%2),139+644*(j//2)
    with Image.open(folder/"shots"/(key+".jpg")) as view:
        page.paste(view.resize((1029,579),Image.Resampling.LANCZOS),(x,y))
    label(x,y+591,caption,23)
page.save(folder/"32-laibung.jpg",quality=89,optimize=True)
