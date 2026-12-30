"""Двор Oberes Tor. Чертёж в осях ворот, сборка в осях мостового настила."""
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector as V, geometry

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE/'construction'),str(HERE.parent/'bruecken')]
from mesh import Batch, X, Y, Z, STONE, CUT, OAK, TILE, BLACK, IRON, BOARD, frame
from arches import head, locus
from gate_plan import site, axis, SHIFT, RADIUS
from layout import BRIDGES
from members import Assembly
from timber import assemble, plank_edges
from weathering import grid, clip
from stonework import ashlar
from gates import site as gate_site

SPEC = BRIDGES['O']
_, ENDS = site('O')
A,B = map(V,ENDS)
ANGLE = math.atan2(A.x-B.x,B.y-A.y)
TO_GATE = frame(A,ANGLE)
TO_BRIDGE = TO_GATE.inverted()
H = B.z
COAT = 'Lime_Rubble'
WIDTH = 2.2


def grade(y):
    return A.z + (H-A.z)*clip((y-A.y)/(B.y-A.y))


def span(a,b):
    return min(a,b), max(a,b)


def supports(b):
    # Штатные лежни, спаренные козлы и прогоны вместе с передней подсыпкой.
    # Центральная полоса ±0,60 м под досками остаётся открытой до лотка.
    pieces = assemble(Assembly(),'O',min(b.lod,1))
    b.mat = TO_GATE
    for p in pieces:
        if p.name.startswith('RampS'):
            mat = 'Earth'
        elif b.lod>=2 or p.group not in ('Bent0','Bent1','Bent2','Bent3','Stringers','Braces'):
            continue
        else:
            mat = STONE if p.role=='base' else OAK
        if mat!='Earth' and p.group!='Stringers':
            x = p.verts[:,0]
            assert x.min()>=.5999 or x.max()<=-.5999,p.name
        n = len(p.verts)//2
        b.solid(p.verts[:n],p.verts[n:],mat,Y if p.group=='Stringers' else Z if p.role=='pile' else X)
    if b.lod<2:
        for i,t in enumerate(SPEC.bents):
            h = t*SPEC.rise/SPEC.length
            for sign in (-1,1):
                # Стыкуем насадки над новой парой стоек. Западная полоса для воза,
                # боковые полосы под дворовую землю на тех же поперечных осях.
                b.box(span(sign*2.30,sign*9.44),(t-.2,t+.2),(h-.8,h-.49),OAK,X)
                for x in (3.4,5.9,8.75):
                    b.box(span(sign*(x-.16),sign*(x+.16)),(t-.16,t+.16),(-4.42,h-.8),OAK,Z)
                if not b.lod:
                    b.beam((sign*3.4,t,h-2.52),(sign*4.74,t,h-.88),.17,.18)
        for x in (-7.7,-5.7,-4.1,-2.62,2.52,3.18,3.84,4.51,5.23,5.83,6.65,7.85):
            b.beam((x,0,-.295),(x,SPEC.length,.495),.26,.39)
    b.mat = Matrix.Identity(4)


