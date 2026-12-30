"""Доминиканский двор. Запуск из Blender, каталог вывода за пределами проекта."""
from math import sin, cos, pi
from pathlib import Path
import sys
import json
import bpy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'kirchen')]
import setting as c
from campus import begin,save,wall_run as make_wall,cover,braces,works
from parts import Wall,box,slab,prism,strut,section,arc
from east import vault


HALL='02_Hall'
CHURCH='03_Choir'
VAULT='04_Vault'
TIMBER='05_Trusses'
SKIN='06_NaveRoof'
CONVENT='07_Convent'
WALK='08_Cloister'
FRAMES='09_InnerRoof'
TILES='10_ConventRoof'
GARDEN='11_Precinct'


# Оси фактических проёмов для заполнений игровой сцены.
lights={}


def wall_run(key,g,w,level,cap,holes,**kwargs):
    for i,(u,width,h,z,rise,kind) in enumerate(holes):
        lights[f'{key}_{i:02}']=(w.p(u,0,-w.t/2)[:2],w.dx,w.dy,width/2,h,z,rise,kind)
    make_wall(key,g,w,level,cap,holes,**kwargs)


def west_front():
    # 04, снимок Tilman2007. Точка отсчёта у лестницы сохраняет посадку двора.
    w=Wall((.44,7.8),(.44,-7.8),.88)
    lintel=5.49-c.DATUM
    wall_run('Front',HALL,w,0,5.78,[(7.82,2.22,c.PORTAL,lintel,1.48,'portal')])
    w.form('Tympanum',HALL,'cut',arc(7.82,1.11,1.48,lintel,-1,0)+arc(7.82,1.11,1.48,lintel,1,0)[-2::-1],0,.23)
    for i in range(7):
        box(f'Step{i}',HALL,'cut',-.36*(7-i),-1.96,-1.50,-.36*(6-i),1.92,c.PORTAL*(i+1)/7)
    w.rect('Hood',HALL,'cut',0,5.69,w.n,5.82,-.51,.14)
    # Стрела большого окна заходит в треугольник. Край каждого простенка
    # подрезан по тому же уклону от пят щипца к вершине.
    def top(u):
        return c.GABLE-abs(7.8-u)*(c.GABLE-c.EAVE)/7.8
    u=7.59
    spring=16.67-c.DATUM-2.17
    sill=7.92-c.DATUM
    lights['FrontLight']=((0,.21),0,-1,1.25,sill,spring,2.17,'light')
    l,r=w.opening('FrontLight',HALL,u,2.5,sill,spring,2.17,16.0,.22,bottom=5.78)
    w.rect('FrontLip',HALL,'cut',l,sill-.14,r,sill,-.52,.16)
    w.tracery('FrontLight',HALL,u,2.5,spring,2.17,sill,count=3)
    w.ring('FrontCircle',HALL,u,spring+1.33,.68,.112,.22,'cut')
    w.form('NorthCheek',HALL,'masonry',[(0,5.78),(l,5.78),(l,top(l)),(0,c.EAVE)])
    # Два малых света по Мериану. На снимке различима лишь верхняя закладка.
    for i,(base,head,cap) in enumerate(((5.78,9.21,10.36),(10.36,13.89,14.70))):
        wall_run('Stair'+str(i),HALL,Wall((.44,7.8-r),(.44,-3.70),.88),base,cap,
                 [(10.23-r,.83,head-1.44,head,0,'plain')],under=False)
    w.form('SouthCheek',HALL,'masonry',[(11.5,5.78),(15.6,5.78),(15.6,c.EAVE),(11.5,top(11.5))])
    w.form('StairHead',HALL,'masonry',[(r,14.7),(11.5,14.7),(11.5,top(11.5)),(r,top(r))])
    wall_run('Loft',HALL,Wall((.44,7.8-l),(.44,7.8-r),.88),16.,20.40,
             [(7.47-l,.46,19.12,20.16,0,'plain')],under=False)
    w.form('WestGable',HALL,'masonry',[(l,20.40),(r,20.40),(r,top(r)),(7.8,c.GABLE),(l,top(l))])


