"""Косой проезд ворот 5. Ось 3,60 м, оба устья прорезаны в разных плоскостях."""
import numpy as np
import shapely as sh


class Passage:
    half=1.8
    spring=2.60

    def __init__(self,m,q,h):
        self.m=m
        a,b=m.local(m.C["inneres-tor"]["axis"])
        self.a=a
        self.u=m.unit(b-a)
        self.v=np.array([-self.u[1],self.u[0]])
        # v смотрит вдоль лицевого фасада по направлению обхода.
        if self.v@(q[3]-q[2])<0:
            self.v=-self.v
        self.ends={}
        for i in [2,7]:
            l,r=q[i:i+2]-a
            k=((r-l)@self.u)/((r-l)@self.v)
            self.ends[i]=(l@self.u-k*(l@self.v),k)
        slot=sh.Polygon(m.local(m.C["inneres-tor"]["outline"]))
        piers=sh.get_parts(sh.Polygon(q)-slot)
        assert len(piers)==2
        for piece in piers:
            m.prism("Rubble",piece.exterior.coords[:-1],-7.5,4.4,"3")
        m.prism("Lime",q,4.4,h,"3")
        for lod,n in (("0",27),("1",17),("2",9)):
            self.barrel(lod,n)
        for side in (-1,1):
            self.leaf(side)
            for i in (2,7):
                self.bumper(side,i)

    def xy(self,x,station):
        return self.a+self.u*station+self.v*x

    def edge(self,i,x):
        start,slope=self.ends[i]
        return start+slope*x

    def end(self,i,x,z,d):
        return [*self.xy(x,self.edge(i,x)+(1 if i==2 else -1)*d),z]

    def barrel(self,lod,n):
        # Одна и та же образующая у стены и у свода. Свод разделён по постелям.
        m=self.m
        t=np.linspace(0,np.pi,n+1)
        ring=[(-self.half,-7.5),*zip(-self.half*np.cos(t),self.spring+self.half*np.sin(t)),
              (self.half,-7.5)]
        for idx,(p,q) in enumerate(zip(ring,ring[1:])):
            u,z=p
            v,h=q
            if idx in [0,n+1]:
                heights=[-7.5,.04,.28,.66,1.3,self.spring]
                parts=[[(u,a),(v,b)] for a,b in zip(heights,heights[1:])]
            else:
                parts=[[p,q]]
            for seg in parts:
                # На стенках нормаль в проезд, на своде вниз.
                pts=np.array([self.end(i,x,y,.36 if lod!="2" else 0)
                              for i in (2,7) for x,y in seg])
                face=[0,1,3,2]
                normal=np.cross(pts[1]-pts[0],pts[2]-pts[0])
                middle=np.r_[self.xy(0,9),1.2]
                if normal@(middle-pts[0])<0:
                    face.reverse()
                heights=[z for _,z in seg]
                if idx not in (0,n+1):
                    heights=[self.spring+j*np.pi*self.half/n for j in (idx-1,idx)]
                # Делим свод поперёк пути для локальной копоти и сырых пятен.
                slices=np.linspace(pts[:2],pts[2:],{"0":18,"1":6,"2":1}[lod]+1)
                faces=[[j*2+k for k in face] for j in range(len(slices)-1)]
                m.add("Rubble",slices.reshape(-1,3),faces,lod,
                      f"skin/vault/{self.u[0]}/{self.u[1]}/{heights[0]}/{heights[1]}")
        if lod=="0":
            # Полуарки COL замыкаются в пяте, выше них лежит сплошной этаж.
            for side in [-1,1]:
                a=np.linspace(0,np.pi/2,8)
                curve=[(side*self.half*np.cos(t),self.spring+self.half*np.sin(t)) for t in a]
                curve.append((side*self.half,4.4))
                m.loft("Rubble",*[np.array([self.end(i,x,z,0) for x,z in curve]) for i in [2,7]],"3")

    def mouth(self,p,i):
        n={"0":27,"1":17,"2":9}[p.lod]
        t=np.linspace(0,np.pi,n+1)
        rad=.33 if i==2 else .287
        width=self.half+(rad if p.lod!="2" else 0)
        ring=[(-width,-7.5),*zip(-width*np.cos(t),self.spring+width*np.sin(t)),(width,-7.5)]
        hole=sh.Polygon([((self.xy(x,self.edge(i,x))-p.l)@p.u,z) for x,z in ring])
        if p.lod=="2":
            return hole
        def block(poly,d=-.056,e=.36,tag=""):
            self.m.loft("Limestone",*[np.array([self.end(i,x,z,b) for x,z in poly])
                                       for b in [d,e]],p.lod,tag)
        def stone(a,b):
            return [(-r*np.cos(w),self.spring+r*np.sin(w))
                    for r,w in [(self.half,a),(width,a),(width,b),(self.half,b)]]
        for j,(a,b) in enumerate(zip(t,t[1:])):
            # Швы утоплены, замок выступает на два пальца.
            d=-.118 if j==n//2 else -.067-.017*np.sin(j*17.)
            block(stone(a,b),-.015,.36,"step")
            block(stone(a+.003,b-.003),d,.018,"wedge")
        for side in (-1,1):
            x=side*self.half
            X=side*width
            for z,h in zip([-7.6,.02,.36,.78,1.23,1.6,1.967,2.38],
                           [.02,.36,.78,1.23,1.6,1.967,2.38,self.spring]):
                # В уровне ступицы переднее ребро стёрто. Нижняя постель непрерывна.
                block([(x,z),(X,z),(X,h),(x,h)],-.012,.36)
                over=.046 if z==2.38 else 0
                pts=[(x,z+.004),(X,z+.004),(X,h-.004),(x,h-.004)]
                if z==.36:
                    # Подрезанные грани скола уходят в боковую плоскость камня.
                    for a,b,j in [(z+.004,.572,.003),(.572,.607,.042),(.607,.661,.068),
                                  (.661,.701,.047),(.701,.727,.015),(.727,h-.004,.003)]:
                        poly=[(-.063,j),(-.063,rad),(.012,rad),(.012,0),(-.055+j,0)]
                        def course(t):
                            return [self.end(i,x+side*dx,t,d) for d,dx in poly]
                        self.m.loft("Limestone",course(a),course(b),p.lod,"scuff" if j>.04 else "")
                else:
                    block(pts,-.064-over-.009*np.sin(z*12),.013)
        return hole

    def bumper(self,side,i):
        # Втопленный в грунт отбойник, скошенная шапка и тыльный хвост в откосе.
        def base(z,r,delta):
            return [self.end(i,side*(self.half+.03+delta+r*np.cos(t)),z,-.132+.96*r*np.sin(t))
                    for t in np.arange(10)*np.pi/5]
        for p,q in [((-.57,.252,0),(.09,.252,0)),((.09,.252,0),(.49,.178,.018)),
                    ((.49,.178,.018),(.567,.116,.048))]:
            self.m.loft("Limestone",base(*p),base(*q),"01","step")
        self.m.loft("Limestone",base(-.57,.252,0),base(.5,.178,.018),"3")

    def leaf(self,side):
        # Раскрытые внутрь полотна. В проезде видна дубовая обвязка с подкосом.
        def pt(t,z,depth):
            return [*self.xy(side*(1.72-depth),.781+t),z]
        def box(mat,l,r,z,h,d,e,lod="01",tag=""):
            poly=[(l,z),(r,z),(r,h),(l,h)]
            self.m.loft(mat,*[[pt(t,a,k) for t,a in poly] for k in (d,e)],lod,tag)
        def beam(a,b,w,h):
            self.m.beam("Oak_Old",pt(*a),pt(*b),w,h,"01",.009)
        box("Dark",0,1.71,.082,2.52,-.052,-.023)
        rng=np.random.default_rng(515+side)
        widths=rng.uniform(.15,.23,9+int(side>0))
        joints=np.r_[0,np.cumsum(widths)/sum(widths)*1.71]
        for j,(a,b) in enumerate(zip(joints,joints[1:])):
            box("Oak_Old",a+.003,b-.003,.077+.006*np.sin(j),2.52,-.042,
                .034+.005*np.sin(7*j),"01","plank/leaf")
        for z in [.315,1.34,2.285]:
            box("Oak_Old",.013,1.692,z-.075,z+.075,.027,.101)
            box("Iron",-.021,1.17,z-.036,z+.036,.098,.119)
            box("Iron",-.053,.053,z-.093,z+.093,-.126,.113)
            for t in [.148,.34,.556,.79,1.078]:
                box("Iron",t-.014,t+.014,z-.014,z+.014,.119,.133,"0")
        for z,h in [(.39,1.265),(1.415,2.21)]:
            beam((.16,z-.032,.065),(1.56,h+.032,.065),.09,.118)
        box("Iron",1.397,1.504,1.22,1.47,.098,.136)
        for t in np.linspace(0,2*np.pi,13)[:-1]:
            def ring(a):
                return pt(1.452+.084*np.cos(a),1.298+.084*np.sin(a),.139)
            self.m.beam("Iron",ring(t),ring(t+np.pi/6),.018,.018,"0")
        box("Lime",-.045,1.715,-.12,2.54,-.076,.125,"3")
