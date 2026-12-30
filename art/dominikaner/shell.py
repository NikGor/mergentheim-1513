"""Игровая сцена из кадра 1, в той же системе U,V,H, что и разборка."""
import json
from math import cos, sin, pi
from pathlib import Path
from random import Random
import sys
import bpy
from mathutils import Matrix,Vector

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'kirchen'),str(HERE.parent/'stadtbefestigung')]
import setting as c
from campus import transform
from siting import Site
from mesh import Batch,STONE,CUT,TILE,IRON,OAK,BOARD,Z,SWATCH
from parts import Wall,arc
from masonry import surround,glass

SWATCH['Glass']='3c4140'
WASH='Lime_Rubble'
OPEN={'Gate_00','Wing0_02','Wing2_03','CloisterWall0_00','CloisterWall2_00'}
BLOCKED={'Upper2_02','WingPantry_00'}
SITE=Site(c)


def weather(p,coat):
    # После поворота Blender X = -V, Y = U. Грязь следует за грунтом.
    u,v=p.y,-p.x
    foot=max(0.,min(1.,1.-(p.z-.022*u+.025*v+.18)/1.22))
    wet=.22 if v>3 else .05
    return .69*foot,wet+.70*foot,max(0.,min(1.,coat+.11*sin(.86*u+v+p.z)-.48*foot))


def gate_wash(b,pts):
    # Белая свежая известь поверх старой. Внизу видны рваные островки бута.
    from math import ceil
    y0,y1=min(p[1] for p in pts),max(p[1] for p in pts)
    z0,z1=min(p[2] for p in pts),max(p[2] for p in pts)
    if z1-z0<.01 or y1-y0<.01:return False
    n,m=ceil((y1-y0)/.56),ceil((z1-z0)/.46)
    vs=[(10.4,y1+(y0-y1)*u/n,z0+(z1-z0)*v/m) for v in range(m+1) for u in range(n+1)]
    ids=[v*(n+1)+u for v in range(m) for u in range(n)]
    start=len(b.faces)
    b.add(vs,[(i,i+1,i+n+2,i+n+1) for i in ids],WASH,age=.23)
    def paint(p):
        y,z=-p.x,p.z
        foot=max(0.,min(1.,(1.86-z+.18*sin(y*3.1))/.88))
        wear=.112*sin(3.63*y+1.3*z)+.071*sin(2.4*y-4.3*z)+.055*cos(7*y+5*z)
        gutter=max(0.,1.-abs(y+22.72)*2.1)*max(0.,1.-abs(z-1.66)*.85)
        return .72*foot,.38*foot+gutter*.27,max(.12,min(.99,.74+wear-.42*foot-gutter*.16))
    for k in range(start,len(b.faces)):b.paints[k]=paint
    return True


def patina(b,lights):
    rng=Random(1498)
    for key,(p,dx,dy,a,h,z,rise,kind) in lights.items():
        if not key.startswith(('Wing0_', 'Upper0_', 'WingPantry_', 'Wing1_', 'WingRef_')) or kind=='portal':continue
        w=Wall(p,(p[0]+dx,p[1]+dy),0)
        if rng.random()<.5:continue
        for side in rng.choice(((-1,),(1,),(-1,1))):
            t=side*(a+rng.uniform(-.018,.081))
            width=rng.uniform(.1,.34)
            high=h-.1
            low=high-rng.uniform(.3,1.67)
            b.soot=rng.uniform(.0,.37)
            b.stain([w.p(t+u,v,-.003) for u,v in ((-width,low),(width,low),(width,high),(-width,high))],13)
        b.soot=0.
    for y,h,cell,width in ((-22.76,1.65,8,.49),(-17.4,1.48,13,.44),(-18.86,1.62,8,.42),
                           (-21.93,1.28,13,.56),(-13.97,1.18,13,.37),(-12.9,1.77,8,.28)):
        b.stain([(10.397,y+u,z) for u,z in ((width,h-.73),(-width,h-.73),(-width,h),(width,h))],cell)


def flashing(b):
    # Верх старой черепицы совпадает по обоим скатам. Лишь прерывистое
    # уплотнение раствором по краям, без прямой светлой ленты на дне.
    rng=Random(1496)
    for s in (-1,1):
        a=Vector((14.955+s*3.86,-24.20,8.38))
        d=Vector((14.955,-24.2-3.87*6.165/5.64,12.25))
        def knot(t):
            p=a.lerp(d,t)
            return [p+Vector((0,-w,.009+max(0.,w)*5.64/6.165)) for w in
                    (-rng.uniform(.016,.043),rng.uniform(.022,.051))]
        for j in range(23):
            if rng.random()<.19:continue
            l,r=knot((j+.04)/23),knot((j+rng.uniform(.74,1.))/23)
            b.tone=rng.uniform(.72,.86)
            b.wet=.45
            pts=l+r
            b.add(pts,[(2,3,1,0) if s==1 else (0,1,3,2)],CUT,age=.84)
        b.tone=None
        b.wet=0.