def sanctus(x,base):
    # Две балки на соседних парах, короткий восьмерик и игла по M и LABW.
    def pt(i,h,r):
        angle=(i+.5)*pi/4
        return x+r*cos(angle),r*sin(angle),base+h
    for side in (-1,1):
        y=side*.51
        box('BellBearer'+str(side),TIMBER,'oak',x-1.7,y-.10,base-1.35,x+1.7,y+.10,base-1.09)
    slab('Sanctus_Sole',SKIN,'oak',[pt(i,0,1.02)[:2] for i in range(8)],base,base+.20)
    for i in range(8):
        strut(f'BellPost{i}',SKIN,'oak',pt(i,-1.09,.88),pt(i,2.57,.88),.17,.17)
        strut(f'BellHead{i}',SKIN,'oak',pt(i,2.57,.88),pt(i+1,2.57,.88),.16,.19)
        for j,(a,b,ra,rb) in enumerate(((-1.61,.62,1.,1.),(2.64,3.64,1.21,.77),(3.64,10.85,.77,.062))):
            def face(k):
                return [pt(k,a,ra),pt(k,b,rb),pt(k,b,rb-.055),pt(k,a,ra-.055)]
            prism(f'BellFace{i}_{j}',SKIN,'oak' if not j else 'cover',face(i),face(i+1))
    box('CrossStaff',SKIN,'oak',x-.065,-.065,base+10.70,x+.065,.065,base+12.55)
    strut('CrossArm',SKIN,'oak',(x-.61,.48,base+11.95),(x+.61,-.48,base+11.95),.118,.12)


def pair(key,x,half,eave,ridge,thick):
    # Верхние грани ног параллельны скату. Между ними и низом кровли
    # остаются 52 мм по вертикали. У конька подрезаем обе ноги по оси.
    slope=(ridge-eave)/half
    heel=half-(.25+.052)/slope
    head=(.27-.052)/slope
    z0,z1=eave+.25,ridge-.27
    box(key+'_Tie',TIMBER,'oak',x-thick/2,-heel,eave,x+thick/2,heel,z0)

    def inside(z):
        return (heel-.275)*(z1-z)/(z1-z0)

    for sign in (-1,1):
        section(key+f'_Foot{sign}',TIMBER,'fir',x,thick*.88,[
            (sign*inside(z0),z0),(sign*heel,z0),(sign*head,z1),(0,z1)])
        level=eave+(ridge-eave)*.32
        strut(key+f'_Strut{sign}',TIMBER,'oak',(x,sign*half*.43,z0),
              (x,sign*inside(level),level),thick*.70,thick*.85)
    a=eave+.472*(ridge-eave)
    b=a+.148
    section(key+'_Collar',TIMBER,'fir',x,thick,[
        (-inside(a),a),(inside(a),a),(inside(b),b),(-inside(b),b)])


def hall():
    # Северный бок открывается на улицу, южный почти весь занят монастырём.
    w=Wall((27.82,7.36),(.88,7.36),.88)
    wall_run('N',HALL,w,0,c.EAVE,[(27.82-u,2.38,3.54,8.29,2.18,'light')
                                   for u in (24.65,17.92,11.38,4.38)])
    for i,x in enumerate((8.16,14.68,21.21,28.70)):
        braces(f'N{i}',HALL,w,27.82-x,0,9.78,1.27,.64)
    wall_run('S',HALL,Wall((.88,-7.36),(27.82,-7.36),.88),0,c.EAVE,
             [(3.49,2.4,3.54,8.29,2.18,'light'),(7.74,1.49,.18,2.33,1.32,'portal'),
              (17.02,1.38,.86,2.93,1.15,'portal')])
    west_front()
    # Под щипцом хора остаются два низких плеча зала.
    w=Wall((28.26,-7.8),(28.26,7.8),.88)
    wall_run('Arch',HALL,w,0,c.EAVE,[(7.8,8.56,.36,7.36,5.53,'plain')])
    section('EastGable',HALL,'masonry',28.26,.88,[
        (-7.8,c.EAVE), (7.8,c.EAVE), (5.20,c.CHOIR_EAVE),
        (0,c.CHOIR_RIDGE), (-5.20,c.CHOIR_EAVE)])
    for i,x in enumerate(c.FRAMES):
        pair(f'R{i}',x,7.8,c.EAVE,c.RIDGE,.228)
    for side in (-1,1):
        for i in range(4):
            a=c.FRAMES[i*6]
            b=c.FRAMES[i*6+5]
            strut(f'Wind{side}_{i}',TIMBER,'oak',(a,side*6.92,c.EAVE+.80),(b,side*4.22,c.EAVE+3.68),.117,.10)
    for j in range(10):
        y=-6.93+1.386*j
        box('Lining'+str(j),TIMBER,'fir',.88,y,c.EAVE-.08,27.82,y+1.385,c.EAVE)
    cover('HallSkin',SKIN,.88,27.82,0,7.80,c.EAVE,c.RIDGE)


