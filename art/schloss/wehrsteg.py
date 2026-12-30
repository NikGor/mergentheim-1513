"""Настил на консолях старых HofRain и BurgHof. X вдоль прясла, Y во двор, Z от порога."""
import numpy as np
from bastei import S,START,U,N,WALK,GATE,RUN,OAK

LAST=np.linalg.norm(np.array(GATE["path"][-1])-START)
FLIGHTS=((0.,S-4.91),(S+4.91,RUN))
PITCH=.295
RISE=.186
STAIRS=29


def roof(m,a,b,lod):
    # Две наклонные плоскости с кобылками и тенью под свесом.
    for y in (-.96,2.52):
        profile=[(y,2.305),(.76,3.54),(.76,3.685),(y,2.45)]
        m.prism("Shingle",profile,a,b,lod,0,"slope")
        if lod=="0":
            for j in range(1,10):
                q=np.array([y,2.432])+j/10*np.array([.76-y,1.235])
                m.beam("Shingle",[a,*q],[b,*q],.052,.049,lod,tag="lap")
            m.box(OAK,a,y-.042,2.275,b,y+.042,2.413,lod)
    m.box(OAK,a,.642,3.368,b,.87,3.578,lod)
    m.box(OAK,a,.666,3.611,b,.858,3.723,lod)
    m.box(OAK,a,2.012,2.245,b,2.201,2.439,lod)
    m.box(OAK,a,-.428,2.25,b,-.206,2.43,lod)


def sill(m,x,lod,breaks):
    profile=[(-.726,.787),(-.726,.882),(-.44,.925)]
    if lod!="0" or not breaks:
        m.prism("Limestone",profile+[(.574,.962),(.574,.787)],x-.488,x+.488,lod,0,"drip")
        return
    # Скол проходит через ребро одного блока. Вглубь и вниз камень откалывается
    # по-разному, а тыльный уклон к щели остаётся непрерывным.
    sections=[(-.488,.007,.006),*breaks,(.488,.009,.006)]
    vertices=[]
    faces=[]
    for offset,depth,drop in sections:
        section=profile+[(.574-depth,.962-.037*depth),(.574,.962-drop),(.574,.787)]
        start=len(vertices)
        vertices.extend((x+offset,y,z) for y,z in section)
        if start:
            for i in range(6):
                j=(i+1)%6
                faces.append([start+i-6,start+j-6,start+j,start+i])
    faces.extend([list(range(6)),list(range(start,start+6))])
    m.add("Limestone",vertices,faces,lod,"drip")


def screen(m,a,b,spans,lod):
    # Под верхней кладкой в толще остаётся старая черепичная шапка.
    # Нижний край новой стены опущен с уклоном вдоль HofRain.
    def seat(x):
        return 6.16-WALK+1.241*x/RUN-.145
    # Вынос торца перекрывает обрез черепицы в плоскости старой стены.
    l=a-.035 if a==0 else a
    r=b+.035 if b==RUN else b
    m.prism("Rubble",[(l,seat(l)),(r,seat(r)),(r,.7),(l,.7)],-.693,.69,lod,1,"seat")
    if lod=="0":
        for l,r in zip(spans,spans[1:]):
            for x in np.linspace(l,r,5)[:-1]:
                d=(r-l)/4.
                m.box("Limestone",x,-.723-.017*np.cos(5*x),.587,x+d-.006,.703,.746,lod,"drip")
    else:
        m.box("Limestone",a,-.719,.594,b,.691,.739,lod,"drip")
    if lod=="2":
        m.box("Lime",a,-.62,.73,b,.51,2.36,lod)
        return
    m.box("Lime",a,-.626,.737,b,.503,.921,lod)
    m.box("Lime",a,-.626,1.905,b,.503,2.344,lod)
    for i,(l,r) in enumerate(zip(spans,spans[1:])):
        x=(l+r)/2+.109*np.cos(l*1.78)
        # Широкая внутренняя ниша за узкой бойницей.
        for sign,t in ((-1,l),(1,r)):
            m.prism("Lime",[(t,-.626),(x+sign*.214,-.626),(x+sign*.215,-.44),
                             (x+sign*.457,.503),(t,.503)],.921,1.905,lod)
            levels=[.92,1.266,1.587,1.91] if lod=="0" else [.92,1.91]
            for k,(g,h) in enumerate(zip(levels,levels[1:])):
                m.prism("Limestone",[(x+sign*j,d) for j,d in [
                    (.106,-.658-.009*np.cos(k+x)),(.246,-.659),(.246,-.452),(.49,.515),
                    (.345,.515),(.106,-.429)]],g,h,lod,tag="jamb")
        chips={
            (True,2):[(-.31,.012,.008),(-.269,.052,.025),(-.171,.094,.069),
                      (-.118,.073,.047),(-.044,.076,.031),(.013,.01,.008)],
            (True,4):[(.095,.008,.01),(.155,.043,.039),(.232,.037,.026),
                      (.257,.083,.051),(.313,.062,.054),(.372,.011,.008)],
            (False,1):[(-.052,.007,.009),(.012,.036,.048),(.079,.081,.062),
                       (.165,.022,.03),(.24,.006,.009)]}
        sill(m,x,lod,chips.get((a==0,i)))
        m.box("Limestone",x-.50,-.662,1.855,x+.50,.531,2.055,lod,"lintel")


