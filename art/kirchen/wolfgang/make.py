"""Brückenkapelle. Локальные u от порога к хору, v на север, h вверх."""
import json
from math import atan2, cos, dist, hypot, pi, sin, sqrt, tau
from pathlib import Path
import sys
import bpy
from mathutils import Vector as V, Matrix

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'stadtbefestigung'))
from wachbach import passage
from mesh import Batch, X, Y, Z, CUT, STONE, TILE, BOARD, IRON, OAK, BLACK, SWATCH
sys.path.insert(0, str(HERE.parent))
from parts import Wall

LIME, GLASS, SHAKE = 'Lime', 'Glass', 'Shingle'
SWATCH.update(Glass='405055', Shingle='776952')
TURN = Matrix.Rotation(pi/2, 4, 'Z')
W, L, H, RIDGE = 3.75, 9.46, 5.85, 11.1
C, A, E, CH, CR = 2.44, 13.42, 14.90, 6.85, 9.62
APSE = [(L,-C),(A,-C),(E,-.99),(E,.99),(A,C),(L,C)]
WEST = Wall((0,0),(0,-1),.70)
# Ось от начала стены, полуоткрытие, подоконник, пята, подъём.
NAVE = (7.08, .99, 2.06, 3.79, 1.11)
CHOIR = (2.12, .81, 2.43, 4.18, 1.00)
DOOR = (0., 1.19, .0, 2.11, 1.57)
SUN = (0., .49, 4.30, 4.79, .49)


def panel(b,w,outline,d,e,key,grain=None):
    b.solid(*[[w.p(x,h,v) for x,h in outline] for v in (d,e)],key,grain)


def strip(b,w,x,y,z,t,d,e,key,grain=None):
    panel(b,w,[(x,z),(y,z),(y,t),(x,t)],d,e,key,grain)


def curve(hole,sign,dr,t):
    x,a,_,z,r = hole
    c = (r*r-a*a)/(2*a)
    radius = c+a+dr
    theta = t*atan2(sqrt(radius**2-c**2),c)
    return x+sign*(radius*cos(theta)-c), z+radius*sin(theta)


def bed(b,w,left,right,base,top,hole,lod):
    """Настоящая сквозная арка. В простенках нет ни одного листа поверх окна."""
    x,a,h,z,r = hole
    n = (8,6,3)[lod]
    if h>base:
        strip(b,w,left,right,base,h,0,.58,LIME)
    for s,k in ((-1,left),(1,right)):
        strip(b,w,x+s*a,k,h,top,0,.58,LIME)
        for i in range(n):
            p,q = (curve(hole,s,0,t/n) for t in (i,i+1))
            panel(b,w,[p,q,(q[0],top),(p[0],top)],0,.58,LIME)


def surround(b,w,hole,lod,portal=False):
    x,a,h,z,r = hole
    # Скос у стекла. Профиль портала от внутреннего упора к лицу стены.
    section = [(-.236,.42),(-.236,.288),(-.191,.255),(-.155,.259),
               (-.13,.205),(-.095,.197),(-.049,.135),(-.02,.105),
               (.009,-.018),(.075,-.067),(.135,-.061),(.156,-.02),(.158,.42)] if portal else [
               (-.225,.39),(-.225,.258),(-.196,.23),(-.154,.218),(.0,-.013),(.15,-.016),(.163,.016),(.163,.39)]
    if lod:
        section = [(-.21,.38),(-.21,.26),(.03,-.034),(.119,-.031),(.119,.38)]
    for sign in (-1,1):
        def straight(height):
            return [w.p(x+sign*(a+dr),height,d) for dr,d in section]
        count = 1 if lod else 5
        for i in range(count):
            b.solid(straight(h+(z-h)*i/count),straight(h+(z-h)*(i+1)/count),CUT)
        def ring(t):
            return [w.p(*curve(hole,sign,dr,t),d) for dr,d in section]
        n = 6 if lod else 8
        for i in range(n):
            # Клинья опираются на общую постель. Внутренние грани под раствором скрыты.
            start = ring(i/n)
            finish = ring((i+1)/n)
            m = len(start)
            faces = [(j,j+1,j+1+m,j+m) for j in range(m-1)]
            if sign<0:
                faces = [f[::-1] for f in faces]
            b.add(start+finish,faces,CUT)
        if portal and not lod:
            for dr,d,sz in ((.064,-.048,.057),(-.068,.117,.045),(-.157,.217,.033)):
                p = w.p(x+sign*(a+dr),z,d)
                for i in range(1,15):
                    q = w.p(*curve(hole,sign,dr,i/14),d)
                    b.rod(p,q,sz,CUT,8)
                    p = q