def kitchen(b):
    # Профиль колоды из art/geraete/handwerk.py, anvil. Без оправки,
    # со щепой от последней рубки. Положение рядом с лежнями Wood.
    rng=Random(1451)
    x,y=8.06,-32.64
    foot=SITE.height(x,y)
    for h,z,r,t in [(-.083,.141,.207,.196),(.141,.554,.196,.165),(.554,.584,.165,.158)]:
        b.rod((x,y,foot+h),(x,y,foot+z),r,OAK,13,t)
    for i in range(17):
        u,v=x+rng.uniform(-.51,.64),y+rng.uniform(-.71,.66)
        h=SITE.height(u,v)+.007
        b.beam((u,v,h),(u+.12*cos(i),v+.12*sin(i),h+.011),rng.uniform(.012,.036),.017,BOARD)
    # Скат кухни обращён к югу. От угла щипца короткий настенный лоток
    # ведёт к бочке. Поднятые щёки выступают выше дна.
    route=[(13.34,-36.82,7.99),(10.16,-36.82,7.86),(9.71,-36.48,7.74),(9.71,-28.68,6.56)]
    for p,q in zip(route,route[1:]):
        side=(Vector(q)-Vector(p)).cross(Z).normalized()
        for v in (-.127,0,.127):
            offset=side*v+Z*(.07 if v else 0)
            b.beam(Vector(p)+offset,Vector(q)+offset,.044 if v else .26,.175 if v else .042,OAK)
    for y in (-36.14,-33.16,-30.,-28.85):
        z=6.56+(-28.68-y)*1.18/7.8
        b.beam((10.52,y,z-.076),(9.53,y,z-.076),.125,.115,OAK)
        b.beam((10.44,y,z-.74),(9.76,y,z-.125),.095,.11,OAK)


def beds(b):
    # Двенадцать приподнятых гряд. Поперёк четыре гребня, между ними
    # неровные борозды. Листья выходят из земли под разными углами.
    rng=Random(151307)
    nx,ny=21,8
    for i,(x,y,r,d) in enumerate(c.BEDS):
        a,c0,f,g=[SITE.height(u,v) for u,v in ((x,y),(r,y),(x,d),(r,d))]
        def soil(t,s):
            base=(a*(1-t)+c0*t)*(1-s)+(f*(1-t)+g*t)*s
            return Vector((x+(r-x)*t-73,y+(d-y)*s+12,base+.24))
        pts=[]
        for j in range(ny+1):
            for k in range(nx+1):
                level=.068*(j%2)-(.058 if k in (0,nx) else 0)+rng.uniform(-.027,.023)
                pts.append(soil(k/nx,j/ny)+Z*level)
        faces=[]
        for j in range(ny):
            for k in range(nx):
                n=j*(nx+1)+k
                faces.extend(((n,n+1,n+nx+2),(n,n+nx+2,n+nx+1)))
        rim=[0,nx,len(pts)-1,len(pts)-nx-1,0]
        for p,q in zip(rim,rim[1:]):
            step=1 if abs(q-p)==nx else nx+1
            if q<p:step=-step
            for n in range(p,q,step):
                faces.append((n,len(pts),len(pts)+1,n+step))
                pts.extend([pts[n]-Z*.42,pts[n+step]-Z*.42])
        b.tone=rng.uniform(.69,.78)
        b.soot=rng.uniform(.19,.32)
        b.wet=.57
        b.add(pts,faces,'Earth')
        b.soot=b.wet=0.
        b.tone=None
        cell=(14,7,15,14,7,14,15,7,14,15,7,14)[i]
        for row in range(4):
            for k in range(nx):
                foot=soil((k+rng.uniform(.31,.69))/nx,(row+rng.uniform(.38,.62))/4)+Z*.014
                size=rng.uniform(.75,1.22)
                start=rng.uniform(0,2*pi)
                for j in range(3):
                    a0=start+j*2.094
                    direction=Vector((cos(a0),sin(a0),0))
                    side=direction.cross(Z)*size*(.24 if cell==14 else .214)
                    tip=foot+size*(direction*(.22 if cell==14 else .135)+Z*
                                   (.17+.05*j if cell==14 else .48 if cell==15 else .38))
                    b.leaves[len(b.faces)]=cell
                    b.add([foot-side,foot+side,tip+side,tip-side],[(0,1,2,3)],'Foliage')


def sward(src):
    # Отдельная декоративная поверхность по образцу WestGrass. Капсула
    # по-прежнему идёт по исходному грунту. Высота дернины 21 мм.
    tris=json.loads(src.with_name('sod.json').read_text())
    scene=bpy.data.scenes.new('FriaryGarden')
    bpy.context.window.scene=scene
    b=Batch('FriaryGarden_LOD0','Garden_LOD0',Matrix.Translation((0,0,-1.5)))
    b.leaves={}
    for tri in tris:
        b.add([(x-73,y+12,z+.021) for x,y,z in tri],[(0,1,2)],'Grass')
    beds(b)
    ob=b.finish()
    plant_uv(ob,b)
    uv=ob.data.uv_layers[0].data
    for i in range(len(tris)):
        for j in ob.data.polygons[i].loop_indices:
            p=b.pts[ob.data.loops[j].vertex_index]
            uv[j].uv=p.x,p.y
    print(ob.name,len(ob.data.loop_triangles))


