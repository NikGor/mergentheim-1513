"""Quartalskirchlein I/III. Внутренние оси от западного входа к востоку, к северу и вверх."""
from math import cos,sin,pi
from pathlib import Path
from random import Random
import sys
import bpy
from mathutils import Matrix,Vector as V

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'stadtbefestigung')]
from mesh import Batch,STONE,CUT,TILE,IRON,OAK,BOARD,X,Y,Z,SWATCH
from parts import Wall,arc
from masonry import glass,surround

NAME='Friedhofskapelle'
LIME='Lime_Rubble'
SWATCH.update(Glass='405055',Shingle='776952')
# Контур L70. У двух плеч восточной грани разные длины.
W=2.33
E=10.30
H=4.47
RIDGE=7.51
WALL=[(0,-W),(8.03,-W),(E,-.88),(E,.88),(7.63,W),(0,W)]
TURN=Matrix.Rotation(pi/2,4,'Z')
ENTRY=Wall((0,0),(0,-1),.69)
EAST=Wall((E,0),(E,1),.63)
DOOR=(.571,.012,1.56,.571)
LIGHT=(.443,1.44,2.978,.728)


def block(b,w,profile,d1,d2,key,grain=None):
    b.solid(*[[w.p(x,h,d) for x,h in profile] for d in (d1,d2)],key,grain)


def plain(b,w,l,r,h,z,d1,d2,key,grain=None):
    block(b,w,[(l,h),(r,h),(r,z),(l,z)],d1,d2,key,grain)


def lime(p):
    # Побелка держится под карнизом, обнажает бут у подошвы и водосброса.
    u,v,h=p.y,-p.x,p.z
    foot=max(0.,min(1.,(1.37-h+.12*cos(5.3*u-3.5*v))/.94))
    wear=.085*sin(2.12*u+2.6*v+1.01*h)+.047*cos(3*u-3.5*h)
    return .51*foot,.083+.49*foot,max(.12,min(.96,.757+wear-.422*foot))


def walls(b,lod):
    # Непрерывная лента до -1,60. Свет окна и вход разомкнуты на всю толщину.
    b.solid(*[[(x,y,h) for x,y in WALL] for h in (-1.6,-.024)],STONE)
    for i,(p,q) in enumerate(zip(WALL,WALL[1:]+WALL[:1])):
        wall=Wall(p,q,.64)
        if i not in (2,5):
            plain(b,wall,0,wall.n,-.031,.54,-.035,.64,STONE)
            plain(b,wall,0,wall.n,.54,H,0,.64,LIME)
            if not lod:
                plain(b,wall,0,wall.n,.492,.566,-.058,.01,CUT)
            continue
        w,span,hole=(ENTRY,W,DOOR) if i==5 else (EAST,.88,LIGHT)
        a,h,z,rise=hole
        if w==EAST:
            plain(b,w,-span,span,-.03,.54,-.035,.65,STONE)
            plain(b,w,-span,span,.54,h,0,.65,LIME)
        for side in (-1,1):
            l,r=sorted((side*a,side*span))
            if w==ENTRY:
                plain(b,w,l,r,-.029,.54,-.035,.65,STONE)
            plain(b,w,l,r,max(.54,h),H,0,.65,LIME)
            curve=arc(0,a,rise,z,side,0)
            for (x,k),(u,v) in zip(curve,curve[1:]):
                block(b,w,[(x,k),(u,v),(u,H),(x,H)],0,.65,LIME)
    block(b,ENTRY,[(-W,H),(W,H),(0,RIDGE)],0,.49,LIME)