def light(b,w,hole,lod):
    x,a,h,z,r = hole
    if lod<2:
        surround(b,w,hole,lod)
        b.solid(*[[w.p(u,y,d) for y,d in ((h-.132,-.123),(h-.056,-.123),
                (h+.158,.292),(h+.158,.42),(h-.132,.42))] for u in (x-a-.134,x+a+.134)],CUT)
    # Сплошная тёмная четверть позади стекла, косая сетка в каждой половине.
    def top(dx):
        c = (r*r-a*a)/(2*a)
        return z+sqrt(max(0,(c+a)**2-(c+abs(dx))**2))
    n = (24,10,4)[lod]
    outline = [(x-a,h),(x+a,h)]+[(x+a-2*a*i/n,top(a-2*a*i/n)) for i in range(n+1)]
    panel(b,w,outline,.32,.412,GLASS if lod<2 else BOARD)
    if lod==2:
        return
    strip(b,w,x-.054,x+.054,h+.09,top(.05)-.053,.176,.346,CUT)
    if lod:
        return
    # Прутки жёсткости и свинцовые жилы. Обрезка по интрадосу откоса.
    b.rod(w.p(x,h+.1,.179),w.p(x,top(.05)-.15,.179),.043,CUT,8)
    for i in range(4):
        y = h+.48+i*.52
        c = (r*r-a*a)/(2*a)
        span = sqrt((c+a-.207)**2-max(0,y-z)**2)-c
        b.rod(w.p(x-span,y,.26),w.p(x+span,y,.26),.018,IRON,8)
    width = a-.205
    for side in (-1,1):
        for i in range(-9,27):
            def line(u):
                return h+i*.255+side*u*1.52
            def ok(u):
                return h+.137<line(u)<top(u)-.239
            # Одно пересечение выпуклого стрельчатого света.
            points = [width*(k/90-1) for k in range(181) if ok(width*(k/90-1))]
            if len(points)>1:
                # Свинец в 16 мм идёт по стеклу. Две наклонные видимые грани.
                rail = [w.p(x+u,line(u)+offset,d) for u in (points[0],points[-1])
                        for offset,d in ((-.014,.319),(0,.303),(.014,.319))]
                b.add(rail,[(0,3,4,1),(1,4,5,2)],IRON)


def boss(b,center,size,key=CUT,n=10):
    """Ломаные параллели тесаного рельефа."""
    steps = 4 if max(size)<.06 else 6
    n = 6 if steps==4 else n
    def row(j):
        a = (j/steps-.5)*pi*.94
        return [V(center)+V((size[0]*cos(a)*cos(tau*i/n),size[1]*cos(a)*sin(tau*i/n),
                             size[2]*sin(a))) for i in range(n)]
    pts = sum([row(j) for j in range(steps+1)],[])
    faces = [tuple(reversed(range(n))),tuple(range(steps*n,(steps+1)*n))]
    for j in range(steps):
        for i in range(n):
            u,v = j*n+i,j*n+(i+1)%n
            faces.append((u,v,v+n,u+n))
    b.add(pts,faces,key)