def choir():
    walls=[Wall(a,b,.84) for a,b in zip(c.CHANCEL,c.CHANCEL[1:])]
    def tangent(a,b):return (a.dx*b.dy-a.dy*b.dx)/(1+a.dx*b.dx+a.dy*b.dy)
    for i,w in enumerate(walls):
        w.miter=(tangent(walls[i-1],w) if i else 0,tangent(w,walls[i+1]) if i<12 else 0)
        width=2.09 if i==6 else 1.86
        base=9.30 if i<4 else 3.26
        wall_run(f'C{i}',CHURCH,w,.36,c.CHOIR_EAVE,[(w.n/2,width,base,10.31,2.62,'light')])
    for i,p in enumerate(c.CHANCEL[1:-1],1):
        a,b=walls[i-1],walls[i]
        u,v=a.dx+b.dx,a.dy+b.dy
        w=Wall(p,(p[0]+u,p[1]+v),.84)
        braces(f'B{i}',CHURCH,w,0.,.36,12.85,.76 if i<5 else 1.78)
    # Пять замков. Опоры соседних ячеек объединены, восточная ячейка шире прямых.
    supports=set()
    for i,a in enumerate(c.BAYS):
        b=c.BAYS[i+1] if i<4 else 53.03
        corners=[(a,-4.32),(b,-4.32),(b,4.32),(a,4.32)] if i<4 else [
             (a,-4.32),(50.42,-4.32),(53.03,-1.81),(53.03,1.81),(50.42,4.32),(a,4.32)]
        mid=((a+b)/2,0.) if i<4 else (49.74,0.)
        vault(f'Cell{i}',corners,mid,5.06,8.54,VAULT,VAULT,responds=False)
        for x,y in corners:
            if (x,y) in supports:continue
            tag=f'Bracket{len(supports)}'
            supports.add((x,y))
            side=1 if y>0 else -1
            if x<52.:
                section(tag,VAULT,'cut',x,.49,[(y-side*.27,8.54),(y+side*.22,8.54),
                        (y+side*.22,7.92),(y+side*.02,7.92),(y-side*.27,8.34)])
            else:box(tag,VAULT,'cut',x-.28,y-.24,8.06,x+.14,y+.24,8.54)
    for i in range(20):pair(f'P{i}',29.24+i*1.07,5.20,c.CHOIR_EAVE,c.CHOIR_RIDGE,.177)
    cover('Chancel',SKIN,28.70,49.74,0,5.20,c.CHOIR_EAVE,c.CHOIR_RIDGE)
    apex=(49.74,0,c.CHOIR_RIDGE)
    edge=[(49.74,-5.46),(50.88,-5.46),(54.14,-2.14),(54.14,2.14),(50.88,5.46),(49.74,5.46)]
    for i,p in enumerate(edge):
        strut(f'Hip{i}',TIMBER,'oak',(*p,c.CHOIR_EAVE-.73),(49.74,0,c.CHOIR_RIDGE-.31),.158,.18)
        if i:
            tri=[apex,(*edge[i-1],c.CHOIR_EAVE-.4015),(*p,c.CHOIR_EAVE-.4015)]
            prism(f'Facet{i}',SKIN,'cover',tri,[(x,y,h+.13) for x,y,h in tri])
    sanctus(34.06,c.CHOIR_RIDGE+.13)


