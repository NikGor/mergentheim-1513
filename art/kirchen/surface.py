"""Детали наружной отделки и второй UV. Примитивы, U вдоль волокна и Wear берём у steinbau."""
from math import atan2, cos, sin, pi
from random import Random
from mathutils import Vector
from mesh import Batch, CUT, OAK, BOARD, IRON, TILE, STONE, Z, SWATCH
from layout import ENTRY
from survey import Land, CITY, read_plan, town

SWATCH.update(Glass='373932',Sign='bfad8a')
WOOD=(OAK,BOARD,'Oak_Fresh')


class Surface(Batch):
    def __init__(self,*args):
        super().__init__(*args)
        self.rng=Random(151307)
        self.patches={}

    def add(self,pts,faces,key,grain=None,age=None):
        # Разорвать растяжку Wear от земли до карниза общей постелью у цоколя.
        if (key=='Lime' and 'LOD' in self.name
                and max(p[2] for p in pts)>3.4 and min(p[2] for p in pts)<.8):
            pts=list(pts)
            clipped=[]
            for face in faces:
                if (max(pts[j][2] for j in face)<1.07 or min(pts[j][2] for j in face)>1.07):
                    clipped.append(face)
                    continue
                rings=[[],[]]
                for a,i in enumerate(face):
                    p0,p1=Vector(pts[i]),Vector(pts[face[(a+1)%len(face)]])
                    rings[int(p0.z>1.07)].append(i)
                    if (p0.z>1.07)!=(p1.z>1.07):
                        for ring in rings:ring.append(len(pts))
                        pts.append(p0.lerp(p1,(1.07-p0.z)/(p1.z-p0.z)))
                clipped.extend(rings)
            faces=clipped
        start=len(self.faces)
        if age is None:age=self.age
        if key=='Lime':age=min(.65,age*.69)
        if key==IRON:age=.042
        if key in WOOD:age=self.rng.uniform(.52,.98)
        if key==CUT:age=.10 if self.tone else self.rng.uniform(.20,.62)
        if key==TILE:age=self.rng.uniform(.43,.64)
        x,y,z=map(lambda a:sum(a)/len(a),zip(*pts))
        if key in (CUT,TILE,'Lime',STONE):
            if 22.55<x<31.11 and y<-10.32:age*=.32
            elif 31<=x<=38.2 and y<-3.85 and z>24.36:age*=.64
            elif x>31:age=min(.98,age*1.28)
        super().add(pts,faces,key,grain,age)
        small=key==TILE and len(pts)==10 and (Vector(pts[0])-Vector(pts[1])).length<.28
        tone=self.rng.uniform(.69,1.23) if small else self.rng.uniform(.81,1.14)
        shift=self.rng.random()*.999 if key in WOOD or small else 0
        if key not in (*WOOD,CUT,IRON) and not small:tone=0.
        if key==IRON:tone=self.rng.uniform(1.11,1.23)
        if key==CUT:tone=self.rng.uniform(.72,.93) if len(pts)==4 else self.rng.uniform(.78,1.15)
        if self.tone is not None:tone=self.tone
        # Стандартный пакет каменщика сам выдаёт оба UV. У храма меняется разброс тона.
        self.pieces[start:]=[(tone,shift,self.wet,self.soot)]*(len(self.faces)-start)

    def patch(self,points,slot,reverse=False):
        # UV по рамке ячейки из art/materials/sign.py, со свободным полем 16 px.
        u,v=(slot%4*512+16)/2048,1-(slot//4*512+496)/2048
        w=480/2048
        self.patches[len(self.faces)]=[(u+(1-x if reverse else x)*w,v+y*w)
                                      for x,y in [(0,0),(1,0),(1,1),(0,1)]]
        self.add(points,[(0,1,2,3)],'Sign',age=.60)

    def finish(self):
        ob=super().finish()
        m=ob.data
        base=m.uv_layers[0].data
        for f,(key,grain,age) in zip(m.polygons,self.tags):
            for k,idx in enumerate(f.loop_indices):
                point=self.pts[f.vertices[k]]
                # Грязная кромка под цоколем и задуваемый дождём участок под отливом.
                col=m.color_attributes['Wear'].data[idx]
                dirt,smoke,damp,patina=col.color
                x,y,z=point.x+ENTRY,point.y,point.z
                if key in (STONE,CUT,'Lime') and abs(y)<.82 and z<9:
                    foot=max(0.,min(1.,(1.17-z)*1.47))
                    damp=max(damp,.59*foot,.38*max(0.,1.-abs(z-3.04)*1.91))
                    dirt=max(dirt,foot*(.69+.22*sin(x*3.47)))
                    if key=='Lime':
                        patina=min(.71,patina+.12*sin(x*.93+z*.74)+.09*cos(x*2.9-z*1.78))
                    col.color=(dirt,smoke,damp,patina)
                # Выпуклые заклёпки и кольца, затёртые в месте хвата.
                if key==IRON and z<3:col.color=(.0,.0,.76 if .8<z<1.36 else .36,.031)
                if f.index in self.patches:base[idx].uv=self.patches[f.index][k]
        return ob


def eaves(b):
    r=Random(512)
    # Последний ряд кроется на вылете. Закруглённые днища образуют неравномерную тень.
    for l,end,v,h,s in [(-.26,22.69,-10.76,8.9976,.74),(22.59,31.1,-14.38,6.898,.58),
                          (-.26,31.1,10.76,8.9976,.74)]:
        sign=1 if v>0 else -1
        n=round((end-l)/.19)
        for j in range(n):
            x=l+(end-l)*j/n
            w=(end-l)/n-.005
            dy=r.uniform(.045,.127)
            dz=r.uniform(.009,.030)
            # Верх, низ и четыре торца. Тыл под покрытием.
            pts=[(x+u,v+sign*y,h+dz-s*y-t) for t in (0,.055) for u,y in
                 [(0,-.18),(w,-.18),(w,dy-.031),(w*.48,dy),(0,dy-.031)]]
            faces=[(0,1,2,3,4),(4,3,8,9),(3,2,7,8),(2,1,6,7),(0,4,9,5)]
            faces.append((9,8,7,6,5))
            if sign<0:faces=[f[::-1] for f in faces]
            b.add(pts,faces,TILE)


def details(b):
    rand=Random(1613)
    r=rand.uniform
    # Узкие швы под кромками отдельных камней. Мелкие сколы только у земли.
    def stone(x,v,z,w,d,h):
        c=r(.014,.039)
        body=[(x+c,z),(x+w-.02,z+.003),(x+w,z+.029),(x+w,z+h-.012),
              (x+w-.015,z+h),(x+.017,z+h),(x,z+h-.015),(x,z+c)]
        b.profile(body,(v-d,v),CUT)
    for u,a in ((6.50,1.18),(15.95,.97)):
        for side in (-1,1):
            x=u+side*(a+.247)
            for j in range(7):
                stone(x-.099,-10.55,j*.396,.199,r(.022,.042),.39)
            # Каменное основание фиалы у второго входа.
            if u>10:stone(u+side*1.54-.168,-10.303,2.77,.336,.41,.122)
        # Вытоптанная площадка и скошенная передняя кромка.
        b.solid(*[[(u+a*k,v,h+lift) for k,h in [(-1,-.002),(-.83,-.003),(-.38,-.018),
                  (.14,-.024),(.65,-.012),(.96,-.004),(1,-.013),(1,-.19),(-1,-.2)]]
                  for v,lift in ((-10.87,-.015),(-10.56,0))],CUT)
    # Толстая нижняя забутовка с выступающими камнями в один ряд у тропы.
    for l,end,v in [(.32,4.90,-10.30),(8.12,14.55,-10.30),(17.36,22.65,-10.30),(22.66,31.1,-14.)]:
        x=l
        while x<end-.25:
            w=min(end-x,r(.33,.79))
            stone(x,v-.057,-.22,w-.008,r(.096,.153),r(.21,.32))
            x+=w
    # Трещины и капель ниже окна, небольшие ремонты, низкая растительность между входами.
    for slot,x,z,w,h in [(8,13.32,.81,.56,.47),(8,20.78,.78,.70,.41),(10,9.03,1.77,.54,.39),
                          (9,18.3,.80,.62,1.16),(13,19.65,2.43,.5,.61),(13,10.,2.52,.5,.52),
                          (14,11.9,.26,2.1,1.41),(14,17.42,.51,1.71,.86)]:
        depth=-10.304 if slot!=14 else -10.38
        b.patch([(x,depth,z),(x+w,depth,z),(x+w,depth,z+h),(x,depth,z+h)],slot,x>15)
    land=Land(CITY/'gelaende.npz',read_plan())
    zero=land.boden([town(ENTRY,-10.30)])[0]+.15
    tufts=[(r(l,rim),v-r(.25,.49)) for l,rim,v in
           [(1,4.89,-10.3),(8.3,14.39,-10.3),(17.38,22.52,-10.3),(22.8,31,-14)] for _ in range(11)]
    for (x,y),z in zip(tufts,land.boden([town(*p) for p in tufts])-zero):
        h=r(.17,.52)
        w=r(.22,.62)
        z-=h*.10
        b.patch([(x-w/2,y,z),(x+w/2,y,z),(x+w/2,y-.075,z+h),(x-w/2,y-.038,z+h)],11,rand.random()>.5)
        for _ in range(2):
            u,v=x+r(-.20,.20),y-r(.0,.56)
            q=r(.017,.056)
            b.add([(u+q,v,z+.046),(u,v+q,z+.046),(u-q,v,z+.04),(u,v-q,z+.045),(u,v,z+.04+q*.69)],
                  [(0,1,4),(1,2,4),(2,3,4),(3,0,4)],STONE)
    # Инвентарь у капеллы. Гипотеза F о мелкой починке водосброса.
    for i in range(4):
        u=22.61-i*.07
        b.beam((u-.22,-11.4-i*.19,-.15),(u,-11.4-i*.19,r(.61,1.1)),.108,.045,BOARD)
    for i in range(6):
        x=21.67+r(-.028,.028)
        y=-10.81+r(-.018,.018)
        h=-.14+i*.047
        slab=[(x+dx,y+dy) for dx,dy in [(0,0),(.21,0),(.21,-.37),(.11,-.405),(0,-.37)]]
        b.solid(*[[(a,d,h+t) for a,d in slab] for t in (0,.047)],TILE)