def roadway(b,ground):
    # Сечение колеи выпилено в самих плахах, потёртые гребни светлее.
    b.mat = TO_GATE
    def track(t):
        p = TO_GATE @ V((0,t,0))
        return float(axis(p.y))-p.x
    def top(t):
        return t*SPEC.rise/SPEC.length
    sections = [0,3.5,8,12.5,SPEC.length]
    steps = plank_edges('O') if b.lod==0 else sections
    for j,(u,v) in enumerate(zip(steps,steps[1:]) if b.lod!=3 else ()):
        if not b.lod:
            u += .004 if j else 0
            v -= .004 if j+1<SPEC.count else 0
        # Шов 8 мм. Глубина двух дорожек до 16 мм.
        drift=.037*math.sin(1.36*u)
        groove=[(x+drift+dx,dz) for x in (-.84,.84)
                for dx,dz in ((-.136,0),(-.082,-.011),(-.027,-.016),(.06,-.015),(.124,0))]
        profile=[(-WIDTH,-.10),(WIDTH,-.10),(WIDTH,0)]
        if not b.lod: profile+=groove[::-1]
        profile+=[(-WIDTH,0)]
        def strip(t):
            d = track(t)
            z = top(t)
            return [(d+x,t,z+h) for x,h in profile]
        first = len(b.faces)
        b.tone = b.rng.uniform(.69,1.01)
        b.solid(strip(u),strip(v),OAK,X,.18 if j in SPEC.repairs else .74)
        if not b.lod:
            for i in range(first,len(b.faces)):
                pts=[b.pts[k] for k in b.faces[i]]
                if geometry.normal(pts).z<.8:continue
                mid=sum(pts,V())/len(pts)
                if abs(abs(mid.x-float(axis(mid.y))-drift)-.84)<.14:
                    tone,shift,*_=b.pieces[i]
                    b.pieces[i]=(b.rng.uniform(1.16,1.23),shift,0.,0.)
            for sign in (-1,1):
                t=(u+v)/2+sign*.014*math.sin(j)
                x=track(t)+sign*(WIDTH-.16)
                b.box((x-.017,x+.017),(t-.017,t+.017),(top(t)-.012,top(t)+.005),IRON)
        b.tone = None
    # Под решёткой проезда нет объёмного COL до дна рва. Вода идёт поперёк.
    if b.lod==3:
        b.solid(*[[(x,t,top(t)+dz) for x,dz in ((-9.35,-.10),(9.35,-.10),(9.35,0),(-9.35,0))]
                  for t in (0,SPEC.length)],'Earth')
    else:
        for sign in (-1,1):
            # Край полосы под досками заходит на ладонь внутрь.
            def fill(t):
                x = track(t)+sign*(WIDTH-.32)
                return [(a,t,top(t)+dz) for a,dz in ((x,-.49),(sign*9.32,-.49),(sign*9.32,-.018),(x,-.018))]
            for u,v in zip(sections,sections[1:]):
                b.solid(fill(u),fill(v),'Earth')
    # Сход от старой отметки конца моста к фактическому рельефу.
    def exit_strip(t,section):
        edge = []
        for x in section:
            p = TO_GATE @ V((x,t,0))
            edge.append((x,t,SPEC.rise + .01*(t-SPEC.length) if t<=SPEC.length+1 else ground(p.x,p.y)-A.z+.003))
        return edge+[(x,y,z-.10) for x,y,z in edge[::-1]]
    for a,c in ((0,1),(1,3.45)):
        for part in ((-9.35,-2.21),(-2.21,6.24),(6.24,9.35)):
            b.solid(exit_strip(SPEC.length+a,part),exit_strip(SPEC.length+c,part),'Earth')
    b.mat = Matrix.Identity(4)


def plaster(b,first,normal,base,age=.32):
    if b.lod>=2:return
    def patina(p):
        x,y,h = p
        z = h-base(y)
        side = x if abs(normal.y)>.9 else y
        splash = clip(1-z/(.65+.15*math.sin(1.7*side)))
        loss = .24*math.sin(side*2.21+z*2.8)+.18*math.cos(3.42*z-side*.94)
        exposed = normal.y>.9
        # Ветер с поля, мокрые швы под плитами. Обмазка изрежена и высоко.
        run = clip((z-4.)/2.5)*(.5+.5*math.sin(5.3*side+.8*z))
        mask = .24+min(.42*z,.58 if exposed else .77)+loss-.2*age
        if exposed:mask-=.24*run+.16*math.cos(z+side*1.63)
        return .67*splash,.47*splash+.08*clip(1-z/3.)+.31*run,clip(mask)
    for i in range(first,len(b.faces)):
        pts = [b.pts[j] for j in b.faces[i]]
        if len(pts)!=4 or b.tags[i][0]!=STONE or geometry.normal(pts).dot(normal)<.99:continue
        side = [p.x if abs(normal.y)>.9 else p.y for p in pts]
        w = max(side)-min(side)
        z = max(p.z for p in pts)-min(p.z for p in pts)
        if min(w,z)<.06: continue
        a = 2.45 if b.lod else .63
        grid(b,i,max(1,math.ceil(w/a)),max(1,math.ceil(z/a)),patina,COAT)


