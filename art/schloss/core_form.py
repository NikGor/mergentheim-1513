"""Проверка форм 45. Отдельная сцена без подмены игровых строк.
Метры плана, Blender +Y на север. Высоты от пола двора, все места проёмов C.
"""
from pathlib import Path
import json
import sys
import numpy as np

# Участки примыкания к западу сохраняют скат west.adjoining. Север ниже паласа.
# Индексы рёбер от нулевой точки каждого контура plan-1513.
ROOFS={
    "palas": (11.02,6.2,[(201,7),(211,9),(225,20)],[0,1,2,2,1,0]),
    "southeast":(8.27,4.87,[(230,24),(229,37)],[0,0,1,1,0]),
    "schlosskapelle":(10.64,7.1,[(226,49),(237,52),(248,55)],[0,1,1,1,2,2,1,1,1,0]),
    "northeast":(10.43,5.86,[(214,66),(222,61),(229,61)],[0,1,2,2,2,2,2,1,0]),
    "north":(9.43,5.95,[(182,56),(194,64),(204,68)],[0,0,1,2,2,2,2,2,1,0,0])}

# Расстояние вдоль стороны, отметка подоконника, ширина, высота, назначение.
# Сдвоенная аркада на бывшем западном торце скрыта примыканием. Во дворе
# две группы меньших светов в зал и в комнату за ним, без повтора аркады.
CUTS={
 "palas":{
  0:[(6.7,5.9,.45,.96,"light"),(14,3.8,.17,.81,"slit"),(16.8,7.2,.73,1.3,"light")],
  1:[(4,4.2,.17,.8,"slit"),(8.4,6.7,.52,1.1,"light"),(10,6.7,.52,1.1,"light"),(17.2,5.1,.19,.9,"slit")],
  3:[(3.4,0,1.37,2.4,"door"),(6.4,1.42,.19,.9,"slit"),(5.2,5.3,.65,1.1,"light"),
     (6.6,5.3,.61,1.1,"light"),(10,.2,2.03,2.81,"fill"),(11.9,4.25,.44,.78,"light"),
     (16.15,7.06,.92,1.76,"light"),(17.82,7.06,.92,1.76,"light"),(19.49,7.06,.92,1.76,"light"),
     (15.25,1.6,.23,.74,"slit"),(21.3,.02,1.48,2.51,"door"),(22.65,4.7,.27,.87,"slit")],
  4:[(2.07,6.75,.65,1.28,"light"),(3.45,6.75,.6,1.28,"light"),(6.2,3.72,.24,.89,"slit")]},
 "southeast":{1:[(6.5,4,.21,.9,"slit")],3:[(2.38,0,1.25,2.2,"door"),(5,1.55,.18,.7,"slit"),
                      (6,4.66,.52,.99,"light"),(7.47,4.66,.43,.99,"light")]},
 "north":{
  1:[(2.82,4.82,.21,.87,"slit"),(6.58,1.84,.19,.84,"slit"),(9.87,3.45,.97,1.93,"fill"),
     (11.31,6.34,.51,1.03,"light"),(12.54,6.34,.51,1.03,"light")],
  2:[(2.3,1.78,.17,.87,"slit"),(5.23,5.62,.24,.92,"slit"),(10.32,3.25,.33,.74,"slit")],
  4:[(3.2,5.11,.38,.9,"light")],7:[(3.1,.05,1.15,2.15,"door"),(4.5,5.42,.6,.98,"light"),
         (6.1,5.42,.6,.98,"light"),(9,1.6,.19,.68,"slit")],
  8:[(2.1,3.88,.5,1.03,"light"),(5.2,0,1.24,2.2,"door")],9:[(3.2,5.47,.38,.93,"light")]},
 "northeast":{0:[(3.55,3.75,.18,.81,"slit"),(10.84,5.8,.62,1.12,"light")],
    2:[(3.806,-.7,3.672,5.1,"pass"),(4.3,6.22,.37,.84,"light")],
    7:[(2.235,-.7,3.61,5.1,"pass"),(6.7,1.55,.18,.82,"slit"),(8.9,5.5,.57,1.07,"light"),
       (10.4,5.5,.57,1.07,"light")]},
 "schlosskapelle":{9:[(5.62,.02,1.79,3.24,"door"),(6.36,5.38,1.12,3.23,"choir")],
       4:[(4.15,4.25,1.06,3.65,"choir")],5:[(3.5,4.25,1.06,3.65,"choir"),(7,4.25,1.06,3.65,"choir")]}}

