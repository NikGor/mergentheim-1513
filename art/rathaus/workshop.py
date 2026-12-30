"""Деревянные и каменные призмы. Независимые от Blender метры, вертикаль Z."""
from dataclasses import dataclass
from math import hypot, sin, cos, tau, sqrt
from frame import Part, box, prism

OAK, NEW, BOARD = "Oak_Old", "Oak_Fresh", "Board"
LIME, STONE, BLOCK, TILE = "Lime","Rubble","Ashlar","Tile"
DARK, GLASS, IRON, PAVE = "Dark","Glass","Iron","Cobble"
SIGN = "Sign"


@dataclass
class Piece:
    solid: Part
    material: str
    grain: tuple
    age: float
    outer: tuple | None = None
    runoff: dict | None = None  # вершины у выпусков подоконника, канал Wear.B


def axis(i):
    return tuple(int(k==i) for k in range(3))


def direction(p):
    """Продольная ось наклонного бруса определяется по самой длинной кромке."""
    edges = [tuple(y-x for x,y in zip(p.vertices[i],p.vertices[j]))
             for face in p.faces for i,j in zip(face,face[1:]+face[:1])]
    return max(edges,key=lambda v:sum(i*i for i in v))


class Shop:
    def __init__(self,lod,age=.74):
        self.lod,self.age = lod,age
        self.pieces = []
        self.drips = []

    def add(self,p,m,grain=None,age=None):
        self.pieces.append(Piece(p,m,direction(p) if grain is None else grain,
                                 self.age if age is None else age))

    def box(self,key,m,x1,x2,y1,y2,z1,z2,grain=None,age=None):
        self.add(box(key,0,"",x1,x2,y1,y2,z1,z2),m,grain,age)

    def cut(self,key,m,i,a,b,poly,grain=None,age=None):
        self.add(prism(key,0,"",i,a,b,poly),m,grain,age)

    def wall(self,i,datum,side):
        return Face(self,i,datum,side)

    def rod(self,key,m,a,b,r,n=8):
        """Круглая тяга в любой плоскости, в том числе звенья кольца."""
        d = tuple(y-x for x,y in zip(a,b))
        def unit(v):
            l = sqrt(sum(i*i for i in v))
            return tuple(i/l for i in v)
        def cross(v,w):
            return tuple(v[i-2]*w[i-1]-v[i-1]*w[i-2] for i in range(3))
        u = unit(cross(d,axis(min(range(3),key=lambda i:abs(d[i])))))
        v = unit(cross(d,u))
        p = prism(key,0,"",2,0,1,[(cos(tau*i/n),sin(tau*i/n)) for i in range(n)])
        p.vertices = [tuple(a[j]+d[j]*z+r*(x*u[j]+y*v[j]) for j in range(3)) for x,y,z in p.vertices]
        self.add(p,m,d)


