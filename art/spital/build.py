"""Два зала на разных осях, двор с оградой и самостоятельная капелла II."""
from math import sin,cos,pi,hypot
from pathlib import Path
import sys,json
import bpy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'kirchen')]
import setting as c
from campus import begin,save,wall_run,works,cover
from parts import Wall,box,slab,prism,strut

SOUTH='02_Hall'
WEST='03_Link'
NORTH='04_Infirmary'
FLOOR='05_Floors'
CHAPEL='06_Chapel'
BELFRY='07_Bell'
SMALL='08_ChapelRoof'
TRUSS='09_Pairs'
SKIN='10_Roof'
COURT='11_Court'
lights={}


def course(key,group,w,h,z,holes,under=True):
    for i,(u,width,base,head,rise,kind) in enumerate(holes):
        lights[f'{key}_{i:02}']=(w.p(u,0,-w.t/2)[:2],w.dx,w.dy,width/2,base,head,rise,kind)
    wall_run(key,group,w,h,z,holes,under=under)


def row(locations,base=1.31,head=2.43):
    # Ширина дана в свету. У широких окон поперечина и каменный средник.
    return [(u,a,base,head,0,'cross' if a>=.92 else 'plain') for u,a in locations]


def gable(key,g,w,h,z,vents):
    w.miter=(0.,0.)
    mid=w.n/2
    half=mid*.44
    cap=h+.56*(z-h)
    for side in (-1,1):
        p=mid+side*half
        w.form(key+'Side'+str(side),g,'masonry',[(mid+side*mid,h),(p,h),(p,cap)])
    strip=Wall(w.p(mid-half,0,0)[:2],w.p(mid+half,0,0)[:2],w.t)
    course(key,g,strip,h,cap,row([(half+u,a) for u,a in vents],h+.49 if g==CHAPEL else h+.88,
                                  h+1.16 if g==CHAPEL else h+1.94),False)
    w.form(key+'Peak',g,'masonry',[(mid-half,cap),(mid+half,cap),(mid,z)])


def pair(key,g,w,u,width,eave,ridge,thick):
    # Торцы в толще стены. Гребень пары сводится под покрытием.
    m=width*.5
    inset=max(.29,.33*m/(ridge-eave))
    strut(key+'_Tie',g,'oak',w.p(u,eave+.093,inset),w.p(u,eave+.093,width-inset),thick,.186)
    for sign in (-1,1):
        strut(key+'_Leg'+str(sign),g,'fir',w.p(u,eave+.186,m+sign*(m-inset-.115)),
              w.p(u,ridge-.285,m),thick*.84,thick)
    strut(key+'_Collar',g,'oak',w.p(u,eave+.427*(ridge-eave),m*.48),
          w.p(u,eave+.427*(ridge-eave),m*1.52),thick*.8,thick*.89)


def hall(g,key,ends,heights,walls,windows,vents,n):
    # Линия наклонного восточного щипца и обе кромки кровли идут параллельно.
    origin,point,width,bias=ends
    eave,ridge=heights
    axis=Wall(origin,point,.65)
    length=axis.n
    def end(t):return length+bias*t
    def pt(x,y):return axis.p(x,0,y)[:2]
    a=.325
    west=Wall(pt(a,width),pt(a,0),.65)
    off=a*hypot(1.,bias)
    east=Wall(pt(end(0)-off,0),pt(end(width)-off,width),.65)
    sides=[Wall(pt(0,a),pt(end(a),a),.65),east,
           Wall(pt(end(width-a),width-a),pt(0,width-a),.65),west]
    for j,(name,w,(low,high)) in enumerate(zip(walls,sides,windows)):
        prev,nxt=sides[j-1],sides[(j+1)%4]
        def bevel(l,r):return (l.dx*r.dy-l.dy*r.dx)/(1+l.dx*r.dx+l.dy*r.dy)
        w.miter=(bevel(prev,w),bevel(w,nxt))
        course(name,g,w,0.,3.52,low)
        course(name+'High',g,w,3.52,eave,row(high,4.76,5.86 if g==NORTH else 5.79),False)
    for j,w in enumerate((west,east)):
        gable(key+'Gable'+str(j),g,w,eave,ridge,vents[j])
    mid=width/2
    for sign in (-1,1):
        v=mid+sign*(mid+.265)
        h=eave-.265*(ridge-eave)/mid
        ring=[axis.p(x,z,t) for x,z,t in ((-.23,h,v),(end(v)+.23,h,v),
              (end(mid)+.23,ridge,mid),(-.23,ridge,mid))]
        prism(key+str(sign),SKIN,'cover',ring,[(x,y,z+.13) for x,y,z in ring])
    step=(min(length,end(width))-1.84)/(n-1)
    for i in range(n):
        u=.92+i*step
        pair(key+str(i)+'R',TRUSS,axis,u,width,eave,ridge,.173 if g==NORTH else .213)
        strut(f'{key}Beam{i}',FLOOR,'oak',axis.p(u,3.46,.32),axis.p(u,3.46,width-.32),.18,.24)
    if g==NORTH:
        for i in range(9):
            x=.60+i*3.03
            box(f'Deck{i}',FLOOR,'fir',x,-7.31,3.58,x+3.028,-.63,3.63)
    else:
        stations=[.32]+[.92+i*step for i in range(3,n-1,4)]+[end(mid)-.31]
        for i,u in enumerate(stations[1:-1]):
            slab(f'Pad{i}',FLOOR,'foot',[pt(u+du,mid+dv) for du,dv in
                 [(-.36,-.36),(.36,-.36),(.36,.36),(-.36,.36)]],-1.65,.18)
            strut(f'Post{i}',FLOOR,'oak',axis.p(u,.18,mid),axis.p(u,3.04,mid),.245,.24)
            for s in (-1,1):
                strut(f'Brace{i}_{s}',FLOOR,'oak',axis.p(u,2.24,mid),axis.p(u+s*.96,3.09,mid),.138,.16)
        for i,(u,v) in enumerate(zip(stations,stations[1:])):
            strut('Girder'+str(i),FLOOR,'oak',axis.p(u,3.19,mid),axis.p(v,3.19,mid),.34,.30)