def dressed_jamb(b,sign,y0,y1,radius,spring,thickness=.37):
    """Тычковые швы смещены через ряд. В нижних рядах колёса задели въезд."""
    start=spring-2.80
    if b.lod:
        for i in range(8):
            inner=radius+b.rng.uniform(-.009,.004)
            z=start+i*.35
            def block(h):
                return [(sign*u,v,h) for u,v in ((inner,y0),(inner,y1-.05),
                        (inner+.06,y1),(radius+thickness,y1),(radius+thickness,y0))]
            b.solid(block(z),block(z+.347),CUT)
        return
    heights=[.36,.33,.32,.38,.35,.37,.31,.38]
    z=start
    for i,dh in enumerate(heights):
        cuts=[0,.28,.67,1] if i%2 else [0,.38,.76,1]
        cuts=[y0+(y1-y0)*t for t in cuts]
        axle=i in (2,3)
        for j,(a,c) in enumerate(zip(cuts,cuts[1:])):
            # У самого въезда стёрт нос, сильнее справа по ходу с поля.
            lost=.093 if axle and j==2 and sign<0 else .039 if j==2 else .009
            def point(p):
                u,d,h=p
                nose=clip(1-(c-u)/.15)*clip(1-d/.13)
                return (sign*(radius+d+lost*nose*(.68+.32*math.sin(15*h))),u,h)
            b.wet=.24 if i<2 else .07
            ashlar(b,a+.004,c-.004,z+.005,z+dh-.004,b.rng.uniform(-.008,.009)+(.011 if axle else 0),
                   thickness,b.rng,point,tone=b.rng.uniform(.71,.95) if axle else b.rng.uniform(.83,1.08),
                   age=.89 if axle else .60)
        z+=dh
    b.wet=0.


def tuft(b,x,y,z,height):
    for k in range(3):
        a=b.rng.random()*math.tau
        vec=V((math.sin(a),math.cos(a),0))*min(.105,height*.45)
        p=V((x,y,z))
        q=p+Z*height*b.rng.uniform(.74,1.17)+V((-vec.y,vec.x,0))*.74
        b.add([p-vec,p+vec,q+vec,q-vec],[(0,1,2,3)],'Foliage')


def coping(b,p,q):
    """Плиты поверх раствора с капельником с обеих сторон."""
    a,c=V(p),V(q)
    if b.lod:
        b.beam(a+Z*.064,c+Z*.064,1.04,.15,CUT)
        return
    length=(c-a).length
    t=(c-a).normalized()
    n=t.cross(Z).normalized()
    b.beam(a+Z*.023,c+Z*.023,.94,.062,STONE)
    count=max(1,round(length/.76))
    joints=[0.]+[(i+b.rng.uniform(-.15,.15))/count for i in range(1,count)]+[1.]
    for i,(l,r) in enumerate(zip(joints,joints[1:])):
        center=a.lerp(c,(l+r)*.5)
        sag=.101*math.exp(-((center.y-18.2)/1.01)**2) if center.x<0 else 0.
        shift=b.rng.uniform(-.032,.032)
        h=b.rng.uniform(.169,.222)-sag
        w=b.rng.uniform(.498,.548)
        b.tone=b.rng.uniform(.69,1.03)
        b.wet=.52 if sag>.023 or i%5==1 else .06
        def end(u):
            pos=a.lerp(c,u)+n*shift
            return [pos+n*d+Z*z for d,z in ((-w,.012),(w,.012),(w,h-.041),
                                              (w-.028,h),(-w+.033,h-.013),(-w,h-.028))]
        b.solid(end(l+.006/length),end(r-.006/length),CUT)
        b.tone=None
        b.wet=0.
        if i and (sag>.015 or b.rng.random()<.31):
            pos=a.lerp(c,l)+n*b.rng.uniform(-.38,.38)
            b.beam(pos-n*.18+Z*(h-.012),pos+n*.18+Z*(h-.013),.045,.025,'Grass')
            tuft(b,pos.x,pos.y,pos.z+h-.041,b.rng.uniform(.125,.31))


def door(b,x):
    # Полотно входит между стойками. Тёмная четверть за полотном не даёт видеть камень.
    b.box((x-.59,x+.54),(26.975,27.024),(H+.02,H+2.065),BLACK)
    cuts=(-.56,-.415,-.224,-.102,.073,.221,.365,.49)
    for i,(a,c) in enumerate(zip(cuts,cuts[1:])):
        b.tone=(.77,.91,.72,1.14,.90,.73,.86)[i]
        b.box((x+a+.003,x+c-.003),(26.917+b.rng.uniform(-.006,.006),26.981),
              (H+.091+b.rng.uniform(0,.01),H+2.022),OAK,Z)
    b.tone=None
    for u in (x-.72,x+.49):
        b.box((u,u+.16),(26.80,27.03),(H+.066,H+2.03),OAK,Z)
    b.box((x-.8,x+.73),(26.79,27.03),(H+2.03,H+2.23),OAK,X)
    b.box((x-.75,x+.68),(26.64,27.025),(H-.13,H+.079),CUT)
    for h in (.33,1.71):
        b.box((x-.654,x+.144),(26.884,26.915),(H+h,H+h+.078),IRON,X)
        if b.lod:continue
        b.rod((x-.57,26.815,H+h-.041),(x-.57,26.815,H+h+.145),.043,IRON)
        b.box((x-.676,x-.543),(26.766,26.865),(H+h,H+h+.078),IRON)
        for i in range(5):
            u=x-.477+i*.138
            b.rod((u,26.888,H+h+.04),(u,26.862,H+h+.04),.019,IRON,6,.012)
    if b.lod:return
    for u in (x-.643,x+.562):
        b.rod((u,26.798,H+2.12),(u,26.777,H+2.12),.027,BOARD)
    # Оттянутая от досок скоба на двух кованых лапках.
    for z in (.877,1.116):
        b.box((x+.274,x+.364),(26.888,26.928),(H+z-.055,H+z+.055),IRON)
        b.rod((x+.32,26.9,H+z),(x+.32,26.793,H+z),.016,IRON)
    b.rod((x+.32,26.793,H+.86),(x+.32,26.793,H+1.132),.019,IRON)