def group(positions,width,base,head,kind='plain'):
    return [(u,width,base,head,0,kind) for u in positions]


def convent_walls(floor,at):
    # Две постели по всему корпусу. Ризница и кельи на востоке, приёмная
    # и привратник на западе. Отдельно кухня и большой зал трапезной.
    def facade(key,a,b,cap,low,high):
        w=Wall(a,b,.72)
        wall_run('Wing'+key,CONVENT,w,floor,at,low)
        wall_run('Upper'+key,CONVENT,w,at,cap,high,under=False)

    facade('0',(10.76,-7.8),(10.76,-24.20),c.WEST_EAVE,
           group([2.35,3.54],.78,2.12,3.45)+[(12.6,1.71,floor,3.06,1.24,'portal')]
           +group([14.92],.52,2.49,3.38),
           group([1.51],.49,5.63,6.52)+group([6.7,7.77,8.84],.69,5.49,6.75)
           +group([13.73],.62,5.72,6.68))
    facade('Pantry',(10.76,-24.20),(10.76,-35.81),c.KITCHEN_EAVE,
           group([2.4],.50,2.85,3.65)+group([6.82,7.97],.72,2.17,3.59),
           group([3.34,4.52],.69,5.62,6.92)+group([9.34],.51,5.85,6.83))
    facade('1',(10.40,-36.17),(19.51,-36.17),c.KITCHEN_EAVE,
           group([1.52,2.64],.71,2.3,3.53)+group([7.24],.48,2.73,3.43),
           group([3.95,5.05],.67,5.64,6.99))
    facade('Ref',(19.51,-36.17),(33.45,-36.17),c.HALL_EAVE,
           group([1.46,2.94,4.42,8.76,10.24],1.01,1.89,3.93,'cross'),
           group([2.18,3.40],.72,5.91,7.51)+group([7.26,8.54,9.82],.83,6.12,7.85)
           +group([12.53],.54,6.24,7.14))
    facade('End',(33.45,-36.17),(47.,-36.17),c.EAST_EAVE,
           group([2.48],.57,2.68,3.54)+group([7.58,8.93],.81,2.25,3.58),
           group([1.85,5.16,8.07],.73,5.76,7.05)+group([10.87],.46,6.10,7.02))
    facade('2',(46.64,-35.81),(46.64,-5.20),c.EAST_EAVE,
           group([1.26,2.32,7.89],.62,2.38,3.54)+[(15.41,1.54,1.47,3.16,1.07,'portal')]
           +[(u,1.12,1.90,3.15,.91,'light') for u in (23.19,25.44,27.69)],
           group([2.41,6.51,10.38,14.04,18.79],.62,5.73,6.94)
           +group([22.58,27.34],.69,5.65,7.10))
    facade('3',(28.70,-7.68),(33.45,-7.68),7.37,
           [(2.17,1.13,1.63,3.05,.94,'light')],group([1.43,2.52],.57,5.65,6.75))
    box('EastReturn',CONVENT,'masonry',33.45,-7.68,-1.85,34.02,-5.20,c.EAST_EAVE)


