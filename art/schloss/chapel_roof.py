"""Два покрытия, желоб у ворот и звонница. Единственный колокол под шатром."""
import numpy as np
from chapel_form import Sketch,unit,at


class Roof(Sketch):
    def __init__(self,m):
        self.m=m

    def plate(self,key,rim,thickness):
        m=self.m
        rim=np.array(rim)
        m.loft("Tile",rim-[0,0,thickness],rim,"012",key)
        a,b,c,d=rim
        if key=="aisle":
            return
        if a[2]>b[2]+.3 or a[2]>c[2]:
            a,b,c,d=d,c,b,a
        for l,r in [(a,b),(a,d),(b,c)]:
            m.beam("Oak_Old",l-[0,0,.225],r-[0,0,.225],.139,.114,"01")
        for t in np.linspace(.035,.965,round(np.linalg.norm(b-a)/.86)):
            out=a*(1-t)+b*t
            top=d*(1-t)+c*t
            m.beam("Oak_Old",out-[0,0,.285],out+(top-out)*.119-[0,0,.285],.126,.125,"0")


def gutter(m,left,right,corner,normal):
    # Дубовая колода с выдолбленным пазом. Выпуск с востока над откосом.
    tangent=unit(right-left)
    length=np.linalg.norm(right-left)
    def xy(x,y):
        return left+x*tangent-normal*y
    def point(x,y,h):
        return at(xy(x,y),6.155-.0076*x+h)
    # Отвод под скатом, загнутый край частично входит в паз стены.
    section=[(-.04,.51),(.029,.51),(.044,.296),(.166,.251),(.158,.21),(-.035,.252)]
    def apron(x):
        return [at(xy(x,y),6.19+z) for y,z in section]
    m.loft("Iron",apron(-.019),apron((corner-left)@tangent),"012","flashing")
    # Под желобом непрерывная подшивка, врубленная в плоскость стены.
    def board(x):
        # Верх постели следует желобу. Под колодой сохраняется уклон.
        height=6.155-.0076*x
        return [at(xy(x,y),z) for y,z in [(-.019,5.701),(.469,5.865),(.469,6.375),
                      (.408,6.277),(.384,height+.021),(.037,height+.023),(.017,6.083),(-.019,6.083)]]
    m.loft("Oak_Old",board(-.063),board(length+.027),"012","bed")
    profile=[(.032,.21),(.086,.21),(.099,.092),(.337,.092),(.349,.21),
             (.405,.21),(.384,.034),(.339,0),(.094,0),(.032,.043)]
    # Карниз перекрывает паз, вода выходит в сторону рва.
    def cut(x):
        return [point(x,y,z) for y,z in profile]
    for x,y in zip([-.14,length*.5,length],[length*.5,length,length+.87]):
        m.loft("Oak_Old",cut(x),cut(y),"012","gutter")
    for x in np.linspace(.10,length-.11,12):
        m.beam("Oak_Old",point(x,-.1,-.078),point(x,.36,-.078),.141,.156,"0")
        m.beam("Iron",point(x,.407,-.02),point(x,.407,.17),.041,.039,"0")
    # Подкос последнего выпуска опирается на восточный щипец.
    m.beam("Oak_Old",point(length-.32,.225,-.074),point(length+.53,.19,-.074),.147,.17,"01")
    m.beam("Oak_Old",point(length-.071,.19,-.79),point(length+.442,.19,-.149),.102,.104,"0")