def corbel(b,s):
    # Две различающиеся консоли западной двери, по крупным планам 0004/0005.
    w = WEST
    def p(x,h,d):
        return V(w.p(s*(1.134+x),2.073+h,d))
    def stroke(points,r):
        for a,c in zip(points,points[1:]):
            b.rod(p(*a),p(*c),r,CUT,7)
    b.tone = .98
    for a,c,d,h in [(-.186,.228,-.112,.045),(-.16,.205,-.085,.003)]:
        strip(b,w,s*(1.134+a),s*(1.134+c),2.054+h,2.104+h,d,.23,CUT)
    boss(b,p(.024,-.075,.006),(.124,.165,.124))
    for k in (-1,1):
        stroke([(.08*k,-.05,-.049),(.157*k,-.119,-.102),(.171*k,-.028,-.096)],.034)
        boss(b,p(.162*k,-.022,-.096),(.043,.031,.051))
    x = -.039 if s>0 else .015
    boss(b,p(x,-.073,-.127),(.088,.09,.104))
    boss(b,p(x,-.079,-.214),(.023,.017,.032))
    for k in (-1,1):
        stroke([(x+.008*k,-.043,-.208),(x+.053*k,-.05,-.20)],.009)
        boss(b,p(x+.032*k,-.063,-.205),(.008,.015,.006))
    stroke([(x-.029,-.117,-.201),(x+.013,-.118,-.205),(x+.028,-.113,-.2)],.006)
    if s>0:
        boss(b,p(x,.001,-.127),(.099,.104,.047))
        b.eye(p(x,-.019,-.127),.105,.077,.022,Z,14,CUT)
    else:
        for i in range(9):
            boss(b,p(x+.091*cos(i*pi/8),-.014+.02*sin(i),-.131-.058*sin(i*pi/8)),(.029,.032,.038))
    b.tone = None


def entrance(b,lod):
    w = WEST
    bed(b,w,-W,W,0,4.18,DOOR,lod)
    strip(b,w,-W,W,-1.69,0,0,.62,CUT)
    # Круглый свет в отдельном ряду кладки. Нижняя половина зеркальна верхней.
    a,z = SUN[1],SUN[3]
    for s in (-1,1):
        strip(b,w,s*a,s*W,4.18,H,0,.58,LIME)
        n = (8,6,3)[lod]
        for j in (-1,1):
            for i in range(n):
                vals = [k*pi/(2*n) for k in (i,i+1)]
                p,q = [(s*a*cos(t),z+j*a*sin(t)) for t in vals]
                top = H if j>0 else 4.18
                panel(b,w,[p,q,(q[0],top),(p[0],top)],0,.58,LIME)
    b.rod((.237,0,z),(.32,0,z),a+.01,GLASS if lod<2 else BOARD,n*4)
    if lod<2:
        b.eye((.102,0,z),.568,.452,.24,X,4*n,CUT)
        for i in range(8 if lod==0 else 2):
            t = i*pi/8
            b.rod(*[(.221,d*cos(t),z+d*sin(t)) for d in (-a,a)],.014,IRON,6)
        b.eye((.206,0,z),.248,.222,.036,X,24,IRON)
        surround(b,w,DOOR,lod,True)
    _,radius,_,spring,rise = DOOR
    c = (rise**2-radius**2)/(2*radius)
    def crown(x):
        return spring+sqrt(max(0,(radius+c)**2-(abs(x)+c)**2))
    strip(b,w,-radius,radius,.001,3.717,.39,.45,BLACK if not lod else BOARD)
    if lod:
        return
    for s in (-1,1):
        corbel(b,s)
        for i in range(5):
            a,cx = s*(.005+i*.202),s*((i+1)*.202-.004)
            b.tone = b.rng.uniform(.72,1.14)
            panel(b,w,[(a,.012),(cx,.012),(cx,crown(cx)-.133),(a,crown(a)-.133)],.345,.407,OAK,Z)
        b.tone = None
        for h in (.38,1.77):
            strip(b,w,s*.982,s*.331,h-.038,h+.038,.32,.354,IRON)
            for x in (.873,.718,.531,.367):
                b.rod(w.p(s*x,h,.33),w.p(s*x,h,.302),.017,IRON,8,.012)
            for sign in (-1,1):
                b.rod(w.p(s*.447,h,.324),w.p(s*.322,h+.094*sign,.324),.017,IRON,8,.011)
                b.eye(V(w.p(s*.296,h+.091*sign,.323)),.036,.016,.02,X,10,IRON)
            b.rod(w.p(s*.971,h-.107,.313),w.p(s*.971,h+.107,.313),.031,IRON,10)
    strip(b,w,.064,.272,.918,1.216,.308,.349,IRON)
    b.rod(w.p(.168,1.149,.345),w.p(.168,1.149,.217),.029,IRON,10)
    b.eye(V(w.p(.168,1.056,.228)),.111,.085,.029,X,20,IRON)
    for h in (.965,1.175):
        for x in (.093,.246):
            b.rod(w.p(x,h,.315),w.p(x,h,.295),.012,IRON,8)


