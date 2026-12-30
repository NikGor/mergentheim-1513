"""Несущие части дворов. Местные оси каждого крыла сохраняются до записи в Blender."""
from math import cos,sin,pi,hypot
from dataclasses import dataclass
import siteplan
from frame import box,prism,knee


@dataclass
class Joint:
    wing: object
    solid: object
    kind: str
    on: str
    how: str

    @property
    def id(self): return self.solid.key

    @property
    def stage(self): return self.solid.group


TINT={"base":"#8c9795","stone":"#bbac95","jamb":"#c88a50","post":"#935031",
      "tie":"#456983","brace":"#16786f","floor":"#a16737","roof":"#705068",
      "gallery":"#246270","shores":"#ab4131","press":"#836533","vault":"#ae815a"}
LAYERS=["Ground","Bearing","FirstDeck","Upper","Ties","Stools","Couples","Access","Scaffold"]
# Назначение, опирание и способ установки сохраняются в самом файле Blender.
GUIDE={
    "base":("передача на грунт","плотное дно выемки","по шнуру слоями"),
    "stone":("несущая кладка","лента либо кладка ниже","перевязать, выровнять постель"),
    "jamb":("опора над проёмом","косяки либо кружало","держать до замыкания верха"),
    "post":("передача веса","камень либо нижний брус","поднять в раме, раскрепить"),
    "tie":("связать стены","головы стоек или обвязка","подать с подмостей, осадить"),
    "brace":("жёсткость угла","стойка и пояс","ввести до замыкания рамы"),
    "floor":("нести настил","два прогона или стены","уложить по рискам"),
    "roof":("нести кровлю","затяжка, парная нога","поднять парой, удержать до связи"),
    "gallery":("доступ","нижние опоры","завести с открытого края"),
    "shores":("временная опора","лежень либо стойка","поставить заранее, снять последней"),
    "press":("выжимка","внутренняя рама","поднять воротом, закрепить"),
    "vault":("распор","пяты, временные кружала","вести симметрично к замку"),
}