def port(b,lod):
    a,h,z,rise=DOOR
    w=ENTRY
    # Отдельные клинья. Внутреннее ребро переходит в скос у четверти.
    rng=Random(1238)
    for side in (-1,1):
        for i in range(5):
            l,r=sorted((side*(a-.014),side*(a+rng.uniform(.203,.257))))
            plain(b,w,l,r,h+i*(z-h)/5+.002,h+(i+1)*(z-h)/5-.002,-.092,.32,CUT)
    for j in range(11):
        extra=.044 if j==5 else rng.uniform(-.009,.013)
        def ring(t):
            return [w.p(r*cos(t),z+r*sin(t),d) for r,d in
                    ((a-.014,.36),(a-.014,-.044),(a+.018,-.095-extra),
                     (a+.221+extra,-.095-extra),(a+.242+extra,-.056),(a+.242+extra,.07))]
        b.solid(ring((j+.012)*pi/11),ring((j+.988)*pi/11),CUT)
    b.box((-.29,.38),(-.794,.794),(-.18,.012),CUT)
    for i in range(7):
        l=-a+2*a*i/7
        r=l+2*a/7
        def top(x):return z+max(0.,a*a-x*x)**.5
        block(b,w,[(l,h),(r,h),(r,top(r)),(l,top(l))],.261,.337,OAK,Z)
        if not lod:
            block(b,w,[(l+.004,h),(r-.004,h),(r-.004,top(r)),(l+.004,top(l))],
                  rng.uniform(.224,.244),.263,OAK,Z)
    for k in (.4,1.397):
        plain(b,w,-.614,.076,k-.027,k+.027,.193,.227,IRON)
        if lod:continue
        for t in (-.465,-.315,-.097,.04):
            b.rod(w.p(t,k,.196),w.p(t,k,.174),.017,IRON,6,.012)
        for s in (-1,1):
            b.beam(w.p(-.082,k,.204),w.p(.074,k+s*.077,.204),.032,.023,IRON)
        b.rod(w.p(-.545,k-.079,.201),w.p(-.545,k+.079,.201),.034,IRON,8)
    plain(b,w,.302,.436,.808,1.07,.186,.234,IRON)
    if not lod:
        b.rod(w.p(.373,.988,.207),w.p(.373,.988,.121),.029,IRON,8)
        ring_handle(b,w,.373,.913,.129,.072)
        b.stain([w.p(x,k,-.004) for x,k in ((.857,.49),(1.54,.49),(1.54,1.53),(.857,1.53))],8)


def ring_handle(b,w,t,h,d,r):
    loop=[w.p(t+r*cos(i*pi/8),h+r*sin(i*pi/8),d) for i in range(16)]
    for p,q in zip(loop,loop[1:]+loop[:1]):b.rod(p,q,.009,IRON,5)


def lancet(b,lod):
    a,h,z,rise=LIGHT
    surround(b,EAST,a,h,z,rise,'anna',lod,False)
    arch=arc(0,a,rise,z,1,0)+arc(0,a,rise,z,-1,0)[-2::-1]
    loop=[(-a,h),(a,h)]+arch
    b.add([EAST.p(t,k,.417) for t,k in loop],[tuple(range(len(loop)))],'Glass')
    if not lod:
        glass(b,EAST,a-.064,h,z,rise,'east')
        for k in (1.783,2.438,2.973):
            b.rod(EAST.p(-a,k,.369),EAST.p(a,k,.369),.013,IRON,7)
        for side,length in [(-1,.74),(1,.42)]:
            x=side*.51
            b.stain([EAST.p(t,q,-.004) for t,q in
                     ((x-.17,1.34-length),(x+.17,1.34-length),(x+.17,1.34),(x-.17,1.34))])


def corner_stones(b):
    rng=Random(1359)
    for i,(x,y) in enumerate(WALL):
        p,q=WALL[i-1],WALL[(i+1)%6]
        w,v=Wall(p,(x,y),.51),Wall((x,y),q,.51)
        h=.556
        for k in range(12):
            z=min(H,h+rng.uniform(.26,.401))
            if rng.random()>.19:
                for wall,m,s in [(w,w.n,-1),(v,0,1)]:
                    a=rng.uniform(.31,.445) if (s==1)==bool(k%2) else rng.uniform(.18,.284)
                    l,r=sorted((m,m+s*a))
                    cut=rng.uniform(.009,.027)
                    block(b,wall,[(l,h+.004),(r,h+.011),(r,z-.028),(r-.024,z-.003),
                                  (l+.025,z-.003),(l,z-.023)],-cut,.032,CUT)
            h=z
            if H-h<.06:break


def frame(b):
    # Учебная разборка. Затяжка на двух лежнях, пары на затяжках,
    # в восточной части диагональные ноги до плеч граней.
    for s in (-1,1):
        b.beam((.27,s*2.045,H+.075),(7.59,s*2.045,H+.075),.20,.15,OAK)
    for k in range(9):
        x=.56+k*.89
        b.beam((x,-2.04,H+.25),(x,2.04,H+.25),.174,.20,OAK)
        for s in (-1,1):
            b.beam((x,s*2.005,H+.288),(x,0,RIDGE-.127),.148,.176,OAK)
        b.beam((x+.12,-.908,6.195),(x+.12,.908,6.195),.12,.128,OAK)
    for x,y in WALL[1:-1]:
        b.beam((x-.184,y*.92,H+.31),(7.68,0,RIDGE-.126),.144,.184,OAK)