def envelope(b,items,lights,lod):
    walls={k.split('_')[0]:(row[2],-row[1],0) for k,row in lights.items()}
    for key,item in items.items():
        group=int(item['group'][:2])
        if group in (4,5,9,12) or key.startswith(('Bed','Arch_', 'GardenStep','Tree','GardenLeft','GardenRight','Fence','Enclosure')):continue
        if key=='Gate_Base' or key.startswith('Gutter'):continue
        pts,faces=item['pts'],item['tri']
        tag=key.split('_')[0]
        material={'masonry':WASH,'cut':CUT,'foot':STONE,'cover':TILE,'oak':OAK,'garden':'Earth'}[item['role']]
        if key.startswith('Cross') or 'Strap' in key:material=IRON
        if 'Board' in key:material=BOARD
        tracery=any(a in key for a in ('_Eye','_Light','_Post','FrontCircle'))
        if lod and (tracery or key.endswith(('_Lip','_Cap0','_Cap1')) or 'Strap' in key
                    or key.startswith(('Gutter','Coping'))):continue
        if not lod and tag in ('Wing0','Upper0') and key.endswith(('_Pier','_End','_Head','_Apron')):
            if gate_wash(b,pts):continue
        if lod and 'Board' in key:
            faces=[f for f in faces if all(abs(pts[i][1]-min(v[1] for v in pts))<1e-4 for i in f)]
        if tag in walls and not tag.startswith(('Arc','CloisterWall','Gate')) and not key.startswith(('Wing0_02','Wing2_03','Wing0_Base','Wing2_Base')):
            normal=Vector(walls[tag])
            def visible(face):
                a,d,e=[Vector(pts[i]) for i in face]
                n=(d-a).cross(e-a).normalized()
                # На торцах уличной стены 72 см видимой перевязки.
                if tag in ('Wing1','Upper1') and n.x<-.99 and max(pts[i][0] for i in face)<10.401:return True
                if tag in ('WingEnd','UpperEnd') and n.x>.99 and min(pts[i][0] for i in face)>46.999:return True
                if tag=='Front' and abs(n.y)>.99 and abs(pts[face[0]][1])>7.799:return True
                # Сплошная кладка скрывает постели и задние стороны.
                if lod or key.endswith(('_Pier','_Head','_Haunch','_End','_Apron','_Base')):
                    return n.dot(normal)>.9
                return n.dot(normal)>-.9
            faces=[f for f in faces if visible(f)]
            if not faces:continue
        # На продольных лежнях фундамента скрыты низ и верх.
        if group==1 and not lod:
            faces=[f for f in faces if max(pts[j][2] for j in f)-min(pts[j][2] for j in f)>.001]
        if group==8 and not lod and not key.startswith('CloisterWall') and tag in walls and key.endswith(('_Haunch','_Pier','_End','_Head','_Apron')):
            normal=Vector(walls[tag])
            faces=[f for f in faces if abs((Vector(pts[f[1]])-Vector(pts[f[0]])).cross(
                Vector(pts[f[2]])-Vector(pts[f[0]])).normalized().dot(normal))>.9]
        if lod and group==8:
            if key.startswith('CloisterWall'):continue
            if tag in walls:
                normal=Vector(walls[tag])
                faces=[f for f in faces if (Vector(pts[f[1]])-Vector(pts[f[0]])).cross(
                    Vector(pts[f[2]])-Vector(pts[f[0]])).normalized().dot(normal)>.9]
        old=tag in ('WingEnd','UpperEnd','Wing2','Upper2','ArcTop1','Wing1','Upper1','WingPantry','UpperPantry')
        fresh=tag in ('WingRef','UpperRef','ArcTop2') or key.startswith(('RefGable','RefReturn'))
        if fresh and material==WASH:material='Lime'
        start=len(b.faces)
        b.add(pts,faces,material,age=.83 if old else .29 if fresh else .59)
        if material==TILE:
            def tile_wear(p,valley=key.startswith('Valley')):
                return .02,.55 if valley else .04
            for i in range(start,len(b.faces)):
                b.paints[i]=tile_wear
                tone,shift,wet,_=b.pieces[i]
                center=sum((b.pts[j] for j in b.faces[i]),Vector())/len(b.faces[i])
                soot=max([0.]+[.76-.35*((center.y-x)**2+(center.x+y)**2)**.5 for x,y in
                                ((13.4,-31.45),(28.18,-29.3),(41.53,-14.35))])
                b.pieces[i]=(tone,shift,wet,soot)
        if material==WASH:
            for i in range(start,len(b.faces)):
                b.paints[i]=lambda p,f=.55 if old else .91:weather(p,f)


def panel(b,w,l,r,h,z,d,thick,mat,grain=None):
    b.solid(*[[w.p(t,k,q) for t,k in ((l,h),(r,h),(r,z),(l,z))]
              for q in (d,d+thick)],mat,grain)