def turret(m,root,along):
    across=np.array([-along[1],along[0]])
    def f(x,y,z):
        return at(root+x*along+y*across,z)
    def square(width):
        return [f(x*width,y*width,0)[:2] for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    def wood(a,b,w,h,lod="01"):
        m.beam("Oak_Old",f(*a),f(*b),w,h,lod)
    # Прямые опоры уходят к паре стропил. Пол с выпуском, открытые стороны.
    m.prism("Board",square(.852),15.25,17.334,"012",tag="plank/stool")
    m.prism("Oak_Old",square(.974),17.334,17.514,"012")
    for x in (-.77,.77):
        for y in (-.77,.77):
            wood((x,y,17.514),(x,y,19.484),.205,.205,"012")
            wood((x,y*.867,18.901),(x,y*.292,19.484),.119,.119)
            wood((x*.867,y,18.901),(x*.292,y,19.484),.119,.119)
        wood((x,-.935,19.575),(x,.935,19.575),.184,.182)
        wood((-.678,x,19.575),(.678,x,19.575),.184,.182)
        wood((x,-.656,17.64),(x,.656,17.64),.122,.193)
        wood((-.656,x,17.64),(.656,x,17.64),.122,.193)
    # Двускатная кромка под стойками повторяет наклон главной кровли.
    for sign in (-1,1):
        wood((sign*.865,0,16.794),(sign*.865,-.89,15.478),.101,.086)
        wood((sign*.865,0,16.794),(sign*.865,.89,15.478),.101,.086)
    wood((-.805,0.,19.348),(.805,0.,19.348),.196,.241,"012")
    m.prism("Oak_Old",square(1.09),19.665,19.816,"012")
    def plate(r,z):
        return [at(t,z) for t in square(r)]
    m.loft("Tile",plate(1.178,19.816),plate(.052,22.407),"012","cap")
    m.beam("Iron",f(0,0,22.406),f(0,0,22.78),.083,.083,"01")
    # Один колокол, колода, подвес и язык. Снизу полость, язык виден.
    m.beam("Iron",f(0,0,19.25),f(0,0,18.955),.084,.086,"01")
    m.beam("Iron",f(0,0,18.981),f(0,0,17.963),.068,.068,"01")
    m.beam("Iron",f(0,0,18.081),f(0,0,17.942),.126,.126,"01")
    for lod,n in (("0",24),("1",12),("2",6)):
        ring=[(.038,19.055),(.272,19.018),(.335,18.936),(.371,18.491),(.447,18.274),
              (.559,18.178),(.579,18.092),(.488,18.092),(.31,18.415),(.228,18.911),(.038,18.936)]
        if lod=="2":
            ring=[(.05,19.21),(.316,18.99),(.567,18.092),(.05,18.105)]
        pts=[f(r*np.cos(a),r*np.sin(a),z) for a in np.arange(n)*np.pi*2/n for r,z in ring]
        size=len(ring)
        loops=[[i*size+j,i*size+(j+1)%size,((i+1)%n)*size+(j+1)%size,((i+1)%n)*size+j]
               for i in range(n) for j in range(size)]
        m.add("Iron",pts,loops,lod,"bell")


def roofs(m,p,a,b,c,d,k,v,w,t):
    roof=Roof(m)
    roof.saddle("nave",a,b,c,d,9.69,16.76)
    roof.saddle("choir",k,v,w,t,7.,11.65)
    run=unit(c-d)
    normal=unit(p[0]-a)
    # До стены ворот укладываем по линии шва. Вода со ската падает в жёлоб.
    delta=at(run*.14,0.)
    roof.plate("aisle",[at(d,9.25)-delta,at(c,9.25)+delta,
                         at(p[2]-.295*normal,6.4)+delta,at(p[0]-.295*normal,6.4)-delta],.185)
    for i,j,z in [(p[0],d,9.10),(p[2],c,9.10)]:
        m.beam("Oak_Old",at(i-.437*normal,6.243),at(j,z-.089),.137,.151,"01")
    # Желоб продолжается ещё на три метра за концом стены ворот.
    # Выпуск свободен над откосом, без упора в последний ряд черепицы.
    gutter(m,p[0],p[2],p[1],normal)
    for start,end,z,key in [((a+d)/2,(b+c)/2,16.76,"nave"),((k+t)/2,(v+w)/2,11.65,"choir")]:
        n=round(np.linalg.norm(end-start)/.405)
        for i in range(n):
            l=start+(end-start)*(i/n)
            r=start+(end-start)*((i+1)/n)
            m.beam("Tile",at(l,z-.016),at(r,z-.016),.214,.154,"0",.041,key)
        m.beam("Tile",at(start,z-.016),at(end,z-.016),.21,.154,"1",0,key)
    direction=unit((b+c-a-d)/2)
    turret(m,(a+d)/2+direction*3.15,direction)