def convent_roofs():
    # Каждый отрезок имеет свою ось и уклон. Постель кровли проходит
    # через внешний край стены, за ним скат продолжается до капельника.
    def roof(key,start,end,width,eave,ridge,over=.29):
        w=Wall(start,end,.18)
        slope=(ridge-eave)/width
        for sign in (-1,1):
            side=sign*(width+over)
            z=eave-over*slope
            prism(key+str(sign),TILES,'cover',*[
                [w.p(u,z,side),w.p(u,ridge,0),w.p(u,ridge+.13,0),w.p(u,z+.13,side)]
                for u in (0,w.n)])
        n=round(w.n/1.18)
        strut(key+'Ridge',FRAMES,'oak',w.p(.35,ridge-.31,0),w.p(w.n-.35,ridge-.31,0),.15,.21)
        for i in range(n):
            u=(i+.5)*w.n/n
            strut(f'{key}Tie{i}',FRAMES,'oak',w.p(u,eave+.09,-width+.22),
                  w.p(u,eave+.09,width-.22),.16,.18)
            for sign in (-1,1):
                strut(f'{key}Leg{i}_{sign}',FRAMES,'fir',w.p(u,eave+.19,sign*(width-.33)),
                      w.p(u,ridge-.20,0),.14,.16)

    def gable(key,a,b,eave,ridge,vents=()):
        w=Wall(a,b,.46)
        m=w.n/2
        if not vents:
            w.form(key,CONVENT,'masonry',[(0,eave),(w.n,eave),(m,ridge)])
            return
        # Полоса с настоящими отверстиями, два треугольных плеча по краям.
        half=m*.56
        cap=eave+.44*(ridge-eave)
        for side in (-1,1):
            x=m+side*half
            w.form(key+'Side'+str(side),CONVENT,'masonry',[(m+side*m,eave),(x,eave),(x,cap)])
        strip=Wall(w.p(m-half,0,0)[:2],w.p(m+half,0,0)[:2],w.t)
        wall_run(key,CONVENT,strip,eave,cap,group([half+i for i in vents],.48,eave+.63,eave+1.62),under=False)
        w.form(key+'Peak',CONVENT,'masonry',[(m-half,cap),(m+half,cap),(m,ridge)])

    # Старое западное крыло ниже кухни. Ендова уходит к её северному свесу.
    roof('West',(14.955,-7.8),(14.955,-24.20),4.555,c.WEST_EAVE,12.12)
    roof('Kitchen',(10.16,-30.365),(19.51,-30.365),6.165,c.KITCHEN_EAVE,13.89)
    roof('Ref',(19.30,-30.365),(33.64,-30.365),6.165,c.HALL_EAVE,16.56)
    roof('East',(40.225,-5.20),(40.225,-36.75),6.775,c.EAST_EAVE,14.64)
    gable('PantryGable',(10.63,-24.20),(10.63,-36.53),c.KITCHEN_EAVE,13.89,(-1.28,-.02))
    gable('EastGableEnd',(33.45,-36.30),(47.,-36.30),c.EAST_EAVE,14.64,(-.61,.74))
    gable('SacristyGable',(47.,-5.43),(33.45,-5.43),c.EAST_EAVE,14.64)
    for i,x in enumerate((19.74,33.22)):
        gable('RefGable'+str(i),(x,-24.20),(x,-36.53),c.HALL_EAVE,16.56)
        box('RefReturn'+str(i),CONVENT,'masonry',x-.23,-36.53,
            (c.KITCHEN_EAVE,c.EAST_EAVE)[i],x+.23,-24.20,c.HALL_EAVE)
    box('PantryReturn',CONVENT,'masonry',10.4,-24.64,c.WEST_EAVE,19.51,-24.20,c.KITCHEN_EAVE)
    # Глухая стена на стыке кампаний. Корпус с келиями идёт до хора.
    box('EastPartition',CONVENT,'masonry',33.45,-35.81,4.63,33.99,-24.47,c.EAST_EAVE)
    box('SacristyReturn',CONVENT,'masonry',33.45,-11.62,4.63,33.99,-7.68,c.EAST_EAVE)
    box('PorterReturn',CONVENT,'masonry',18.97,-11.62,4.63,19.51,-7.8,c.WEST_EAVE)
    # Треугольник примыкания к кухне. Верхний отрезок западного конька
    # дотягивается до северного ската, нижняя кромка остаётся на стене.
    for sign in (-1,1):
        tri=[(14.955,-24.20,12.12),(14.955+sign*3.86,-24.20,c.KITCHEN_EAVE),
             (14.955,-24.20-(12.12-c.KITCHEN_EAVE)*6.165/(13.89-c.KITCHEN_EAVE),12.12)]
        prism('Valley'+str(sign),TILES,'cover',tri,[(x,y,h+.13) for x,y,h in tri])
        # Вдоль стыка ендова. На разновысоком примыкании черепица
        # заходит под каменный отлив в стене зала.
        _,b,d=tri
        strut('Gutter'+str(sign),TILES,'cut',(b[0],b[1]+.05,b[2]+.13),
              (d[0],d[1],d[2]+.13),.24,.095)
        strut('Coping'+str(sign),TILES,'cut',(19.46,-30.365,14.07),
              (19.46,-30.365+sign*6.28,8.33),.25,.18)
    # Северный ход под односкатной кровлей к стене церкви.
    prism('NorthWalk',TILES,'cover',*[
        [(x,-12.43,7.17),(x,-7.8,9.38),(x,-7.8,9.51),(x,-12.43,7.30)]
        for x in (19.51,33.45)])
    for i,x in enumerate((19.35,33.61)):
        section(f'LeanCheek{i}',CONVENT,'masonry',x,.32,[(-12.0,7.37),(-7.8,7.37),(-7.8,9.38)])
    box('LeanSeat',CONVENT,'masonry',28.7,-8.04,7.37,33.45,-7.32,9.38)
    for i,x in enumerate((20.80,24.38,27.96,31.54)):
        strut(f'Lean{i}',FRAMES,'fir',(x,-12.13,7.21),(x,-7.80,9.24),.14,.16)

    # Слуховые с коротким коньком до встречи со скатом и тёмным просветом.
    for i,(x,z,slope) in enumerate(((15.51,10.13,5.64/6.165),(22.06,11.44,6.96/6.165),
                                    (24.61,11.44,6.96/6.165),(30.39,11.44,6.96/6.165))):
        y=-36.53+(z-(c.KITCHEN_EAVE if not i else c.HALL_EAVE))/slope
        key='Dormer'+str(i)
        for side in (-1,1):
            a=x+side*.52
            prism(key+'Side'+str(side),TILES,'oak',*[
                [(u,y,z),(u,y,z+.85),(u,y+.85/slope,z+.85)] for u in (a,a-side*.16)])
            roof_pts=[(a,y-.12,z+.85),(x,y-.12,z+1.45),(x,y+1.45/slope,z+1.45),(a,y+.85/slope,z+.85)]
            prism(key+'Roof'+str(side),TILES,'cover',roof_pts,[(u,v,h+.10) for u,v,h in roof_pts])
        Wall((x-.52,y+.08),(x+.52,y+.08),.16).form(key+'Head',TILES,'oak',[(0,z+.85),(1.04,z+.85),(.52,z+1.45)])
        # Доски с обвязкой. На кухне верхняя полоса под жалюзи.
        for j in range(4):
            a=x-.36+j*.18
            box(key+'Board'+str(j),TILES,'oak',a,y+.035,z,a+.18,y+.092,z+(.85 if i else .56))
        for j in range(2):
            h=z+.22+j*(.48 if i else .24)
            box(key+'Strap'+str(j),TILES,'cut',x-.39,y+.012,h,x+.21,y+.036,h+.046)
        if not i:
            for j in range(3):
                h=z+.56+j*.096
                prism(key+'Vent'+str(j),TILES,'oak',*[
                    [(u,y-.022,h),(u,y+.115,h+.085),(u,y+.115,h+.116),(u,y-.022,h+.031)]
                    for u in (x-.36,x+.36)])
    for i,(x,y,z) in enumerate(((13.4,-31.45,15.05),(28.18,-29.3,17.92),(41.53,-14.35,15.23))):
        box(f'Flue{i}',CONVENT,'masonry',x-.39,y-.32,4.63,x+.39,y+.32,z)
        box(f'FlueRim{i}',CONVENT,'cut',x-.48,y-.41,z,x+.48,y+.41,z+.19)