def door(b,w,l,r,h,z,d,lod,hinge):
    panel(b,w,l,r,h,z,d+.014,.065,OAK,Z)
    if lod:return
    steps=round((r-l)/.17)
    for i in range(steps):
        panel(b,w,l+i*(r-l)/steps+.004,l+(i+1)*(r-l)/steps-.004,h,z,d,.023,BOARD,Z)
    for level in (h+.35,z-.32):
        a=l if hinge>0 else r
        tip=a+.79*(r-l)*hinge
        b.beam(w.p(a,level,d-.017),w.p(tip,level,d-.017),.04,.068,IRON)
        b.rod(w.p(a,level-.136,d-.02),w.p(a,level+.106,d-.02),.044,IRON,6)
        for f in (.3,.67,.95):
            u=a+(tip-a)*f
            b.rod(w.p(u,level,d-.05),w.p(u,level,d-.03),.021,IRON,5)
    b.eye(w.p((r if hinge>0 else l)-hinge*.135,h+.96,d-.058),.083,.066,.025,
          Vector((w.dy,-w.dx,0)),10,IRON)


def distant_light(b,w,a,h,z,rise,count):
    # На расстоянии остаются каменные стойки и вложенные арки.
    pitch=2*a/count
    def line(p,q,width):
        x,y=p
        u,v=q
        off=Vector((y-v,u-x)).normalized()*width
        b.add([w.p(t,k,-.043) for t,k in (Vector(p)-off,Vector(q)-off,Vector(q)+off,Vector(p)+off)],[(0,1,2,3)],CUT)
    for i in range(1,count):line((-a+pitch*i,h),(-a+pitch*i,z),.067)
    for i in range(count):
        for side in (-1,1):
            points=arc(-a+pitch*(i+.5),pitch*.5,.74*pitch,z,side,0)[::5]
            for p,q in zip(points,points[1:]):line(p,q,.055)
    radius=rise*.178
    for j in range(8):
        def point(i):return radius*cos(i*pi/4),z+rise*.58+radius*sin(i*pi/4)
        line(point(j),point(j+1),.048)


def thresholds(b):
    # Пять изношенных рядов на пологом подъёме у привратника.
    rng=Random(1486)
    for row in range(5):
        n=2+row%2
        a=7.49+.58*row
        for j in range(n):
            l=-21.37+1.94*j/n
            r=l+1.94/n
            outline=[(a+.011,l+.016),(a+.535,l+.009),(a+.57,l+.088),
                     (a+.57,r-.045),(a+.42,r-.012),(a+.025,r-.019)]
            lift=rng.uniform(.016,.039)
            ring=[(x,y,.43+.43*(x-7.5)/2.9+lift) for x,y in outline]
            b.solid([(x,y,z-.076) for x,y,z in ring],ring,CUT)
    for x,y,dx,dy,d in [(12.13,-20.97,-1,-.157,1.66),(45.47,-19.88,1,.161,1.47)]:
        w=Wall((x,y),(x+dx,y+dy),0)
        h=.935 if x<20 else 1.53
        door(b,w,0,d,h,h+1.98,-.026,0,-1)
        for t in (0,d-.13):
            panel(b,w,t,t+.13,h,h+1.98,.039,.084,OAK,Z)
    for i in range(120):
        x=rng.uniform(9.78,10.36)
        y=rng.uniform(-34.,-8.5)
        if -21.52<y<-19.26:continue
        z=SITE.height(x,y)
        h=rng.uniform(.11,.49)
        a=Vector((x,y,z-.045))
        for angle in (i,i+1.57):
            r=Vector((cos(angle),sin(angle),0))*h*.59
            leaf(b,a,r,h,12 if i%3 else 15)
    # Уступы с раздельными постелями между камнями архивольта.
    w=Wall((10.4,-20.4),(10.4,-21.4),0)
    for side in (-1,1):
        inside=arc(0,.855,1.24,3.06,side,.154)
        outside=arc(0,.855,1.24,3.06,side,.316)
        for i in range(10):
            ring=[]
            for curve,j,k in ((inside,i,i+1),(outside,i,i+1),(outside,i+1,i),(inside,i+1,i)):
                ring.append(Vector(curve[j]).lerp(Vector(curve[k]),.023))
            depth=rng.uniform(-.177,-.164)
            b.solid(*[[w.p(t,k,d) for t,k in ring] for d in (depth,-.135)],CUT)
        for j in range(7):
            h=.86+(3.06-.86)*j/7
            panel(b,w,*sorted((side*1.008,side*1.17)),h,h+.308,rng.uniform(-.18,-.165),.045,CUT)