def infirmary():
    hall(NORTH,'North',c.NORTH,(6.83,12.48),['Yard','East','Market','Back'],[
        (row([(2.3,.52),(6.1,.69),(7.41,.63)],1.49,2.41)+
         row([(11.44,1.08),(14.78,1.08),(18.21,.94),(21.05,.98)],1.04,2.54)+
         [(24.66,1.79,0.,2.05,1.04,'portal')]+row([(27.95,.68)]),
         [(2.13,.72),(5.38,.63),(10.06,.81),(11.58,.71),(15.94,.97),(19.36,.95),(24.13,.71),(27.28,.69)]),
        (row([(2.22,.61),(5.87,.94)]),[(2.56,.84),(4.12,.65)]),
        (row([(2.23,.56),(5.09,.98),(8.64,.98),(12.08,.96),(15.24,.96)],1.34,2.66)+
         row([(19.15,.56),(20.42,.51),(25.91,.54)],1.69,2.45),
         [(2.48,.63),(6.38,.86),(9.8,.87),(13.07,.72),(14.38,.72),(18.52,.62),(23.16,.78),(25.26,.62)]),
        (row([(1.8,.52),(5.15,.49)],1.64,2.44),[(2.74,.81),(4.18,.68)])],
         [[(-.18,.49)],[(.26,.47)]],25)


def earlier():
    hall(SOUTH,'South',c.SOUTH,(6.43,14.55),['ChurchSide','Crook','Long','Corner'],[
        (row([(2.52,.66),(6.37,.78),(7.69,.64),(13.7,.58),(17.12,.97),(20.31,1.01),
              (23.55,.97),(27.63,.88),(30.75,.71),(35.87,.62),(37.13,.6),(41.53,.59)],1.39,2.52),
         [(3.2,.56),(7.21,.77),(10.7,.84),(14.56,.71),(17.93,.81),(21.12,.84),
          (24.3,.83),(28.78,.65),(30.18,.66),(34.39,.58),(38.21,.77),(40.69,.58)]),
        (row([(1.93,.56),(5.86,.94),(9.36,.86),(10.96,.68)]),[(2.28,.62),(6.27,.91),(10.15,.58)]),
        (row([(2.66,.86),(5.76,.97)],1.12,2.48)+[(9.12,1.68,0,2.2,1.04,'portal')]+
         row([(13.07,1.02),(16.42,.98),(19.47,.94)],1.03,2.48)+[(22.52,1.21,0,2.37,0,'door')]+
         row([(25.47,.61),(27.06,.57),(31.75,.96),(34.49,.94),(39.11,.61)]),
         [(2.29,.68),(4.02,.62),(8.58,.78),(12.05,.84),(15.11,.71),(18.64,.77),(22.91,.58),
          (26.39,.54),(27.68,.56),(32.42,.73),(35.48,.81),(39.05,.62)]),
        (row([(2.51,.57),(5.92,.86),(10.19,.67)]),[(2.68,.72),(4.04,.63),(8.72,.84),(10.71,.56)])],
         [[(-1.17,.54),(.24,.56)],[(.28,.54)]],35)