def roof(b,lod):
    z=H-.28*(RIDGE-H)/W
    rim=[(-.213,-2.61,z),(8.121,-2.61,z),(10.58,-1.031,z),
         (10.58,1.051,z),(7.702,2.61,z),(-.213,2.61,z)]
    head=(-.213,0,RIDGE)
    joint=(7.68,0,RIDGE)
    rng=Random(1456)
    for i,(p,q) in enumerate(zip(rim,rim[1:])):
        poly=[p,q,joint]+([head] if i==0 else [])
        if i==4:poly=[p,q,head,joint]
        b.tone=.78
        b.solid(poly,[V(u)+.132*Z for u in poly],TILE,age=1.)
        b.tone=None
        if lod==2:continue
        b.beam(V(p)-Z*.045,V(q)-Z*.045,.096,.135,OAK)
        if lod:continue
        # Сдвиг отдельных плиток по линии свеса и подрубка двух уголков.
        a,d=V(p),V(q)
        e=(d-a).normalized()
        n=Z.cross(e)
        skew=V(joint)-a
        up=n+Z*skew.z/skew.dot(n)
        count=round((d-a).length/.171)
        step=(d-a).length/count
        for j in range(count):
            edge=a+e*j*step+Z*.137-up*rng.uniform(.012,.036)
            skin=[edge+e*t+up*f for t,f in ((0,.115),(0,.037),(.032,0),(step-.032,0),
                                        (step,.037),(step,.115))]
            b.tone=rng.uniform(.78,1.13)
            b.solid([u-.048*Z for u in skin],skin,TILE,age=1.)
        b.tone=None
    if lod==2:return
    for p,q in [(head,joint)]+[(r,joint) for r in rim[1:-1]]:
        a,d=V(p)+Z*.154,V(q)+Z*.154
        count=1 if lod else round((d-a).length/.393)
        for j in range(count):
            b.rod(a.lerp(d,j/count),a.lerp(d,(j+1)/count),.117,TILE,7,.092)
    for s in (-1,1):
        b.beam((-.154,s*2.606,z-.059),(-.154,0,RIDGE-.059),.126,.148,OAK)
    b.rod((.28,0,RIDGE+.11),(.28,0,RIDGE+.869),.026,IRON,6)
    b.rod((.28,-.228,RIDGE+.658),(.28,.228,RIDGE+.658),.023,IRON,6)


def tools(b):
    # Плечевые носилки на двух козлах. Под каждой парой ручек два упора.
    for x in (4.698,5.864):
        for s in (-1,1):
            b.beam((x,-3.601+s*.433,-.095),(x,-3.601+s*.241,.67),.081,.087,OAK)
        b.beam((x,-4.022,.64),(x,-3.18,.64),.106,.084,OAK)
        b.beam((x,-3.99,.186),(x,-3.213,.186),.074,.058,OAK)
    for s in (-1,1):
        y=-3.601+s*.304
        b.rod((4.006,y,.729),(6.592,y,.729),.056,OAK,9,.048)
        for x in (4.485,6.051):
            b.rod((x,y,.729),(x,y,.957),.027,OAK,7)
        b.rod((4.455,y,.958),(6.084,y,.958),.026,OAK,7)
    for j in range(9):
        x=4.544+j*.159
        b.box((x,x+.153),(-3.941,-3.26),(.778,.811),BOARD,Y)
    # Две заступные лопаты. Тонкая тёмная полоса по краю дубового полотна.
    for x,y,s in ((3.994,-2.807,-.068),(4.367,-2.725,.044)):
        foot=V((x,y,-.066))
        def p(u,v,h):return foot+V((u+s*h,v+.248*h,h))
        profile=[(-.138,.356),(-.15,.122),(-.087,.026),(0,0),(.106,.044),(.143,.118),(.141,.356)]
        b.solid(*[[p(u,d,h) for u,h in profile] for d in (-.023,.022)],OAK,Z)
        for j in range(1,5):
            u,h=profile[j]
            v,z=profile[j+1]
            b.solid(*[[p(t,d,k) for t,k in ((u,h),(v,z),(v,z+.046),(u,h+.046))] for d in (-.031,.028)],IRON)
        b.rod(p(0,-.013,.157),p(0,0,1.486),.033,OAK,9,.024)
        b.beam(p(-.119,0,1.475),p(.119,0,1.475),.047,.048,OAK)
        b.rod(p(0,-.017,.292),p(0,-.017,.396),.038,IRON,7)
    # Подвес под короткой консолью, гранёный фонарь с колпаком.
    x,y=6.135,-4.32
    b.rod((x,y,1.783),(x,y,1.99),.096,'Glass',6)
    for z in (1.77,1.991):
        b.rod((x,y,z),(x,y,z+.031),.116,IRON,6)
    for k in range(6):
        u,v=x+.096*cos(pi*k/3),y+.096*sin(pi*k/3)
        b.rod((u,v,1.787),(u,v,2.002),.008,IRON,4)
    b.rod((x,y,2.022),(x,y,2.109),.122,IRON,6,.037)
    b.rod((x,y,2.10),(x,y,2.302),.011,IRON,5)
    b.rod((x,y+.016,2.302),(x,-4.448,2.302),.016,IRON,6)