def openings(b,lights,lod):
    for i,(key,(p,dx,dy,a,h,z,rise,kind)) in enumerate(lights.items()):
        if kind=='arc' or lod and key.startswith('CloisterWall'):continue
        w=Wall(p,(p[0]+dx,p[1]+dy),0)
        if rise and not lod and (kind=='portal' or key in ('FrontLight','N_00','N_01','N_02','N_03','C6_00')):
            surround(b,w,a,h,z,rise,'door' if kind=='portal' else 'west' if key=='FrontLight' else 'east',0,False)
        if key in OPEN:
            if key=='Gate_00':
                # Портал двора в высокой ограде открыт, как и проход в клуатр.
                for side in (-1,1):
                    q=w.p(a*side,h,.22)
                    leaf=Wall(q[:2],w.p((a+.24)*side,h,1.57)[:2],0)
                    door(b,leaf,0,1.31,.235,2.2,-.01,lod,1)
            continue
        if key in BLOCKED:
            panel(b,w,-a,a,h,z,-.022 if lod else .064,.23,STONE if key=='Upper2_02' else WASH)
            continue
        if kind=='portal':
            if lod:
                panel(b,w,-a,a,h,z,-.022,.03,OAK,Z)
            elif a>.8:
                for s in (-1,1):door(b,w,*sorted((s*.005,s*a)),h,z,.21,lod,-s)
            else:door(b,w,-a,a,h,z,.21,lod,1)
            if key=='Front_00':
                # Поле над перемычкой должно закрывать свет и в дальнем виде.
                crown=arc(0,a,rise,z,1,0)+arc(0,a,rise,z,-1,0)[-2::-1]
                b.add([w.p(t,k,-.025) for t,k in crown],[tuple(range(len(crown)))],CUT)
                continue
        if rise:
            light=kind=='light'
            depth=-.013 if lod else .417
            crown=arc(0,a,rise,z,1,0)+arc(0,a,rise,z,-1,0)[-2::-1]
            if light:crown=[(-a,h),(a,h)]+crown
            b.add([w.p(t,k,depth) for t,k in crown],[tuple(range(len(crown)))],'Glass' if light else OAK)
            if light and not lod:glass(b,w,a,h,z,rise,'east')
            if light and lod and a>.7:distant_light(b,w,a,h,z,rise,3 if key=='FrontLight' else 2)
            continue
        closed=i%5 in (0,3) and kind!='cross'
        if lod:
            b.add([w.p(t,k,-.01) for t,k in ((-a,h),(a,h),(a,z),(-a,z))],[(0,1,2,3)],OAK if closed else 'Glass')
            if kind=='cross':
                for l,r,low,top in ((-.061,.061,h,z),(-a,a,z-.49,z-.385)):
                    b.add([w.p(t,k,-.029 if r==a else -.034)
                           for t,k in ((l,low),(r,low),(r,top),(l,top))],[(0,1,2,3)],CUT)
            continue
        if kind!='cross':panel(b,w,-a,a,h,z,.225,.04,OAK if closed else 'Glass',Z if closed else None)
        if closed:
            for j in range(4):panel(b,w,-a+j*a/2+.005,-a+(j+1)*a/2-.005,h,z,.19,.04,BOARD,Z)
            for k in (h+.17,z-.19):panel(b,w,-a,a*.48,k,k+.046,.167,.026,IRON)
        elif kind=='cross':
            # Крестовина доходит до стекла, свинец проходит перед ним.
            panel(b,w,-a,a,h,z,.424,.04,'Glass')
            glass(b,w,a,h,z,0,'east')
        elif i%3==0:
            s=1 if i%2 else -1
            q=w.p(a*s,h,-.073)
            end=w.p(a*2.85*s,h,-.24)
            leaf=Wall(q[:2],end[:2],0)
            panel(b,leaf,0,leaf.n,h,z,0,.054,OAK,Z)
            for k in (h+.14,z-.19):panel(b,leaf,0,leaf.n*.79,k,k+.049,-.018,.09,IRON)
        else:
            for t in (-a*.46,a*.46):panel(b,w,t-.016,t+.016,h,z,.111,.032,IRON)


def cloister(b,lod):
    # Боковые стены сквозных сеней и тыльная плоскость прохода.
    for l,r in ((11.12,16.385),(36.795,46.28)):
        for y in (-21.45,-19.35):b.box((l,r),(y-.11,y+.11),(.65,4.63),WASH)
    for l,r,a,d in ((11.12,16.4,-21.45,-19.35),(36.79,46.28,-21.45,-19.35),
                    (16.4,36.79,-27,-24.12),(16.4,36.79,-12.,-7.8),
                    (16.4,19.26,-24.12,-12.),(33.7,36.79,-24.12,-12.)):
        b.box((l,r),(a,d),(4.44,4.64),BOARD)
        if lod:continue
        if r-l>d-a:
            for i in range(round((r-l)/1.23)):
                x=l+(i+.5)*(r-l)/round((r-l)/1.23)
                b.beam((x,a,4.36),(x,d,4.36),.17,.23)
        else:
            for i in range(10):
                y=a+.56+i*1.21
                b.beam((l,y,4.36),(r,y,4.36),.17,.23)
    if not lod:
        for x in (17.05,35.9):
            b.box((x-.14,x+.14),(-16.42,-14.5),(1.39,1.52),BOARD)
            for y in (-16.23,-14.7):b.box((x-.116,x+.116),(y-.085,y+.085),(.77,1.39),CUT)


def paths(b,collision=False):
    # Под каменными плитами та же непрерывная плоскость для капсулы.
    def strip(l,r,a,d,h,z):
        top=[(l,a,h),(r,a,z),(r,d,z),(l,d,h)]
        b.solid([(x,y,k-.56) for x,y,k in top],top,CUT)
    strip(7.5,10.4,-21.38,-19.42,.43,.86)
    strip(10.4,16.4,-21.38,-19.42,.86,.98)
    strip(16.4,36.8,-27,-7.8,.98,1.37)
    strip(36.8,47,-21.38,-19.42,1.37,1.47)
    strip(47,49,-21.38,-19.42,1.47,1.32)
    if collision:strip(-2.87,0,-1.92,1.92,-.27,c.PORTAL)


