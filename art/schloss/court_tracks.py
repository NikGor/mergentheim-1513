"""Колёса и выгоны внешнего двора. Метры плана (x, z), грунт в SchlossCourt."""
import numpy as np
import shapely as sh
from shapely.ops import substring
from schafscheune import approaches


def arc(a,b,c,d):
    t=np.linspace(0,1,71)[:,None]
    return (1-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d


def gates(m,number):
    a,b=np.array(m.C[f"wirtschaft-{number}"]["outline"])[[3,2] if number==1 else [0,3]]
    along=m.unit(b-a)
    out=along[::-1]*[-1,1]
    return [(a+b)*.5+x*along for x in ([-17.65,-1.32,16.4] if number==1 else [-3.13])],along,out


def routes(m):
    # Первые пять путей согласованы с обмером воза и каменного амбара.
    town,field,loft,first,second=approaches(m)
    roads={"gate":substring(town,197,294.5),"east":substring(field,48,163.5),"hay":loft,
           "grain_a":substring(first,0,first.length-8.3),"grain_b":substring(second,40,second.length-8.3)}
    stable,u,v=gates(m,1)
    # Порожний воз поворачивает у люка и подходит к нужному пролёту задом.
    turn=np.array(loft.interpolate(36.).coords[0])
    x=stable[0]+v*8-u*8
    feed=arc(turn,turn+[0,-13],x-u*6,x)
    run=[*feed]
    for i,gate in enumerate(stable):
        stop=gate+v*8-u*8
        if i:
            run.append(stop)
        bend=arc(stop,stop+u*5,gate+v*4.4,gate+v*.78)
        roads["stable"+str(i)]=sh.LineString(bend)
    roads["feed"]=sh.LineString(run)
    (gate,),u,v=gates(m,3)
    p=np.array(field.interpolate(143).coords[0])
    mid=np.array([275.,-78.])
    roads["casks"]=sh.LineString(np.vstack([arc(p,p+[-5.,12.],mid+[-11.,-8.],mid),
                                         arc(mid,mid+[7.,5.],gate+v*8,gate+v*.78)[1:]]))
    return roads


def sample(line,spacing):
    s=np.linspace(0.,line.length,1+int(np.ceil(line.length/spacing)))
    p=sh.get_coordinates(sh.line_interpolate_point(line,s))
    tangent=np.gradient(p,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    return p,tangent[:,::-1]*[-1,1]


def sentry():
    # Ось настила и его ступеней. Обходим выступ круглой башни и уходим
    # к мосту до глухой щеки Burggassentor. Ответвление встречает береговую тропу.
    from wehrsteg import START,U,N,PITCH,STAIRS,LAST
    landing=1.77+PITCH*STAIRS
    run=np.array([[landing-1.1,3.04],[landing+.85,3.12],[13.,4.18],
                  [16.,5.72],[19.85,6.52],[22.,6.33],[26.,5.39],
                  [31.,4.19],[37.,3.55],[43.,3.36],[LAST+1.,4.12],[LAST+4.8,4.23]])
    road=sh.LineString(START+run@np.array([U,N]))
    bank=sh.LineString([road.interpolate(3.2).coords[0],(212.26,23.89),(213.67,19.5),
                        (215.25,16.3),(217.05,12.07)])
    rng=np.random.default_rng(1491)
    def trace(line,width):
        pts,n=sample(line,.78)
        sides=[]
        for side in (-1,1):
            drift=.105*np.cos(pts[:,0]*1.45+pts[:,1]*.94)
            radius=width+drift+rng.uniform(-.135,.145,len(n))
            sides.append(pts+side*n*radius[:,None])
        return sh.Polygon(np.vstack([sides[0],sides[1][::-1]])).buffer(0)
    return trace(road,.626)|trace(bank,.448)


def ragged(shape,rng):
    # На каждом пролёте меандр из вытоптанных языков. У коротких
    # отрезков сохраняем углы с соседними корнями и воротами.
    def ring(source):
        pts=[]
        for a,b in zip(source.coords,source.coords[1:]):
            d=np.subtract(b,a)
            length=np.linalg.norm(d)
            pts.append(a)
            if length<.76:
                continue
            n=int(length/.76)+1
            normal=d[::-1]*[-1,1]/length
            for j in range(1,n):
                q=a+d*(j/n)
                x,y=q
                drift=.22*np.sin(x*.67+y*1.04)+.13*np.cos(y*2.39-x*1.17)
                pts.append(q+normal*(rng.uniform(-.255,.24)+drift))
        return pts
    return sh.union_all([sh.Polygon(ring(p.exterior),[ring(r) for r in p.interiors])
                         .buffer(0) for p in sh.get_parts(shape)])


class Court:
    def __init__(self,m,apron):
        self.paths=roads=routes(m)
        rng=np.random.default_rng(15130719)
        wear=[]
        tracks=[]
        for key,line in roads.items():
            w=2.92 if key=="gate" else 2.44 if key in ("east","feed") else 2.04
            wear.append(line.simplify(.125).buffer(w,quad_segs=3))
            p,n=sample(line,1.35 if key.startswith("stable") else 2.07)
            for k in (-1,1):
                shift=.043*np.sin(.8*p[:,0]+.72*p[:,1])+rng.uniform(-.022,.022,len(p))
                tracks.append(sh.LineString(p+n*(k*.74+shift)[:,None]))
        for i in [1,3]:
            doors,u,v=gates(m,i)
            wear.append(sh.Polygon(m.C[f"wirtschaft-{i}"]["outline"]).buffer(.57,quad_segs=3))
            for q in doors:
                apron_floor=q+np.array([[-2.8,-.4],[2.5,-.4],[3.77,3.8],[1.84,5.63],[-2.8,5.48],[-4.34,2.1]])@np.array([u,v])
                wear.append(sh.Polygon(apron_floor))
        # У развилки едут и в обход глубокой колеи. Граница доходит до
        # травы только после соединения всех подходов.
        wear.extend([sh.Polygon([(178,-88),(184,-95),(192,-102),(199,-99),
                                 (201,-92),(189,-85),(181,-83)]),
                     sh.Point(243,-90).buffer(6.6,quad_segs=3)])
        self.bare=ragged(sh.union_all(wear).simplify(.235),rng)
        self.footpath=sentry()
        self.bare|=self.footpath
        # Согласованные колеи у амбара продолжаются до разветвления.
        wheel=sh.union_all(tracks)
        self.bottom=wheel.buffer(.071,quad_segs=1).simplify(.017)
        self.lips=wheel.buffer(.211,quad_segs=1).simplify(.017)
        self.room=apron.lips.buffer(.047,quad_segs=1)|apron.pads
        # На камни в проезде и у ворот колеса выходят без обрыва колеи.
        self.lips-=self.room
        self.bottom&=self.lips
        self.bare|=self.lips
        sh.prepare(self.lips)
        sh.prepare(self.bottom)

    def cut(self,ground,apron,patch):
        top=self.lips&ground
        bottom=self.bottom&top
        # Колея не добавляет второго слоя. Все края вырезаны и в COL.
        def worn(piece,mat,tag="bank"):
            patch(piece-top,mat,tag)
        apron.divide(ground,worn)
        patch(top-bottom,"Earth","wheel_lip")
        patch(bottom,"Earth","wheel")

    def height(self,point,h):
        if not self.lips.intersects(point):
            return h
        x,y=point.coords[0]
        depth=.026+.004*np.cos(.94*x+.55*y)+.002*np.sin(3.1*x+1.6*y)
        d=self.bottom.distance(point)
        fade=np.clip(min((x-179.94)/1.62, (-y-69.95)/2.3,self.room.distance(point)/.46),0.,1.)
        return h-depth*max(0.,1.-d/.137)*fade

    def finish(self,m,earth):
        from stadtaufbau.geometry import Surface
        import sys
        sys.path.insert(0,str(m.ROOT/"art/strassen"))
        from kies import flake
        # Под все мелкие детали подводим реальную опору уже после зарезки колеи.
        tris=np.concatenate([np.array(v)[f] for mat,v,f,levels,name in m.parts
                             if "3" in levels and name in ("wheel","wheel_lip","bank","forecourt","rut","rut_edge")
                             and mat in ("Earth","Grass","Cobble")])
        floor=Surface(tris[:,:,[0,2,1]]*[1,1,-1])
        rng=np.random.default_rng(1476)
        class Gravel:
            def add(self,mat,v,part,wet,piece):
                m.add(mat,np.asarray(v)*[1,-1,1],[[0,1,2]],"0",
                      "gravel/"+"/".join(f"{n:.5f}" for n in (*piece,*wet)))
        chips=Gravel()
        lines=list(self.paths.values())
        for j in range(391):
            if j<139:
                q=np.array([180.6,-86.34])+rng.normal(0,[1.09,1.56])
                if q[0]<180.18:
                    continue
            else:
                index=rng.choice([0,0,0,1,2,3,4,5,6,7,8,8,9])
                path=lines[index]
                d=rng.uniform(.28,path.length-.28)
                tangent=m.unit(np.subtract(path.interpolate(d+.2).coords[0],path.interpolate(d-.2).coords[0]))
                q=path.interpolate(d).coords[0]+tangent[::-1]*[-1,1]*rng.choice([-1,1])*rng.uniform(.24,2.38)
                if q[0]>302 and q[1]>-145 or q[1]>-70.6:
                    continue
            if np.linalg.norm(q-[225.86,-168.435])<1. or np.linalg.norm(q-[295,-77.25])<1.:
                continue
            flake(chips,floor,q,rng.uniform(.035,.099),rng)

        def root(p):
            return np.array([p[0],-p[1],floor.height(p)])

        def herb(q,cell,h):
            phi=rng.uniform(0.,2*np.pi)
            r=np.array([np.cos(phi),np.sin(phi),0])*h*rng.uniform(.51,.89)
            start=root(q)-[0,0,.24*h+.023]
            top=start+[.11*h,.27*h,1.24*h]
            m.add("Foliage",[start-r,start+r,top+r,top-r],[[0,1,2,3]],"0",f"plant/{cell}")
        # Короткая щётка дернины только по берегам следов. В плотном проезде
        # остаются лишь выбитые островки. Крапиву с северной стороны не косят.
        front,u,v=gates(m,1)
        for _ in range(48):
            q=front[1]+u*rng.uniform(-24.,26.)-v*rng.uniform(10.78,11.86)
            for _ in range(4):
                herb(q+rng.normal(0,.176,2),15,rng.uniform(.41,.97))
        for gate in front:
            for side in (-1,1):
                for _ in range(15):
                    q=gate+side*u*rng.uniform(2.27,5.35)+v*rng.uniform(.23,.71)
                    herb(q,rng.choice([7,12,15,15]),rng.uniform(.23,.76))
        roots=[]
        for ring in sh.get_parts(earth.boundary):
            for d in np.arange(0.,ring.length,.46):
                p=np.array(ring.interpolate(d).coords[0])
                x,y=p
                if x<183.6 or y> -73 or x>302 or y< -182:
                    continue
                if self.bare.boundary.distance(sh.Point(p))<.32:
                    roots.append(p)
        sites=np.array(roots)
        branch=np.linalg.norm(sites-[190,-92],axis=1)
        stable=np.linalg.norm(sites-front[0],axis=1)
        weights=1.+1.86*np.exp(-(branch/14)**2)+1.4*np.exp(-(stable/24)**2)
        for i in rng.choice(len(roots),size=min(611,len(roots)),replace=False,p=weights/weights.sum()):
            q=roots[i]
            h=rng.uniform(.074,.233)
            for _ in range(rng.integers(1,5)):
                p=q+rng.normal(0,.39,2)
                herb(p,rng.choice([7,7,12,12,13]),h*rng.uniform(.53,1.24))

        # Пастбище вытоптано на разное расстояние. Низкие веера в паре шагов от дороги.
        for _ in range(133):
            q=roots[rng.choice(len(roots),p=weights/weights.sum())]+rng.normal(0,1.26,2)
            if not earth.contains(sh.Point(q)):
                herb(q,rng.choice([7,12,12,13]),rng.uniform(.142,.33))
        # Небольшие кучки за полосой колеса и солома вдавлены в грязь у дверей.
        for gate in front:
            for j in range(3):
                q=gate+v*rng.uniform(.94,2.35)+u*rng.choice([-1.,1.])*rng.uniform(1.11,1.76)
                for k in range(6):
                    c=q+rng.normal(0,[.084,.119])
                    d=rng.uniform(.043,.093)
                    phi=np.arange(5)*np.pi*.4+rng.uniform(0,1.26)
                    ring=c+np.stack([np.cos(phi),np.sin(phi)],axis=1)*d*rng.uniform(.73,1.26,(5,1))
                    # Нижний край уходит в землю, обмятый верх приплюснут.
                    rim=np.array([root(p) for p in ring[::-1]])
                    crown=root(c)+(rim-root(c))*.61
                    crown[:,2]+=d*np.array([.50,.74,.66,.42,.49])
                    faces=[[i,(i+1)%5,(i+1)%5+5,5+i] for i in range(5)]
                    m.add("Earth",[*list(rim-[0,0,.013]),*list(crown)],faces+[list(range(5,10))],"0","dung")
            for j in range(68):
                s=gate+u*rng.uniform(-2.51,2.51)+v*(.65+rng.exponential(.79))
                a=rng.uniform(0.,np.pi)
                end=s+np.array([np.cos(a),np.sin(a)])*rng.uniform(.069,.292)
                r=np.array([-np.sin(a),-np.cos(a),0])*rng.uniform(.003,.009)
                foot=root(s)+[0,0,.004]
                tip=root(end)+[0,0,.007]
                m.add("Straw",[foot-r,foot+r,tip+r*.44,tip-r*.44],[[0,1,2,3]],"0","litter")
        # Невысокие пучки на рваной кромке. Тропа посередине остаётся чистой.
        rng=np.random.default_rng(1525)
        edge=self.footpath.exterior
        for d in np.arange(0.,edge.length,.41):
            c=np.array(edge.interpolate(d).coords[0])
            if c[1]<14. or rng.random()<.30:
                continue
            h=rng.uniform(.09,.31)
            for _ in range(5):
                q=c+rng.normal(0,.27,2)
                if not earth.contains(sh.Point(q)):
                    herb(q,rng.choice([7,12,12,13]),h*rng.uniform(.65,1.25))
        # В тени каменного основания траву выкашивают реже.
        from bastei import PLACE,U,N,R
        for a in np.linspace(-1.43,1.43,48):
            c=PLACE+(N*np.cos(a)+U*np.sin(a))*(R+.23)
            for _ in range(3):
                herb(c+rng.normal(0,.135,2),rng.choice([7,12,15]),rng.uniform(.21,.56))
