"""Из деталей, в метрах. Центр переднего порога, X вдоль фасада, +Y во двор."""
from dataclasses import dataclass
from math import hypot, sin, cos, tan, pi, asin, radians
from pathlib import Path
import json
import numpy as np

HERE=Path(__file__).resolve().parent
TOWN=json.loads((HERE.parent/'haeuser/stadt.json').read_text())
SIGNS={'Smithy':'smithy','Wright':'wainwright','Fleshbank':'butcher'}
SHIFTS=[(0,0,0),(0,0,.8),(-2.2,-1.,2.2),(1.6,0.,4.1),(0.,0.,6.2),(0.,0.,8.5),
        (0.,0.,10.4),(-3.9,-3.6,.6),(3.8,1.,.4)]
LABELS=['Камень','Стены низа','Горн и дым','Перекрытие','Верхняя рама','Затяжки',
        'Стропила','Навес','Рабочее место']


def prism(poly,a,b,axis=1):
    """Плоский профиль на осях XZ, YZ или XY и его поперечный размер."""
    def point(p,w):
        k=list(p)
        k.insert(axis,w)
        return tuple(k)
    n=len(poly)
    assert b>a and n>=3
    return ([point(p,w) for w in (a,b) for p in poly],
            [tuple(range(n-1,-1,-1)),tuple(range(n,n*2))]+
            [(i,(i+1)%n,n+(i+1)%n,i+n) for i in range(n)])


def box(x,X,y,Y,z,Z):
    assert X>x and Y>y and Z>z,(x,X,y,Y,z,Z)
    return prism([(x,z),(X,z),(X,Z),(x,Z)],y,Y)


def parallel(a,b,width):
    x,z=a
    X,Z=b
    k=width/2/hypot(X-x,Z-z)
    dx,dz=(z-Z)*k,(X-x)*k
    return [(x+dx,z+dz),(x-dx,z-dz),(X-dx,Z-dz),(X+dx,Z+dz)]


def linear(a,b,base,end):
    return [a+(b-a)*t/(end-base) for t in range(end-base+1)]


@dataclass
class Member:
    name:str
    step:int
    role:str
    mesh:tuple
    grain:object=0

    def bounds(self):
        v=np.asarray(self.mesh[0])
        return v.min(0),v.max(0)