# D44. Порог следует уклону подсыпки поперёк прохода, отметки от порога башни.
WICKET = (5.30, 6.30)
LINTEL = 2.669


def wicket(b):
    """Петли на северном косяке. Днём створка откинута во двор на 97°."""
    if b.lod == 2:
        return
    def sill(x,y):
        return .527-.026*(x+9.55)+.05*(y-5.8)
    corners = [(-10.09,5.28),(-9.01,5.28),(-9.01,6.32),(-10.09,6.32)]
    b.solid(*[[(x,y,sill(x,y)+dz) for x,y in corners] for dz in (-.16,0)],CUT)
    old = b.mat
    hinge = frame((-9.014,5.274,.565),math.radians(-97))
    if b.lod == 3:
        b.mat = old @ hinge
        b.box((-.04,.04),(0,1.016),(0,2.067),OAK)
        b.mat = old
        return
    # Шов бывшей кладки остаётся в глубине за тесаными косяками.
    def block(a,c,lo,hi,front,back,tone):
        if b.lod:
            b.box((front,back),(a,c),(lo,hi),STONE)
            return
        b.wet = .54 if lo<.91 else .29
        ashlar(b,a,c,lo,hi,front,back,b.rng,lambda p: (p[1],p[0],p[2]),tone,age=.67)
        b.wet = 0.
    block(5.01,6.59,LINTEL-.003,LINTEL+.246,-10.07,-9.048,.76)
    for i,edge in enumerate(WICKET):
        side = 2*i-1
        heights = (.42,.87,1.28,1.70,2.04,2.42,LINTEL) if i else (.44,.79,1.17,1.68,2.13,LINTEL)
        if b.lod:
            heights=(.42,LINTEL)
        else:
            b.box((-10.012,-9.09),span(edge+side*.014,edge+side*.19),(.43,LINTEL),STONE)
        for j,(lo,hi) in enumerate(zip(heights,heights[1:])):
            u,v=span(edge,edge+side*(.206+.061*(j%2)))
            block(u,v,lo+.005,hi-.005,-10.037-j%3*.006,-9.067+j%2*.008,
                  (.76,.70,.81,.72,.74)[(j+2*i)%5])
    if not b.lod:
        # Дубовая четверть на стороне прохода и гнездо для задвижки.
        b.box((-9.99,-9.926),(6.304,6.413),(.5,LINTEL),OAK,Z)
        b.box((-9.99,-9.926),(5.186,5.296),(.5,LINTEL),OAK,Z)
        b.box((-9.99,-9.926),(5.199,6.406),(LINTEL+.002,LINTEL+.10),OAK,Y)
        b.box((-9.28,-9.05),(6.296,6.342),(1.45,1.55),IRON)
    b.tone = None
    b.mat = old @ hinge
    edges = [0,.193,.333,.518,.748,.901,1.016] if not b.lod else [0,1.016]
    for j,(lo,hi) in enumerate(zip(edges,edges[1:])):
        b.tone = (.77,.93,.74,.87,.82,1.)[j]
        b.box((-.025,.032),(lo+.002,hi-.002),(.012+j%3*.004,2.063),OAK,Z)
    b.tone = None
    if not b.lod:
        b.beam((-.062,.12,.43),(-.062,.89,1.645),.08,.12,OAK,X)
    for z in (.34,1.72):
        b.box((-.104,-.023),(.05,.96),(z-.03,z+.11),OAK,Y)
        b.box((.031,.052),(-.01,.687),(z,z+.07),IRON)
        if not b.lod:
            b.rod((0,0,z-.05),(0,0,z+.135),.047,IRON)
            for y in (.16,.38,.637):
                b.rod((.05,y,z+.035),(.064,y,z+.035),.022,IRON,6,.014)
    if not b.lod:
        b.rod((.028,.868,1.04),(.11,.868,1.04),.028,IRON)
        b.eye((.115,.868,.966),.091,.066,.025,X,12,IRON)
    b.mat = old
    if not b.lod:
        for h in (.905,2.285):
            b.box((-9.15,-9.012),(5.217,5.29),(h-.045,h+.031),IRON)