class Kit:
    def __init__(self,w):
        self.w=w
        self.parts=[]

    def add(self,p,on=None,how=None):
        label=p.key
        p.key=f"{self.w.code}_{len(self.parts):03}_{label}"
        _,base,operation=GUIDE[p.role]
        self.parts.append(Joint(self.w,p,label,on or base,how or operation))
        return p

    def block(self,k,stage,mat,x1,x2,y1,y2,z1,z2,**notes):
        return self.add(box(k,stage,mat,x1,x2,y1,y2,z1,z2),**notes)

    def cut(self,k,stage,mat,axis,a,b,q,**notes):
        return self.add(prism(k,stage,mat,axis,a,b,q),**notes)

    def leg(self,k,stage,x,y,lo,hi,side=.20,mat="post",**notes):
        r=side/2
        return self.block(k,stage,mat,x-r,x+r,y-r,y+r,lo,hi,**notes)

    def brace(self,n,axis,center,edge,z,distance,drop=.57):
        self.add(knee("Knee",n,axis,center,edge,z,distance,-drop,.125))

    def strip(self,width=.45,from_z=-1.55,top=0):
        w=self.w
        for x in (-w.r,w.r-width):
            self.block("Strip",1,"base",x,x+width,0,w.d,from_z,top)
        for y in (0,w.d-width):
            self.block("Return",1,"base",-w.r+width,w.r-width,y,y+width,from_z,top)

    def portal(self,y,depth,c,width,z,span,rise,cap,thick=.25,stage=2,n=13):
        """Эллиптическая дуга с отдельными клиньями. Пяты на уровне span над порогом."""
        r=width/2
        for d in (-1,1):
            a,b=sorted((c+d*r,c+d*(r+thick)))
            self.block("GateCheek",stage,"stone",a,b,y,y+depth,z,span)
        def end(i,t):
            return c+(r+t)*cos(i*pi/n),span+(rise+t)*sin(i*pi/n)
        for j in range(n):
            l,u=end(j+1,thick),end(j,thick)
            self.cut("Voussoir",stage,"jamb",1,y,y+depth,
                     [end(j,0),end(j+1,0),l,u],on="пяты и кружало до укладки замка",
                     how="с двух сторон к верхнему клину")
            self.cut("Haunch",stage,"stone",1,y,y+depth,[l,u,(u[0],cap),(l[0],cap)],
                     on="наружная грань клина",how="после замыкания арки")

    def frame(self,stage,z,t,center=0,ends=(),openings=(),foot=.20):
        """t — низ следующего ряда поперечных балок. Подкосы входят в грани."""
        w=self.w
        r=w.r
        d=w.d
        xs=[-r+.14,center,r-.14]
        ys=w.frames
        h=t-.24
        for j,x in enumerate(xs):
            # В середине опирание на поперечные балки либо отдельные камни.
            if j!=1:
                for a,b in runs(0,d,[o[1:] for o in openings if o[0]==j+2]):
                    self.block("WallSill",stage,"post",x-.12,x+.12,a,b,z,z+foot,
                               on="цоколь или балки вдоль стены")
            self.block("Plate",stage,"tie",x-.12,x+.12,0,d,h,t)
            for i,y in enumerate(ys):
                self.leg("Stud",stage,x,y,z+(foot if j!=1 or i in (0,w.bays) else 0),h)
                for s in (-1,1):
                    if (i==0 and s==1) or (i==len(ys)-1 and s==-1):
                        self.brace(stage,0,x,y+s*.10,h,s*.65)
        for end,y in enumerate((ys[0],ys[-1])):
            for a,b in runs(-r+.26,r-.26,[o[1:] for o in openings if o[0]==end]):
                self.block("EndSill",stage,"post",a,b,y-.11,y+.11,z,z+foot,
                           on="каменный цоколь или торцевая балка")
            for l,b in zip(xs,xs[1:]):
                self.block("Head",stage,"tie",l+.12,b-.12,y-.10,y+.10,h,t,on="торцевые стойки")
                xi=(l+b)/2 if not ends else ends[0 if l==xs[0] else 1]
                self.leg("Mullion",stage,xi,y,z+foot,h,.17)
                for x,s in ((l,1),(b,-1)):
                    self.brace(stage,1,y,x+s*.1,h,s*.56)

    def floor(self,tie=False,opening=None):
        """Обрамление люка вписано в раскладку соседних балок. Низ каждого торца открыт."""
        w=self.w
        z=w.tie if tie else w.deck
        n=5 if tie else 3
        depth=.24 if tie else .30
        for i,y in enumerate(spacing(w)):
            a,b=y-.09,y+.09
            if opening and opening[0]<i<opening[1]:
                _,_,x1,x2=opening
                for l,h in ((-w.r,x1),(x2,w.r)):
                    self.block("Short",n,"floor",l,h,a,b,z-depth,z,on="обвязка и обрамление")
            else:
                self.block("CollarFoot" if tie else "Joist",n,"tie" if tie else "floor",
                           -w.r,w.r,a,b,z-depth,z)
        if opening:
            i,j,x1,x2=opening
            for x in (x1,x2-.17):
                self.block("Trimmer",n,"floor",x,x+.17,spacing(w)[i]+.09,spacing(w)[j]-.09,
                           z-depth,z,on="две целые балки",how="вставить до коротких балок")

    def roof(self):
        w=self.w
        t,h=w.tie,w.peak
        span=w.r*.445
        bearing=h-w.slope*(span+.115)-.285
        level=bearing-.20
        # Стойки под прогонами поднимают вместе с продольными подкосами.
        for sign in (-1,1):
            x=sign*span
            self.block("StoolPlate",6,"floor",x-.11,x+.11,0,w.d,t,t+.15,on="затяжки")
            self.block("Purlin",6,"tie",x-.115,x+.115,0,w.d,level,bearing,on="стойки стула")
            for i,y in enumerate(w.frames):
                self.leg("Chair",6,x,y,t+.15,level,.18)
                for s in (-1,1):
                    if (i==0 and s>0) or (i==w.bays and s<0):
                        self.brace(6,0,x,y+s*.09,level,s*.68)
        # Укороченные ноги перед полувальмой запиливаются на диагональное ребро.
        inner=w.r-.285/w.slope
        for j,y in enumerate(spacing(w)):
            cut=max(0.,w.hip-y)
            for sign in (-1,1):
                q=[(w.r,t),(cut,h-w.slope*cut),(cut,h-w.slope*cut-.285),(inner,t)]
                self.cut("Jack" if cut else "Rafter",7,"roof",1,y-.075,y+.075,[(sign*x,z) for x,z in q])
            edge=(h-bearing-.285)/w.slope
            head=edge-.16/w.slope
            self.cut("Collar",7,"tie",1,y-.07,y+.07,
                     [(-edge,bearing),(edge,bearing),(head,bearing+.16),(-head,bearing+.16)],
                     on="оба прогона",how="до замыкания пары, торцы по скату")
        for y in w.frames:
            for d in (-1,1):
                self.brace(6,1,y,d*(span-.09),bearing,-d*.61)
        if w.hip:
            self.hip()

    def hip(self):
        w=self.w
        # Два ребра и средний нарожник. Положение ребра задано пересечением скатов.
        a=w.hip-.14
        height=w.peak-w.slope*a
        for sign in (-1,1):
            x1=sign*(a-.09)
            x2=sign*.05
            p=prism("HipRib",7,"roof",0,-.078,.078,
                    [(.14,height-.235),(.14,height),(w.hip,w.peak),(w.hip,w.peak-.235)])
            p.vertices=[(x+x1+(x2-x1)*(y-.14)/a,y,z) for x,y,z in p.vertices]
            self.add(p,on="шпренгель и полная крайняя пара",how="поставить до нарожников")
        self.block("HipBeam",6,"tie",-a,a,.045,.235,height-.42,height-.235,on="стойки фронтона")
        for x in (-a+.13,a-.13):
            self.leg("HipPost",6,x,.14,w.tie,height-.42,.16,on="первая затяжка")

    def scaffold(self,x,y,top=3.0):
        for a in (x,x+2.6):
            for b in (y,y+.85):
                self.leg("Standard",9,a,b,-.12,top,.122,"shores",on="земля, временно")
            self.block("Ledger",9,"shores",a-.08,a+.08,y-.12,y+.97,top,top+.13)
        for i in range(4):
            self.block("Plank",9,"shores",x-.16,x+2.76,y-.08+i*.25,y+.16+i*.25,top+.13,top+.19)
        self.add(knee("ScaffoldKnee",9,1,y,x+.061,top,1.58,-1.96,.11))


def spacing(w):
    n=w.bays*3
    return [.14+(w.d-.28)*i/n for i in range(n+1)]


def runs(a,b,voids):
    for l,r in sorted(voids):
        if l>a: yield a,l
        a=r
    if b>a: yield a,b
