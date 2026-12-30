"""Малые замкнутые тела для исследовательского остова. Оси U, V, H."""
from math import atan2, cos, hypot, pi, sin, sqrt

import bmesh
import bpy
from mathutils import Vector

from layout import ENTRY, HALF

# Цвет объектов во вьюпорте, без узлов материалов и текстур.
COLORS = {'foot':'79818a','masonry':'c4c4bf','cut':'b5a48b','vault':'73a9a9',
          'rib':'286f73','fir':'bf7233','oak':'723d25','cover':'526879',
          'temporary':'bb4944','new':'8e6877','garden':'8c967f','tier':'c3a475'}
GROUPS = {}
PREFIX = 'SM_Johannes_'


def local(p):
    return Vector((p[0]-ENTRY,p[1]+HALF,p[2]))


def rgb(code):
    return tuple((int(code[i:i+2],16)/255)**2.2 for i in [0,2,4])


def family(group):
    if group not in GROUPS:
        col=bpy.data.collections.new('COL_'+group)
        bpy.context.scene.collection.children.link(col)
        GROUPS[group]=col
    return GROUPS[group]


def solid(name,group,kind,coords,faces):
    verts=[local(p) for p in coords]
    center=sum(verts,Vector())/len(verts)
    label=PREFIX+name
    if bpy.data.objects.get(label) or len(label)>63:
        raise ValueError(label)
    me=bpy.data.meshes.new(label)
    me.from_pydata([v-center for v in verts],[],faces)
    # Соседние призмы могут смотреть в разные стороны.
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if not all(e.is_manifold for e in bm.edges) or bm.calc_volume()<1e-8:
        raise ValueError('Bad solid: '+label)
    bm.to_mesh(me)
    bm.free()
    me.update()
    ob=bpy.data.objects.new(label,me)
    ob.location=center
    ob['role']=kind
    ob['part']=group
    ob.color=(*rgb(COLORS[kind]),1)
    family(group).objects.link(ob)
    return ob


def prism(name,g,c,p,q):
    n=len(p)
    side=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    return solid(name,g,c,p+q,[tuple(range(n)),tuple(range(n,2*n))]+side)


def slab(name,g,c,pts,h,t):
    return prism(name,g,c,[(x,y,h) for x,y in pts],[(x,y,t) for x,y in pts])


def box(name,g,c,x,y,h,r,s,t):
    if r<=x or s<=y or t<=h: raise ValueError(name)
    return slab(name,g,c,[(x,y),(r,y),(r,s),(x,s)],h,t)


def section(name,g,c,x,w,poly):
    # Поперечный профиль (V,H), толщина по оси U.
    return prism(name,g,c,[(x-w/2,y,z) for y,z in poly],[(x+w/2,y,z) for y,z in poly])