def corners(b,p,q,u,z0,z1):
    """Грани одного углового камня, общая вертикаль и разные плечи перевязки."""
    a,c = V(p)-V(q),V(u)-V(q)
    a.normalize(); c.normalize()
    i,h = 0,z0
    while h<z1-.01:
        end = min(z1,h+b.rng.uniform(.314,.536))
        if z1-end<.17:
            end = z1
        left,right = b.rng.uniform(.381,.484),b.rng.uniform(.586,.767)
        if i%2:
            left,right = right,left
        offset = b.rng.uniform(.006,.015)
        ring = [(left,-offset),(.019,-offset),(-offset,.019),(-offset,right),
                (.085,right),(.085,.085),(left,.085)]
        def row(height):
            return [(*(V(q)+a*x+c*y),height) for x,y in ring]
        b.tone = b.rng.uniform(.905,1.109)
        b.solid(row(h+.003),row(end-.003),CUT)
        h = end
        i += 1
    b.tone = None


def walls(b,lod):
    entrance(b,lod)
    panel(b,WEST,[(-W,H-.102),(W,H-.102),(.777,9.98),(-.777,9.98)],0,.49,LIME)
    strip(b,WEST,-W-.031,W+.031,H-.143,H,-.099,.25,CUT)
    # Восточная щипцовая стена за кровлей хора.
    east = Wall((L,0),(L,1),.54)
    panel(b,east,[(-W,H-.102),(W,H-.102),(0,RIDGE-.102)],0,.56,LIME)
    for s in (-1,1):
        strip(b,east,s*(C-.14),s*W,-1.67,H,0,.55,LIME)
    for vertices,top in [([(0,-W),(L,-W)],H),(APSE,CH), ([(L,W),(0,W)],H)]:
        for j,(p,q) in enumerate(zip(vertices,vertices[1:])):
            w = Wall(p,q,.58)
            choir = top==CH
            window = CHOIR if choir else NAVE
            if q[0]<p[0]:
                window = (w.n-window[0],*window[1:])
            if choir and j==2:
                window = (.99,.635,2.43,4.18,.92)
            base = 1.97 if choir else .372
            strip(b,w,0,w.n,-1.67,base,-.023,.58,CUT if not choir else STONE)
            if not choir or j in (0,2,4):
                bed(b,w,0,w.n,base,top,window,lod)
                light(b,w,window,lod)
            else:
                strip(b,w,0,w.n,base,top,0,.58,LIME)
            if lod<2:
                for z,sz,d in ((base,.123,.093),(top-.14,.139,.108),(top-.255,.13,.06)):
                    b.solid(*[[w.p(x,h,depth) for h,depth in ((z-sz,.19),(z-sz,-d+.029),
                             (z-sz+.04,-d),(z-.022,-d),(z+.026,.016),(z+.026,.19))]
                             for x in (0,w.n)],CUT)
    if not lod:
        for poly,base,cap in [([(0,-W),(L,-W),(L,W),(0,W)],.389,H-.22),(APSE,2.,CH-.21)]:
            for i,q in enumerate(poly):
                if poly==APSE and i in (0,5):
                    continue
                corners(b,poly[i-1],q,poly[(i+1)%len(poly)],base,cap)


