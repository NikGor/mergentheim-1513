"""Наружный камень по Außen 01, 08, 11, 13 и 18. Координаты U,V,H."""
from math import cos, sin, pi, hypot
from mesh import CUT, STONE, TILE, IRON
from parts import Wall, arc
from east import CHOIR_EDGES
from layout import LEVELS
from random import Random

# Отметка нижнего шва на уменьшенном Außen 01 (высота 1050), длины
# видимых плеч до оси трубы. У скрытых постелей длины восстановлены.
ANNA_ROWS = [(650,25,30),(614,50,21),(578,32,31),(551,24,29),(525,21,35),
             (501,14,24),(481,20,25),(458,42,18),(440,29,25),(416,40,22),
             (404,26,29),(386,30,22),(374,23,26),(357,36,19),(343,26,27),
             (322,34,21),(308,23,27),(292,31,20),(275,25,20),(258,34,16),
             (244,20,22),(225,18,19),(205,18,18)]


def quoins(b,x,y,s,t,base,cap):
    # Две наружные грани в слое извести (запас глубины 2 мм).
    def level(p):
        return (650-p)/(1-.00085*(650-p))
    j=0
    z=base
    while z<cap-.02:
        p,a,c=ANNA_ROWS[j%22]
        q=ANNA_ROWS[j%22+1][0]
        if (x,y)==(22.65,-14):
            end=base+(cap-base)*level(q)/level(205)
        else:
            end=min(cap,z+min(.46,max(.22,(level(q)-level(p))*.009)))
        for dx,dy,length in ((s,0,a),(0,t,c)):
            u,v=x-.002*s,y-.002*t
            size=length*.011/(1-.00085*(650-p))
            pts=[(u+dx*k,v+dy*k,h) for k,h in
                 [(0,z),(size,z),(size,end-.009),(0,end-.009)]]
            b.add(pts,[(0,1,2,3) if dx*t-dy*s>0 else (3,2,1,0)],CUT)
        z=end
        j+=1


def tower_corner(b,x,y,s,t,lod):
    """Два плеча одного камня. Задние кромки утоплены в известь."""
    rng=Random(round(100*x+50*y))
    for floor,cap in LEVELS:
        floor=max(.84,floor)
        n=round((cap-floor)/.355)
        z=floor
        for j in range(n):
            hi=floor+(cap-floor)*(j+1)/n+(rng.uniform(-.041,.041) if j+1<n else 0)
            a,c=rng.uniform(.39,.66),rng.uniform(.38,.62)
            d=rng.uniform(.008,.020)
            e=rng.uniform(.008,.020)
            k=rng.uniform(.012,.029)
            # Угол перехвачен узкой гранью. Косая постель даёт блик.
            faces=[]
            pts=[]
            for h,inset in [(z+.003,True),(z+.016,False),(hi-.017,False),(hi-.004,True)]:
                profile=[(a,-e),(k-d,-e),(-d,k-e),(-d,c)]
                if inset:profile=[(a,.004),(0,.004),(.004,0),(.004,c)]
                pts.extend((x+s*u,y+t*v,h+u*.008-v*.006) for u,v in profile)
            if lod:
                for i in (4,8):
                    pts[i+1]=(x-s*d,y-t*e,pts[i+1][2])
                faces=[(4,8,9,5),(5,9,11,7)]
                b.add(pts,[f if s*t>0 else f[::-1] for f in faces],CUT)
                z=hi
                continue
            for i in (0,4,8):
                for j0 in range(i,i+3):
                    face=(j0,j0+4,j0+5,j0+1)
                    faces.append(face if s*t>0 else face[::-1])
            if not lod:
                for j0 in (0,3):
                    a0=len(pts)
                    for idx in (4+j0,8+j0):
                        u,v,h=pts[idx]
                        pts.append((u if not j0 else x+.01*s,y+.01*t if not j0 else v,h))
                    edge=(4+j0,8+j0,a0+1,a0)
                    faces.append(edge if (s*t>0)==bool(j0) else edge[::-1])
            b.add(pts,faces,CUT)
            z=hi


