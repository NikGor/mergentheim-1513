"""Северо-западная башенка D43. Координаты относительно запада, пол ядра Z=0."""
import sys
import json
from pathlib import Path
import numpy as np
import shapely as sh
from core_wall import Panel, layers
from northwest_wear import EAVE, R

CENTRE = np.array([0.,R])
PLACE = np.array([173.762895,-58.909136])
HEIGHT = 11.6
LENGTH = 2*np.pi*R
# Два верхних света на запад. Нижние по одному смещаются в сторону моста.
CUTS = [(-.65,6.42,.439,1.005,"light"),(.54,6.4,.46,1.038,"light"),
        (-.17,3.98,.33,.932,"slit"),(-1.07,1.334,.211,.778,"slit"),
        (-4.04,5.08,.282,.974,"slit"),(-4.38,2.38,.214,.82,"slit"),
        (3.4,5.26,.243,.827,"slit")]


def circle(radius,count,z,centre=CENTRE):
    a=np.arange(count)*np.pi*2/count
    return np.column_stack((centre+radius*np.column_stack((np.cos(a),np.sin(a))),np.full(count,z)))


def erosion(length,h,seed,lod,patches):
    from shapely.affinity import translate
    if lod=="2":
        x=np.linspace(-length/2,length/2,15)
        z=.53*h+.39*np.sin(4*np.pi*x/length)+.24*np.cos(10*np.pi*x/length)
        return sh.Polygon([(-length/2,-9),*zip(x,z),(length/2,-9)])
    loss=translate(layers(length,h,seed),-length/2,0)
    # Связать оба края развёртки, сохранив местный подъём бута.
    def bend(pts):
        x,z=pts.T
        f=np.clip((length/2-abs(x))/.7,0,1)
        level=.57*h+.47*np.sin(4*np.pi*x/length)+.19*np.cos(10*np.pi*x/length)
        return np.column_stack((x,np.where(z<-.2,z,level+(z-h*.52)*(.02+.98*f))))
    loss=sh.make_valid(sh.transform(loss,bend))
    shape=np.array([(-.58,-.16),(-.39,-.18),(-.37,-.33),(.21,-.35),(.22,-.26),
                    (.63,-.23),(.59,.04),(.38,.09),(.38,.24),(.08,.27),(.02,.42),
                    (-.32,.37),(-.33,.16),(-.53,.1)])
    for x,z,w in patches:
        loss|=sh.Polygon(shape*w+[x,z]).buffer(.046,quad_segs=2)
    return loss.simplify(.032 if lod=="0" else .112)


class Tower(Panel):
    surface=0.

    def __init__(self,m,lod):
        self.m,self.lod,self.sign=m,lod,1
        self.u=np.array([1.,0.])

    def project(self,pts,depth):
        s,z=np.asarray(pts).T
        a=s/R
        return np.column_stack(((R-depth)*np.sin(a),R-(R-depth)*np.cos(a),z))

    def block(self,mat,x,z,X,Z,d,e,tag=""):
        if mat=="Limestone" and d<-.05:
            # Каменная плита с уклоном наружу и капельником под носом.
            def cheek(u):
                profile=[(.32,Z),(.089,Z),(-.127,Z-.045),(-.154,Z-.065),
                         (-.154,z+.016),(-.131,z),(-.091,z),(-.079,z+.019),
                         (-.066,z),(.32,z)]
                return [self.project([(u,h)],depth)[0] for depth,h in profile]
            self.m.loft(mat,cheek(x),cheek(X),self.lod,"drip")
        elif mat=="Limestone" and Z-z>.5:
            # Два или три камня по высоте. Ребро четверти срезано в проёме.
            count=3 if Z-z>.9 else 2
            heights=np.linspace(z,Z,count+1)
            lower=heights[:-1]
            for i,(l,h) in enumerate(zip(lower,heights[1:])):
                front=d-.008*(1+np.cos(i*3+x))
                def course(y):
                    profile=[(x,e),(x,front+.02),(x+.018,front),
                             (X-.018,front),(X,front+.02),(X,e)]
                    return [self.project([(u,y)],depth)[0] for u,depth in profile]
                self.m.loft(mat,course(l),course(h),self.lod,"jamb")
        else:
            super().block(mat,x,z,X,Z,d,e,tag)

    def drum(self):
        lod=self.lod
        n={"0":112,"1":64,"2":28}[lod]
        field=sh.box(-LENGTH/2,-7.5,LENGTH/2,EAVE-.065)
        for cut in CUTS:
            field-=self.window(*cut)
        # Два обнажения с разрывом по постелям, без рядов гнёзд.
        loss=erosion(LENGTH,2.16,1504,lod,[(-2.31,5.45,.75),(3.85,3.54,.48)])
        self.shell(field,loss,n)

    def shell(self,field,loss,n,radius=R,top=EAVE,tag="nw",older=None):
        length=2*np.pi*radius
        lod=self.lod
        xx=np.linspace(-length/2,length/2,n+1)
        zz={"0":np.r_[-7.5,-5.7,-5.16,-4.75,-3.8,-2.14,-1.,-.24,np.linspace(.06,top,31)],
            "1":np.r_[-7.5,-5.7,-4.75,-2.14,-.27,np.linspace(.1,top,14)],
            "2":np.array([-7.5,top])}[lod]
        cells=sh.box(xx[:-1],zz[:-1,None],xx[1:],zz[1:,None]).ravel()
        coats=[("Lime",field-loss,tag),("Rubble",field&loss,tag)]
        if older is not None and lod!="2":
            coats[0]=("Lime",(field-loss)-older,tag)
            coats.append(("Lime",(field-loss)&older,tag+"/old"))
        for mat,part,layer in coats:
            fragments=sh.intersection(cells[sh.intersects(cells,part)],part)
            q=sh.get_coordinates(sh.constrained_delaunay_triangles(fragments)).reshape(-1,4,2)[:,:3]
            a,b=(q[:,1:]-q[:,:1]).transpose(1,0,2)
            area=a[:,0]*b[:,1]-a[:,1]*b[:,0]
            q[area<0]=q[area<0,::-1]
            xy=q[abs(area)>1.e-7].reshape(-1,2)
            inset=.023 if mat=="Rubble" and lod!="2" else 0.
            points=self.project(xy,inset)
            if inset:
                # На границе бута изнанка извести опирается на кладку.
                # Шов выбирается из краёв треугольников, без второй стены.
                tri=xy.reshape(-1,3,2)
                edges=np.stack((tri,np.roll(tri,-1,axis=1)),axis=2).reshape(-1,2,2)
                keys=np.sort(edges[:,:,0]+1j*edges[:,:,1],axis=1).round(7)
                _,index,count=np.unique(keys,axis=0,return_index=True,return_counts=True)
                rim=edges[index[count==1]]
                rim=rim[(rim[:,:,1].min(axis=1)>-.3)&(abs(rim[:,:,0]).max(axis=1)<length/2-.001)]
                pair=rim.reshape(-1,2)
                faces=[[j,j+1,j+1+len(pair),j+len(pair)] for j in range(0,len(pair),2)]
                self.m.add("Lime",np.vstack((self.project(pair,0.),self.project(pair,inset))),
                           faces,lod,"skin/chip")
            # Слабая забутовка у воды доходит до скалы у подошвы.
            flare=.087*np.clip((-xy[:,1]-.38)/4.85,0,1)
            points[:,:2]+=(points[:,:2]-[0.,radius])*flare[:,None]/radius
            self.m.add(mat,points,np.arange(len(points)).reshape(-1,3).tolist(),lod,f"skin/drum/{layer}")