def details(b,items):
    # Камни разной длины в угловой перевязке, в том числе внутри позднего шва.
    rng=Random(1362)
    for x,y,s,t,cap in [(0,7.8,1,-1,c.EAVE),(0,-7.8,1,1,c.EAVE),
                         (10.4,-36.53,1,1,c.KITCHEN_EAVE),(47,-36.53,-1,1,c.EAST_EAVE),
                         (47,-5.2,-1,-1,c.EAST_EAVE),(19.51,-36.53,-1,1,c.KITCHEN_EAVE),
                         (33.45,-36.53,1,1,c.EAST_EAVE),(10.4,-24.20,1,-1,c.WEST_EAVE)]:
        h=.07
        while h<cap-.08:
            z=min(cap,h+rng.uniform(.25,.48))
            a,d=rng.uniform(.42,.71),rng.uniform(.24,.35)
            if rng.random()<.54:a,d=d,a
            b.box(sorted((x-.046*s,x+a*s)),sorted((y-.042*t,y+d*t)),(h,z-.011),CUT)
            h=z
    for key,item in items.items():
        if not key.endswith('_Cap2'):continue
        # Слив начинается на наклонной постели каменного колпака.
        prefix=key.split('_')[0]
        upper=items[prefix+'_Upper']['pts']
        def center(pts):
            return sum(map(Vector,pts),Vector())/len(pts)
        out=center(items[prefix+'_Spur']['pts'])-center(upper)
        out.z=0
        out.normalize()
        cross=out.cross(Z)
        lip=max((Vector(p) for p in item['pts']),key=lambda p:p.dot(out))
        head=center(upper)
        head+=out*(lip.dot(out)-head.dot(out))
        head.z=max(p[2] for p in upper)+.015
        b.wet=.37
        b.beam(head-out*.16,head+out*.20-Z*.082,.28,.09,CUT)
        for side in (-1,1):
            p=head+cross*(.117*side)+Z*.042
            b.beam(p-out*.135,p+out*.205-Z*.082,.052,.15,CUT)
        b.wet=0
    for y in (-7.81,7.81):
        b.beam((0,y,c.EAVE-.11),(28.7,y,c.EAVE-.11),.31,.21,CUT)
    for i in range(3):
        pts=items['FlueRim'+str(i)]['pts']
        u,v,z=map(max,zip(*pts))
        b.box((u-.77,u-.19),(v-.66,v-.16),(z-.03,z+.02),IRON)


def fence_collision(b):
    # Четыре ленты без поперечных стенок на каждом изломе.
    for outer,chain in enumerate((c.WALL,c.GARDEN)):
        gate=Wall(chain[1],chain[2],0)
        l,r=(18.55,19.85) if outer else (gate.n*.582-1.36,gate.n*.582+1.36)
        for path in (chain[:2]+[gate.p(l,0,0)[:2]],[gate.p(r,0,0)[:2]]+chain[2:]):
            walls=[Wall(p,q,0) for p,q in zip(path,path[1:])]
            points=[]
            faces=[(3,2,1,0)]
            for i,(x,y) in enumerate(path):
                a=walls[max(i-1,0)]
                d=walls[min(i,len(walls)-1)]
                side=Vector((a.dy+d.dy,-a.dx-d.dx,0))*.215/(1+a.dx*d.dx+a.dy*d.dy)
                foot=Vector((x,y,SITE.height(x,y)))
                points.extend([foot+side*s+Z*h for s,h in ((1,-1.85),(-1,-1.85),(-1,1.89),(1,1.89))])
                if i:
                    for j in range(4):
                        k=4*(i-1)+j
                        m=4*(i-1)+(j+1)%4
                        faces.append((k,m,m+4,k+4))
            faces.append(tuple(range(len(points)-4,len(points))))
            b.add(points,faces,STONE)


def courtyard(b,lod):
    # Два газона по сторонам прохода через двор.
    rng=Random(1488)
    for a,d in ((-17.84,-13.21),(-23.18,-21.15)):
        l,r=20.63,32.33
        def h(x):return .98+.39*(x-16.4)/20.4
        ring=[(x,y,h(x)+.094) for x,y in ((l,a),(r,a),(r,d),(l,d))]
        b.solid([(x,y,z-.18) for x,y,z in ring],ring,'Earth')
        for p,q in zip(ring,ring[1:]+ring[:1]):b.beam(p,q,.145,.16,CUT)
        for i in range(12 if lod else 106):
            x=rng.uniform(l+.12,r-.12)
            y=rng.uniform(a+.13,d-.13)
            root=Vector((x,y,h(x)+.067))
            height=rng.uniform(.25,.68)
            leaf(b,root,Vector((sin(i),cos(i),0))*height*.56,height,15 if i%6==0 else 12)


def leaf(b,base,vec,h,cell):
    b.leaves[len(b.faces)]=cell
    b.add([base-vec,base+vec,base+vec+Z*h,base-vec+Z*h],[(0,1,2,3)],'Foliage')


