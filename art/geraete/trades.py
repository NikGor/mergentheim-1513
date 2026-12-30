"""Приметы дворов. У каждой формы опора в местной Z=0, фасад обращён в −Y."""
from math import cos,sin,pi,radians,exp
from mathutils import Vector
from parts import loft,rx,ry,rz,moved
from game_mesh import BRASS,HORN,ROPE,CLOTH,OAK,NEW,BOARD,CLAY,STRAW,IRON,DARK,STONE

GREEN='MAT_Grass'
WHITE='MAT_Lime'
FRONT=rx(pi/2)
BOTH=(-1,1)
TRADES=[]


def prop(name, size, cy=0., args=(), limits=(1200,350,112)):
    """Один габарит COL, три стадии одной и той же формы. Смещение для консоли на стене."""
    def register(fn):
        def draw(m):
            if m.lod<0:
                m.box((0,cy,size[2]/2),size)
            else:
                fn(m,*args)
                # У столярных изделий ноль приходится на низ детали даже при смене числа граней.
                h=min(p[2] for vertices,_ in m.geos for p in vertices)
                m.geos=[([(x,y,z-h) for x,y,z in vertices],faces) for vertices,faces in m.geos]
        i=len(TRADES)
        TRADES.append((name,draw,(),limits,(-7+1.93*(i%8),9.2+1.87*(i//8),0)))
        return fn
    return register


def bent(m,points,r,mat):
    for p,q in zip(points,points[1:]):
        m.bar(p,q,r,mat,6 if m.lod==0 else 4)


def panel(m,outline,depth,mat,p=(0,0,0),rot=None):
    rows=[[(x,y,h) for x,h in outline] for y in (-depth/2,depth/2)]
    m.add(moved(loft(rows),p,rot),mat,1 if rot else 0)


@prop('Staves',(.8,.52,.62))
def stock(m):
    if m.lod==2:
        m.box((0,0,.129),(.8,.45,.258),NEW)
        m.ring((0,.14,.375),.20,.245,.14,OAK,7,FRONT)
        return
    for i in range(6 if m.lod==0 else 3):
        m.box((0,-.12,(i+.5)*(.24/(6 if m.lod==0 else 3))),
              (.79-i*.01,.226,.039 if m.lod==0 else .079),NEW,rz(.023*sin(i)),age=.12+i*.047)
    for i in range(3 if m.lod==0 else 1):
        m.ring((0,.056+i*.064,.29),.263,.29,.04,OAK,16 if m.lod==0 else 8,FRONT)
    for x in (-.26,.26):
        m.box((x,-.12,.124),(.031,.248,.248))


@prop('Trestle',(1.16,.52,.7),args=(False,))
@prop('Table',(1.56,.74,.781),args=(True,))
def trestle(m,table):
    for sign in BOTH:
        if m.lod==2:
            m.box((sign*.465,0,.30),(.086,.46,.60))
            continue
        for t in BOTH:
            m.bar((sign*.49,t*.214,.017),(sign*.428,t*.027,.639),.047,OAK,6)
        m.box((sign*.465,0,.33),(.046,.321,.066),BOARD)
    m.box((0,0,.65),(1.16,.154,.1))
    if table:
        n=4 if m.lod==0 else 1
        for i in range(n):
            m.box((0,-.37+(i+.5)*.74/n,.7405),(1.56,.74/n-.002,.081),BOARD,age=.31+.076*i)
        if m.lod<2:
            for d in BOTH:
                m.box((d*.467,0,.658),(.082,.613,.084))


@prop('Spokes',(.68,.245,.20))
def spokes(m):
    if m.lod==2:
        m.box((0,0,.093),(.642,.217,.186),NEW)
        return
    for i in range(3):
        for j in range(4-i):
            x,y,z=.315,.059*(j-(3-i)*.5),.03+.055*i
            m.box((0,y,z),(.58,.056,.06),NEW)
            if m.lod==0:
                m.bar((-x-.013,y,z),(x+.013,y,z),.018,NEW,5)
    for x in (-.16,.16):
        m.ring((x,0,.071),.115,.127,.016,OAK,9,ry(pi/2))


@prop('Hook',(.16,.075,.32))
def hook(m):
    m.ring((0,0,.271),.021,.038,.027,IRON,(12,6,4)[m.lod],FRONT)
    path=[(0,0,.241),(0,0,.063),(.022,0,.019),(.082,0,.019),(.102,0,.05),(.102,0,.085)]
    bent(m,path,.015,IRON)


@prop('Lamp',(.215,.215,.425))
def lamp(m):
    m.lathe((0,0,0),[(0,.092),(.037,.096),(.073,.066),(.278,.088),(.33,.041)],BOARD, (10,6,4)[m.lod])
    m.ring((0,0,.357),.044,.060,.019,IRON,(12,7,4)[m.lod],FRONT)
    if m.lod<2:
        m.bar((0,0,.071),(0,0,.263),.087,'MAT_Glass',8)
        m.lathe((0,0,0),[(.25,.102),(.30,.078),(.337,.023)],IRON,8)
        for t in range(4):
            x,y=.085*cos(t*pi/2),.085*sin(t*pi/2)
            m.bar((x,y,.046),(x,y,.27),.011,OAK,5)


@prop('Cloth',(.845,.38,.301))
def roll(m):
    for i in range(1 if m.lod==2 else 3):
        y,z=[(-.089,.084),(.089,.084),(0,.224)][i]
        if m.lod:
            m.bar((-.408,y,z),(.408,y,z),.084,CLOTH,7 if m.lod==1 else 5)
            continue
        # Плотная сердцевина и два оборота сложенного вдоль полотна.
        m.bar((-.401,y,z),(.401,y,z),.070,CLOTH,14,age=.52)
        rings=[]
        for j in range(25):
            a=pi*(4*j/24+.24*i+.16)
            r=.070+.011*j/24
            width=.406+.002*sin(1.7*a+i)
            rings.append([(x,y+d*cos(a),z+d*sin(a)) for x,d in
                          ((-width,r),(width,r),(width,r+.0045),(-width,r+.0045))])
        m.add(loft(rings),CLOTH,0,age=.14+.12*i)
        for x in (-.237,.237):
            m.ring((x,y,z),.079,.088,.015,ROPE,9,ry(pi/2))


@prop('Pulley',(.248,.161,.531))
def pulley(m):
    for s in BOTH:
        m.box((0,s*.057,.235),(.163,.035,.339),BOARD,grain=2)
    m.bar((0,-.042,.231),(0,.042,.231),.105,OAK,(14,8,5)[m.lod])
    if m.lod<2:
        m.bar((0,-.088,.231),(0,.088,.231),.022,IRON)
        m.cord([(-.118,0,.006),(-.118,0,.245),(-.072,0,.323),(0,0,.349),
                (.072,0,.323),(.118,0,.245),(.118,0,.006)],.012,5 if not m.lod else 4)
    m.ring((0,0,.446),.050,.075,.032,IRON,(12,7,5)[m.lod],FRONT)


@prop('Herbs',(.386,.27,.54))
def herbs(m):
    if m.lod==2:
        m.lathe((0,0,0),[(0,.129),(.24,.114),(.508,.029)],GREEN,6)
        return
    for j in range(9 if m.lod==0 else 5):
        a=j*2.39
        p=(cos(a)*.12,sin(a)*.095,.02+.07*sin(8*a)**2)
        q=(cos(a)*.022,sin(a)*.022,.484)
        m.bar(p,q,.009,OAK,4)
        m.bar(p,Vector(p).lerp(Vector(q),.58),.059,GREEN,5)
    m.ring((0,0,.401),.038,.059,.044,NEW,8)


@prop('Basin',(.503,.164,.614))
def basin(m):
    profile=[(-.065,.149),(-.023,.191),(.053,.221),(.069,.252),(.081,.252)]
    if m.lod<2:
        profile+=[(.081,.243),(.075,.222),(.049,.211),(-.019,.184),(-.055,.141)]
    n=(36,14,5)[m.lod]
    rows=[]
    for i,(depth,radius) in enumerate(profile):
        row=[]
        for j in range(n):
            a=2*pi*j/n
            # Замятый край и неглубокая вмятина рядом с ним.
            edge=exp(-((a-2.33)/.22)**2)+.55*exp(-((a-5.67)/.31)**2)
            r=radius-(.012*edge if 2<=i<=6 else 0)+.0015*sin(5*a)
            row.append((r*cos(a),-depth+(.014*edge if 3<=i<=6 else 0),.252+r*sin(a)))
        rows.append(row)
    m.add(loft(rows),BRASS,age=.21)
    if m.lod<2:
        m.ring((0,0,.54),.047,.062,.025,BRASS,9,FRONT)


@prop('SackLean',(.43,.43,.715),args=(1.,))
@prop('Sack',(.43,.43,.715))
def sack(m,lean=.16):
    if m.lod:
        m.lathe((0,0,0),[(0,.166),(.124,.226),(.371,.21),(.589,.066),(.687,.122)],
                CLOTH,(11,8,5)[m.lod])
        if m.lod==1:
            m.ring((0,0,.583),.052,.078,.025,ROPE,8)
        return
    # Нагруженный низ остаётся на земле, горловина следует за плечом.
    profile=[(0,.200,-.022),(.028,.216,-.012),(.094,.22,-.004),(.152,.216,-.001),
             (.193,.212,.004),(.224,.211,.008),(.253,.209,.012),(.30,.201,.019),
             (.374,.181,.039),(.446,.143,.075),(.512,.105,.086),(.56,.076,.086),
             (.586,.061,.086),(.606,.073,.086),(.642,.091,.083),(.677,.107,.079),
             (.674,.095,.079),(.642,.081,.083),(.615,.05,.086)]
    rings=[]
    for i,(z,r,x) in enumerate(profile):
        ring=[]
        for j in range(21):
            a=2*pi*j/21
            crease=exp(-((a-3.99)/.81)**4)
            fold=sin(7*a+.7+z*2)+.55*cos(4*a+z*5)
            gather=[.004,.003,.001,.002,.003,.003,.002,.002,.003,.005,.009,.009,.004,.01,.015,.019,.019,.015,.008][i]
            radius=r+fold*gather-.010*crease*(i==5)+.004*crease*(i in (4,6))
            h=z+(.067*sin(a-3.99)*crease if 3<=i<=6 else 0)
            if i in (15,16):h+=.009*sin(3*a)+.004*cos(7*a)
            ring.append((x*lean+radius*cos(a),.78*radius*sin(a),h))
        rings.append(ring)
    m.add(loft(rings),CLOTH,("cloth",21),age=.28)
    x=.086*lean
    # Два оборота, перехлёст спереди и короткий свободный конец.
    turns=[]
    for j in range(29):
        a=pi*(j/7-.5)
        turns.append((x+.067*cos(a),.052*sin(a),.573+.017*j/28))
    m.cord(turns,.0085,5,age=.42)
    knot=[(-.021,-.054,.57),(-.003,-.067,.585),(.013,-.064,.596),
          (.021,-.052,.584),(.011,-.051,.565),(-.005,-.065,.567),
          (-.013,-.073,.583),(-.001,-.077,.591),(.016,-.078,.574),
          (.031,-.084,.541),(.036,-.104,.506)]
    m.cord([(x+u,v,z) for u,v,z in knot],.008,5,age=.46)


@prop('Press',(1.62,1.04,2.18),limits=(1620,350,112))
def press(m):
    for d in BOTH:
        m.box((d*.60,0,1.04),(.159,.211,2.08))
        if m.lod<2:
            m.box((d*.60,0,.063),(.26,1.04,.126),BOARD,wet=.52)
    m.box((0,0,1.902),(1.62,.211,.259))
    m.box((0,0,.317),(1.51,.921,.146),BOARD,wet=.22)
    m.bar((0,0,1.02),(0,0,2.18),.081,OAK,(12,7,4)[m.lod])
    m.bar((0,0,.387),(0,0,1.022),.42,BOARD,(20,12,6)[m.lod])
    if m.lod<2:
        for h in (.485,.919):
            m.ring((0,0,h),.403,.446,.048,OAK,10)
        m.bar((-.71,-.182,1.327),(.71,.182,1.327),.039,NEW)
    if m.lod==0:
        for i in range(20):
            a=pi*i/10
            m.box((.42*cos(a),.42*sin(a),.697),(.023,.107,.602),BOARD,rz(a),age=.13+.072*(i%8))
        for i in range(9):
            m.ring((0,0,1.05+i*.078),.068,.097,.036,NEW,7,ry(.127))
@prop('Crown',(.12,1.08,.812),-.54,('Crown',))
@prop('Ox',(.12,1.08,.812),-.54,('Ox',))
def sign(m,key):
    m.box((0,-.54,.756),(.107,1.08,.112))
    m.box((0,-.611,.262),(.058,.754,.524),BOARD,grain=1,age=.67)
    for d in BOTH:
        m.bar((0,-.611+d*.225,.514),(0,-.611+d*.225,.722),.015,OAK,4)
        if m.lod==0:
            m.ring((0,-.611+d*.225,.537),.029,.041,.016,IRON,9,ry(pi/2))
        if m.lod<2:
            # Прозрачная краска, оси UV оговорены с библиотекой материалов.
            left,bottom,right,top,w=(.515625,.515625,.984375,.984375,.249) if key=='Crown' else (
                .015625,.59375,.484375,.90625,.356)
            coords=[(left,bottom),(right,bottom),(right,top),(left,top)]
            points=[(d*.0315,-.611+d*y,.262+z) for y,z in ((-w,-.237),(w,-.237),(w,.237),(-w,.237))]
            m.add((points,[(0,1,2,3)]),'MAT_Sign',('paint',coords),age=.13)


@prop('Bough',(.286,1.266,.69),-.633,(True,))
@prop('Hoop',(.102,1.21,.69),-.605,(False,))
def pole_sign(m,twig):
    m.bar((0,0,.50),(0,-1.207,.633),.034,OAK,7 if m.lod<2 else 4)
    if twig:
        n=(18,9,4)[m.lod]
        for j in range(n):
            angle=j*2.39
            a=Vector((.131*sin(angle),-1.08+.153*cos(angle),.059+.06*sin(angle*1.6)))
            b=Vector((0,-1.08,.638))
            m.bar(a,b,.006 if m.lod<2 else .013,OAK,4)
            right=Vector((cos(angle),-sin(angle),0))*.148
            cell=(0,1,3,6)[j%4]
            x,y=(cell%4)/4,1.-(cell//4)/4
            coords=[(x+.005,y-.005),(x+.245,y-.005),(x+.245,y-.245),(x+.005,y-.245)]
            points=[a-right,a+right,b+right,b-right]
            m.add((points,[(0,1,2,3)]),'MAT_Foliage',('paint',coords),age=.24)
        if m.lod<2:
            m.ring((0,-1.08,.51),.052,.078,.042,NEW,9)
    else:
        m.ring((0,-.847,.307),.276,.307,.041,NEW,(19,10,6)[m.lod],ry(pi/2))


@prop('Manger',(1.58,.671,1.206))
def manger(m):
    m.box((0,0,.713),(1.58,.644,.089),BOARD)
    for s in BOTH:
        m.box((s*.659,0,.356),(.096,.509,.713))
        m.box((0,s*.293,1.166),(1.58,.069,.08))
        n=(11,6,2)[m.lod]
        for j in range(n):
            x=1.48*(j/(n-1)-.5)
            m.bar((x,s*.146,.754),(x,s*.293,1.166),.021 if n>2 else .035,BOARD,4)


@prop('Hay',(1.043,.721,.604))
def hay(m):
    m.add(loft([[(x*u,y*v,z) for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
                for z,u,v in ((0,.45,.283),(.164,.515,.342),(.452,.469,.293),(.56,.38,.211))]),STRAW)
    if m.lod<2:
        for x in (-.299,.299):
            m.box((x,0,.281),(.032,.701,.565),OAK)
        for j in range(18 if m.lod==0 else 6):
            y=(j%6-2.5)*.084
            h=.56-.041*abs(y)+.017*sin(j)
            m.bar((-.562+.044*cos(j),y,h-.059),(.56,y+.043*sin(j),h+.016),
                  .033,STRAW,4,age=.07*(j%10))


@prop('Rail',(1.842,.135,1.98))
def rail(m):
    for d in BOTH:
        m.bar((d*.776,0,0),(d*.776,0,1.966),.051,OAK,7 if m.lod==0 else 4)
    m.bar((-.921,-.065,1.85),(.921,-.065,1.85),.04,BOARD,6)
    if m.lod<2:
        for d in BOTH:
            m.ring((d*.776,-.032,1.85),.046,.080,.069,NEW,8)


@prop('Collar',(.50,.147,.69))
def collar(m):
    n=(19,11,7)[m.lod]
    def yoke(t,r):
        return (.202*sin(t)*(1-.14*cos(t))+r[0]*sin(t),r[1],.342+(.286+r[0])*cos(t))
    section=[(-.044,-.057),(.043,-.063),(.059,.024),(.014,.071),(-.041,.053)]
    m.add(loft([[yoke(2*pi*i/n,p) for p in section] for i in range(n)],True),OAK,2)
    if m.lod<2:
        for s in BOTH:
            m.bar((s*.232,-.063,.207),(s*.182,-.063,.591),.023,NEW)
            m.ring((s*.235,-.083,.277),.034,.046,.017,IRON,8,FRONT)


@prop('Pots',(.964,.364,.396))
def pots(m):
    for x,profile in ((-.327,[(0,.102),(.172,.151),(.27,.076),(.349,.094)]),
            (0,[(0,.092),(.076,.124),(.169,.171)]),(.307,[(0,.085),(.083,.136),(.236,.118),
            (.278,.056),(.365,.053),(.394,.075)])):
        z,r=profile[-1]
        if m.lod<2:
            profile+=[(z,r-.016),(z-.075,r-.024)]
        elif len(profile)>3:
            profile=[profile[0],profile[1],profile[-1]]
        m.lathe((x,0,0),profile,CLAY,(14,8,5)[m.lod],age=.38+x)
        if m.lod==0:
            m.ring((x,0,z-.01),r-.014,r+.008,.026,CLAY,14)
    if m.lod<2:
        m.ring((.422,0,.277),.064,.079,.031,CLAY,(13,7)[m.lod],FRONT)


@prop('Basket',(.604,.604,.624))
def basket(m):
    profile=[(0,.202),(.327,.30)]
    if m.lod<2:
        profile+=[(.327,.27),(.02,.18)]
    m.lathe((0,0,0),profile,NEW,(14,9,6)[m.lod],age=.26)
    n=(14,7,4)[m.lod]
    bent(m,[(.279*cos(pi*i/n),0,.317+.279*sin(pi*i/n)) for i in range(n+1)],.014,OAK)
    if m.lod==0:
        for j in range(8):
            z=.038+j*.04
            m.ring((0,0,z),.189+.3*z,.209+.3*z,.022,NEW,12,age=.12+.09*j)


@prop('Horn',(.614,.102,.473))
def horn(m):
    curve=[(-.261,.292,.012),(-.195,.191,.021),(-.11,.138,.027),(.035,.117,.038),
           (.160,.136,.047),(.246,.219,.079),(.306,.296,.127)]
    n=(18,9,4)[m.lod]
    rings=[]
    along=[]
    steps=3 if not m.lod else 1
    for i in range(len(curve)-1):
        a,b,c,d=[Vector(curve[min(6,max(0,k))]) for k in (i-1,i,i+1,i+2)]
        for j in range(steps+(i==5)):
            t=j/steps
            q=-a+3*b-3*c+d
            u=2*a-5*b+4*c-d
            x,z,r=b+.5*t*(c-a+t*(u+t*q))
            dx,dz,_=c-a+2*t*u+3*t*t*q
            side=Vector((dz,0,-dx)).normalized()
            center=Vector((x,0,z-.078))
            row=[center+r*(side*cos(2*pi*k/n)+Vector((0,sin(2*pi*k/n),0))) for k in range(n)]
            rings.append(row)
            along.append(.035+.92*(i+t)/6)
    if m.lod<2:
        # Стенка у среза и уходящий внутрь раструб.
        for j in (-1,-2,-3):
            row=rings[len(curve[:-1])*steps+1+j]
            axis=sum(row,Vector())/n
            rings.append([axis+.92*(pt-axis) for pt in row])
            along.append(.96+.028*j)
    m.add(loft(rings),HORN,('horn',n,along),age=.13)
    if m.lod<2:
        m.cord([(-.224,0,.169),(.006,0,.397),(.211,0,.09)],.009,5)


@prop('Notice',(.933,.067,.735))
def notice(m):
    m.box((0,0,.367),(.933,.052,.734),BOARD)
    if m.lod<2:
        for d in BOTH:
            m.box((d*.199,-.032,.379),(.321,.015,.526),WHITE,ry(.056*d))
            m.bar((d*.199,-.063,.609),(d*.199,0,.609),.013,IRON)


@prop('Keys',(.245,.061,.282))
def keys(m):
    m.ring((0,0,.209),.058,.072,.014,IRON,(12,8,4)[m.lod],FRONT)
    for i in BOTH:
        m.ring((i*.038,0,.126),.018,.032,.016,IRON,(10,6,3)[m.lod],FRONT)
        m.box((i*.038,0,.057),(.013,.015,.109),IRON)
        if m.lod<2:
            m.box((i*.056,0,.019),(.036,.015,.026),IRON)


@prop('Shield',(.453,.064,.565))
def shield(m):
    panel(m,[(0,0),(-.158,.113),(-.226,.266),(-.226,.566),(.226,.566),(.226,.266),(.158,.113)],.062,OAK)
    if m.lod<2:
        for x in (-.146,.146):
            m.bar((x,-.045,.503),(x,.044,.503),.017,IRON)


@prop('Spade',(.252,.117,1.34))
def spade(m):
    m.bar((0,0,.141),(0,0,1.318),.024,NEW,7 if m.lod<2 else 4)
    m.bar((-.097,0,1.314),(.097,0,1.314),.028,BOARD,5)
    panel(m,[(-.062,0),(.062,0),(.126,.101),(.126,.283),(-.126,.283),(-.126,.101)],.042,IRON)


@prop('Lock',(.18,.086,.238))
def lock(m):
    m.box((0,0,.071),(.174,.071,.142),IRON)
    m.ring((0,0,.164),.045,.072,.03,IRON,(12,7,4)[m.lod],FRONT)
    if m.lod<2:
        m.bar((0,-.043,.088),(0,-.031,.088),.021,DARK)
        m.box((0,-.043,.069),(.024,.009,.052),DARK)
@prop('Bread',(.926,.588,.162))
def bread(m):
    n=(11,6,4)[m.lod]
    for j in range(2 if m.lod<2 else 1):
        for i in range(-1,2):
            x,y=i*.305,(j-.5)*.291
            m.lathe((x,y,0),[(0,.124),(.059,.143),(.117,.108),(.132,.043)],NEW,n,age=.28+.13*i)
            if m.lod==0:
                for s in BOTH:
                    m.box((x+s*.031,y,.124),(.013,.141,.009),STRAW,rz(.296))


@prop('Ironwork',(.79,.42,.089))
def ironwork(m):
    # Скобы, дверные петли и кованые подковы на лавке.
    for i in range(3-m.lod):
        m.box((-.223,-.172+.076*i,.014),(.34,.051,.028),IRON)
        if m.lod<2:
            m.ring((-.07,-.172+.076*i,.032),.015,.031,.053,IRON,7,FRONT)
        x=-.275+i*.229
        n=(10,6,4)[m.lod]
        arc=[(x+.086*cos(pi*j/n),.134+.068*sin(pi*j/n),.013) for j in range(n+1)]
        m.add(loft([[(x1+cos(pi*j/n)*r,y1+sin(pi*j/n)*r,z1+h)
                     for r,h in ((-.019,-.013),(.019,-.013),(.019,.013),(-.019,.013))]
                    for j,(x1,y1,z1) in enumerate(arc)]),IRON)
        for t in BOTH:
            m.box((x+t*.086,.096,.013),(.038,.076,.026),IRON)


@prop('Blades',(1.124,.446,.173))
def blades(m):
    for x in BOTH:
        m.box((x*.29,0,.052),(.071,.417,.104),BOARD)
    for y in (-.094,.094):
        m.box((.063,y,.127),(.849,.049,.028),IRON)
        m.box((-.444,y,.127),(.17,.032,.037),OAK)
        m.box((-.365,y,.13),(.029,.167,.041),IRON)
        if m.lod<2:
            m.bar((-.532,y,.127),(-.562,y,.127),.041,IRON)


@prop('Spice',(.929,.526,.55))
def spice(m):
    m.box((0,.091,.029),(.19,.132,.058))
    m.bar((0,.091,.058),(0,.091,.536),.014,OAK)
    m.box((0,.091,.499),(.568,.022,.028),IRON)
    for t in BOTH:
        if m.lod==2:
            m.bar((.228*t,.091,.143),(.228*t,.091,.499),.052,OAK,4)
            continue
        m.lathe((.228*t,.091,0),[(.144,.049),(.199,.127),(.206,.117),(.153,.046)],
                IRON,(10,6,4)[m.lod])
        for y in BOTH:
            m.bar((.228*t,.091+y*.12,.201),(.228*t,.091,.492),.006,OAK,4)
    if m.lod<2:
        for i in range(3):
            m.box((i*.193-.351,-.127,.059),(.178,.151,.118),BOARD)
            m.box((i*.193-.351,-.127,.121),(.15,.128,.018),CLAY)
        m.lathe((.341,-.139,0),[(0,.086),(.231,.022),(.239,.011)],WHITE,9)


@prop('Bell',(.427,.427,.499))
def bell(m):
    m.lathe((0,0,0),[(.045,.211),(.104,.152),(.291,.103),(.344,.057)],IRON,(15,8,4)[m.lod])
    m.ring((0,0,.39),.057,.078,.049,OAK,(10,6,4)[m.lod],FRONT)
    m.bar((0,0,0),(0,0,.071),.029,IRON,6)


@prop('Chest',(.963,.52,.57))
def chest(m):
    m.box((0,0,.222),(.933,.488,.444),BOARD)
    m.box((0,0,.51),(.963,.52,.128),OAK)
    if m.lod<2:
        for d in BOTH:
            m.box((d*.348,0,.301),(.056,.548,.566),IRON)
        m.box((0,-.269,.434),(.087,.033,.183),IRON)


@prop('Blocks',(.984,.46,.583))
def blocks(m):
    m.box((0,0,.162),(.945,.439,.324),STONE)
    m.box((-.137,0,.451),(.577,.41,.254),STONE,rz(.046))
    if m.lod<2:
        for i in range(4):
            m.box((.25+.041*i,-.083+.052*sin(i),.354),(.078,.06,.06),STONE,rz(i*.54))
@prop('Sherds',(.678,.455,.047),limits=(320,148,40))
def sherds(m):
    """Фрагменты венчика и брюшка. Светлый скол обращён вверх, толщины 6–10 мм."""
    chips=[(-.144,.083,.167,1.04,.126),(.087,-.049,.128,.826,-.216),
           (.203,.129,.114,.558,.835),(-.203,-.112,.088,1.142,-.63),
           (.032,.164,.109,.671,1.684),(.238,-.112,.113,.493,2.38),
           (-.025,-.159,.088,.578,2.826)]
    for i,(x,y,r,a,theta) in enumerate(chips[:(7,5,3)[m.lod]]):
        n=(4,2,1)[m.lod]
        rows=[]
        for j in range(n+1):
            t=(j/n-.5)*a
            z=r*(1-cos(t))
            u=r*sin(t)
            v=.043+.014*sin(j*.47+i*3)
            row=[(u,-v,z),(u+.004,v,z+.011),(u+.004,v,z+.018),(u,-v,z+.009)]
            if i==0 and m.lod<2:
                row[2:3]=[(u+.004,v+.001,z+.022),(u+.004,v-.009,z+.022),(u+.004,v-.011,z+.018)]
            rows.append(row)
        m.add(moved(loft(rows),(x,y,.0),rz(theta)),CLAY,0,wet=.18+.06*i,age=.14+.095*i)