def walls(b,ground,links):
    # От каждого плеча по линии L60, две арки над рвом оставлены открытыми снизу.
    for sign in (-1,1):
        xa,xb = span(9.10*sign,10*sign)
        ya,yb = links[sign]
        start = (ya+yb)/2
        ys = [start,11.03,26.72,27.7]
        if b.lod==3:
            end = WICKET[0] if sign < 0 else 27.7
            b.solid(*[[(xa,ya,z),(xb,yb,z),(xb,end,z),(xa,end,z)] for z in (-.32,H+6)],STONE)
            if sign < 0:
                b.box((xa,xb),WICKET,(LINTEL,H+6),STONE)
                b.box((xa,xb),(WICKET[1],27.7),(-.32,H+6),STONE)
            continue
        def line(t):
            return grade(t) if t>=11.03 else ground(9.55*sign,start)+(A.z-ground(9.55*sign,start))*(t-start)/(11.03-start)
        # Щели в толще кладки. К двору амбразура расширяется до 48 см.
        holes = [] if b.lod>=2 else ([8.26,14.4,21.6] if sign<0 else [9.44,17.4,22.7])
        def section(y,flare,low,high):
            left=ya if y==start else y+(flare if sign>0 else 0)
            right=yb if y==start else y+(flare if sign<0 else 0)
            return [(xa,left,low),(xb,right,low),(xb,right,high),(xa,left,high)]
        for a,c in zip(ys,ys[1:]):
            low = -3.1 if c<=11.03 or a>=26.72 else -.62
            first = len(b.faces)
            prev,flare=a,0
            if sign < 0 and a == start:
                lo,hi = WICKET[0]-.018,WICKET[1]+.018
                if b.lod == 2: lo,hi = WICKET
                b.solid(section(a,0,low,line(a)+6),section(lo,0,low,line(lo)+6),STONE)
                b.solid(section(lo,0,LINTEL,line(lo)+6),section(hi,0,LINTEL,line(hi)+6),STONE)
                prev=hi
            for y in (y for y in holes if a<y<c):
                b.solid(section(prev,flare,low,line(prev)+6),section(y-.07,-.17,low,line(y-.07)+6),STONE)
                h=line(y)+1.55
                for bot,top in ((low,h),(h+.68,line(y)+6)):
                    b.solid(section(y-.07,-.17,bot,top),section(y+.07,.17,bot,top),STONE)
                prev,flare=y+.07,.17
            b.solid(section(prev,flare,low,line(prev)+6),section(c,0,low,line(c)+6),STONE)
            plaster(b,first,-sign*X,line)
            if b.lod<2:
                coping(b,((xa+xb)/2,a,line(a)+6),((xa+xb)/2,c,line(c)+6))
    for l,r in [(-9.12,SHIFT-2.86),(SHIFT+2.86,9.12)]:
        first = len(b.faces)
        if b.lod>=2:
            b.box((l,r),(27.01,27.8),(-.11,H+6.4),STONE)
            continue
        def cheek(x,flare,lo,hi):
            return [(x+flare,27.01,lo),(x,27.8,lo),(x,27.8,hi),(x+flare,27.01,hi)]
        prev,flare=l,0
        for x in (-7.16,-5.03,7.53):
            if l<x<r:
                b.solid(cheek(prev,flare,-.11,H+6.4),cheek(x-.078,-.19,-.11,H+6.4),STONE)
                for lo,hi in ((-.11,H+2.1),(H+2.78,H+6.4)):
                    b.solid(cheek(x-.078,-.19,lo,hi),cheek(x+.078,.19,lo,hi),STONE)
                prev,flare=x+.078,.19
        b.solid(cheek(prev,flare,-.11,H+6.4),cheek(r,0,-.11,H+6.4),STONE)
        plaster(b,first,Y,lambda y:H)
        coping(b,(l,27.39,H+6.4),(r,27.39,H+6.4))