def north(b,lod):
    # Нижняя ризница C, без поздней верхней капеллы. Гранёный всход у стыка.
    ring=[(32.96+1.24*cos(i*pi/4),8.36+1.24*sin(i*pi/4)) for i in range(8)]
    def prism(plan,lo,hi,key):
        b.solid(*[[(x,y,h) for x,y in plan] for h in (lo,hi)],key)
    plan=[(33.6,5.31),(41.42,5.31),(41.42,8.52),(39.99,9.95),(33.6,9.95)]
    prism(plan,-1.65,4.35,'Lime')
    prism(ring,-1.65,6.35,STONE)
    if lod==-1:return
    roof=[(33.54,5.31),(41.61,5.31),(41.61,8.61),(40.06,10.17),(33.54,10.17)]
    b.solid(*[[(x,y,4.31+(10.17-y)*.49+t) for x,y in roof] for t in (0,.12)],TILE)
    b.solid([(x,y,4.34) for x,y in plan],[(x,y,4.31+(10.17-y)*.49) for x,y in plan],'Lime')
    b.solid([(x,y,6.34) for x,y in ring],
            [(32.96+(x-32.96)*.05,8.36+(y-8.36)*.05,8.6) for x,y in ring],TILE)
    if lod==2:return
    prism([(32.96+1.01*(x-32.96),8.36+1.01*(y-8.36)) for x,y in ring],4.05,6.32,CUT)
    for a,c in zip(ring,ring[1:]+ring[:1]):
        w=Wall(a,c,0)
        for z,h,d,key in [(3.94,4.12,-.09,CUT),(4.36,6.03,-.022,'Glass'),(6.16,6.35,-.1,CUT)]:
            k=.2 if key=='Glass' else -.03
            b.solid(*[[w.p(u,v,depth) for u,v in [(k,z),(w.n-k,z),(w.n-k,h),(k,h)]]
                      for depth in (d,.03)],key)
    for a,c in zip(plan[1:],plan[2:]):
        w=Wall(a,c,0)
        b.solid(*[[w.p(u,z,d) for u,d in [(0,-.08),(w.n,-.08),(w.n,.01),(0,.01)]]
                  for z in (-.6,.68)],STONE)
        if w.n<4:
            for d,extent,key in [(-.08,.54,CUT),(-.1,.42,'Glass')]:
                b.solid(*[[w.p(w.n/2+u,z,v) for u,z in [(-extent,1.9),(extent,1.9),(extent,3.32),(-extent,3.32)]]
                          for v in (d,d+.035)],key)
    for x in (34.95,36.98,39.01):
        b.box((x-.51,x+.51),(9.94,10.03),(1.85,3.38),CUT)
        b.box((x-.4,x+.4),(10.03,10.04),(1.96,3.27),'Glass')
        if not lod:
            for i in range(-2,3):b.box((x+i*.14-.016,x+i*.14+.016),(10.04,10.09),(1.95,3.28),IRON)
    for x in (25.1,30.6):
        b.box((x-.456,x+.456),(10.29,11.106),(0,7.86),CUT)
    for i in range(16):
        def pt(k,r):
            a=pi*(k+.004)/16
            return 27.85+r*cos(a),5.24+r*sin(a)
        b.profile([pt(i,2.31),pt(i,2.67),pt(i+.99,2.67),pt(i+.99,2.31)],(10.3,11.09),CUT)