def plant_uv(ob,b):
    # Общий атлас сада art/gruen/game_mesh.py, tile. Нумерация с нуля.
    uv=ob.data.uv_layers[0].data
    for i,k in b.leaves.items():
        foot=(236,236,236,236,235,235,234,234,234,236,233,233,233,233,233,234)[k]
        for j,(u,v) in zip(ob.data.polygons[i].loop_indices,((0,0),(1,0),(1,1),(0,1))):
            uv[j].uv=((k%4*256+9+238*u)/1024,1-(k//4*256+foot+.75-(foot-9)*v)/1024)


def precinct(b,lod):
    if lod==-1:
        fence_collision(b)
        return
    # Непрерывная ограда по DGM1. Над уличными воротами кладка из остова.
    for outer,chain in enumerate((c.WALL,c.GARDEN)):
        for i,(p,q) in enumerate(zip(chain,chain[1:])):
            w=Wall(p,q,0)
            h,j=SITE.height(*p),SITE.height(*q)
            spans=[(0,w.n)]
            if i==1:
                l,r=(18.55,19.85) if outer else (w.n*.582-1.36,w.n*.582+1.36)
                spans=[(0,l),(r,w.n)]
                if outer and lod<2:
                    foot=SITE.height(*w.p(l,0,0)[:2])
                    hinge=w.p(l,0,.24)
                    leaf=Wall(hinge[:2],w.p(l-.4,0,1.48)[:2],0)
                    door(b,leaf,0,1.24,foot+.09,foot+1.88,0,lod,1)
                    # За счёт длины сада в створе калитки уже действует LOD1.
                    for z in (foot+.43,foot+1.56):
                        panel(b,leaf,.02,1.06,z,z+.073,.076,.035,IRON)
                        if lod:panel(b,leaf,.02,1.06,z,z+.073,-.015,.035,IRON)
                        b.rod(leaf.p(.02,z-.10,.092),leaf.p(.02,z+.17,.092),.044,IRON,5)
                    b.eye(leaf.p(1.09,foot+1.02,.119),.095,.071,.032,
                          Vector((leaf.dy,-leaf.dx,0)),8,IRON)
                    for u in (l-.085,r+.085):
                        panel(b,w,u-.082,u+.082,foot-.4,foot+2.01,-.26,.51,OAK,Z)
                    panel(b,w,l-.21,r+.21,foot+1.98,foot+2.13,-.29,.58,OAK)
            def cap(u):
                return 4.1 if i==1 and not outer else h+(j-h)*u/w.n+1.89
            for l,r in spans:
                if i!=1 or outer or lod==2:
                    b.solid(*[[w.p(t,cap(t)+k,d) for d,k in ((-.215,-3.78),(.215,-3.78),(.215,0),(-.215,0))]
                              for t in (l,r)],STONE)
            if lod==2:continue
            for l,r in (spans if outer else [(0,w.n)]):
                b.solid(*[[w.p(t,cap(t)+k,d) for d,k in ((-.31,-.06),(.31,-.06),(.31,.04),(0,.22),(-.31,.04))]
                          for t in (l,r)],TILE)


def kitchen_garden(b,lod):
    rng=Random(1513)
    start=len(b.faces)
    old=b.age
    b.age=.99
    for x,y,r,d in c.BEDS:
        b.tone=rng.uniform(.69,.86)
        chain=[(x,y),(r,y),(r,d),(x,d),(x,y)]
        for p,q in zip(chain,chain[1:]):
            w=Wall(p,q,0)
            h,j=SITE.height(*p),SITE.height(*q)
            def point(u,z,v=0):return w.p(u,h+(j-h)*u/w.n+z,v)
            if lod:
                b.beam(point(0,.15),point(w.n,.15),.065,.36,OAK)
                continue
            n=round(w.n/.76)
            for k in range(n):
                t=k*w.n/n
                # Дно заострённого кола под землёй скрыто.
                tip=Vector(point(t,-.06))
                cap=Vector(point(t,.45+rng.uniform(-.035,.035)))
                ring=[Vector((cos(j*2*pi/3),sin(j*2*pi/3),0)) for j in range(3)]
                b.add([tip+p*.032 for p in ring]+[cap+p*.024 for p in ring],
                      [(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],OAK,Z)
                for a in range(4):
                    off=.046*(-1)**(a+k)
                    left=point(t,.033+.085*a,off)
                    right=point(t+w.n/n,.033+.085*a,-off)
                    b.add([left,right,Vector(right)+Z*.081,Vector(left)+Z*.081],
                          [(0,1,2,3)],OAK,Vector(right)-Vector(left))
    b.tone=None
    b.age=old
    b.exposed=range(start,len(b.faces))
    for i,(x,y) in enumerate(c.TREES):
        z=SITE.height(x,y)
        b.rod((x,y,z-.26),(x+.08,y,z+1.71),.128,OAK,5,.075)
        for k in range(4):
            a=k*pi/2+i
            p=Vector((x+.08,y,z+1.44))
            q=p+Vector((cos(a),sin(a),rng.uniform(.74,1.3)))
            b.rod(p,q,.064,OAK,4,.025)
            for j in range(3 if lod else 10):
                delta=Vector((cos(j),sin(j),0))*.86
                base=q+Vector((rng.uniform(-.56,.56),rng.uniform(-.56,.56),rng.uniform(-.6,.38)))
                leaf(b,base,delta,1.45,(i+j//4)%3)


def mass(b,items,collision):
    b.box((0,28.7),(-7.8,7.8),(-1.85,c.EAVE),WASH)
    apse=[(28.7,-5.2),(50.76,-5.2),(53.87,-2.14),(53.87,2.14),(50.76,5.2),(28.7,5.2)]
    b.solid(*[[(x,y,h) for x,y in apse] for h in (-1.85,c.CHOIR_EAVE)],WASH)
    if collision:
        for l,r in [(10.4,16.91),(36.27,47)]:
            for a,d in [(-36.53,-21.145),(-19.655,-7.8)]:
                b.box((l,r),(a,d),(-1.85,8.5),STONE)

        b.box((16.91,36.27),(-36.53,-26.735),(-1.85,9.6),STONE)
        for x in (19.24,33.72):
            for a,d in ((-24.47,-20.71),(-18.46,-11.62)):
                b.box((x-.27,x+.27),(a,d),(-.2,4.63),STONE)
        for y in (-11.89,-24.20):
            b.box((19.51,33.45),(y-.27,y+.27),(-.2,4.63),STONE)
        # По шесть треугольников на гряду. Верх повторяет землю,
        # подземная часть сходится в точку, не закрывая поперечные дорожки.
        for x,y,r,d in c.BEDS:
            top=[(u,v,SITE.height(u,v)+.31) for u,v in ((x,y),(r,y),(r,d),(x,d))]
            b.add(top+[((x+r)/2,(y+d)/2,-3.6)],
                  [(0,1,2),(2,3,0)]+[(j,4,(j+1)%4) for j in range(4)],STONE)
        b.box((7.86,8.26),(-32.84,-32.44),(.71,1.49),STONE)
        paths(b,True)
        return
    for l,r,a,d,k in ((10.4,19.51,-24.2,-7.8,c.WEST_EAVE),(10.4,19.51,-36.53,-24.2,c.KITCHEN_EAVE),
                      (19.51,33.45,-36.53,-24.2,c.HALL_EAVE),(33.45,47,-36.53,-5.2,c.EAST_EAVE),
                      (19.51,33.45,-12.1,-7.8,7.37)):
        b.box((l,r),(a,d),(-1.85,k),WASH)
    for k,obj in items.items():
        if obj['role']=='cover' and not k.startswith(('Bell','Dormer')):m=TILE
        elif k.startswith(('RefGable','EastGable','SacristyGable','PantryGable','Flue','Lean','RefReturn')):m=WASH
        elif k.startswith('Cross'):m=OAK
        else:continue
        pts,faces=obj['pts'],obj['tri']
        if m==TILE:
            faces=[f for f in faces if (Vector(pts[f[1]])-Vector(pts[f[0]])).cross(
                    Vector(pts[f[2]])-Vector(pts[f[0]])).z>.00001]
        b.add(pts,faces,m)
    b.solid(*[[(x,y,z) for y,z in ((-7.8,c.EAVE),(7.8,c.EAVE),(0,c.GABLE))] for x in (0,.88)],WASH)
    h=c.CHOIR_RIDGE+.13
    for z,a,r,t,key in ((-1.61,2.64,1,.91,OAK),(2.64,3.64,1.21,.77,TILE),(3.64,10.85,.77,.062,TILE)):
        b.rod((34.06,0,h+z),(34.06,0,h+a),r,key,8,t)


def build(src,dest):
    items=json.loads(src.read_text())
    frame=bpy.data.scenes[c.ID+' | 1513']
    frame.use_fake_user=True
    lights=json.loads(frame['openings'])
    scene=bpy.data.scenes.new(c.ID)
    bpy.context.window.scene=scene
    scene.unit_settings.system='METRIC'
    scene.collection.objects.link(frame.objects['ANCHOR_place__friary'])
    for lod in (0,1,2,-1):
        b=Batch(c.ID+'_Shell_LOD'+str(lod),'Game_'+('COL' if lod<0 else 'LOD'+str(lod)),transform(c))
        b.leaves={}
        if lod in (0,1):
            envelope(b,items,lights,lod)
            openings(b,lights,lod)
            cloister(b,lod)
            paths(b)
            if not lod:
                details(b,items)
                thresholds(b)
                flashing(b)
                patina(b,lights)
                kitchen(b)
            kitchen_garden(b,lod)
            courtyard(b,lod)
        else:mass(b,items,lod<0)
        precinct(b,lod)
        if lod==1:
            mapping={'Lime':WASH,BOARD:OAK,'Earth':STONE}
            b.tags=[(mapping.get(k,k),grain,age) for k,grain,age in b.tags]
        ob=b.finish()
        plant_uv(ob,b)
        if lod in (0,1):
            # Piece 6/8 — открытый непокрытый дуб. Выбелены только борта и колья.
            piece=ob.data.uv_layers['Piece'].data
            for i in b.exposed:
                for j in ob.data.polygons[i].loop_indices:piece[j].uv.y+=4.
        if lod<0:
            ob.name='COL_'+c.ID
            ob.data.materials.clear()
            ob.display_type='WIRE'
        ob.hide_set(lod!=0)
        ob.hide_render=lod!=0
        print(ob.name,len(ob.data.loop_triangles),len(ob.data.materials),[s.name for s in ob.data.materials])
    sward(src)
    bpy.context.window.scene=scene
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


if __name__=='__main__':build(*map(Path,sys.argv[-2:]))