def foundation(m,x,lod,covered):
    m.box(OAK,x-.099,.41,-.398,x+.099,2.34,-.177,lod)
    m.beam(OAK,[x,.42,-1.92],[x,2.062,-.345],.18,.18,lod,.018 if lod=="0" else 0)
    m.box(OAK,x-.083,2.014,-.248,x+.083,2.181,2.33 if covered else 1.09,lod)
    if covered:
        m.box(OAK,x-.083,-.704,2.094,x+.083,2.266,2.256,lod)
        for e in (-.88,2.466):
            m.beam(OAK,[x,e,2.267],[x,.76,3.49],.16,.145,lod)
        if lod=="0":
            for d in (-1,1):
                if (d<0 and (x<.01 or abs(x-S-4.91)<.01)) or (d>0 and (abs(x-RUN)<.01 or abs(x-S+4.91)<.01)):
                    continue
                m.beam(OAK,[x,2.106,1.595],[x+d*.718,2.106,2.324],.109,.141,lod)
    else:
        m.box(OAK,x-.077,.592,-.28,x+.077,.741,1.09,lod)
    if lod=="0":
        m.box("Limestone",x-.166,.36,-2.116,x+.166,.862,-1.806,lod,"support")
        m.box("Limestone",x-.14,.42,-2.29,x+.14,.777,-2.105,lod,"support")
        m.beam("Iron",[x-.116,2.09,-.25],[x+.117,2.09,-.25],.044,.044,lod,.009)


def deck(m,a,b,lod):
    # Доходят до внутреннего настила под сквозными дверями.
    if lod=="0":
        for y in (.774,1.401,2.027):
            m.box(OAK,a,y-.083,-.218,b,y+.083,-.078,lod)
        count=round((b-a)/.278)
        x=np.linspace(a,b,count+1)
        x[1:-1]+=.035*np.sin(x[1:-1]*4.41)
        for i,(l,r) in enumerate(zip(x,x[1:])):
            m.box("Board",l+.0025,.569,-.086,r-.0025,2.193+.013*np.cos(i),-.002-.004*(i%3),lod)
    else:
        m.box(OAK,a,.569,-.217,b,2.193,-.006,lod)


def gate(m,lod):
    # Местная система Burggassentor. Отклонение его щеки от торца стены 2,47°.
    d=np.subtract(GATE["origin"][:2],GATE["street"])
    d=d/np.linalg.norm(d)
    e=np.array([-d[1],d[0]])
    def p(x,y):
        q=GATE["origin"][:2]+x*e+y*d-START
        return [q@U,q@N]
    def plank(x,y,X,Y,z,h):
        m.prism(OAK,[p(x,y),p(X,y),p(X,Y),p(x,Y)],z,h,lod)
    if lod=="0":
        for i in range(10):
            plank(-4.96,-.14+.25*i,-3.39,.105+.25*i,-.096,-.003)
        for x in (-4.825,-3.563):
            plank(x-.082,-.14,x+.082,2.36,-.266,-.093)
    else:
        plank(-4.96,-.14,-3.39,2.36,-.241,0)
    for y in (.105,2.239):
        if lod!="3":
            m.beam(OAK,[*p(-3.304,y),-1.715],[*p(-4.83,y),-.246],.174,.194,lod)
            plank(-4.91,y-.091,-4.75,y+.091,-.225,1.096)
    for z in ([0] if lod=="3" else [.46,1.]):
        h=1.08 if lod=="3" else z+.099
        plank(-4.96,-.13,-4.84,2.361,z,h)
        plank(-4.86,2.245,-3.39,2.36,z,h)