def porch(b,lod):
    # У глухого западного полотна пониженный первый ряд, затем наклон к земле.
    b.box((-.36,.49),(-1.315,1.315),(-.252,.004),CUT)
    if lod==2:
        return
    for i in range(4):
        u = -.36-i*.48
        y = -1.32-.235*i
        while y<1.319+.235*i:
            end = min(1.32+.235*i,y+b.rng.uniform(.42,.799))
            if 1.32+.235*i-end<.19:
                end = 1.32+.235*i
            def level(x,v):
                return -.018+.034*x+.024*v*min(1,-x/1.53)
            b.tone = b.rng.uniform(.69,.89)
            b.solid(*[[(x,v,level(x,v)+h) for x,v in ((u-.475,y),(u-.004,y),
                     (u-.004,end-.009),(u-.475,end-.009))] for h in (-.22,0)],CUT)
            y = end
    b.tone = None


def roof(b,lod):
    # Рёбра скатов пересекаются над одним и тем же многоугольником стен.
    # Рёбра вальмы сходятся над осью хора.
    def plane(poly,grain):
        b.solid([V(p)-Z*.124 for p in poly],poly,TILE,grain)
    for s in (-1,1):
        v = (W+.159)*s
        eave = RIDGE-abs(v)*(RIDGE-H)/W
        plane([(-.046,v,eave),(L+.098,v,eave),(L+.098,0,RIDGE),(-.046,0,RIDGE)],-s*X)
        plane([(L-.10,s*2.661,6.638),(13.551,s*2.661,6.638),(12.47,0,CR),(L-.1,0,CR)],-s*X)
        plane([(13.551,s*2.661,6.638),(15.11,s*1.082,6.638),(12.47,0,CR)],V((1,-s,0)))
        if not lod:
            b.rod((13.551,s*2.661,6.638),(12.47,0,CR),.084,TILE)
            b.rod((15.11,s*1.082,6.638),(12.47,0,CR),.084,TILE)
        if lod==2:
            continue
        b.box((0,L),tuple(sorted((s*(W-.19),s*(W+.081)))),(H-.253,H-.1),BOARD,X)
        # Тень под выступом, верхняя доска опирается у обреза стены.
        for i in range(13):
            x = .15+i*(L-.3)/12
            b.beam((x,s*(W-.3),H+.209),(x,s*(W+.126),H-.346),.114,.105,BOARD,X)
        if lod:
            continue
        # Видимые нижние кромки плашек. Общая плоскость под ними закрывает швы.
        for start,end,span,lo,hi,rows in [(-.046,L+.098,v,eave,RIDGE,34),
                                          (L,13.55,s*2.661,6.638,CR,20)]:
            for j in range(rows):
                if start==L:
                    end = 13.55-1.09*(j+1)/rows
                n = round((end-start)/.198)
                for k in range(n):
                    if start<L and j>28 and k<8:
                        continue
                    # В поле ската шаг и разнобой рядов уже даёт общий MAT_Tile.
                    # Оставляем геометрию по свесу, кромкам и одиночным выступам.
                    if j>=2 and k not in (0,n-1) and (23*k+17*j+j*k*3)%29>0:
                        continue
                    a,c = [start+(end-start)*i/n for i in (k,k+1)]
                    t = (j+b.rng.uniform(-.041,.041))/rows
                    h = lo+(hi-lo)*t
                    y = span*(1-t)
                    up = V((0,-span,hi-lo)).normalized()
                    normal = V((0,s*up.z,abs(up.y)))
                    dye = .978+.081*sin(a*1.21+h*1.37)+b.rng.uniform(-.106,.108)
                    b.tone = dye
                    o = b.rng.uniform(.018,.034)
                    pts = [V((x,y,h))+up*d+normal*f for x,d,f in
                           ((a+.002,.02,-.008),(a+.018,-.003,-.008),(c-.017,-.003,-.008),
                            (c-.002,.02,-.008),(a+.002,.02,o),(a+.018,-.003,o),
                            (c-.017,-.003,o),(c-.002,.02,o),(a+.002,.124,-.006),(c-.002,.124,-.006))]
                    faces = [(4,5,6,7),(4,7,9,8),(1,2,6,5)]
                    b.add(pts,faces if s<0 else [f[::-1] for f in faces],TILE,-s*X)
        b.tone = None
    plane([(15.11,-1.082,6.638),(15.11,1.082,6.638),(12.47,0,CR)],Y)
    for a,c,h in ((1.54,L+.102,RIDGE),(L,12.49,CR)):
        n = 1 if lod else round((c-a)/.382)
        for i in range(n):
            b.rod((a+i*(c-a)/n,0,h-.038),(a+(i+1)*(c-a)/n,0,h-.038),
                  .109,TILE,6 if lod else 9,.093)