def strut(name,g,c,a,b,width,depth):
    start,end=Vector(a),Vector(b)
    d=(end-start).normalized()
    u=d.cross(Vector((0,0,1))) if abs(d.z)<.999 else Vector((1,0,0))
    u.normalize()
    v=d.cross(u)
    rings=[[p+u*(i*width/2)+v*(j*depth/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
           for p in (start,end)]
    return prism(name,g,c,*rings)


class Wall:
    """Развёртка прямой стены. Слева от направления a→b положительная глубина."""
    def __init__(self,a,b,t):
        x,y=a
        dx,dy=b[0]-x,b[1]-y
        self.n=hypot(dx,dy)
        self.t=t
        self.dx,self.dy=dx/self.n,dy/self.n
        self.origin=a
        self.miter=(0.,0.)

    def p(self,u,z,v):
        # Продлить обе постели до биссектрисы при повороте стены.
        if abs(u)<1e-6:u+=self.miter[0]*v
        elif abs(u-self.n)<1e-6:u-=self.miter[1]*v
        x,y=self.origin
        return (x+self.dx*u-self.dy*v,y+self.dy*u+self.dx*v,z)

    def form(self,name,g,c,poly,d=0,t=None):
        width=self.t if t is None else t
        return prism(name,g,c,*[[self.p(u,z,v) for u,z in poly] for v in (d-width/2,d+width/2)])

    def rect(self,name,g,c,u,h,r,z,d=0,t=None):
        return self.form(name,g,c,[(u,h),(r,h),(r,z),(u,z)],d,t)

    def opening(self,name,g,u,w,base,spring,rise,cap,band=.23,detail=False,wall="masonry",trim="cut",bottom=0,rebate=0):
        """Проём без булева резака. Два центра, общие для внутренней и наружной дуг."""
        a=w/2
        if base>bottom:
            self.rect(name+'_Apron',g,wall,u-a-band,bottom,u+a+band,base)
        if rise<=a or arc(u,a,rise,spring,1,band)[-1][1]>=cap:
            raise ValueError(name)
        for side,code in [(-1,'L'),(1,'R')]:
            key=name+'_'+code
            x=u+side*a
            x1=u+side*(a+band)
            self.rect(key+'_Jamb',g,trim,min(x,x1),base,max(x,x1),spring-rebate)
            if rebate:
                x2=x+side*.16
                self.rect(key+'_Cheek',g,trim,min(x2,x1),spring-rebate,max(x2,x1),spring)
            def curve(inc):return arc(u,a,rise,spring,side,inc)
            inner,outer=curve(0),curve(band)
            self.form(key+'_Haunch',g,wall,outer+[(u,cap),(x1,cap)])
            if detail:
                for j,(p,q) in enumerate(zip(inner,outer)):
                    if j+1<len(inner):
                        self.form(f'{key}_Wedge{j:02}',g,trim,[p,q,outer[j+1],inner[j+1]])
            else:
                self.form(key+'_Arch',g,trim,inner+outer[::-1])
        return (u-a-band,u+a+band)

    def tracery(self,name,g,u,w,z,h,base,stone='cut',count=2):
        """Светы разделены стойками. Вершины сходятся к каменному кольцу."""
        a=w/2
        b=.065*w
        pitch=w/count
        depth=.22
        for i in range(1,count):
            x=u-a+i*pitch
            self.rect(f'{name}_Post{i}',g,stone,x-b/2,base,x+b/2,z,0,depth)
        k=pitch/2-b/2
        rise=.73*pitch
        for j in range(count):
            center=u-a+(j+.5)*pitch
            for sign in (-1,1):
                arc1=arc(center,k,rise,z,sign,0)
                arc2=arc(center,k,rise,z,sign,b/2)
                self.form(f'{name}_Light{j}_{sign}',g,stone,arc1+arc2[::-1],0,depth)
        if count==2:
            # Каменное кольцо вписано в вершину за вычетом постели.
            cy=z+h*.68
            c=(h*h-a*a)/(2*a)
            radius=c+a-hypot(c,cy-z)
            # На вписанной дуге вместо гладкой окружности опираемся
            # на хорды кольца и на две последние точки малой арочки.
            self.ring(name+'_Eye',g,u,cy,radius,b*.8,depth,stone)
            for j,side in enumerate((-1,1)):
                foot=arc(u+side*pitch/2,k,rise,z,-side,b/2)[-2:]
                head=[(u+side*radius*cos(t*pi/16),cy-radius*sin(t*pi/16)) for t in (3,5)]
                self.form(f'{name}_EyeSeat{j}',g,stone,foot+head,0,depth)

    def foil(self,name,g,u,z,a,h,d=0,t=.22):
        # Внешний профиль ровно на откосе, три округлые лопасти открыты снизу.
        for side in (-1,1):
            tag=name+str(side)+'_Foil'
            def pt(x,y):return (u+side*a*x,z+h*y)
            crown=[pt(.44*sin(i*pi/16),.36+.44*cos(i*pi/16)) for i in range(9)]
            cheek=[pt(.44+.42*sin(i*pi/14),.08+.28*cos(i*pi/14)) for i in range(15)]
            rim=arc(u,a,h,z,side,0)
            self.form(tag+'0',g,'cut',crown+rim[5:],d,t)
            self.form(tag+'1',g,'cut',cheek+[pt(1,-.20)]+rim[:6],d,t)


    def ring(self,name,g,u,h,r,band,depth,kind):
        pts=[(u+r*cos(i*pi/16),h+r*sin(i*pi/16)) for i in range(32)]
        ip=[(u+(r-band)*cos(i*pi/16),h+(r-band)*sin(i*pi/16)) for i in range(32)]
        for i in range(4):
            ids=[j%32 for j in range(i*8,(i+1)*8+1)]
            self.form(f'{name}_{i}',g,kind,[pts[j] for j in ids]+[ip[j] for j in ids[::-1]],0,depth)


def arc(u,a,rise,z,side,thickness):
    c=(rise*rise-a*a)/(2*a)
    r=c+a+thickness
    theta=atan2(sqrt(r*r-c*c),c)
    return [(u+side*(r*cos(theta*i/10)-c),z+r*sin(theta*i/10)) for i in range(11)]


def drain(name,group,l,r,v,high,h1,h2):
    # Две плоскости выкружки. От ската к каналу, затем вдоль башни.
    top=[(l,-v,high),(r,-v,high),(r,-4.01,h2),(l,-4.01,h1)]
    for j in (1,2):
        tri=[top[0],top[j],top[j+1]]
        prism(name+str(j),group,'cover',tri,[(x,y,h-.05) for x,y,h in tri])
    a=[(l,-4.05,h1-.05),(l,-4.01,h1-.05),(l,-4.01,h1+.25),(l,-4.05,h1+.25)]
    prism(name+'Upstand',group,'cover',a,[(r,y,h+h2-h1) for _,y,h in a])