class House:
    def __init__(self,key):
        self.key=key
        self.trade=SIGNS[key]
        self.data=next(b for b in TOWN['buildings'] if b['trade']==self.trade)
        self.w,self.d=self.data['width']/2,self.data['depth']
        self.smith=key=='Smithy'
        self.meat=key=='Fleshbank'
        self.gate=None if self.meat else ((-1.40,1.40) if self.smith else (-3.19,-.39))
        self.door=2.49 if self.smith else (-.03 if self.meat else .49)
        self.pitch=radians(dict(Smithy=54,Wright=51,Fleshbank=53)[key])
        self.clip=0 if self.smith else (1.34 if self.meat else 1.65)
        self.ax=self.w-.10
        # Разный достаток и этап перестройки — игровое допущение.
        self.top,self.jet,axes,self.pattern={
            'Smithy':(6.10,.0,[-1.53,-.42,.60,1.53],['up','twin','rail','window','down']),
            'Wright':(5.83,.12,[-1.91,-.30,1.49],['up','rail','twin','down']),
            'Fleshbank':(6.39,.27,[-2.08,-1.14,-.27,.64,1.56,2.25],
                         ['up','window','window','rail','window','rail','down'])
        }[key]
        self.ridge=self.top+self.ax*tan(self.pitch)
        self.posts=[-self.ax,*axes,self.ax]
        self.bays=[.10]+[self.d*i/5 for i in range(1,5)]+[self.d-.10]
        self.canopy=(-3.07,-1.43,1.31) if self.smith else (
            (.81,2.875,1.56) if self.meat else (1.18,3.54,1.47))
        self.members={}
        self.frame()

    def add(self,name,step,role,mesh,grain=0):
        assert name not in self.members,name
        self.members[name]=Member(name,step,role,mesh,grain)

    def rect(self,name,step,role,x,X,y,Y,z,Z):
        self.add(name,step,role,box(x,X,y,Y,z,Z),int(np.argmax((X-x,Y-y,Z-z))))

    def stick(self,name,step,role,p,q,breadth,depth,at,axis=1):
        diff=list(np.subtract(q,p))
        diff.insert(axis,0.)
        self.add(name,step,role,prism(parallel(p,q,breadth),at-depth/2,at+depth/2,axis),tuple(diff))

    def arch(self,tag,L,R,base,spring,rise,cap,y,Y,step,n,thick):
        """Круговая сегментная арка. Соседние клинья имеют общие радиальные швы."""
        r=(R-L)/2
        radius=(r*r+rise*rise)/(2*rise)
        z=spring+rise-radius
        a=asin(r/radius)
        def ring(t,h):
            return ((L+R)/2+(radius+h)*sin(t),z+(radius+h)*cos(t))
        for i in range(n):
            l=a*(2*i/n-1)
            u=a*(2*(i+1)/n-1)
            self.add(f'{tag}Arch{i:02}',step,'cut',
                     prism([ring(l,0),ring(u,0),ring(u,thick),ring(l,thick)],y,Y))
        left,bottom=ring(-a,thick)
        right=R+L-left
        for i,(l,h) in enumerate(((left,L),(R,right))):
            self.add(tag+'Heel'+str(i),step,'stone',prism([(l,base),(h,base),
                (h,spring if i==0 else bottom),(l,bottom if i==0 else spring)],y,Y))
        arc=[ring(a*(2*i/n-1),thick) for i in range(n+1)]
        self.add(tag+'Crown',step,'stone',prism([(left,cap),*arc,(right,cap)],y,Y))
        return left,right

    def ground(self):
        w,d=self.w,self.d
        self.rect('StoneL',0,'stone',-w,-w+.34,0,d,-1.55,.29)
        self.rect('StoneR',0,'stone',w-.34,w,0,d,-1.55,.29)
        segments=[(-w+.34,w-.34)] if not self.gate else [
            (-w+.34,self.gate[0]),(self.gate[1],w-.34)]
        for i,(a,b) in enumerate(segments):
            for j,y in enumerate((0,d-.36)):
                start=-1.695 if self.smith and i==j==0 else a
                self.rect(f'StoneFront{i}{j}',0,'stone',start,b,y,y+.36,-1.55,0 if j==0 or not self.smith else .29)
        if self.smith:
            for i,(l,r) in enumerate(((-w,-w+.34),(w-.34,w),(-1.66,-1.40),(1.40,1.66))):
                if i==0:
                    self.rect('SideReveal',1,'stone',-w,-2.976,.36,1.39,.29,2.89)
                self.rect('Side'+str(i),1,'stone',l,r,1.39 if i==0 else .36,d-.36,.29 if i<2 else -1.55,2.89)
            for i,y in enumerate((0,d-.36)):
                l,r=self.arch('Gate'+str(i),-1.40,1.40,0,2.31,.233,2.89,y,y+.36,1,13,.191)
                for k,(a,b,z) in enumerate([(-w,-2.976,.29),(-1.695,l,0),(r,2.02,0),(2.96,w,.29)]
                                              if i==0 else [(-w,l,.29),(r,w,.29)]):
                    self.rect('Pier%d_%d'%(i,k),1,'stone',a,b,y,y+.36,z,2.89)
            self.rect('DoorHead',1,'cut',2.02,2.96,0,.36,2.04,2.89)
            self.forge()
        else:
            for s in (-1,1):
                u=s*self.ax
                for j,y in enumerate(self.bays):
                    self.rect(f'LowPost{s}_{j}',1,'post',u-.10,u+.10,y-.10,y+.10,.47,2.89)
                self.rect(f'LowSill{s}',1,'oak',u-.10,u+.10,0,d,.29,.47)
                for j,(a,b) in enumerate(zip(self.bays,self.bays[1:])):
                    self.field(f'LowSide{s}_{j}',1,u,0,a+.10,b-.10,.47,2.89,
                               ('up','rail','rail','down','rail')[j])
            for side,y in enumerate((.1,d-.1)):
                entries=[] if not self.gate else [self.gate]
                if not side:entries.append((self.door-.47,self.door+.47))
                axes=[-self.ax,self.ax]
                for a,b in entries:axes.extend((a-.10,b+.10))
                extras=[1.98] if not self.meat else [-1.76,1.76]
                if side:extras.append(0 if self.meat else .70)
                axes=sorted(set(axes+extras))
                for i,x in enumerate(axes[1:-1]):
                    self.rect(f'Jamb{side}_{i}',1,'post',x-.10,x+.10,y-.10,y+.10,0,2.89)
                for j,(a,b) in enumerate(zip(axes,axes[1:])):
                    l,r=a+.10,b-.10
                    name=f'LowFace{side}_{j}'
                    if any(abs(x-l)<1e-6 and abs(X-r)<1e-6 for x,X in entries):
                        z=2.48 if r-l>2 else 2.03
                        self.rect(f'Header{side}_{j}',1,'oak',l,r,y-.1,y+.1,z,z+.185)
                        self.field(name,1,y,1,l,r,z+.185,2.89)
                    else:
                        self.rect(name+'Sill',1,'oak',l,r,y-.1,y+.1,0,.29)
                        self.field(name,1,y,1,l,r,.29,2.89,'up' if j==0 else
                                   'down' if j==len(axes)-2 else 'rail')
                if side==0:self.ground_axes=axes
            if self.gate:
                for i,x in enumerate((self.gate[0]-.10,self.gate[1]+.10)):
                    self.rect(f'LaneBase{i}',0,'stone',max(x-.10,-w+.34),x+.10,.36,d-.36,-1.55,0.)
                    self.rect(f'LaneSill{i}',1,'oak',x-.10,x+.10,.20,d-.20,.0,.20)
                    for j,y in enumerate(self.bays[1:-1]):
                        self.rect(f'LanePost{i}_{j}',1,'post',x-.10,x+.10,y-.10,y+.10,.20,2.89)
                    for j,(a,b) in enumerate(zip(self.bays,self.bays[1:])):
                        self.field(f'Lane{i}_{j}',1,x,0,a+.10,b-.10,.20,2.89,'up' if j==0 else 'rail')
                    self.rect(f'LaneTie{i}',1,'oak',x-.10,x+.10,.20,d-.20,2.89,3.10)

    def forge(self):
        self.rect('ForgeFoot',2,'stone',-self.w+.34,-1.695,0,1.39,-1.55,.29)
        self.rect('ForgeBed',2,'stone',-2.976,-1.695,0,1.39,.29,.853)
        l,r=self.arch('Fire',-2.774,-1.897,.853,1.459,.348,2.24,0,.35,2,9,.142)
        for i,(a,b) in enumerate(((-2.976,l),(r,-1.695))):
            self.rect(f'FireJamb{i}',2,'cut',a,b,0,.35,.853,2.24)
        self.rect('FireLeft',2,'stone',-2.976,-2.786,.35,1.39,.853,2.24)
        self.rect('FireRight',2,'stone',-1.888,-1.695,.35,1.39,.853,2.24)
        self.rect('FireBack',2,'stone',-2.786,-1.888,1.205,1.39,.853,2.24)
        for i,(x,X,y,Y) in enumerate(((-2.976,-2.51,0,1.39),(-2.16,-1.695,0,1.39),
                                     (-2.51,-2.16,0,.735),(-2.51,-2.16,1.07,1.39))):
            self.rect('Hood'+str(i),2,'stone',x,X,y,Y,2.24,2.89)
        for i,(x,X,y,Y) in enumerate(((-2.685,-2.51,.57,1.235),(-2.16,-1.985,.57,1.235),
                                     (-2.51,-2.16,.57,.735),(-2.51,-2.16,1.07,1.235))):
            self.rect('Chimney'+str(i),2,'shaft',x,X,y,Y,2.89,9.156)
            edge=.016 if i<2 else 0
            self.rect('Coping'+str(i),2,'cut',x-(edge if i==0 else 0),X+(edge if i==1 else 0),y-.016,Y+.016,9.156,9.29)
    def deck(self):
        w,d=self.w,self.d
        self.joists=[.10-self.jet]+list(np.linspace(1.47 if self.smith else .92,d-.10,13 if self.smith else 15))
        for j,y in enumerate((0,d-.20)):
            self.rect(f'PlateLow{j}',1,'beam',-w,w,y,y+.20,2.89,3.10)
        for s in (-1,1):
            x=s*self.ax
            self.rect(f'LowBeam{s}',1,'beam',x-.10,x+.10,.2,d-.20,2.89,3.10)
            if self.smith:
                x=s*1.53
                self.rect('LaneTie'+str(s),1,'beam',x-.10,x+.10,.2,d-.20,2.89,3.10)
        if self.jet:
            # Выпуск стеновой рамы на коротких балках между фасадной и второй балкой.
            for j,x in enumerate(self.posts):
                self.rect(f'Outrigger{j}',3,'joist',x-.08,x+.08,self.joists[0]+.085,
                          self.joists[1]-.085,3.10,3.32)
        # Между двумя балками оставлены открытый лестничный проём и канал.
        self.stair_x=(1.74,2.70) if self.smith else (1.24,2.20)
        a,b=self.stair_x
        self.stair_y=self.joists[-5]+.085,self.joists[-1]-.085
        for i,y in enumerate(self.joists):
            if self.stair_y[0]<y<self.stair_y[1]:
                self.rect(f'Joist{i:02}L',3,'joist',-w-.058,a-.16,y-.085,y+.085,3.10,3.32)
                self.rect(f'Joist{i:02}R',3,'joist',b+.16,w+.058,y-.085,y+.085,3.10,3.32)
            else:
                self.rect(f'Joist{i:02}',3,'joist',-w-.058,w+.058,y-.085,y+.085,3.10,3.32)
        for i,x in enumerate((a-.08,b+.08)):
            self.rect('Trimmer'+str(i),3,'joist',x-.08,x+.08,self.stair_y[0],self.stair_y[1],3.10,3.32)
        # Торцы учебных досок у дымохода опираются на две перемычки.
        if self.smith:
            for i,x in enumerate((-2.835,-1.835)):
                self.rect(f'FlueBridge{i}',3,'joist',x-.07,x+.07,.185,1.385,3.10,3.32)

    def panel(self,name,step,at,axis,poly,role='lime',grain=0):
        """Сечение задаётся между внутренними гранями брусьев в плоскости рамы."""
        h=.096 if role=='lime' else .100
        self.add(name,step,role,prism(poly,at-h,at+h,axis),grain)

    def field(self,key,step,at,axis,l,r,z,Z,kind='plain'):
        if r-l<.001 or Z-z<.001:return
        def piece(s,x,X,a,b,role='lime',grain=0):
            if X-x>.001 and b-a>.001:
                self.panel(key+s,step,at,axis,[(x,a),(X,a),(X,b),(x,b)],role,grain)
        if kind in ('up','down'):
            t=(Z-z)/(r-l)
            dx=.067*hypot(1,1/t)
            dz=dx*t
            def flipped(poly):return poly if kind=='up' else [(a,z+Z-b) for a,b in poly]
            beam=[(l,z),(l+dx,z),(r,Z-dz),(r,Z),(r-dx,Z),(l,z+dz)]
            v=[r-l,(Z-z)*(1 if kind=='up' else -1)]
            v.insert(axis,0)
            self.panel(key+'Brace',step,at,axis,flipped(beam),'brace',v)
            self.panel(key+'A',step,at,axis,flipped([(l,z+dz),(r-dx,Z),(l,Z)]))
            self.panel(key+'B',step,at,axis,flipped([(l+dx,z),(r,z),(r,Z-dz)]))
        elif kind in ('window','twin'):
            a=z+(.70 if self.trade=='wainwright' else .84)
            b=min(Z-.21,a+(.82 if self.meat else .72)+.135)
            piece('Base',l,r,z,a)
            piece('Sill',l,r,a,a+.135,'oak',1-axis)
            piece('Head',l,r,b,b+.135,'oak',1-axis)
            piece('Above',l,r,b+.135,Z)
            if kind=='twin':
                u=(l+r)/2
                piece('Mullion',u-.047,u+.047,a+.135,b,'oak',2)
        elif kind=='rail':
            m=(z+Z)/2
            piece('Base',l,r,z,m-.068)
            piece('Rail',l,r,m-.068,m+.068,'beam',1-axis)
            piece('Above',l,r,m+.068,Z)
        else:
            piece('Field',l,r,z,Z)

    def storey(self):
        w,d=self.w,self.d
        z,Z=3.5,self.top-.38
        for j,y in enumerate((.1-self.jet,d-.1)):
            for idx,(a,b) in enumerate(((3.32,z),(Z,Z+.18))):
                self.rect(f'Rail{j}_{idx}',4,'beam',-w,w,y-.10,y+.10,a,b)
            for i,x in enumerate(self.posts):
                self.rect(f'Post{j}_{i}',4,'post',x-.10,x+.10,y-.10,y+.10,z,Z)
            pattern=self.pattern if not j else ['up']+['window']+['rail']*(len(self.posts)-4)+['down']
            for i,(l,r) in enumerate(zip(self.posts,self.posts[1:])):
                self.field(f'Upper{j}_{i}',4,y,1,l+.1,r-.1,z,Z,pattern[i])
        axes=[.10-self.jet,*self.bays[1:]]
        for s in (-1,1):
            x=s*self.ax
            for i,(a,b) in enumerate(((3.32,z),(Z,Z+.18))):
                self.rect(f'SideRail{s}_{i}',4,'beam',x-.1,x+.1,.20-self.jet,d-.20,a,b)
            for i,y in enumerate(axes[1:-1]):
                self.rect(f'SidePost{s}_{i}',4,'post',x-.10,x+.10,y-.10,y+.10,z,Z)
            for j,(a,b) in enumerate(zip(axes,axes[1:])):
                self.field(f'SideField{s}_{j}',4,x,0,a+.10,b-.10,z,Z,
                           ('up','rail','down','rail','down')[j])

    def roof(self):
        d,ax,top=self.d,self.ax,self.top
        slope=tan(self.pitch)
        self.pairs=[.10-self.jet]+list(np.linspace(1.47 if self.smith else .98,d-.10,13 if self.smith else 15))
        for i,y in enumerate(self.pairs):
            self.rect(f'Bind{i:02}',5,'beam',-self.w,self.w,y-.10,y+.10,top-.2,top)
            # У полувальмы два крайних стропила укорочены к наклонной грани.
            cut=max(0,self.clip-min(y-.1+self.jet,d-y-.1))
            girth=.10 if i in (0,len(self.pairs)-1) else .066
            for s in (-1,1):
                h=.149/cos(self.pitch)
                poly=[(s*ax,top),(s*cut,self.ridge-cut*slope),
                      (s*cut,self.ridge-cut*slope+h),(s*(ax+.149/sin(self.pitch)),top)]
                self.add(f'Rafter{i:02}_{s}',6,'rafter',prism(poly,y-girth,y+girth),(-s,0,slope))
            if not cut and girth<.10:
                r=ax*.47
                z=self.ridge-r*slope
                self.add(f'Collar{i:02}',6,'brace',
                         prism([(-r,z),(r,z),(r-.14/slope,z+.14),(-r+.14/slope,z+.14)],y-.06,y+.06))
        for j,y in enumerate((.1-self.jet,d-.1)):
            # Ригель до внутренних граней скатов. На нём кончаются нижние стойки.
            h=self.ridge-self.clip*slope
            upper=h if self.clip else top+(self.ridge-top)*.57
            lower=upper-.16
            u=(self.ridge-upper)/slope
            a=(self.ridge-lower)/slope
            self.panel(f'GableTie{j}',6,y,1,[(-a,lower),(a,lower),(u,upper),(-u,upper)],'beam')
            axes=([-a+.09,0,a-.09] if self.smith else
                  [-a+.09,-.66,.66,a-.09] if not self.meat else [-a+.09,-.54,.54,a-.09])
            for i,t in enumerate(axes):
                self.rect(f'GablePost{j}_{i}',6,'post',t-.09,t+.09,y-.1,y+.1,top,lower)
            pattern=['up','down'] if self.smith else ['down','window','up'] if self.meat else ['rail','rail','rail']
            for i,(l,r) in enumerate(zip(axes,axes[1:])):
                self.field(f'Gable{j}_{i}',6,y,1,l+.09,r-.09,top,lower,pattern[i])
            for s in (-1,1):
                self.panel(f'GableEnd{j}_{s}',6,y,1,[(s*a,top),(s*ax,top),(s*a,lower)])
            if not self.clip:
                z=self.ridge-.09*slope
                self.panel(f'King{j}',6,y,1,[(-.09,upper),(.09,upper),(.09,z),(0,self.ridge),(-.09,z)],'post',2)
                for s in (-1,1):
                    self.panel(f'Apex{j}_{s}',6,y,1,[(s*.09,upper),(s*u,upper),(s*.09,z)])
            if self.clip:
                for s in (-1,1):
                    p=np.array((s*self.clip,y,h))
                    q=np.array((0,y+(1-2*j)*self.clip,self.ridge))
                    v=(q-p)/np.linalg.norm(q-p)
                    u=np.cross(v,(0.,0.,1.))
                    u=.075*u/np.linalg.norm(u)
                    t=np.cross(v,u)
                    vs=[tuple(pt+a*u+b*t) for pt in (p,q) for a,b in ((1,1),(-1,1),(-1,-1),(1,-1))]
                    self.add(f'Hip{j}_{s}',6,'rafter',(vs,box(0,1,0,1,0,1)[1]),q-p)

    def leg(self,name,x,w,a,b,z,Z,half):
        self.add(name,8,'post',prism([(a-half,z),(a+half,z),(b+half,Z),(b-half,Z)],
                 x-w/2,x+w/2,0),(0,b-a,Z-z))

    def awning(self):
        a,b,d=self.canopy
        for i,x in enumerate((a+.105,b-.105)):
            self.rect(f'Foot{i}',7,'cut',x-.102,x+.102,-d-.102,-d+.102,-.26,.20)
            self.rect(f'CanPost{i}',7,'post',x-.075,x+.075,-d-.075,-d+.075,.20,2.12)
            k=1-2*i
            p=x+k*.075
            q=x+k*.412
            self.add(f'CanBrace{i}',7,'brace',prism([(p,1.687),(q+k*.069,2.12),
                (q-k*.069,2.12),(p,1.833)],-d-.0575,-d+.0575),(k*.337,0,.36))
        pitch=.683/(d+.165)
        def seat(y):return 2.255+(y+d+.19)*pitch-.06*hypot(1,pitch)
        for name,l,r,z in [('CanPlate',-d-.085,-d+.085,2.12),('CanBack',-.145,0,2.67)]:
            self.add(name,7,'beam',prism([(l,z),(r,z),(r,seat(r)),(l,seat(l))],a,b,0))
        for i,x in enumerate(np.linspace(a+.075,b-.075,5)):
            self.stick(f'CanRafter{i}',7,'rafter',(-d-.19,2.255),(-.025,2.938),.12,.115,x,0)
            p=self.members[f'CanRafter{i}']
            p.mesh=prism([(-d-.19,seat(-d-.19)),(0,seat(0)),(0,seat(0)+.12*hypot(1,pitch)),
                          (-d-.19,seat(-d-.19)+.12*hypot(1,pitch))],x-.0575,x+.0575,0)
        if self.smith:
            # Отдельная колода принимает удары. Опирание на грунт, не на настил.
            cx=-2.287
            self.add('Block',8,'log',prism([(cx+.228*cos(i*pi/7),-.705+.228*sin(i*pi/7))
                             for i in range(14)],-.095,.59,2),2)
            profile=[(-.237,.59),(.185,.59),(.104,.68),(.114,.768),(.218,.804),(.218,.851),
                     (-.212,.851),(-.392,.827),(-.221,.786),(-.109,.758),(-.113,.676)]
            self.add('Anvil',8,'iron',prism([(cx+x,z) for x,z in profile],-.793,-.617))
        if self.key=='Wright':
            # Колесо ставится вертикально между двумя продольными перекладинами.
            for j,s in enumerate((-1,1)):
                for i,x in enumerate((1.85,2.95)):
                    self.leg(f'RackLeg{j}{i}',x,.10,-.911+s*.26,-.911+s*.111,-.075,.646,.043)
                self.rect(f'RackBar{j}',8,'beam',1.68,3.12,-.911+s*.111-.048,
                          -.911+s*.111+.048,.646,.751)
            self.rect('RackBed',8,'oak',1.79,3.01,-.985,-.837,.067,.140)
            for i,x in enumerate((1.85,2.95)):
                self.rect(f'RackTie{i}',8,'oak',x-.053,x+.053,-1.16,-.662,.046,.102)
        if self.meat:
            for i,x in enumerate((1.12,2.55)):
                for j,s in enumerate((-1,1)):
                    self.leg(f'Horse{i}{j}',x,.122,-.877+s*.292,-.877+s*.164,-.043,.731,.045)
                self.rect(f'TableTie{i}',8,'beam',x-.06,x+.06,-1.188,-.56,.731,.828)
            self.rect('Slab',8,'oak',.935,2.757,-1.223,-.528,.828,.941)
            for j,x in enumerate((a+.105,b-.105)):
                self.rect(f'HangerShoe{j}',8,'oak',x-.066,x+.066,-d+.075,-d+.218,1.714,1.81)
            self.rect('Hanger',8,'beam',a+.05,b-.05,-d+.09,-d+.183,1.81,1.915)

    def frame(self):
        self.ground()
        self.deck()
        self.storey()
        self.roof()
        self.awning()
