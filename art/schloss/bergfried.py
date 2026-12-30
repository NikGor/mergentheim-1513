"""Лист 45 C. Развёртка круглого ствола с настоящими откосами и гнёздами лесов."""
import numpy as np
import shapely as sh
from core_wall import Panel

R=4.5
HALF=np.pi*R
CENTRE=np.array([0.,R])
DOOR=-np.pi/8
RADIAL=np.array([np.cos(DOOR),np.sin(DOOR)])
TANGENT=np.array([-RADIAL[1],RADIAL[0]])


def radial(angle):
    return np.column_stack((np.cos(angle),np.sin(angle)))


def cartesian(x,y,z):
    return np.r_[CENTRE+y*RADIAL+x*TANGENT,z]


def apertures():
    # Номера старых граней служат только азимутами. Переводим их на развёртку.
    positions=[(0,6.02,1.06,2.22,"door"), (3,11.38,.19,1.06,"slit"),
               (5,15.78,.43,.83,"light"), (10,8.35,.17,.82,"slit"),
               (13,15.33,.25,.90,"slit"), (-12,10.36,.18,.84,"slit"),
               (-6,15.51,.34,.92,"light"), (-3,4.07,.15,.73,"slit")]
    return [(k*HALF/16,z,w,h,kind) for k,z,w,h,kind in positions]


class Cylinder(Panel):
    surface=0.
    def __init__(self,m,lod):
        self.m=m
        self.lod=lod
        self.sign=1
        self.u=TANGENT

    def project(self,pts,depth):
        s,z=np.asarray(pts).T
        return np.column_stack((CENTRE+(R-depth)*radial(DOOR+s/R),z))

    def drum(self):
        wall=sh.box(-HALF,-2,HALF,18.375)
        for x,z,w,h,kind in apertures():
            if kind=="door":
                hole=self.arch(x,z,w,h,kind)
            else:
                hole=self.window(x,z,w,h,kind)
            wall-=hole
        if self.lod!="2":
            rng=np.random.default_rng(1265)
            # Шаг по высоте одного оборота лесов 4,62 м.
            for j in range(45):
                x=(3.22+j*2.347+HALF)%(2*HALF)-HALF
                z=1.89+.384*j
                if abs(x)>HALF-.22 or z>18 or not wall.contains(sh.box(x-.28,z-.36,x+.28,z+.14)):
                    continue
                wall-=self.socket(x,z,rng.uniform(.143,.205),rng.uniform(.134,.187))
        # Одно переложенное место с более светлым раствором.
        repair=sh.Polygon([(2.95,2.04),(3.36,2.04),(3.36,1.85),(4.5,1.85),(4.5,2.14),
                           (4.92,2.15),(4.92,2.39),(4.71,2.4),(4.71,2.65),(4.29,2.65),
                           (4.29,2.87),(3.22,2.87),(3.22,2.62),(2.81,2.62),(2.81,2.36),
                           (2.95,2.36)])
        from shapely.affinity import scale
        repair=scale(repair,xfact=-1,origin=(0,0))
        repair=repair.buffer(-.048,quad_segs=2).buffer(.096,quad_segs=2).buffer(-.048,quad_segs=2)
        # Ячейка ограничивает хорду в фасаде. У выреза сохраняются координаты периметра.
        n={"0":144,"1":96,"2":48}[self.lod]
        xx=np.linspace(-HALF,HALF,n+1)
        zz={"0":np.r_[-2,-.08,.04,.16,.34,.58,.82,1.1,1.42,np.linspace(1.63,18.375,39)],
            "1":np.r_[-2,-.03,.22,.59,1.10,np.linspace(1.63,18.375,18)],
            "2":np.array([-2,.05,1.4,18.375])}[self.lod]
        cells=sh.box(xx[:-1],zz[:-1,None],xx[1:],zz[1:,None]).ravel()
        def cover(shape,kind):
            polys=sh.intersection(cells[sh.intersects(cells,shape)],shape)
            tri=sh.get_coordinates(sh.constrained_delaunay_triangles(polys)).reshape(-1,4,2)[:,:3]
            a,b=(tri[:,1:]-tri[:,:1]).transpose(1,0,2)
            det=a[:,0]*b[:,1]-a[:,1]*b[:,0]
            tri[det<0]=tri[det<0,::-1]
            tri=tri[abs(det)>2.e-8]
            pts=tri.reshape(-1,2)
            v=self.project(pts,0.)
            # Заужение от подошвы к вертикали идёт в самой сетке оболочки.
            # На стыке с мощением сохраняется тот же бут вплоть до грунта.
            a=DOOR+pts[:,0]/R
            z=pts[:,1]
            relief=.071+.016*np.cos(19*a+3*z)+.011*np.sin(32*a-12*z)
            swell=np.clip((1.42-z)/1.44,0,1)*relief
            v[:,:2]+=swell[:,None]*radial(a)
            faces=np.arange(len(v)).reshape(-1,3)
            self.m.add("Rubble",v,faces.tolist(),self.lod,"skin/drum/"+kind)
        if self.lod!="2":
            cover(wall-repair,"main")
            cover(wall&repair,"repair")
        else:
            cover(wall,"main")