def western():
    # Только ограда. Нынешний соединительный корпус поздний.
    w=Wall((.24,-7.76),(.24,-21.03),.44)
    course('Link',WEST,w,0.,2.89,[(5.24,1.18,0.,1.97,.71,'portal')])
    for s in (-1,1):
        prism('Coping'+str(s),WEST,'cover',*[[w.p(x,h,v) for v,h in
              [(s*.318,2.79),(0,3.08),(0,3.19),(s*.318,2.9)]] for x in (-.05,w.n+.05)])


def bell():
    # Квадратная клетка, обвязка, переход на восьмерик и игла без шара.
    x,y=16.76,-12.265
    def p(i,r,z):return (x+r*cos((i+.5)*pi/4),y+r*sin((i+.5)*pi/4),z)
    for i in (-1,1):
        for j in (-1,1):
            a,b=x+.46*i,y+.46*j
            strut(f'BellPost{i}_{j}',BELFRY,'oak',(a,b,6.83),(a,b,10.36),.145,.145)
        for j,h in enumerate((8.66,10.36)):
            box(f'BellRail{i}_{j}',BELFRY,'oak',x-.57,y+i*.46-.08,h-.09,x+.57,y+i*.46+.08,h+.09)
            box(f'BellEnd{i}_{j}',BELFRY,'oak',x+i*.46-.08,y-.38,h-.09,x+i*.46+.08,y+.38,h+.09)
        box(f'BellFoot{i}',BELFRY,'oak',x-.92,y+.46*i-.095,6.65,x+.92,y+.46*i+.095,6.83)
    box('BellSole',BELFRY,'oak',x-.506,y-.506,6.83,x+.506,y+.506,8.57)
    box('BellHead',BELFRY,'oak',x-.64,y-.64,10.45,x+.64,y+.64,10.57)
    for i in range(8):
        strut(f'BellHip{i}',BELFRY,'fir',p(i,.53,10.57),p(i,.012,16.01),.075,.082)
        for j,(a,b,h,z) in enumerate(((.86,.565,10.57,11.44),(.565,.025,11.44,16.46))):
            rim=[p(k,r,t) for k,r,t in ((i,a,h),(i+1,a,h),(i+1,b,z),(i,b,z))]
            prism(f'BellSkin{i}_{j}',BELFRY,'cover',rim,[(u,v,k+.056) for u,v,k in rim])


def chapel():
    for j,(a,b) in enumerate([((14.54,-13.87),(22.28,-13.87)),((22.28,-10.66),(14.54,-10.66))]):
        w=Wall(a,b,.54)
        openings=[(1.81,1.06,1.27,3.07,1.15,'light'),(5.8,1.06,1.27,3.07,1.15,'light')]
        if j:openings[1]=(5.8,1.36,.09,2.21,1.04,'portal')
        course(f'Ch{j}',CHAPEL,w,.09,4.84,openings)
    for j,x in enumerate((14.81,22.01)):
        w=Wall((x,-13.60),(x,-10.93),.54) if j else Wall((x,-10.93),(x,-13.60),.54)
        course(f'End{j}',CHAPEL,w,.09,4.84,[(1.335,1.26,1.02,3.04,1.30,'light')] if j else [])
        gable('Cap'+str(j),CHAPEL,Wall((x,-14.14),(x,-10.39),.54) if j else
              Wall((x,-10.39),(x,-14.14),.54),4.84,7.85,[(0,.36)])
    axis=Wall((0,-14.14),(22.28,-14.14),.54)
    for i in range(8):pair(f'CapR{i}',SMALL,axis,15.116+i*.825,3.75,4.84,7.85,.13)
    for i in (1,2,3):
        x=15.116+i*.825
        box('BellBase'+str(i),SMALL,'oak',x-.077,-12.98,6.47,x+.077,-11.55,6.65)
    cover('CapCover',SMALL,14.31,22.50,-12.265,1.875,4.84,7.85)
    bell()
    works(16.48,-10.66,1.36,2.21,1.04)


def court(site):
    for j,(x,y) in enumerate((c.DOOR,(16.48,-10.39))):
        box(f'Threshold{j}',COURT,'cut',x-.79,y-.25,-.28,x+.79,y+.24,.09*j)
    for i,x in enumerate((25.94,27.56)):
        box(f'Support{i}',COURT,'cut',x-.12,-8.56,site.height(x,-8.4)-.21,x+.12,-8.12,.241)
    box('Rest',COURT,'oak',25.68,-8.57,.241,27.85,-8.13,.328)


if __name__=='__main__':
    site=begin(c)
    infirmary()
    western()
    earlier()
    chapel()
    court(site)
    bpy.context.scene['openings']=json.dumps(lights)
    save(c,site,Path(sys.argv[-1]).resolve())