def turret(b,lod):
    # Четыре действительных слуха и колокол с полой юбкой.
    frame = [(-.021,-.777),(1.554,-.777),(1.554,.777),(-.021,.777)]
    cladding = SHAKE if lod==0 else BOARD
    for p,q in zip(frame,frame[1:]+frame[:1]):
        w = Wall(p,q,.17)
        if lod==2:
            strip(b,w,0,w.n,9.94,12.73,0,.127,BOARD)
            continue
        strip(b,w,0,w.n,9.94,11.316,0,.162,cladding)
        strip(b,w,0,w.n,11.296,11.366,-.043,.268,BOARD)
        for s in (-1,1):
            x = .777+s*.402
            strip(b,w,x,.777+s*.777,11.366,12.69,0,.173,cladding)
            n = 4 if lod else 8
            for i in range(n):
                a,c = [(.777+.402*s*cos(k*pi/(2*n)),12.009+.406*sin(k*pi/(2*n))) for k in (i,i+1)]
                panel(b,w,[a,c,(c[0],12.686),(a[0],12.686)],0,.17,cladding)
            if not lod:
                strip(b,w,x,x+s*.054,11.366,12.076,-.023,.18,BOARD)
        strip(b,w,0,w.n,12.535,12.68,-.076,.22,BOARD)
    if not lod:
        b.box((.68,.874),(-.683,.683),(12.235,12.409),OAK)
        b.rod((.777,0,11.585),(.777,0,12.257),.043,IRON)
        boss(b,(.777,0,11.543),(.067,.067,.067),IRON)
        for z,r,h,d in ((11.615,.339,11.67,.318),(11.67,.318,11.746,.251),
                        (11.746,.251,11.964,.193),(11.964,.193,12.012,.128)):
            b.rod((.777,0,z),(.777,0,h),r,IRON,20,d)
    for z,r,h,d in ((12.64,.94,12.731,.96),(12.731,.96,12.864,.793),
                    (12.864,.793,13.671,.226),(13.671,.226,13.821,.039)):
        b.solid(*[[(.777+x*k,y*k,t) for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
                  for t,k in ((z,r),(h,d))],cladding)
    key = IRON if lod<2 else BOARD
    b.rod((.777,0,13.79),(.777,0,14.427),.031,key,6)
    b.rod((.777,-.174,14.248),(.777,.174,14.248),.026,key,6)
    if not lod:
        boss(b,(.777,0,13.963),(.092,.092,.092),IRON)


def landing(b,lod):
    # Внешний бортик у северного схода Tauberbrücke выше проезда на 16 см.
    # Переход через него из наклонных плит, с открытым стоком у ворот.
    def point(x,v,h):
        # Оси от Thorhäuslein. v<0 к мосту.
        return (-3.71066+.99883*x+.0484*v, -1.01835-.0484*x+.99883*v, h)
    for left,right,z0,z1 in [(.695,1.425,-.063,.118),(1.425,1.825,.118,.121),
                             (1.825,2.52,.121,.011),(2.52,3.43,.011,-.105)]:
        n = 3 if lod==0 else 1
        for i in range(n):
            def ring(j):
                v = -1.882+j*1.50/n
                return [point(x,v,h-.076*v) for x,h in
                        ((left,z0-.43),(right,z1-.43),(right,z1),(left,z0))]
            b.solid(ring(i),ring(i+1),CUT)


def verge(b):
    # Капель со скатов. Трава перемежается с небольшой россыпью камня.
    for sign in (-1,1):
        for i in range(75):
            u = b.rng.uniform(.07,13.36)
            v = sign*((W if u<L else C)+b.rng.uniform(.08,.57))
            h = -.075+.031*v+.002*u
            if u>L:
                h += .026*(u-L)
            base = V((u,v,h))
            if i%4==0:
                b.rod(base-.091*Z,base+.048*Z,.09,CUT,5,.048)
            for k in range(2):
                t = b.rng.random()*tau
                width = b.rng.uniform(.09,.31)
                side = V((cos(t),sin(t),0))*width
                top = base+Z*(width*1.91)
                b.add([base-side-.09*Z,base+side-.09*Z,top+side,top-side],[(0,1,2,3)],'Foliage')


def shell(b,lod):
    b.age = .075
    landing(b,lod)
    if lod<0 or lod==2:
        b.box((0,L),(-W,W),(-1.68,H),LIME)
        b.solid(*[[(u,v,h) for u,v in APSE] for h in (-1.68,CH)],LIME)
        if lod<0:
            b.box((-.36,.49),(-1.315,1.315),(-.252,.004),CUT)
            return
        for w in [WEST,Wall((L,0),(L,1),.5)]:
            panel(b,w,[(-W,H-.102),(W,H-.102),(0,RIDGE-.102)],0,.42,LIME)
        for w,hole in [(WEST,DOOR),(Wall((0,-W),(L,-W),.58),NAVE),
                       (Wall((L,-C),(A,-C),.58),CHOIR),
                       (Wall((0,W),(L,W),.58),NAVE),(Wall((L,C),(A,C),.58),CHOIR),
                       (Wall((E,-.99),(E,.99),.58),(.99,.635,2.43,4.18,.92))]:
            x,a,h,z,r = hole
            panel(b,w,[(x-a,h),(x+a,h),(x+a,z),(x+.65*a,z+.69*r),
                       (x,z+r),(x-.65*a,z+.69*r),(x-a,z)],-.036,.036,BOARD)
        b.rod((-.029,0,4.79),(.042,0,4.79),.49,BOARD,12)
    else:
        walls(b,lod)
    if not lod:
        verge(b)
    porch(b,lod)
    roof(b,lod)
    turret(b,lod)
    def clean(p):
        # Брызги у дороги и слабые потёки под боковыми выпусками.
        u,v,h = p.y,-p.x,p.z
        foot = max(0,min(1,(.68+.086*sin(3.43*u+7*v)-h)/.523))
        wet = .092*max(0,cos(1.48*u+.22*v))**6 if abs(v)>2.35 else 0
        return .23*foot, .19*foot+wet
    for i,(k,_,_) in enumerate(b.tags):
        if k not in (GLASS,IRON,BLACK):
            b.paints[i] = clean
    if lod==1:
        b.tags = [(CUT if key==STONE else key,g,t) for key,g,t in b.tags]


def canal(b,lod,row):
    """За основу взят пролёт Wachbach. Свои берега, вторые перила и вода Herrenmühlkanal."""
    a,c = row['origin'],row['end']
    length = dist(a[:2],c[:2])
    grade = (c[2]-a[2])/length
    grass,rocks,plank = [],[],[]
    if lod in (0,1):
        # Два уреза DGM у откоса, координаты для местной оси. Растения за бортом.
        for x,near,far in [(-12,1.27,14.67),(-10,1.39,14.69),(-8,1.51,14.81),
                           (-6,1.63,14.93),(-4,1.75,15.25),(-3,1.76,15.46),
                           (3,3.14,17.04),(4,3.39,17.49),(6,3.89,18.29),
                           (8,4.69,19.09),(10,5.39,19.99),(12,6.19,20.89),(14,6.99,21.89)]:
            for y,d in ((near,1),(far,-1)):
                for j in range(5):
                    u = b.rng.uniform(-.57,.57)
                    v = y+u*(.363 if x>0 else .109)
                    rocks.append((x+u,v+d*.612,-2.323,b.rng.uniform(.194,.542)))
                    grass.append((x+u,v-d*.494,-.566,b.rng.uniform(.423,.917)))
                if abs(x) in (3,4,6):
                    plank.append((x,y+.738*d,-2.386))
    passage(b,lod,dict(start=a,finish=c,near=[-3.5217,-3.5427],far=[-3.6059,-3.6499],
                       water=[],plank=plank,grass=grass,rocks=rocks))
    if lod<0:
        b.solid(*[[(x,y,h+grade*y) for x,y in [(2.066,0),(2.222,0),(2.222,length),(2.066,length)]]
                for h in (0,1.08)],OAK)
        return
    for j in range(9):
        y = .16+j*(length-.32)/8
        b.box((2.075,2.223),(y-.078,y+.078),(y*grade-.32,y*grade+1.112),OAK,Z)
        if j<8:
            v = y+(length-.32)/8
            b.beam((2.14,y,y*grade+1.046),(2.14,v,v*grade+1.046),.185,.134)
            if lod<2:
                b.beam((2.091,y,y*grade+.543),(2.091,v,v*grade+.543),.136,.104)
                if j in (0,3,4,7):
                    b.beam((2.15,y,y*grade+.132),(2.15,y+.82,y*grade+.969),.091,.119)
    # Защита торцов, опирание крайних досок и заполнение между прогонами на среднем плане.
    if lod==1:
        for x in (-1.90,1.90):
            b.beam((x,0,-.277),(x,length,length*grade-.277),.258,.358)
    if not lod:
        for t in (0,length-.38):
            b.box((-2.25,2.25),(t,t+.38),(-.467+t*grade,-.096+t*grade),OAK,X)
    # Съёмка L20 в системе настила. Дно -6,42, насыпь закрывает полосу до ±6 м.
    samples = [(29.624,21.208),(25.867,19.837),(22.222,18.188),(18.578,16.54),
               (14.952,14.85),(11.328,13.157),(7.613,11.678),(3.887,10.222),
               (0,9.293),(-3.901,8.408),(-7.894,8.16),(-11.886,7.962),
               (-15.881,8.162),(-19.869,8.444),(-23.834,8.967),(-27.788,9.566)]
    banks = []
    for i,(x,y) in enumerate(samples):
        center = V((x,y,-5.66-a[2]-.004*i-max(0,i-11)*.19))
        axis = (V(samples[min(i+1,len(samples)-1)])-V(samples[max(0,i-1)])).normalized()
        normal = V((axis.y,-axis.x,0))
        banks.append((center-normal*6.38,center+normal*6.38))
    for (p,q),(u,v) in zip(banks,banks[1:]):
        b.add([p,q,v,u],[(0,1,2,3)],'Water',(u-p).normalized())
    if lod==2:
        b.tags = [(OAK if key==STONE else key,g,t) for key,g,t in b.tags]


def build(dest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = 'METRIC'
    rows = json.loads((HERE/'city.json').read_text())['items']
    for index,row in enumerate(rows):
        name = row['asset']
        for lod in (0,1,2,-1):
            suffix = 'LOD'+str(lod) if lod>=0 else 'COL'
            b = Batch(name,suffix,TURN if index==0 else Matrix.Identity(4))
            if index:
                # У двух ассетов независимые начала. Смещение только у родителя во вьюпорте.
                canal(b,lod,row)
            else:
                shell(b,lod)
            o = b.finish()
            if lod<0:
                o.data.materials.clear()
                o.display_type = 'WIRE'
                o.name = o.data.name = 'COL_'+name
            else:
                o.name = o.data.name = 'SM_'+name+'_Body_'+suffix
            o.hide_set(lod!=0)
            o.hide_render = lod!=0
            print(o.name,len(o.data.loop_triangles),[m.name for m in o.data.materials])
        if index:
            root = bpy.data.objects.new('Origin_'+name,None)
            bpy.context.scene.collection.objects.link(root)
            root.location.x = 24
            for obj in bpy.context.scene.objects:
                if obj.type=='MESH' and name in obj.name:
                    obj.parent = root
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


if __name__=='__main__':
    build(Path(sys.argv[-1]).resolve())