def arch(x,z,w,h,point):
    import shapely as sh
    if not point:
        return sh.box(x-w/2,z,x+w/2,z+h)
    t=np.linspace(-1,1,19)
    return sh.Polygon([(x-w/2,z),*zip(x+t*w/2,z+h-w*.585*(1-np.sqrt(1-t*t))**.61),
                       (x+w/2,z)])

def wall(m,project,length,top,end,mat,cuts,scar=None):
    """Стык обмазки и бута, рассечённая толща с четвертью. След навеса в кладке."""
    import shapely as sh
    def fill(poly,material,front,back):
        for tri in m.triangles(poly):
            m.loft(material,[project(x,y,front) for x,y in tri],[project(x,y,back) for x,y in tri],"0")
    wall=sh.Polygon([(0,-5.7),(length,-5.7),(length,end),(0,top)])
    for x,z,w,h,use in cuts:
        hole=arch(x,z,w,h,use in ("door","fill","choir"))
        border=.18 if w>.8 else .112
        outer=hole.buffer(border,join_style="mitre") if use!="pass" else hole
        assert wall.covers(outer),(x,z,length)
        wall-=outer
        if use=="pass":
            continue
        fill(outer-hole,"Limestone",-.008,.49)
        if use=="fill":
            fill(hole,"Mortar",.052,.5)
        elif use=="door":
            fill(hole,"Oak_Old",.189,.46)
            for y in [z+h*.21,z+h*.66]:
                fill(sh.box(x-w*.47,y,x+w*.17,y+.067),"Dark",.161,.195)
        else:
            fill(hole,"Glass" if use in ("light","choir") else "Dark",.215,.48)
            if w>.56:
                for p in [sh.box(x-.034,z,x+.034,z+h),sh.box(x-w/2,z+h*.66,x+w/2,z+h*.66+.067)]:
                    fill(hole&p,"Oak_Old",.09,.22)
    if scar:
        x,z,X,Z=scar
        for t in np.linspace(.08,.92,5):
            a,h=x+t*(X-x),z+t*(Z-z)
            hole=sh.box(a-.096,h-.21,a+.096,h-.013)
            fill(hole&wall,"Dark",.174,.45)
            wall-=hole
        strip=sh.LineString([(x,z),(X,Z)]).buffer(.092,cap_style="flat")
        fill(strip&wall,"Mortar",.024,.45)
        wall-=strip
    if mat=="Rubble":
        fill(wall,mat,0,.49)
        return
    rng=np.random.default_rng(int(length*115))
    a=np.linspace(0,length,int(length*10)+3)
    v=1.33+.28*np.cos(a*1.6)+.87*(.5+.5*np.sin(.77*a))**4+rng.uniform(-.137,.137,len(a))
    base=sh.Polygon([(0,-8),*zip(a,v),(length,-8)])
    fill(wall&base,"Rubble",.023,.49)
    fill(wall-base,mat,0,.49)

