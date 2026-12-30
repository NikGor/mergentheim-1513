"""У въезда, на бастее, у палаты и кухни. Четыре группы листа 17."""
from math import cos, sin, pi, tau
from pathlib import Path
import sys
import bpy
from mathutils import Vector

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from game_mesh import asset, OAK, IRON, CLOTH, ROPE, CLAY, DARK, STRAW
from parts import rx, ry, rz, loft
from handwerk import counter, weather, timber, catch, FRONT, BOTH


def guard(m):
    # Самостоятельный навес. Стойки и раскосы несут два лежня.
    counter(m,1.56,.68,.809)
    for d in BOTH:
        x=.839*d
        m.box((x,.354,1.156),(.119,.116,2.528))
        timber(m,(x,.428,2.421),(x,-.731,2.143),.099)
        if m.lod<2:
            timber(m,(x,.347,1.625),(x,-.182,2.231),.081)
            m.box((0,d*.439-.135,2.306+d*.105),(1.98,.089,.092))
    n=(12,6,2)[m.lod]
    for j in range(n):
        m.box(((j+.5-n/2)*2.12/n,-.135,2.379+.004*sin(j)),
              (2.12/n-.003,1.397+.043*sin(j*2),.052),rot=rx(.235))
    # Жердь шлагбаума сложена у крайней стойки. Не пересекает проезд.
    m.bar((-1.34,.067,-.091),(-1.143,.368,3.82),.064,OAK,9)
    m.box((-.322,0,.952),(.602,.396,.292))
    m.box((-.322,0,1.128),(.641,.413,.068))
    if m.lod==2:
        return
    for d in BOTH:
        m.box((-.322+.218*d,-.201,.981),(.036,.024,.333),IRON)
        m.box((-.322+.218*d,0,1.163),(.036,.426,.022),IRON)
        m.ring((-1.232,.227,2.074+d*.059),.056,.081,.049,IRON,9,ry(.057)@rx(-.074))
    m.box((-.322,-.219,1.038),(.083,.029,.16),IRON)
    m.ring((-.322,-.244,.993),.025,.036,.027,IRON,9,FRONT)
    if not m.lod:
        for x in (-.54,-.104,-.322):
            for h in (.868,1.083):
                m.bar((x,-.215,h),(x,-.233,h),.012,IRON,7)
        for x in (-.862,.862):
            m.bar((x,-.707,2.159),(x,-.736,2.159),.018,IRON,7)
    # Мерная рейка с зарубками у коробки.
    m.box((.176,-.266,.827),(1.103,.048,.036),rot=rz(.067))
    if not m.lod:
        for i in range(13):
            m.box((-.318+i*.083,-.299+i*.00556,.846),(.006,.041 if i%3==0 else .024,.004),DARK)
    m.lathe((.477,-.074,.808),[(0,.079),(.03,.085),(.146,.093),(.173,.072),
            (.193,.082),(.192,.067),(.023,.064)],CLAY,18 if not m.lod else 8,soot=.56)
    m.ring((.568,-.074,.921),.039,.056,.031,CLAY,13,FRONT,soot=.66)
    for j in range(3):
        p=Vector((1.124+.093*j,-.247+.054*j,-.083))
        q=Vector((1.216+.058*j,.241,2.436+.126*sin(j*4)))
        m.bar(p,q,.021,OAK,7)
        m.bar(q-Vector((0,.019,.1)),q,.027,IRON,7)
        m.lathe(q,[(0,.019),(.082,.054),(.331,.002)],IRON,4,rx(-.18))
    for h in (1.123,1.175,1.23):
        m.ring((1.259,.022,h),.089,.106,.039,ROPE,11,rx(-.18))