def trim(b,lod):
    north(b,lod)
    if lod in (-1,2):return
    for l,r,v,h in [(0,22.69,-10.3,8.97),(0,31.8,10.3,8.97),(22.65,31.1,-14,6.86),
                    (0,31.1,-5.2,15.92),(0,31.8,5.2,15.92)]:
        side=1 if v>0 else -1
        b.solid(*[[(x,v+side*d,h+z) for d,z in [(-.03,-.38),(.12,-.38),(.16,-.29),
                 (.27,-.23),(.3,-.13),(.44,-.13),(.44,0),(-.03,0)]] for x in (l,r)],CUT)
    for i,(l,r) in enumerate(CHOIR_EDGES[:-1]):
        edge=Wall(l,r,.84)
        nxt=Wall(*CHOIR_EDGES[i+1],.84)
        x,y,_=edge.p(edge.n,0,-.42)
        w=Wall((x,y),(x+edge.dy+nxt.dy,y-edge.dx-nxt.dx),0)
        if not lod:
            for bottom,top,depth,width in [(.83,3.16,1.32,.5),(3.55,7.89,.98,.44),(8.29,10.85,.69,.385)]:
                count=round((top-bottom)/.30)
                for k in range(count):
                    low=bottom+(top-bottom)*k/count
                    high=bottom+(top-bottom)*(k+1)/count-.008
                    b.solid(*[[w.p(u,h,v) for u,v in [(depth-.014,-width),(depth+.005,-width),
                             (depth+.005,width),(depth-.014,width)]] for h in (low,high)],CUT)
        for h,d,width in [(.84,1.39,.56),(3.55,1.4,.56),(8.27,1.04,.49)]:
            b.solid(*[[w.p(u,h+z,v) for u,v in [(-.02,-a),(k,-a),(k,a),(-.02,a)]]
                      for z,k,a in [(-.22,d,width),(0,d-.13,width-.08)]],CUT)
        b.solid(*[[w.p(u,h,v) for v,h in [(-.4,10.8),(.4,10.8),(.4,11.52),(0,12.08),(-.4,11.52)]]
                  for u in (-.03,.69)],CUT)
        for s in (-1,1):
            b.beam(w.p(.35,12.12,0),w.p(.35,11.48,s*.49),.91,.11,CUT,side=(w.dx,w.dy,0))
    for _,h in LEVELS:
        b.box((30.94,38.16),(-11.11,-3.89),(h+.015,h+.14),CUT)
    for s in (-1,1):
        for x in (6.5,15.95):
            a=1.77 if x<10 else 1.65
            b.beam((x,-10.78,6.67),(x+s*a,-10.78,3.56),.32,.19,CUT)
            b.profile([(x,6.63),(x+s*a,3.54),(x+s*1.35,3.54),(x,5.47)],(-10.74,-10.29),CUT)
    for x,y,s,t,h in [(0,-10.3,1,1,8.62),(0,10.3,1,-1,8.62),(22.65,-14,1,1,6.48),
                       (31.1,-14,-1,1,6.48),(33.6,9.95,1,-1,4.31)]:
        quoins(b,x,y,s,t,.74,h)
    for x,s in [(31.1,1),(38,-1)]:
        for y,t in [(-10.95,1),(-4.05,-1)]:
            tower_corner(b,x,y,s,t,lod)
    if lod:return
    for side in (-1,1):
        for j in range(27):
            b.box((-1.224,-1.217),(side*4.65-.5,side*4.65+.5),(.05+j*.43,.47+j*.43),CUT)
    # Слева при взгляде с запада север. Шаг вдоль наклонной полосы.
    def mark(f):return (-1.254,-4.65+.153*(1-f),1.04+.56*f)
    for a,c in [(mark(0),mark(1)),(mark(1),(-1.254,-4.803,1.04)),((-1.254,-4.803,1.04),mark(0))]:
        b.beam(a,c,.038,.045,IRON)
    for f in (.1,.1+.45/hypot(.153,.56)):
        _,y,z=mark(f)
        b.beam((-1.283,y-.024,z-.00656),(-1.283,y+.024,z+.00656),.011,.012,CUT)


def glass(b,w,a,h,z,rise,kind):
    # Косой свинец, отсечённый по прямоугольной части света.
    for s in (-1,1):
        for i in range(1,int((z-h+3*a)/.36)+1):
            low=h+i*.36
            l,r=max(-a,(h-low)/1.5+a),min(a,(z-low)/1.5+a)
            if r-l<.015:continue
            def p(u,d):return w.p(s*u,low+1.5*(u-a)+d,.401)
            b.add([p(l,0),p(r,0),p(r,.022),p(l,.022)],[(0,1,2,3) if s==1 else (3,2,1,0)],IRON)


def chapel_window(b,lod):
    # Западный возврат капеллы, вид с юго-запада.
    w=Wall((22.65,-12.1),(22.65,-13.1),0)
    def block(outline,key):
        b.solid(*[[w.p(x,z,k) for x,z in outline] for k in (0,.72)],key)
    block([(-1.8,0),(1.18,0),(1.18,1.95),(-1.8,1.95)],'Lime')
    block([(-1.8,1.95),(-.79,1.95),(-.79,7.056),(-.79,8.02),(-1.34,8.5176),(-1.8,9.)],'Lime')
    block([(.79,1.95),(1.18,1.95),(1.18,7.056),(.79,7.056)],'Lime')
    block([(-.79,7.056),(1.18,7.056),(-.79,8.02)],'Lime')
    for side in (-1,1):
        block([(side*.65,1.95),(side*.79,1.95),(side*.79,4.97),(side*.65,4.97)],CUT)
    def curve(i,r):return r*cos(i*pi/16),4.97+r*sin(i*pi/16)
    for i in range(16):
        p,q=curve(i,.79),curve(i+1,.79)
        block([p,q,(q[0],7.056),(p[0],7.056)],'Lime')
        block([p,q,curve(i+1,.65),curve(i,.65)],CUT)
    surround(b,w,.65,1.96,4.97,.65,'return',lod,False)
    tracery(b,w,.65,1.96,4.97,.65,2,lod)
    b.tone=1.20
    ring=[(-.65,1.95),(.65,1.95)]+[curve(i,.65) for i in range(17)]
    b.add([w.p(x,z,.43) for x,z in ring],[tuple(range(len(ring)))],'Glass')
    b.tone=None
    if not lod:
        glass(b,w,.62,1.96,4.97,.62,'anna')
        for z in (2.78,3.55,4.32,5.09):
            b.beam(w.p(-.66,z,.28),w.p(.66,z,.28),.046,.042,IRON)