def keep(m):
    # Дверь на восток-юго-восток. Нижнее помещение доступно только сверху.
    centre=np.array(m.C["bergfried"]["center"])*[1,-1]
    R=m.C["bergfried"]["radius"]
    angles=np.arange(32)*np.pi/16-np.pi/32
    p=centre+np.column_stack([np.cos(angles),np.sin(angles)])*R
    m.hip(p,18.46,[centre],7.3,[0]*32,.24)
    def polar(s,z,d):
        a=s/R-np.pi/8
        return [*(centre+(R-d)*np.array([np.cos(a),np.sin(a)])),z]
    # Разбиение по цилиндру ограничивает хорду до 88 см, кроме участка двери.
    lights={0:[(0,6.02,1.06,2.22,"door")],3:[(0,11.38,.19,1.06,"slit")],
            5:[(0,15.78,.43,.83,"light")],10:[(0,8.35,.17,.82,"slit")],
            13:[(0,15.33,.25,.9,"slit")],20:[(0,10.36,.18,.84,"slit")],
            26:[(0,15.51,.34,.92,"light")],29:[(0,4.07,.15,.73,"slit")]}
    step=R*np.pi/16
    for i in [0,*range(2,31)]:
        length=step*(3 if i==0 else 1)
        def project(x,z,d):
            # Свод проёма опирается на прямые косяки внутри хорды.
            a=polar(i*step-length/2,z,d)
            b=polar(i*step+length/2,z,d)
            return np.array(a)+(np.subtract(b,a))*(x/length)
        wall(m,project,length,18.34,18.34,"Rubble",
             [(length/2,*c[1:]) for c in lights.get(i,[])])
    def beam(a,b,w,h):
        m.beam("Oak_Old",polar(*a),polar(*b),w,h)
    for s in [-.64,.64]:
        beam((s,5.87,.29),(s,5.87,-1.23),.18,.19)
        beam((s,4.65,.37),(s,5.84,-1.03),.145,.145)
        beam((s,5.9,-1.09),(s,6.97,-1.09),.105,.105)
        beam((s,6.91,-1.09),(s,6.91,.34),.091,.082)
    for j in np.arange(-1.12,.34,.16):
        beam((-.772,6.,j),(.772,6.,j),.158,.085)
    for s in [-.26,.26]:
        beam((s,0,-2.74),(s,6.57,-1.13),.082,.102)
    for z in np.arange(.27,5.98,.275):
        d=-2.74+1.61*z/6.57
        beam((-.27,z,d),(.27,z,d),.048,.052)

def study(folder):
    import shapely as sh
    import layout as m
    from west import adjoining,seam
    def dump(key):
        for part in m.parts:
            for v in part[1]:
                v[2]+=m.LEVEL
        (folder/(key+".json")).write_text(json.dumps(dict(parts=m.parts)))
        m.parts=[]
    m.parts=[]
    keep(m)
    dump("keep")
    for key,(h,r,ridge,join) in ROOFS.items():
        p=np.array(m.C[key]["outline"])*[1,-1]
        sign=1 if sh.is_ccw(sh.Polygon(p).exterior) else -1
        eaves=np.full(len(p),h+.12)
        if key in ("north","palas"):
            adjoining(m,key,p,h,ridge,join,r)
            m.parts[:]=[part for part in m.parts if part[0]=="Tile"]
            eaves[0]=eaves[-1]=seam(key)[0]
        else:
            m.hip(p,h+.12,ridge,r,join,.266)
        for i,(l,u) in enumerate(zip(p,np.roll(p,-1,axis=0))):
            a=m.unit(u-l)
            normal=sign*np.array([-a[1],a[0]])
            def project(x,z,d):
                return [*(l+a*x+normal*d),z]
            scar={("north",1):(6.79,3.165,12.38,3.165),("palas",3):(8,4.35,11.39,3.35)}.get((key,i))
            mat="Chalk" if key in ("north","southeast") else "Lime"
            wall(m,project,np.linalg.norm(u-l),eaves[i]-.05,eaves[(i+1)%len(p)]-.05,
                 mat,CUTS[key].get(i,[]),scar)
        if key=="northeast":
            gate=np.array(m.C["inneres-tor"]["outline"])*[1,-1]
            for a,b in [(0,1),(2,3)]:
                edge=sh.LineString([gate[a],gate[b]]) & sh.Polygon(p)
                v,u=edge.coords
                m.beam("Rubble",[*v,1.86],[*u,1.86],.14,5.08)
            m.prism("Oak_Old",(sh.Polygon(gate)&sh.Polygon(p)).exterior.coords[:-1],4.36,4.43)
        dump(key)

if __name__=="__main__":
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    folder=Path(sys.argv[-1])
    if "--" in sys.argv:
        from wing_form import export
        for key in ["keep",*ROOFS]:
            export(folder,key,"Core"+key.title())
    else:
        study(folder)