class Face:
    """u вдоль стены, e наружу от лицевой плоскости, z вверх."""
    def __init__(self,shop,i,datum,sign):
        self.s,self.i,self.o,self.sign = shop,i,datum,sign
        self.lod = shop.lod

    def point(self,u,z,e):
        q = [u,z]
        q.insert(self.i,self.o+e*self.sign)
        return tuple(q)

    def poly(self,key,m,p,e1,e2,age=None):
        low,high = sorted((self.o+e1*self.sign,self.o+e2*self.sign))
        self.s.cut(key,m,self.i,low,high,p,age=age)
        self.s.pieces[-1].wall_side=(self.i,self.sign)
        if self.lod and ((self.lod==2 and key not in ("belt","eave","gable-rafter","bell-end")) or key in ("infill","spandrel","panel","shade","gable-fill","gable-stud","gable-rail","gable-knee")):
            self.s.pieces[-1].outer=(self.i,self.sign)

    def box(self,key,m,a,b,z,t,e1,e2,age=None):
        self.poly(key,m,[(a,z),(b,z),(b,t),(a,t)],e1,e2,age)

    def beam(self,key,m,a,z,b,t,width,e1,e2,age=None):
        # Грани по горизонтали или по вертикали. Укосы заканчиваются по уровню пояса.
        dx,dy = b-a,t-z
        f = width*.5/hypot(dx,dy)
        x,y = -f*dy,f*dx
        self.poly(key,m,[(a-x,z-y),(b-x,t-y),(b+x,t+y),(a+x,z+y)],e1,e2,age)

    def pin(self,u,z,e,r=.016):
        self.s.cut("peg",IRON,self.i,*sorted((self.o+self.sign*e,self.o+self.sign*(e+.012))),
                   [(u+r*cos(i*tau/7),z+r*sin(i*tau/7)) for i in range(7)])

    def ring(self,u,z,e,r=.098):
        for i in range(10):
            a,b = i*tau/10,(i+1)*tau/10
            self.s.rod("knocker",IRON,self.point(u+r*cos(a),z+r*sin(a),e),
                       self.point(u+r*cos(b),z+r*sin(b),e),.011,6)
        self.pin(u,z+r,e-.004,.029)

    def boards(self,a,b,z,t,e,width=.175,horizontal=False,repaired=False):
        if self.lod:
            self.box("board",BOARD,a,b,z,t,e-.04,e)
            return
        n = max(1,round(((t-z) if horizontal else (b-a))/width))
        for i in range(n):
            l,r = (i+.006)/n,(i+.994)/n
            rect = (a,b,z+l*(t-z),z+r*(t-z)) if horizontal else (a+l*(b-a),a+r*(b-a),z,t)
            fresh = repaired and i==1
            self.box("splice" if fresh else "board",NEW if fresh else BOARD,*rect,e-.036,e+.002*(i%3),.08 if fresh else None)

    def stops(self,l,r,z,t,depth):
        for x in (l,r-.025):
            self.box("stop",OAK,x,x+.025,z,t,-depth,-depth+.022)
        self.box("stop",OAK,l+.025,r-.025,t-.025,t,-depth,-depth+.022)

    def door(self,a,b,z,t,e=0,double=False):
        # Коробка на 25 мм за камнем, упор и полотно от неё ещё на 102 и 106 мм.
        l,r,h=a+.115,b-.115,t-.145
        for x in (a,r):
            self.box("jamb",OAK,x,x+.115,z,t,-.245,-.025)
        self.box("lintel",OAK,l,r,h,t,-.245,-.025)
        self.box("threshold",BLOCK,l,r,z,z+.045,-.245,0)
        self.stops(l,r,z+.045,h,.127)
        self.box("shade",DARK,l,r,z+.045,h,-.193,-.18)
        n=2 if double else 1
        for j in range(n):
            x=l+(r-l)*j/n
            y=x+(r-l)/n
            self.boards(x+.004,y-.004,z+.05,h-.005,-.135,width=.20)
            if not j and not self.lod:
                self.box("lock",IRON,y-.205,y-.075,z+.91,z+1.12,-.131,-.105)
                self.ring(y-.14,z+.98,-.095,.073)

    def window(self,a,b,z,t,e=0,panes=2,hatch=False,lead=False):
        l,r,lo,hi=a+.065,b-.065,z+.065,t-.065
        self.s.drips.append((self.i,self.o,self.sign,z-(.16 if self.s.age==.44 else .115),a,b))
        for x in (a,r):
            self.box("jamb",OAK,x,x+.065,z,t,-.20,0)
        for h in (z,hi):
            self.box("rail",OAK,l,r,h,h+.065,-.20,0)
        self.box("room-light",DARK,l,r,lo,hi,-.165,-.149)
        if hatch:
            self.stops(l,r,lo,hi,.09)
            self.boards(l+.005,r-.005,lo+.005,hi-.005,-.099)
            for h in (lo+.18,hi-.18):
                self.box("cleat",OAK,l+.03,r-.03,h-.04,h+.04,-.095,-.055)
            return
        self.stops(l,r,lo,hi,.057)
        self.box("stop",OAK,l+.025,r-.025,lo,lo+.025,-.057,-.035)
        if self.lod:
            return
        self.box("light",GLASS,l,r,lo,hi,-.125,-.113)
        for i in range(1,panes):
            x=l+(r-l)*i/panes
            self.box("mullion",OAK,x-.032,x+.032,lo,hi,-.113,-.062)
        mid=lo+.67*(hi-lo)
        for i in range(panes):
            x=l+i*(r-l)/panes+(.032 if i else 0)
            y=l+(i+1)*(r-l)/panes-(.032 if i+1<panes else 0)
            self.box("transom",OAK,x,y,mid-.023,mid+.023,-.113,-.066)
            if lead:
                for side in (-1,1):
                    for k in range(-1,4):
                        base=lo+k*.34
                        u,v=sorted((side*(lo-base),side*(hi-base)))
                        u,v=max(u,0.),min(v,y-x)
                        if v-u>.07:
                            self.beam("lead",IRON,x+u,base+side*u,x+v,base+side*v,.014,-.113,-.107)