def stairs(m,lod):
    a=1.77
    end=a+STAIRS*PITCH
    dz=-RISE*STAIRS
    # Последнее подступенье уходит в двор. В физике поверх ступеней один скат.
    m.box(OAK,0,2.055,-.244,a,3.99,0.,lod)
    if lod=="3":
        m.prism(OAK,[(a,-.314),(end,dz-.314),(end,dz),(a,0)],2.224,3.95,lod,1)
        m.box(OAK,0,.573,0,.1,3.99,1.107,lod)
        m.box(OAK,.084,3.867,0,a,3.99,1.107,lod)
        for y in (2.254,3.827):
            m.prism(OAK,[(a,-.25),(end,dz-.25),(end,dz+1.059),(a,1.059)],y,y+.123,lod,1)
        return
    if lod=="2":
        m.prism(OAK,[(a,-.334),(end,dz-.334),(end,dz),(a,0)],2.229,3.95,lod,1)
    else:
        for i in range(STAIRS):
            x=a+i*PITCH
            m.box(OAK,x,2.23,-.111-i*RISE,x+.322,3.937,-.011-i*RISE,lod)
    for h in (.48,1.):
        m.box(OAK,0,3.874,h,a,3.984,h+.104,lod)
        m.box(OAK,.022,.49,h,.13,3.91,h+.104,lod)
    for y in (2.31,3.875):
        m.beam(OAK,[a-.083,y,-.149],[end+.02,y,dz-.24],.194,.244,lod)
        m.beam(OAK,[a-.04,y,1.055],[end,y,dz+1.055],.122,.113,lod)
        if lod=="2":
            continue
        for i in range(0,30,4):
            x=a+PITCH*i
            m.box(OAK,x-.068,y-.072,-.292-i*RISE,x+.068,y+.072,1.054-i*RISE,lod)
        for x in (.12,1.67):
            m.box(OAK,x-.091,y-.09,-7.702,x+.091,y+.09,1.072,lod)
        m.beam(OAK,[.136,y,-2.06],[1.718,y,-.22],.14,.161,lod)
        m.box(OAK,6.418,y-.097,-6.431,6.611,y+.097,-3.089,lod)
        m.beam(OAK,[1.671,y,-5.923],[6.522,y,-3.162],.161,.179,lod)
        m.beam(OAK,[1.64,y,-4.712],[.13,y,-3.409],.155,.162,lod)
    for x in (.12,1.67):
        m.beam(OAK,[x,2.31,-4.18],[x,3.855,-2.087],.162,.172,lod)
        m.beam(OAK,[x,3.855,-4.18],[x,2.31,-2.087],.152,.152,lod)
        m.box(OAK,x-.115,2.23,-4.226,x+.115,3.972,-4.046,lod)
    if lod=="0":
        for x in (.12,1.67):
            for y in (2.31,3.875):
                m.box("Limestone",x-.198,y-.2,-9.6,x+.198,y+.2,-7.571,lod,"support")


def bridge(m,lod):
    if lod=="3":
        m.box(OAK,0,.568,-.247,LAST,2.2,0,lod)
        for a,b in FLIGHTS:
            m.box(OAK,a,-.704,-1.212,b,.676,2.405,lod)
        m.box(OAK,RUN,.518,-.162,LAST,.735,1.062,lod)
        for a,b in ((1.77,S-4.49),(S+4.49,LAST)):
            m.box(OAK,a,2.026,0,b,2.171,1.08,lod)
        for x in (.12,1.67,6.51):
            for y in (2.31,3.875):
                m.box(OAK,x-.093,y-.093,-7.66,x+.093,y+.093,-.247 if x<5 else -3.067,lod)
        return
    deck(m,0,S-3.712,lod)
    deck(m,S+3.712,LAST,lod)
    for a,b in FLIGHTS:
        spans=np.linspace(a,b,round((b-a)/3.17)+1)
        screen(m,a,b,spans,lod)
        roof(m,a,b,lod)
        if lod!="2":
            for x in spans:
                foundation(m,x,lod,True)
            if lod=="0":
                for x in (spans[:-1]+spans[1:])/2:
                    for e in (-.89,2.441):
                        m.beam(OAK,[x,e,2.26],[x,.76,3.459],.098,.124,lod)
    if lod!="2":
        for x in np.linspace(RUN+.19,LAST-.084,6):
            foundation(m,x,lod,False)
    for h in ([1.] if lod=="2" else [.465,1.]):
        for a,b in ((1.77,S-4.455),(S+4.455,LAST)):
            m.box(OAK,a,2.038,h,b,2.155,h+.106,lod)
        m.box(OAK,RUN,.625,h,LAST,.737,h+.106,lod)


def build(m):
    # Строка настила даёт два конца и не вырезает из макета второе прясло.
    m.frame("schloss_wehrsteg","SchlossWehrsteg","bridge",[],START,U,WALK,end=[*START+LAST*U,WALK],
            house_tone=.53,oak_finish="silver_grey")
    for lod in "0123":
        bridge(m,lod)
        gate(m,lod)
        stairs(m,lod)
    for part in m.GEOM["SchlossWehrsteg"]:
        x,y,z=np.asarray(part[1]).T
        part[1]=np.column_stack((-y,x,z)).tolist()