def cloister():
    # Разбивка на 3 жилых крыла и крытый ход. Северное плечо под стеной зала и сакристии.
    floor=.86
    at=4.63
    convent_walls(floor,at)
    inside=[((19.24,-11.89),(33.72,-11.89)),((33.72,-11.89),(33.72,-24.20)),
            ((33.72,-24.20),(19.24,-24.20)),((19.24,-24.20),(19.24,-11.89))]
    for i,(l,r) in enumerate(inside):
        # Диагональная перевязка всех четырёх углов без сквозной щели.
        w=Wall(l,r,.54)
        w.miter=(-1.,-1.)
        count=5 if i%2==0 else 4
        step=w.n/count
        wall_run(f'Arc{i}',WALK,w,floor,at,[(step*(j+.5),step-.83,floor+.19,2.85,1.36,'arc')
                 for j in range(count)])
        cap=(7.37,c.EAST_EAVE,c.HALL_EAVE,c.WEST_EAVE)[i]
        centres=((1.3,5.63,6.78,12.67),(2.28,3.52,8.64),(2.75,8.14,9.27,10.4),(1.53,6.74,7.99))[i]
        wall_run(f'ArcTop{i}',WALK,w,at,cap,group(centres,.64,5.60,6.86),under=False)
    for i,(a,b) in enumerate([((16.65,-7.8),(16.65,-27.0)),((16.65,-27.),(36.53,-27.)),
                               ((36.53,-27.),(36.53,-7.8))]):
        w=Wall(a,b,.53)
        wall_run(f'CloisterWall{i}',WALK,w,floor,at,[((12.60,10.94,6.6)[i],1.49,floor,3.06,1.07,'portal')])
    # Четыре ступени к восточной двери, на 61 см выше пола.
    for j in range(4):
        box(f'GardenStep{j}',WALK,'cut',44.92+j*.34,-21.28,floor,45.26+j*.34,-19.52,floor+.61*(j+1)/4)
    # Трапезная на юге. Венец балок несёт настил верхнего этажа.
    for i,(a,b) in enumerate([((10.76,-36.17),(10.76,-7.8)),((10.76,-36.17),(46.64,-36.17)),
                               ((46.64,-35.8),(46.64,-7.8)),((19.24,-11.89),(33.72,-11.89))]):
        w=Wall(a,b,.14)
        n=round(w.n/1.26)
        for j in range(n):
            t=(j+.5)*w.n/n
            span=(8.48,11.97,12.92,4.09)[i]
            # Внутренние углы пока проверяются отдельными срезами.
            off=(-1,1,1,1)[i]
            if i in (0,2) and w.p(t,0,0)[1]<-24.20:continue
            strut(f'Floor{i}_{j}',FRAMES,'oak',w.p(t,at-.14,0),w.p(t,at-.14,off*span),.18,.24)
    convent_roofs()


