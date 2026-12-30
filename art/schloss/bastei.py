"""Южная бастея. Вариант А листа 60. Отметки от местной земли, ход от порога ворот."""
import json
from pathlib import Path
import sys
import numpy as np
import shapely as sh
from northwest import Tower, erosion

HERE=Path(__file__).resolve().parent
city=json.loads((HERE.parent/"stadtbefestigung/placement.json").read_text())
GATE=next(r for r in city if r["id"]=="curtain_burghof")
START=np.array([200.,18.5])
JOIN,END=np.array(GATE["path"])
RUN=np.linalg.norm(JOIN-START)
U=(JOIN-START)/RUN
N=np.array([U[1],-U[0]])
S=(np.array([213.,34.])-START)@U
PLACE=START+S*U
# Совпадает с COL_Kapuziner у подошвы со стороны улицы.
BASE=2.093582
WALK=GATE["origin"][2]+4.72
F=WALK-BASE
R=5.
TOP=13.05-BASE
OAK="Oak_Old"
TAU=2*np.pi
DOORS=[(s*R*(np.pi/2+.352),R*.486) for s in (-1,1)]
SLITS=[(i*TAU/7+.12)*R for i in range(-3,4)]


def polar(a,r,z):
    return [r*np.sin(a),R-r*np.cos(a),z]


def ring(n,r,z):
    return np.array([polar(i*TAU/n,r,z) for i in range(n)])


def sector(m,mat,a,b,r,t,z,h,lod,tag="",bevel=0):
    # Один тесаный камень по радиусам. Кромки подрезаны только со стороны дождя.
    def course(k):
        return [polar(u,v,k) for u,v in
            ([(a,r),(a,t-bevel),(a+bevel/t,t),(b-bevel/t,t),(b,t-bevel),(b,r)]
             if bevel else [(a,r),(a,t),(b,t),(b,r)])]
    m.loft(mat,course(z),course(h),lod,tag)