def staging(m):
    # Две врубленные в стену балки, подпёртые снизу, несут поперечный настил.
    def beam(a,b,w,h,lod="01",mat="Oak_Old",bevel=.008):
        m.beam(mat,cartesian(*a),cartesian(*b),w,h,lod,bevel)
    for side in (-1,1):
        x=.601*side
        beam((x,4.11,5.851),(x,5.728,5.851),.18,.21,"012",bevel=0)
        beam((x,4.27,4.651),(x,5.52,5.801),.158,.165,"012",bevel=0)
        beam((x,5.54,5.85),(x,5.54,6.965),.109,.112)
        beam((x,5.54,6.919),(x,4.342,6.919),.088,.096)
        beam((x,5.48,6.47),(x,4.34,6.47),.067,.073)
        for r,z in [(4.42,4.765),(5.456,5.758),(5.54,5.897),(5.54,6.92)]:
            beam((x-.112,r,z),(x+.112,r,z),.038,.036,"0",bevel=.006)
    deck=np.linspace(4.333,5.68,10)
    for i,(l,r) in enumerate(zip(deck,deck[1:])):
        y=(l+r)/2
        beam((-.766,y,5.988),(.755+.009*np.sin(i),y,5.988),r-l-.004,.064,"01",bevel=.004)
    beam((-.758,5.,5.99),(.755,5.,5.99),1.35,.06,"2",bevel=0)
    # Обе тетивы имеют горизонтально подрезанную пяту. Верх выводится выше порога.
    def station(z):
        return 7.24-(7.24-5.73)*z/6.02
    def rail(l,r,tag,lod):
        def section(z):
            return [cartesian(x,station(z)+y,z) for x,y in [(l,-.051),(r,-.051),(r,.051),(l,.051)]]
        m.loft("Oak_Old",section(0.),section(6.626),lod,tag)
    for x in (-.292,.292):
        rail(x-.043,x+.043,"stile","012")
    rail(-.335,.335,"stile","3")
    for j,z in enumerate(np.linspace(.255,5.818,21)):
        t=station(z)
        beam((-.319,t,z),(.321,t,z+.004*np.cos(j)),.054,.051,"01",bevel=.007)
        if j%2==0:
            beam((-.319,t,z),(.321,t,z+.004*np.cos(j)),.054,.051,"2",bevel=0)
        for side in [-1,1]:
            x=side*.292
            beam((x,t-.058,z),(x,t+.058,z),.021,.021,"0",bevel=.005)


def cone(m,n,lod):
    # Замкнутый карниз с подбоем. Ширина черепиц уменьшается к вершине.
    angles=np.linspace(0,2*np.pi,n+1)
    count={"0":13,"1":6,"2":1}[lod]
    for j in range(n):
        p,q=radial(angles[j:j+2])
        def arc(r,z):
            return [[*(CENTRE+r*v),z] for v in (p,q)]
        verts=[]
        for t in np.linspace(0,1,count+1):
            verts.extend(arc(4.746*(1-t)+.058*t,18.46+t*7.26))
        faces=[[i,i+1,i+3,i+2] for i in range(0,2*count,2)]
        m.add("Tile",verts,faces,lod,"skin/cone")
        m.add("Tile",[*arc(4.746,18.46),*arc(4.746,18.298),*arc(4.43,18.298)],
              [[0,2,3,1],[2,4,5,3]],lod,"skin/cap")
        if lod!="2":
            m.beam("Oak_Old",*arc(4.485,18.235),.147,.14,lod)
    m.prism("Tile",CENTRE+.089*radial(angles[:n:max(1,n//8)]),25.627,25.76,lod)


def build(m):
    assert m.C["bergfried"]["radius"]==R
    m.prism("Rubble",CENTRE+R*radial(np.arange(64)*np.pi/32),-2,18.36,"3")
    for lod,n in [("0",144),("1",96),("2",48)]:
        cylinder=Cylinder(m,lod)
        cylinder.drum()
        cone(m,n,lod)
    staging(m)