def grounds(site):
    # Отметки DGM1 на концах каждого прясла. Граница на северной улице идёт вне портала.
    for stem,chain in [('Fence',c.WALL),('Enclosure',c.GARDEN)]:
        for i,(a,b) in enumerate(zip(chain,chain[1:])):
            w=Wall(a,b,.43)
            h,j=site.height(*a),site.height(*b)
            if stem=='Fence' and i==1:
                u=w.n*.582
                wall_run('Gate',GARDEN,w,site.height(*w.p(u,0,0)[:2]),4.10,[(u,2.72,.05,2.25,1.48,'portal')])
                continue
            if stem=='Enclosure' and i==1:
                w.rect('GardenLeft',GARDEN,'masonry',0,-1.68,18.55,3.91)
                w.rect('GardenRight',GARDEN,'masonry',19.85,-1.68,w.n,3.91)
                continue
            w.form(f'{stem}{i}',GARDEN,'masonry',[(0,h-1.6),(w.n,j-1.6),(w.n,j+1.89),(0,h+1.89)])
    for i,(a,b,x,y) in enumerate(c.BEDS):
        pts=[(l,r,site.height(l,r)) for l,r in [(a,b),(x,b),(x,y),(a,y)]]
        prism(f'Bed{i}',GARDEN,'garden',[(l,r,h-.13) for l,r,h in pts],[(l,r,h+.18) for l,r,h in pts])
    for i,(x,y) in enumerate(c.TREES):
        z=site.height(x,y)
        strut(f'Tree{i}',GARDEN,'oak',(x,y,z-.32),(x+.07,y,z+1.52),.104,.104)
        for k in range(3):
            strut(f'Tree{i}_{k}',GARDEN,'oak',(x,y,z+1.36),(x+.86*cos(k*2.09+i),y+.86*sin(k*2.09+i),z+2.42),.075,.075)


if __name__=='__main__':
    site=begin(c)
    hall()
    choir()
    cloister()
    grounds(site)
    works(17.02,-7.36,1.38,2.93,1.15)
    bpy.context.scene["openings"]=json.dumps(lights)
    save(c,site,Path(sys.argv[-1]).resolve())