def hip(b):
    x,y = SHIFT,27.08
    z,h = H+5.33,H+9.57
    a,d = 2.83,2.19
    for s in (-1,1):
        for face in [[(x-a,y+s*d,z),(x+a,y+s*d,z),(x+.17,y,h),(x-.17,y,h)],
                     [(x+s*a,y-d,z),(x+s*a,y+d,z),(x+s*.17,y,h)]]:
            b.solid(face,[(u,v,w-.15) for u,v,w in face],TILE)
        if b.lod<2:
            for t in (-1,1):
                b.rod((x+s*a,y+t*d,z),(x+s*.17,y,h),.091,TILE)
    if not b.lod:
        b.rod((x-.23,y,h),(x+.23,y,h),.098,TILE)
        for x0 in (-2.43,-1.69,-.86,0,.86,1.69,2.43):
            b.beam((x+x0,24.99,z-.23),(x+x0,29.17,z-.23),.16,.19)


def entry(b):
    # Тонкие щёки передней арки охватывают карманы для двух открытых створок.
    x = SHIFT
    for side in (-1,1):
        b.box(span(x+side*2.66,x+side*2.86),(27.01,27.8),(.06,H+5.17),STONE)
        jamb = RADIUS+.37 if b.lod<2 else RADIUS
        a,c = span(x+side*jamb,x+side*2.66)
        b.box((a,c),(27.,28.9),(-.15,H+5.33),STONE)
        if b.lod<2:
            b.box(span(x+side*(RADIUS+(.011 if b.lod else .053)),x+side*jamb),(27.,28.9),(-.21,H+2.65),STONE)
        inner=1.84 if b.lod==3 else 2.17
        b.box(span(x+side*inner,x+side*2.66),(25.03,27.),(.12,H+5.33),STONE)
    b.mat = frame((x,0,H))
    if b.lod==3:
        head(b,RADIUS,2.65,5.33,(25.03,28.9),10)
        b.mat = Matrix.Identity(4)
        return
    if b.lod==2:
        head(b,RADIUS,2.65,5.33,(25.03,28.9),7)
    else:
        head(b,RADIUS+.37,2.65,5.33,(27.,28.9),16)
        for i in range(16):
            def ring(r):
                return [locus(r,2.65,t/8-1) for t in (i,i+1)]
            b.tone = b.rng.uniform(.72,1.06)
            b.profile(ring(RADIUS)+ring(RADIUS+.37)[::-1],(26.99,28.915+b.rng.uniform(0,.026)),CUT)
        for s in (-1,1):
            dressed_jamb(b,s,26.99,28.93,RADIUS,2.65)
        b.tone = None
        head(b,2.17,2.65,5.30,(25.03,27.),14)
        for s in (-1,1):
            # Створки открыты вдоль карманов на дворовой стороне.
            for j in range(10):
                u=25.06+j*.19
                top=2.65+math.sqrt(1.92**2-(.19*j)**2)
                b.tone=b.rng.uniform(.8,1.23)
                b.box(span(s*1.94,s*2.07),(u,u+.184),(.10,top),OAK,Z)
                b.tone=None
                if not b.lod:
                    for h in (1.14,2.51):
                        b.rod((s*1.94,u+.09,h),(s*1.912,u+.09,h),.025,IRON,6,.019)
            for z in (.47,1.95,2.85):
                b.box(span(s*1.86,s*1.95),(25.08,26.96),(z,z+.15),BOARD,Y)
                b.box(span(s*1.837,s*1.86),(25.32,27.04),(z+.044,z+.111),IRON,Y)
                b.rod((s*1.94,26.98,z),(s*1.94,26.98,z+.28),.061,IRON)
                if not b.lod:
                    for j in range(7):
                        u=25.4+.25*j
                        b.rod((s*1.837,u,z+.08),(s*1.802,u,z+.08),.034,IRON,6,.022)
    b.mat=Matrix.Identity(4)
    hip(b)


def keeper(b):
    # Сторожка со своим щипцом на восточной стороне проезда.
    x = -1.68
    if b.lod==3:
        b.box((x-1.67,x+1.67),(27.75,30.9),(-.19,H+4.8),STONE)
        return
    b.mat = frame((x,0,H))
    first = len(b.faces)
    if b.lod<2:
        for xx in ((-1.67,-.51),(-.12,1.67)):
            b.box(xx,(27.76,30.9),(-.69,3.46),STONE)
        b.box((-.51,-.12),(27.76,30.9),(-.69,1.38),STONE)
        b.box((-.51,-.12),(27.76,30.9),(2.07,3.46),STONE)
        b.box((-.51,-.12),(30.58,30.62),(1.38,2.07),BLACK)
        b.box((-.63,.03),(30.55,31.01),(1.29,1.38),CUT)
        b.box((-.63,.03),(30.55,31.),(2.07,2.22),OAK,X)
    else:
        b.box((-1.67,1.67),(27.76,30.9),(-.69,3.46),STONE)
    plaster(b,first,Y,lambda y:H-.15)
    b.profile([(-1.67,3.46),(1.67,3.46),(0,5.51)],(27.76,30.9),'Lime')
    for s in (-1,1):
        b.profile([(0,5.7),(1.94*s,3.34),(1.94*s,3.18),(0,5.54)],(27.995,31.16),TILE)
        if b.lod<2:
            b.beam((0,31.,5.42),(1.88*s,31.,3.16),.14,.135)
            for y in (28.05,28.77,29.52,30.24,30.83):
                b.beam((s*1.6,y,3.26),(s*1.9,y,3.15),.13,.14)
    b.mat = Matrix.Identity(4)
    if b.lod<2:
        door(b,x)