def strip(b,rows,side):
    """Профиль от наружной кромки к свету. Тыльная сторона сидит в кладке."""
    n=len(rows[0])
    faces=[]
    for i in range(len(rows)-1):
        for j in range(n-1):
            k=i*n+j
            face=(k,k+n,k+n+1,k+1)
            faces.append(face if side>0 else face[::-1])
    b.add([p for row in rows for p in row],faces,CUT,age=.10)


def surround(b,w,a,h,z,rise,kind,lod,south):
    door=kind=='door'
    band={'door':.39 if a>.8 else .23,'east':.20,'anna':.17,'west':.37,
          'high':.125,'return':.14}.get(kind,.22)
    if door:
        depth=-.36 if south else -.16
        profile=[(band,.006),(band,depth+.07),(band-.065,depth),
                 (.14,depth),(.09,depth+.07),(.045,depth+.04),(-.012,depth+.09),(-.012,.35)]
        if lod:profile=[(band,.006),(band-.04,depth),(.055,depth),(-.012,.35)]
    else:
        inset=min(.105,a*.22)
        profile=[(band,.006),(band-.012,-.064),(.025,-.064),
                 (-.012,-.026),(-inset,.19),(-inset,.52 if kind!='bell' else .84)]
        if lod:profile=[(band,-.008),(.023,-.067),(-inset,.55 if kind!='bell' else 1.1)]
    b.tone=1.23
    for side in (-1,1):
        curves=[]
        for inc,d in profile:
            pts=[(side*(a+inc),h)]+arc(0,a,rise,z,side,inc)
            curves.append([w.p(u,v,d) for u,v in pts])
        strip(b,list(zip(*curves)),side)
    if not door:
        b.solid(*[[w.p(u,v,d) for d,v in [(-.17,h-.14),(-.17,h-.045),(.18,h+.02),(.54,h+.02),(.54,h-.14)]]
                  for u in (-a-band,a+band)],CUT)
    b.tone=None


def tracery(b,w,a,h,z,rise,count,lod):
    """Стойка, встречные малые дуги и глазок в пазухе. Одна ось на обоих уровнях."""
    b.tone=1.23
    pitch=2*a/count
    half=min(.098,pitch*.096)
    spring=z-.025
    apex=min(.77*pitch,rise*.46)
    for i in range(1,count):
        m=-a+i*pitch
        profile=[(-half,.402),(-half,.183),(-half*.59,.126),(half*.59,.126),(half,.183),(half,.402)]
        if lod:profile=[(-half,.40),(-half,.13),(half,.13),(half,.40)]
        b.solid(*[[w.p(m+u,v,d) for u,d in profile] for v in (h,spring+.02)],CUT)
    for i in range(count):
        m=-a+(i+.5)*pitch
        for sign in (-1,1):
            curves=[]
            for inc,d in [(half,.39),(half,.137),(-half*.42,.137),(-half*.42,.39)]:
                pts=arc(m,pitch/2-half*.38,apex,spring,sign,inc)
                curves.append([w.p(u,v,d) for u,v in pts[::5 if lod else 2]])
            strip(b,list(zip(*curves)),sign)
    if count==2:
        # Кольцо касается обеих дуг и опирается на внешнее обрамление.
        cy=z+.655*rise
        c=(rise*rise-a*a)/(2*a)
        radius=c+a-hypot(c,cy-z)
        n=8 if lod else 16
        rows=[]
        for i in range(n+1):
            angle=2*pi*i/n
            rows.append([w.p(r*cos(angle),cy+r*sin(angle),d) for r,d in
                         [(radius,.38),(radius,.143),(radius*.67,.143),(radius*.67,.38)]])
        strip(b,rows,1)
        for side in (-1,1):
            # Короткая постель соединяет нижнюю четверть кольца с вершиной малой дуги.
            x=side*pitch/2
            y=side*radius*.62
            outline=[(x-half*.72,spring+apex-.025),(x+half*.72,spring+apex-.025),
                     (y+half*.72,cy-radius*.67),(y-half*.72,cy-radius*.67)]
            b.solid(*[[w.p(u,v,d) for u,v in outline] for d in (.16,.35)],CUT)
    b.tone=None