class Drum(Tower):
    def project(self,pts,depth):
        s,z=np.asarray(pts).T
        return np.column_stack(((R-depth)*np.sin(s/R),R-(R-depth)*np.cos(s/R),z))

    def drum(self):
        lod,m=self.lod,self.m
        n={"0":112,"1":56,"2":20}[lod]
        field=sh.box(-np.pi*R,-3,np.pi*R,TOP+.02)
        voids=[]
        # Входы расходятся к наружной щеке. Проход обходит старое прясло со двора.
        for x,w in DOORS:
            voids.append((x-w/2,F-.065,x+w/2,F+2.55,True))
        for i,x in enumerate(SLITS):
            z=8.67+.12*np.sin(i*3.86)
            w=.172+.020*np.cos(i*1.35)
            voids.append((x-w,z,x+w,z+.89+.085*np.sin(i*3),False))
        for a,z,b,h,door in voids:
            if lod=="2" and not door:
                continue
            field-=sh.box(a,z,b,h)
            if lod=="2":
                continue
            width=.205 if door else .10
            # Наличник и откос из одних камней. Верх лежит на косяках.
            for lo,hi in ((a,a+width),(b-width,b)):
                heights=np.linspace(z,h-width,8 if door else 4) if lod=="0" else [z,h-width]
                for j,(k,l) in enumerate(zip(heights,heights[1:])):
                    sector(m,"Limestone",lo/R,hi/R,3.947,R+.031+.013*np.cos(j*2.7+a),
                           k,l,lod,"jamb",.014 if lod=="0" else 0)
            if not door:
                sector(m,"Limestone",a/R,b/R,3.943,R+.039,h-width,h,lod,"lintel")
                sector(m,"Limestone",(a+width)/R,(b-width)/R,3.948,R+.059,z,z+.08,lod,"drip")
            else:
                # Через весь проём идут три дубовые перемычки. Наружная
                # прямая балка чуть выходит из криволинейной грани.
                for radius in (3.892,4.292,4.692):
                    sector(m,OAK,a/R,b/R,radius,radius+.425,h-width,h,lod,"lintel",.012)
                if lod=="0":
                    for edge in (a+.105,b-.105):
                        for k in (.4,1.96):
                            angle=edge/R
                            # Заделанный в камень костыль и загнутый вверх штырь.
                            m.beam("Iron",polar(angle,4.04,F+k),polar(angle,3.824,F+k),.052,.049,lod,.007)
                            m.beam("Iron",polar(angle,3.851,F+k-.023),polar(angle,3.851,F+k+.126),
                                   .047,.047,lod,.012)
        loss=erosion(TAU*R,2.38,1542,lod,[(-3.52,4.34,1.26),(3.43,2.93,1.13),(-12.72,4.42,.84)])
        self.shell(field,loss,n,R,TOP+.02,"bastei")
        if lod=="2":
            return
        # Внутреннюю кладку видим при проходе и сквозь щели.
        x=np.linspace(-np.pi*R,np.pi*R,n+1)
        cells=sh.box(x[:-1],F-.09,x[1:],TOP+.02)
        tri=sh.get_coordinates(sh.constrained_delaunay_triangles(sh.intersection(cells,field)))
        tri=tri.reshape(-1,4,2)[:,:3]
        a,b=(tri[:,1:]-tri[:,:1]).transpose(1,0,2)
        det=a[:,0]*b[:,1]-a[:,1]*b[:,0]
        tri[det>0]=tri[det>0,::-1]
        xy=tri[abs(det)>1.e-7].reshape(-1,2)
        m.add("Rubble",self.project(xy,1.04),np.arange(len(xy)).reshape(-1,3).tolist(),lod,"skin/inside")
        m.loft(OAK,ring(n,4.23,F-.28),ring(n,4.23,F-.056),lod)
        m.loft(OAK,ring(n,4.17,TOP-.24),ring(n,4.17,TOP+.05),lod)
        # Старая забутовка пересекает башню. Продольная лежанка укрывает
        # черепичную шапку HofRain и несёт две стойки потолочного прогона.
        m.box("Rubble",-4.28,R-.723,F-.091,4.28,R+.723,F+.284,lod)
        m.box(OAK,-4.01,R-.75,F+.245,4.01,R+.751,F+.327,lod)
        for j in range(6):
            y=R-.79+.263*j
            m.box(OAK,-4.013,y,F+.325,4.013,y+.258,F+.404,lod)
        m.box(OAK,-4.21,R-.68,TOP-.83,4.21,R-.279,TOP-.232,lod)
        for side in (-1,1):
            x=side*2.293
            m.box("Limestone",x-.223,R-.651,F+.401,x+.223,R-.24,F+.629,lod)
            m.box(OAK,x-.148,R-.59,F+.613,x+.148,R-.306,TOP-.821,lod)
            for d in (-1,1):
                m.beam(OAK,[x,R-.469,TOP-1.955],[x+d*.98,R-.469,TOP-.803],.154,.18,lod)
        if lod=="0":
            # Поперечные плахи не выступают на смежный настил в проёмах.
            for i in range(-16,16):
                x=i*.25+.003
                t=x+.244
                y=lambda k: np.sqrt(4.05**2-k*k)
                m.prism("Board",[(x,R-y(x)),(t,R-y(t)),(t,R+y(t)),(x,R+y(x))],F-.07,F,lod)
            for x in np.linspace(-3.54,3.54,11):
                y=np.sqrt(4.14**2-x*x)
                m.box(OAK,x-.102,R-y,TOP-.51,x+.102,R+y,TOP-.229,lod)
        else:
            m.loft(OAK,ring(n,4.1,F-.058),ring(n,4.1,F),lod)