def sod(b,ground):
    # Восточный берег подступает к бочке. Подхватываем траву рельефа и
    # разрываем кромку пятнами дёрна и выносами глины с боковой отсыпки.
    # По треугольникам SM_Boden_Stadt верх бровки здесь почти плоский.
    # Land даёт дно рва там, где макет уже перекрывает его краем берега.
    def height(x,y):
        bank=1.384-.029*(x+7)+.039*(y-25)
        fill=grade(y)-.018
        weight=clip((y-21.51)/1.32)*clip((-x-3.74)/1.17)
        return max(ground(x,y),fill,fill+weight*(bank-fill))
    # Общие рёбра глины и дёрна. Угол подсыпки сходит вровень с земляным полом.
    def lip(i):
        a=i*math.pi/48.
        u,v=math.cos(a),math.sin(a)*.94
        r=2.96+.23*math.sin(5*a)+.15*math.cos(15*a)+b.rng.uniform(-.17,.17)
        def pt(d,h):
            x,y=-9.16+u*d,27.04-v*d
            return (x,y,height(x,y)+h)
        return [pt(d,h) for d,h in ((1.24,-.016),(r-.4,.019),(r,.026),(r+.38,.018),
                                      (4.42,.022),(5.13,.021),(5.94,-.039))]
    prev=lip(0)
    for i in range(1,25):
        curr=lip(i)
        for k in range(len(prev)-1):
            b.add([prev[k],curr[k],curr[k+1],prev[k+1]],[(0,1,2),(2,3,0)],'Grass' if k<2 else 'Earth')
        prev=curr
    def patch(x,y,r,mat):
        pts=[(x,y,height(x,y)+.048)]
        for j in range(9):
            a=math.tau*j/9
            d=r*b.rng.uniform(.65,1.28)
            u,v=x+d*math.cos(a),y+d*math.sin(a)*.67
            pts.append((u,v,height(u,v)+b.rng.uniform(-.031,.018)))
        b.wet=b.rng.uniform(.03,.31)
        b.add(pts,[(0,i+1,1+(i+1)%9) for i in range(9)],mat)
        b.wet=0.
    for j in range(74):
        a=b.rng.uniform(0,math.pi/2)
        r=b.rng.uniform(2.15,3.62)
        x,y=-9.+r*math.cos(a),26.91-r*math.sin(a)*.83
        patch(x,y,b.rng.uniform(.13,.46),'Grass' if j%3 or r<2.1 else 'Earth')
        if j%3:tuft(b,x,y,height(x,y)-.013,b.rng.uniform(.072,.245))