def shed(b,lod):
    a,d=.415,3.719
    def roofline(y):return 3.458+.426*(y+W)
    b.box((a,d),(-4.52,-2.31),(-.54,.19),STONE)
    b.box((a,d),(-4.48,-2.32),(.19,2.402),OAK)
    for x in (a+.06,d-.07,6.536):
        b.box((x-.112,x+.112),(-4.602,-4.38),(-.32,.132),CUT)
        b.beam((x,-4.49,.129),(x,-4.49,2.242),.159,.164,OAK,Z.cross(Y))
    b.beam((.192,-4.49,2.227),(6.831,-4.49,2.227),.174,.186,OAK)
    skin=[(x,y,roofline(y)) for x,y in ((.126,-4.832),(6.84,-4.832),(6.84,-2.289),(.126,-2.289))]
    b.solid([V(p)-Z*.081 for p in skin],skin,'Shingle' if lod<2 else OAK,Y+Z*.426)
    if lod==2:return
    for x in (a,d):
        edge=[(x,y,h) for y,h in ((-4.49,2.34),(-W,2.34),(-W,3.411),(-4.49,2.477))]
        b.solid(edge,[V(p)+X*.07 for p in edge],OAK)
    for j in range(10):
        x=.244+j*.717
        b.beam((x,-4.784,roofline(-4.784)-.159),(x,-2.257,3.332),.122,.151,OAK)
    for x,t in ((6.536,-1),(d-.07,1)):
        b.beam((x,-4.49,1.572),(x+t*.657,-4.49,2.22),.121,.13,OAK)
        b.beam((x,-4.49,1.717),(x,-3.752,2.706),.137,.128,OAK)
    b.box((1.118,2.322),(-4.758,-4.492),(-.18,.015),CUT)
    b.box((1.117,2.323),(-4.594,-4.467),(1.803,1.967),OAK,X)
    for x in (1.192,2.248):
        b.beam((x,-4.544,.012),(x,-4.544,1.879),.142,.136,OAK,X)
    if lod:return
    rng=Random(1491)
    # Старые дощечки дранки нависают над обрешёткой. Вода стекает с торцов.
    for j in range(41):
        x=.126+j*.1636
        y=-4.832-rng.uniform(.012,.065)
        top=[(u,v,roofline(v)+.009) for u,v in
             ((x,y+.019),(x+.012,y),(x+.145,y+.002),(x+.16,y+.013),(x+.16,-4.65),(x,-4.65))]
        b.tone=rng.uniform(.71,1.14)
        b.solid([V(p)-Z*.045 for p in top],top,'Shingle',Y+Z*.426)
    b.tone=None
    for x in (a,d):
        for j in range(11):
            y=-4.5+j*.199
            h=.187+rng.uniform(-.031,.022)
            b.box((x-.036,x+.084),(y,y+.192),(h,roofline(y)-.091),OAK,Z)
    for l,r,n in [(a+.117,1.119,3),(1.265,2.175,5),(2.322,d-.15,6)]:
        door=l==1.265
        for j in range(n):
            x=l+(r-l)*j/n
            y=-4.512 if door else rng.uniform(-4.589,-4.563)
            b.box((x,x+(r-l)/n-.006),(y,-4.465),(.018 if door else .192,1.807 if door else 2.163),BOARD if door else OAK,Z)
    for h in (.298,1.489):
        b.box((1.201,1.699),(-4.538,-4.504),(h,h+.044),IRON)
    b.box((1.998,2.208),(-4.547,-4.501),(.804,.87),IRON)
    b.box((2.043,2.125),(-4.536,-4.512),(.741,.978),IRON)
    for h in (.32,1.51,.839):
        for x in ((1.302,1.443,1.596) if h!=.839 else (2.065,2.163)):
            b.rod((x,-4.539,h),(x,-4.561,h),.017,IRON,6,.012)
    for x in (a+.06,d-.07,6.536):
        b.rod((x,-4.48,2.212),(x,-4.608,2.212),.025,OAK,7)
    for j in range(3):
        x=2.645+j*.177
        b.box((x,x+.146),(-4.596,-4.55),(1.139,1.514),'Glass')
    for h in (1.096,1.51):
        b.box((2.555,3.222),(-4.646,-4.563),(h,h+.059),OAK,X)
    tools(b)