def crown(m,lod):
    n={"0":96,"1":48,"2":20}[lod]
    def belt(mat,r,h,t,k):
        m.loft(mat,ring(n,r,h-BASE),ring(n,t,k-BASE),lod)
    # Вынос 46 см. Между расходящимися консолями видна скошенная постель.
    belt("Limestone",5.025,13.,5.46,13.787)
    if lod=="0":
        for i in range(32):
            a=i*TAU/32
            def side(u):
                return [polar(u,r,z-BASE) for r,z in
                        [(4.91,12.702),(5.16,12.702),(5.16,12.93),(5.35,13.03),
                         (5.35,13.22),(5.52,13.31),(5.52,13.79),(4.91,13.79)]]
            m.loft("Limestone",side(a-.037),side(a+.037),lod,"support")
    if lod=="0":
        for i in range(48):
            r=5.525+.014*np.sin(3.47*i)
            sector(m,"Limestone",i*TAU/48,(i+1)*TAU/48,4.67,r,13.76-BASE,14.-BASE,lod,"cap",.014)
        belt(OAK,4.71,13.776,4.71,13.999)
    else:
        belt("Limestone",5.525,13.78,5.525,14.)
    if lod=="2":
        belt("Lime",5.46,13.99,5.46,15.29)
    else:
        # Пояс каменного бруствера и выступающие плиты с радиальными постелями.
        for i in range(n):
            a,b=i*TAU/n,(i+1)*TAU/n
            sector(m,"Lime",a,b,4.83,5.46,13.992-BASE,15.16-BASE,lod,"parapet")
            sector(m,"Limestone",a,b,4.76,5.535+.012*np.sin(i*3.1),15.16-BASE,
                   15.32-BASE+.009*np.cos(i*3.3),lod,"cap",.011 if lod=="0" else 0)
    # Пролёт у стыка с западной стеной заложен. Соседние откосы оставлены.
    for i in range(16):
        a=i*TAU/16
        s=.068+.008*np.sin(4.45*i)
        sector(m,"Lime",a-s,a+s,4.85,5.40,15.28-BASE,16.69-BASE,lod,"pier")
        if lod!="2":
            for edge in (-1,1):
                u=a+edge*(s+.011)
                sector(m,"Limestone",u-.012,u+.012,4.805,5.433,15.31-BASE,16.68-BASE,lod,"jamb")
            sector(m,OAK,a-s-.022,a+s+.022,4.79,5.465,16.51-BASE,16.71-BASE,lod)
            # Усталый брус за кладкой держит мауэрлат и подкос.
            sector(m,OAK,a-.024,a+.024,4.635,4.87,14.-BASE,16.71-BASE,lod)
            if lod=="0":
                m.beam(OAK,polar(a,4.73,15.8-BASE),polar(a+.136,4.81,16.62-BASE),.122,.145,lod)
        if i==14:
            stop=a+TAU/16-.068-.008*np.sin(4.45*(i+1))
            sector(m,"Rubble",a+s,stop,4.91,5.226,15.29-BASE,16.69-BASE,lod,"fill")
    belt(OAK,5.52,16.64,5.52,16.82)
    belt(OAK,5.918,16.81,5.918,16.866)
    if lod=="0":
        for i in range(48):
            a=i*TAU/48
            m.beam(OAK,polar(a,5.33,16.66-BASE),polar(a,5.875,16.784-BASE),.138,.144,lod,.012)
    count={"0":24,"1":5,"2":1}[lod]
    for i in range(count):
        r,t=5.95-5.878*i/count,5.95-5.878*(i+1)/count
        h,k=16.851+2.8*i/count,16.851+2.8*(i+1)/count
        lip=.038 if lod=="0" and i else 0.
        bottom=ring(n,r+lip,h-BASE-.017*(lip>0))
        top=ring(n,t,k-BASE)
        faces=[[j,j+1,j+n+2,j+n+1] for j in range(n)]
        m.add("Shingle",np.vstack([bottom,bottom[0],top,top[0]]),faces,lod,
              f"skin/cone/{i/count}/{(i+1)/count}/{r}")
        if lip:
            under=ring(n,r,h-BASE)
            m.add("Shingle",np.vstack([under,bottom]),[[j,(j+1)%n,n+(j+1)%n,j+n] for j in range(n)],lod,"skin/lip")
    belt(OAK,.12,19.584,.049,20.04)


def collision(m):
    # Две дуги по бокам проезда. Каждая секция замкнута, даже у косяка.
    m.loft("Rubble",ring(30,R,-2.8),ring(30,R,F),"3")
    m.box("Rubble",-4.01,R-.768,F,4.01,R+.768,F+.404,"3")
    for x in (-2.293,2.293):
        m.box("Rubble",x-.16,R-.602,F+.392,x+.16,R-.287,F+2.35,"3")
    m.loft("Rubble",ring(20,R,F+2.35),ring(20,R,16.65-BASE),"3")
    for a,b in [(-np.pi/2-.138,np.pi/2+.138),(np.pi/2+.554,np.pi*1.5-.554)]:
        n=round((b-a)*4.)
        for lo,hi in zip(np.linspace(a,b,n+1),np.linspace(a,b,n+1)[1:]):
            sector(m,"Rubble",lo,hi,3.96,R,F,F+2.35,"3")


def build(m):
    m.frame("schloss_bastei","SchlossBastei","tower",[],PLACE-R*N,N,BASE,
            house_tone=.62,oak_finish="silver_grey",landmark=True)
    for lod in "012":
        Drum(m,lod).drum()
        crown(m,lod)
    collision(m)


if __name__=="__main__":
    import layout as m
    import northwest, wehrsteg
    from castle_age import passport
    out=Path(sys.argv[1])
    if "court" in sys.argv[2:]:
        m.moat()
    else:
        northwest.build(m)
        build(m)
    wehrsteg.build(m)
    data=json.loads((HERE/"city.json").read_text())
    known={row["id"]:row for row in data["items"]}
    for row in m.ROWS:
        row["status"]=known.get(row["id"],{}).get("status","trial")
        passport(row)
        known[row["id"]]=row
    data["items"]=list(known.values())
    (out/"city.json").write_text(json.dumps(data,indent=2)+"\n")
    (out/"geometry.json").write_text(json.dumps(m.GEOM,separators=(",",":")))