def watch(m):
    # Подставка вдоль стены. Сбоку тюфяк на дощатом ложе.
    for d in BOTH:
        x=-.68+d*.647
        m.box((x,0,.581),(.109,.13,1.193))
        m.box((x,0,.06),(.179,.585,.122))
        for z in (.485,.919):
            m.box((x,-.124,z),(.096,.344,.072))
            if m.lod<2:
                m.box((x,-.261,z+.051),(.09,.063,.133))
    m.box((-.68,0,.208),(1.4,.086,.099))
    for j in range(2):
        z=.578+.436*j
        m.bar((-1.72,-.161,z),(-.711,-.161,z),.044,OAK,8)
        m.bar((-.761,-.161,z),(.37,-.161,z),.057,IRON,8)
        if m.lod<2:
            for x in (-.731,-.354,.313):
                m.bar((x,-.161,z),(x+.062,-.161,z),.067,IRON,8)
            m.bar((.374,-.161,z),(.38,-.161,z),.031,DARK,8)
            m.box((.099,-.161,z-.116),(.059,.046,.144),IRON)
            m.box((.063,-.161,z-.175),(.094,.047,.042),IRON)
    m.box((1.129,.068,.094),(1.284,.72,.161))
    if m.lod==2:
        m.box((1.124,.043,.263),(1.261,.697,.19),CLOTH)
        return
    # Скруглённые плечи, продавленная середина, жгуты утяжки.
    rows=[]
    for j in range(19):
        t=j/18
        s=.63+.37*sin(pi*t)**.33
        rows.append([(.477+1.291*t,.068+.348*s*cos(a),
                      .28+.133*s*sin(a)-.042*sin(pi*t)+.012*sin(j*2+a))
                     for a in [tau*k/12 for k in range(12)]])
    m.add(loft(rows),CLOTH,0,soot=.28)
    if m.lod:
        return
    for j in (2,16):
        m.cord(rows[j]+[rows[j][0]],.009,5)
    for i in range(32):
        m.bar((1.71,.054+.18*sin(i),.264+.053*cos(i*4)),
              (1.792+.031*sin(i*7),.046+.20*sin(i),.263+.067*cos(i*4)),.004,STRAW,3)
    # Кожаные вёдра с боковым швом, петлями и подвесом.
    for x,y in [(-1.59,-.184),(-1.018,-.226)]:
        m.lathe((x,y,0),[(0,.113),(.077,.127),(.306,.159),(.34,.167),(.34,.149),(.032,.096)],
                CLAY,16,soot=.86,wet=.45)
        for h,r in ((.035,.119),(.323,.165)):
            m.ring((x,y,h),r-.009,r+.005,.022,CLAY,16,soot=.96)
        m.cord([(x+.163*cos(i*pi/12),y-.205*sin(i*pi/12),.307-.108*sin(i*pi/12)) for i in range(13)],.011)
        for i in range(11):
            m.bar((x-.009,y-.121-.004*i,.052+.025*i),(x+.009,y-.122-.004*i,.06+.025*i),.002,ROPE,4)
    m.box((-.419,-.256,.055),(.568,.29,.097))
    for i in range(20):
        m.lathe((-.636+.054*(i%9),-.336+.06*(i//9),.127),
                [(-.024,.007),(-.015,.021),(0,.026),(.018,.019),(.024,.009)],IRON,8)


def hospital(m):
    for d in BOTH:
        m.bar((1.219*d,.223,-.125),(1.233*d,.233,2.083),.053,OAK,8)
    def line(x):
        return 1.767+.137*(x/1.23)**2
    if m.lod<2:
        m.cord([(i*.11,.217,line(i*.11)) for i in range(-12,13)],.01)
    for j,(center,width,length) in enumerate([(-.758,.756,1.285),(.028,.73,1.45),(.731,.586,1.11)]):
        rows=[]
        n=(29,9,4)[m.lod]
        for k in range(n):
            t=k/(n-1)
            x=center+(t-.5)*width
            h=line(x)
            w=.044*sin(21*t+j)+.025*cos(t*43)+.029*sin(8*t)
            length_at=length+.059*cos(4*t+2*j)+.032*sin(t*9+j)
            rows.append([(x,.22+y+w*f,h-z+.021*f*cos(13*t)) for y,z,f in [
                (-.019,-.017,.1),(-.068,.24,.63),(-.121,length_at,1.36),(-.109,length_at,1.36),
                (-.052,.23,.62),(.009,.049,.12),(.068,.227,.39),(.076,.224,.38),(.019,-.016,.1)]])
        m.add(loft(rows),'MAT_Lime' if j!=1 else CLOTH,0,soot=.027+.04*j)
    if m.lod==2:
        return
    if not m.lod:
        for x in (-1.104,-.422,-.29,.34,.49,.966):
            m.box((x,.199,line(x)+.013),(.027,.076,.106),rot=ry(.12*sin(16*x)))
    # Пара костылей с короткой подмышечной поперечиной.
    for i in range(2):
        x=.676+.288*i
        for d in BOTH:
            m.bar((x,-.326,-.019),(x+.062*d+.119,.054,1.295+.042*i),.024,OAK,7)
        m.bar((x+.019,-.123,.69),(x+.109,-.123,.69),.022,OAK,6)
        for k in range(5):
            def tip(j):
                return x-.039+.064*j,.054,1.281+.042*i+.007*(j-2.5)**2
            m.bar(tip(k),tip(k+1),.033,OAK,9)
    c=Vector((-.829,-.26,0))
    m.lathe(c,[(.071,.149),(.109,.241),(.215,.306),(.341,.321),(.486,.271),(.536,.28),
               (.564,.294),(.568,.261),(.436,.242),(.201,.217),(.107,.114)],IRON,22 if not m.lod else 9,soot=.45)
    for k in range(3):
        a=k*tau/3
        m.bar(c+Vector((.201*cos(a),.201*sin(a),-.021)),c+Vector((.176*cos(a),.176*sin(a),.159)),.032,IRON)
    if not m.lod:
        for d in BOTH:
            m.ring(c+Vector((d*.275,0,.512)),.042,.059,.03,IRON,13,FRONT)
        m.bar(c+Vector((0,0,.351)),c+Vector((0,0,.356)),.277,CLAY,20,soot=.66,wet=.93)
        m.bar(c+Vector((.084,0,.343)),c+Vector((.308,.017,.737)),.016,OAK)


def kitchen(m):
    if m.lod==2:
        m.box((-.61,0,.32),(.855,.695,.67),'MAT_Lime')
        m.box((.352,-.229,.122),(.911,.569,.253))
        return
    for j in range(3):
        for d in BOTH:
            for l,r in [(-1.048,-.55+.103*sin(j*4)),(-.545+.103*sin(j*4),-.167)]:
                m.box(((l+r)/2,d*.284,.094+.181*j),(r-l,.143,.177),'MAT_Lime',soot=.39+.137*j)
            m.box((-.608+.366*d,0,.094+.181*j),(.144,.427,.178),'MAT_Lime',soot=.33+.22*j)
    m.box((-.608,0,.463),(.629,.426,.041),IRON,soot=.9)
    for d in BOTH:
        m.box((-.608,d*.257,.591),(.818,.027,.039),IRON)
    for i in range(8):
        x=-.958+.101*i
        m.bar((x,-.279,.607),(x,.279,.607),.014,IRON,5)
    for d in BOTH:
        m.box((.382,-.218+d*.258,.161),(.904,.036,.243))
        m.box((.382+d*.432,-.218,.16),(.037,.493,.244))
    m.box((.382,-.218,.036),(.896,.534,.078))
    for x in (.696,.94):
        m.bar((x,.189,.246),(x+.136,.371,1.716),.022,OAK,7)
        if m.lod:
            m.bar((x,.189,.035),(x+.03,.227,.507),.083,OAK,7)
            continue
        for i in range(17):
            a=tau*i/17
            m.bar((x+.126*cos(a),.149+.093*sin(a),-.024+.026*sin(7*a)),
                  (x+.04+.034*cos(a),.223+.031*sin(a),.514+.022*cos(5*a)),.014,OAK,3,soot=.44)
        for z in (.301,.392):
            m.ring((x+.029,.201,z),.053,.076,.034,OAK,9,soot=.18)
    if not m.lod:
        for side in BOTH:
            x=.382+side*.451
            # Поворотная железная дужка на паре скоб.
            arc=[(x+side*.05*sin(i*pi/7),-.218+.122*cos(i*pi/7),.197+.117*sin(i*pi/7))
                 for i in range(8)]
            for a,b in zip(arc,arc[1:]):
                m.bar(a,b,.011,IRON,4)
            for y in (-.465,.028):
                m.bar((x-.023*side,y,.171),(x+.009*side,y,.171),.014,IRON,7)
        for x,y,h,a,kind in [(.366,-.361,.113,.07,'pike'),(.376,-.161,.107,3.1,'carp'),
                              (.302,-.23,.196,-.25,'barbel'),(.558,-.107,.203,2.9,'roach')]:
            start=len(m.settings)
            catch(m,x,y,h,a,kind)
            # Глаз рыбы занимает несколько точек. Используем тёмную часть железа.
            for i in range(start,len(m.settings)):
                mat,axis,wet,age,soot,piece,tone=m.settings[i]
                if mat==DARK:
                    m.settings[i]=(IRON,axis,wet,age,.85,piece,tone)
        for j in range(12):
            m.bar((-.839+.151*(j%4),-.147+.119*(j//4),.484),(-.812+.151*(j%4),-.13+.119*(j//4),
                  .538+.029*sin(j*4)),.055,'MAT_Lime',4,soot=.92)


MODELS=[('GuardTable',guard,2.75,.97,2.24),('WatchRack',watch,3.59,.84,1.19),
        ('SpitalKettle',hospital,2.55,1.13,1.89),('KitchenHearth',kitchen,2.21,1.071,1.53)]


def build(dest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.name='Courts'
    for i,(name,model,w,d,h) in enumerate(MODELS):
        def draw(m):
            if m.lod<0:
                m.box((0,0,h/2-.022),(w,d,h))
                return
            m.weather=weather
            model(m)
        asset(name,(i*5,0,0),draw,(15000,3000,450))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/'Courts.blend'),compress=True)


if __name__=='__main__':
    build(Path(sys.argv[-1]))