def furniture(b,ground):
    # У входа в сторожку скамья стоит вдоль стены. Сбоку бочка для воды.
    if b.lod==3:
        b.box((-5.7,-3.04),(25.93,26.9),(H-.23,H+.49),OAK)
        b.box((-6.96,-6.14),(25.91,26.81),(H-.16,H+.91),OAK)
        return
    if b.lod>=2:return
    for x in (-5.53,-3.35):
        for s in (-1,1):
            b.beam((x,26.43+.25*s,H-.17),(x,26.43+.14*s,H+.34),.125,.11)
        b.box((x-.08,x+.08),(26.18,26.68),(H+.27,H+.37),OAK,Y)
    b.box((-5.62,-3.24),(26.37,26.49),(H+.11,H+.21),OAK,X)
    for y in (26.17,26.43):
        b.box((-5.8,-3.05),(y,y+.254),(H+.37,H+.465),BOARD,X)
    x,y=-6.55,26.25
    base=max(ground(x,y),grade(y)-.018)-.015
    n=16 if not b.lod else 7
    for j in range(n):
        def stave(r,z):
            return [(x+u*math.cos(t),y+u*math.sin(t),base+z)
                    for k,u in ((j,r),(j+.994,r),(j+.994,r-.036),(j,r-.036))
                    for t in (math.tau*k/n,)]
        b.tone=b.rng.uniform(.73,.97)
        for a,c in zip([(.34,0),(.407,.49)],[(.407,.49),(.34,1.)]):
            b.solid(stave(*a),stave(*c),OAK,Z)
        b.tone=None
        for z,r in ((.09,.366),(.38,.407),(.65,.397),(.92,.362)):
            b.solid(stave(r,z),stave(r,z+.047),IRON)
    b.rod((x,y,base+.83),(x,y,base+.84),.337,BLACK,n)
    # Коновязь в стороне от поворота воза.
    for t in (16.5,20.7):
        b.box((7.13,7.36),(t-.12,t+.12),(grade(t)-.14,grade(t)+1.15),OAK,Z)
    b.beam((7.24,16.17,grade(16.17)+1.15),(7.24,21.,grade(21.)+1.15),.16,.19)
    if b.lod:return
    sod(b,ground)
    # Сколы и полевой камень у подножья ограды.
    for sign in (-1,1):
        for j in range(46):
            t=b.rng.uniform(11.42,25.9)
            x=sign*b.rng.uniform(7.86,9.12)
            h=grade(t)-.04
            d=b.rng.uniform(.034,.12)
            b.rod((x,t,h-.013),(x+.014,t,h+d*.62),d,CUT,5,d*.57)
    for sign in (-1,1):
        for j in range(64):
            t=b.rng.uniform(11.25,25.6)
            x=sign*b.rng.uniform(8.43,9.)
            if j<12:
                x=b.rng.choice([-1,1])*b.rng.uniform(4.5,8.7)
                t=b.rng.uniform(27.96,28.43)
            if 12<=j<33:
                # На востоке край подсыпки переходит в заросший берег.
                t=b.rng.uniform(24.68,26.92)
                x=b.rng.uniform(-9.08,-7.12)
            z=max(ground(x,t),grade(t)-.018 if t<27 else H-.32)-.045
            for k in range(4):
                a=b.rng.random()*math.tau
                h=b.rng.uniform(.16,.47)
                vec=V((math.sin(a),math.cos(a),0))*.102
                p=V((x,t,z))
                q=p+Z*h+V((-vec.y,vec.x,0))*.82
                b.add([p-vec,p+vec,q+vec,q-vec],[(0,1,2,3)],'Foliage')


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    layout=gate_site(False)
    ground=layout['ground']
    # Сечения наружной плоскости L60 при x = ±9,10 и ±10 м.
    links={-1:(2.269,2.470),1:(6.176,6.342)}
    for lod in range(4):
        col=lod==3
        name='Torzwinger'
        key='Collision' if col else 'LOD'+str(lod)
        b=Batch(name if col else name+'_Court_'+key,key)
        b.lod=lod
        b.age=.28
        supports(b)
        roadway(b,ground)
        walls(b,ground,links)
        entry(b)
        keeper(b)
        furniture(b,ground)
        wicket(b)
        # На дальнем плане убираем редкие поверхности, оставляя кровлю и силуэт.
        if lod:
            alias={IRON:OAK,BOARD:OAK,BLACK:OAK}
            if lod>=2:alias.update({CUT:STONE,'Lime':STONE})
            b.tags=[(alias.get(k,k),g,t) for k,g,t in b.tags]
        ob=b.finish()
        mesh=ob.data
        mesh.transform(TO_BRIDGE)
        if col:
            ob.name=ob.data.name='COL_'+name
            ob.display_type='WIRE'
            mesh.materials.clear()
        if lod:
            bpy.data.collections[key].hide_viewport=True
            bpy.data.collections[key].hide_render=True
        count=len(mesh.loop_triangles)
        print(name,key,count,[m.name for m in mesh.materials],flush=True)
        assert count <= [25000,6000,600,512][lod],count
        assert min(f.area for f in mesh.polygons)>1.e-9
    row=next(i for i in json.loads((HERE.parent/'bruecken/city.json').read_text())
             if i['id']=='oberes_tor_steg')
    row.pop('scene')
    row.update(asset=name,source='art/stadtbefestigung/Torzwinger.blend',status='accepted',house_tone=.91)
    (out/'torzwinger.json').write_text(json.dumps([row],indent=2)+'\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Torzwinger.blend'),compress=True)


if __name__=='__main__':
    out=Path(sys.argv[-1]).resolve()
    assert not out.is_relative_to(HERE.parents[1])
    build(out)