def spire(m,lod,radius=R,eave=EAVE,height=HEIGHT):
    centre=np.array([0.,radius])
    def ring(width,count,z):
        return circle(width,count,z,centre)
    # Залом над выносными кобылками. Ряды ложатся с постоянным шагом
    # по скату. В месте смены уклона короткий нижний ряд заходит под длинный.
    n={"0":96,"1":56,"2":28}[lod]
    def frustum(mat,r,h,t,k):
        m.loft(mat,ring(r,n,h),ring(t,n,k),lod)
    timber="Oak_Old" if lod!="2" else "Dark"
    frustum(timber,radius-.012,eave-.244,radius+.086,eave-.123)
    frustum(timber,radius+.342,eave-.124,radius+.363,eave+.061)
    if lod=="0":
        for i in range(42):
            a=i*2*np.pi/42
            v=np.array([np.cos(a),np.sin(a)])
            m.beam("Oak_Old",[*((radius-.09)*v+centre),eave-.32],
                   [*((radius+.298)*v+centre),eave-.131],.115,.127,lod,.014)
    brim=radius+.373
    skirt=.878
    foot=radius-.121
    count={"0":43,"1":10,"2":1}[lod]
    first={"0":4,"1":2,"2":1}[lod]
    rings=[*zip(np.linspace(brim,foot,first+1),np.linspace(0.,skirt,first+1)),
           *zip(np.linspace(foot,.069,count+1)[1:],np.linspace(skirt,height,count+1)[1:])]
    # В каждом ряду целое число дощечек, иначе на линии замыкания рвётся шов.
    arc=0.
    for i,((r,h),(t,k)) in enumerate(zip(rings,rings[1:])):
        rise=np.hypot(t-r,k-h)
        lip=.022 if lod=="0" and i else 0
        low=ring(r+lip,n,eave+h)
        upper=ring(t,n,eave+k)
        faces=[[j,j+1,n+2+j,n+1+j] for j in range(n)]
        m.add("Shingle",np.vstack([low,low[0],upper,upper[0]]),faces,lod,f"skin/shingle/{arc}/{arc+rise}/{r}")
        if lip:
            m.add("Shingle",np.vstack((ring(r,n,eave+h),ring(r,n,eave+h)[0],low,low[0])),faces,lod,"skin/lip")
        arc+=rise
    frustum(timber,.109,eave+height-.151,.045,eave+height+.09)
    if lod!="2":
        frustum("Iron",.049,eave+height+.061,.024,eave+height+.51)


def build(m):
    m.frame("schloss_nw","SchlossNW","tower",[],PLACE-[R,0],[1,0],m.LEVEL,
            # Срез у воды задаёт начало осей. Порог находится с тыла, на уровне крыла.
            house_tone=.57,oak_finish="silver_grey",sill=(PLACE+[R,0]).tolist())
    # При повторной сборке сохранить решение о приёмке из списка производителя.
    known=json.loads(Path(__file__).with_name("city.json").read_text())["items"]
    m.ROWS[-1]["status"]=next((r["status"] for r in known if r["id"]=="schloss_nw"),"trial")
    for lod in "012":
        Tower(m,lod).drum()
        spire(m,lod)
    m.prism("Rubble",circle(R,48,0)[:,:2],-7.5,EAVE,"3")


if __name__=="__main__":
    # Добавление одной башенки к уже принятой сцене без пересборки двора.
    import layout as m
    from castle_age import passport
    folder=Path(sys.argv[1])
    build(m)
    passport(m.ROWS[0])
    data=json.loads(Path(__file__).with_name("city.json").read_text())
    items={r["id"]:r for r in data["items"]}
    items["schloss_nw"]=m.ROWS[0]
    data["items"]=list(items.values())
    (folder/"city.json").write_text(json.dumps(data,indent=2)+"\n")
    (folder/"geometry.json").write_text(json.dumps(m.GEOM,separators=(",",":")))