def mass(b,col):
    b.solid(*[[(x,y,h) for x,y in WALL] for h in (-1.6,H)],LIME)
    if col:
        b.box((.415,3.719),(-4.52,-2.31),(-.37,2.411),OAK)
        b.box((6.433,6.642),(-4.602,-4.38),(-.37,2.307),OAK)
        b.box((4.021,6.548),(-4.033,-3.159),(-.24,.947),OAK)
        b.box((-.29,.0),(-.794,.794),(-.31,.012),CUT)
        b.box((1.118,2.322),(-4.758,-4.483),(-.32,.015),CUT)
        return
    block(b,ENTRY,[(-W,H),(W,H),(0,RIDGE)],0,.42,LIME)
    for w,(a,h,z,rise) in ((ENTRY,DOOR),(EAST,LIGHT)):
        block(b,w,[(-a,h),(a,h),(a,z),(0,z+rise),(-a,z)],-.043,.083,OAK)
    roof(b,2)
    shed(b,2)
    b.tags=[(STONE if k==CUT else k,g,t) for k,g,t in b.tags]


def assembly():
    scene=bpy.context.scene
    scene.name=NAME+' | 1513'
    scene.unit_settings.system='METRIC'
    scene.use_fake_user=True
    scene.frame_start=1
    scene.frame_end=61
    scene.timeline_markers.new('01 · Остов',frame=1)
    scene.timeline_markers.new('61 · Разборка',frame=61)
    for name,build,delta in [('Hall',lambda b:walls(b,0),(0,0,0)),
                             ('West',lambda b:port(b,0),(-2.2,0,0)),
                             ('Light',lambda b:lancet(b,0),(2.2,0,0)),
                             ('Tie',frame,(0,0,2.1)),('Cover',lambda b:roof(b,0),(0,0,6.8)),
                             ('Sexton',lambda b:shed(b,0),(0,-3.6,0))]:
        b=Batch('Study_'+name,'Study_'+name,TURN)
        build(b)
        ob=b.finish()
        ob.keyframe_insert('location',frame=1)
        ob.location=TURN@V(delta)
        ob.keyframe_insert('location',frame=61)
    scene.frame_set(1)


def build(dest):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assembly()
    scene=bpy.data.scenes.new(NAME)
    bpy.context.window.scene=scene
    scene.unit_settings.system='METRIC'
    anchor=bpy.data.objects.new('ANCHOR_place__sexton',None)
    scene.collection.objects.link(anchor)
    anchor.location=TURN@V((1.72,-4.594,.015))
    anchor.empty_display_size=.15
    for lod in (0,1,2,-1):
        col=lod<0
        layer='COL' if col else 'LOD'+str(lod)
        b=Batch(NAME+'_Shell_'+layer,'Chapel_'+layer,TURN)
        if lod in (0,1):
            walls(b,lod)
            port(b,lod)
            lancet(b,lod)
            roof(b,lod)
            shed(b,lod)
            if not lod:corner_stones(b)
        else:mass(b,col)
        for i,(mat,_,_) in enumerate(b.tags):
            if mat==LIME:b.paints[i]=lime
        ob=b.finish()
        if not col:
            # Внешний дуб выгорел. Утварь под навесом сохраняет тёплый цвет.
            piece=ob.data.uv_layers['Piece'].data
            wear=ob.data.color_attributes['Wear'].data
            for polygon,(mat,grain,_) in zip(ob.data.polygons,b.tags):
                if mat!=OAK or polygon.center.x<4.43 or grain is None:continue
                for j in polygon.loop_indices:
                    piece[j].uv.y+=4.
                    wear[j].color[3]=.81
        if col:
            ob.name='COL_'+NAME
            ob.data.materials.clear()
            ob.display_type='WIRE'
        ob.hide_set(lod!=0)
        ob.hide_render=lod!=0
        print(ob.name,len(ob.data.loop_triangles),[m.name for m in ob.data.materials])
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


if __name__=='__main__':build(Path(sys.argv[-1]))
