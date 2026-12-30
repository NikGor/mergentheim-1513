"""Игровая оболочка госпиталя из проверенного первого кадра. Размеры в U,V,H."""
from math import cos,sin,pi,ceil,hypot
from pathlib import Path
from random import Random
import json
import sys
import bpy
from mathutils import Vector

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
SITE=Site(c)
BLOCKED={'ChurchSide_03','Market_06','LongHigh_06'}


def age(p,coat):
    x,y,z=p
    bottom=max(0.,min(1.,1.-(z+.13+.08*cos(4.4*x-y))/.96))
    variation=.12*sin(2.4*x+z+3.1*y)+.07*sin(2.5*y-3.4*x+4*z)
    return .81*bottom,.14+.64*bottom,max(.04,min(.99,coat+variation-.52*bottom))


def plaster(b,pts,normal,coat):
    # Сетка только на наружной плоскости прямоугольных простенков.
    tangent=Z.cross(normal)
    front=max(p.dot(normal) for p in pts)
    corners=[p for p in pts if p.dot(normal)>front-.0001]
    if len(corners)!=4:return False
    l,r=min(p.dot(tangent) for p in corners),max(p.dot(tangent) for p in corners)
    a,d=min(p.z for p in corners),max(p.z for p in corners)
    if min(r-l,d-a)<.01:return False
    n,m=ceil((r-l)/.79),ceil((d-a)/.68)
    ps=[normal*front+tangent*(l+(r-l)*i/n)+Z*(a+(d-a)*j/m) for j in range(m+1) for i in range(n+1)]
    ids=[v*(n+1)+u for v in range(m) for u in range(n)]
    b.add(ps,[(i,i+1,i+n+2,i+n+1) for i in ids],WASH,age=.82 if coat<.51 else .35)
    return True


def tile_age(key):
    # Даты покрытия C. Обе палаты и часовня экспортируются одной сеткой.
    if key.startswith('South'):year=1458
    elif key.startswith('CapCover'):year=1485
    elif key=='North-1':year=1478
    else:year=1469
    return (1513-year)/55


def envelope(b,items,lights,lod):
    walls={k.split('_')[0]:Vector((row[2],-row[1],0)) for k,row in lights.items()}
    for key,o in items.items():
        group=int(o['group'][:2])
        role=o['role']
        if group in (5,9,12) or group==8 and role!='cover':continue
        if key.startswith(('BellHip','BellFoot','Pad')):continue
        tag=key.split('_')[0]
        if lod and (key.endswith(('_Lip','_Bar')) or '_Transom' in key or
                    any(t in key for t in ('_Eye','_Light','_Post'))):continue
        mat={'cut':CUT,'foot':STONE,'cover':TILE,'oak':OAK,'masonry':WASH}[role]
        if key.startswith(('BellSkin','BellSole')):mat=OAK
        ps=list(map(Vector,o['pts']))
        faces=o['tri']
        coat=.46 if group in (2,3) else .83 if group==4 else .79
        begin=len(b.faces)
        if tag in walls and tag not in ('Link','Ch0','Ch1'):
            norm=walls[tag]
            plane=key.endswith(('_Pier','_End','_Head','_Apron','_Haunch','_Base'))
            def visible(f):
                a,d,e=[ps[i] for i in f]
                n=(d-a).cross(e-a).normalized()
                # Открытые торцы сандриков и тыльные кромки косых щипцов.
                if tag.startswith(('SouthGable','NorthGable','Cap')) and not plane:return True
                if lod or plane:return n.dot(norm)>.93
                return n.dot(norm)>-.94
            faces=[f for f in faces if visible(f)]
            if not lod and plane and mat==WASH and plaster(b,ps,norm,coat):faces=[]
        if faces:b.add(ps,faces,mat,age=tile_age(key) if mat==TILE else .82 if coat<.5 else .41)
        if mat==WASH:
            for j in range(begin,len(b.faces)):b.paints[j]=lambda p,k=coat:age(p,k)
        if mat==TILE:
            for j in range(begin,len(b.faces)):
                b.paints[j]=lambda p:(.015,.08)


def face(b,w,l,r,h,z,d,mat,grain=None):
    b.add([w.p(t,k,d) for t,k in ((l,h),(r,h),(r,z),(l,z))],[(0,1,2,3)],mat,grain)


def panel(b,w,l,r,h,z,d,thick,mat,grain=None):
    b.solid(*[[w.p(t,k,q) for t,k in ((l,h),(r,h),(r,z),(l,z))]
              for q in (d,d+thick)],mat,grain)


def jambs(b,w,a,h,z,rise):
    # Отдельные клинья. Внутренние кромки оставляют по 4 мм у каждого стыка.
    rng=Random(round(a*1000))
    width=.34 if a>.8 else .223
    profile=[(width,.019),(width,-.079),(width-.043,-.119),(.122,-.119),
             (.092,-.069),(.039,-.104),(-.009,-.062),(-.009,.28)]
    for sign in (-1,1):
        lifts=round((z-h)/.37)
        curves=[]
        for inc,depth in profile:
            pts=[(sign*(a+inc),h+(z-h)*j/lifts) for j in range(lifts)]
            curves.append((pts+arc(0,a,rise,z,sign,inc),depth))
        for j in range(lifts+10):
            # Внутренний торец откоса уходит за полотно.
            offset=rng.uniform(-.009,.009)
            b.tone=rng.uniform(.997,1.21)
            def ring(f):
                out=[]
                for pts,d in curves:
                    x,k=pts[j]
                    u,r=pts[j+1]
                    out.append(w.p(x+(u-x)*f,k+(r-k)*f,d+offset))
                return out
            b.solid(ring(.013),ring(.987),CUT,age=rng.uniform(.33,.56))
    b.tone=None


def door(b,w,a,h,z,rise,lod):
    # Отдельные доски заканчиваются по внутренней дуге.
    top=arc(0,a,rise,z,1,0)+arc(0,a,rise,z,-1,0)[-2::-1] if rise else [(a,z),(-a,z)]
    edge=[(-a,h),(a,h)]+top
    b.solid(*[[w.p(t,k,d) for t,k in edge] for d in ((-.014,.39) if lod else (.199,.36))],OAK,Z)
    if lod:return
    count=2*round(a/.157)
    def height(t):
        if not rise:return z
        r=(rise*rise+a*a)/(2*a)
        return z+(r*r-(r-a+abs(t))**2)**.5
    for i in range(count):
        l,r=-a+i*2*a/count+.004,-a+(i+1)*2*a/count-.004
        b.solid(*[[w.p(t,k,d) for t,k in ((l,h),(r,h),(r,height(r)),(l,height(l)))]
                  for d in (.17,.207)],BOARD,Z)
    for sign in (-1,1):
        for level in (h+.44,z-.36):
            u,v=sign*(a-.026),sign*(a*.22)
            b.beam(w.p(u,level,.139),w.p(v,level,.139),.043,.061,IRON)
            b.rod(w.p(u,level-.099,.136),w.p(u,level+.115,.136),.036,IRON,7)
            for f in (.15,.58,.94):
                t=u+f*(v-u)
                b.rod(w.p(t,level,.104),w.p(t,level,.136),.019,IRON,6)
            for s in (-1,1):
                b.beam(w.p(v,level,.133),w.p(v+.075*sign,level+.083*s,.133),.029,.023,IRON)
        if sign>0 or a>.8:
            u=sign*.146
            b.rod(w.p(u,h+1.077,.094),w.p(u,h+1.077,.18),.036,IRON,8)
            b.eye(w.p(u,h+.99,.093),.104,.082,.026,Vector((w.dy,-w.dx,0)),12,IRON)


def shutter(b,w,a,h,z,s,angle):
    v=w.p(s*(a+.08),h,-.083)
    end=w.p(s*(a+.08+1.78*a*cos(angle)),h,-.083-1.78*a*sin(angle))
    frame=Wall(v[:2],end[:2],0) if s>0 else Wall(end[:2],v[:2],0)
    n=frame.n
    panel(b,frame,0,n,h,z,.008,.036,OAK,Z)
    for j in range(3):
        panel(b,frame,j*n/3+.003,(j+1)*n/3-.004,h,z,-.013,.028,BOARD,Z)
    for k in (h+.155,z-.151):
        panel(b,frame,.024,n-.024,k,k+.046,-.036,.025,IRON)
        t=.022 if s>0 else n-.022
        b.rod(frame.p(t,k-.045,-.032),frame.p(t,k+.081,-.032),.023,IRON,5)


def openings(b,lights,lod):
    rng=Random(1411)
    rain=Random(1458)
    for i,(key,(p,dx,dy,a,h,z,rise,kind)) in enumerate(lights.items()):
        w=Wall(p,(p[0]+dx,p[1]+dy),0)
        if key in BLOCKED:
            panel(b,w,-a,a,h,z,-.008 if lod else .072,.24,STONE if i%2 else WASH)
            continue
        if rise and not lod:
            if kind=='portal':jambs(b,w,a,h,z,rise)
            else:surround(b,w,a,h,z,rise,'east',0,False)
        if kind in ('portal','door'):
            door(b,w,a,h,z,rise,lod)
            continue
        if rise:
            crown=arc(0,a,rise,z,1,0)+arc(0,a,rise,z,-1,0)[-2::-1]
            b.add([w.p(t,k,-.016 if lod else .417) for t,k in [(-a,h),(a,h)]+crown],
                  [tuple(range(len(crown)+2))],'Glass')
            if not lod:glass(b,w,a,h,z,rise,'east')
            else:face(b,w,-.046,.046,h,z,-.023,CUT)
            continue
        closed=kind!='cross' and (i%7 in (1,3,6) or h>6)
        face(b,w,-a,a,h,z,-.009 if lod else (.239 if closed else .417),OAK if closed else 'Glass')
        if lod:
            if kind=='cross':
                face(b,w,-.058,.058,h,z,-.025,CUT)
                face(b,w,-a,a,z-.49,z-.385,-.032,CUT)
            continue
        if closed:
            for j in range(4):panel(b,w,-a+j*a/2+.004,-a+(j+1)*a/2-.004,h,z,.194,.047,BOARD,Z)
            for k in (h+.13,z-.156):panel(b,w,-a*.95,a*.53,k,k+.044,.168,.03,IRON)
        else:
            glass(b,w,a,h,z,0,'east')
            if kind!='cross':
                for t in (-a*.46,a*.46):panel(b,w,t-.014,t+.014,h,z,.196,.034,IRON)
                if i%3!=1:
                    shutter(b,w,a,h,z,1 if i%2 else -1,rng.uniform(.09,.46))
        if h<6 and rain.random()<.5:
            for side in rain.choice(((-1,),(1,),(-1,1))):
                mid=side*(a+rain.uniform(-.041,.083))
                width=rain.uniform(.095,.327)
                ht=rain.uniform(.38,min(1.71,h+.02))
                b.soot=rain.uniform(0,.37)
                b.stain([w.p(t,k,-.006) for t,k in ((mid-width,h-ht),(mid+width,h-ht),
                          (mid+width,h-.083),(mid-width,h-.083))],13)
            b.soot=0.


def outline(ends):
    a,d,width,bias=ends
    w=Wall(a,d,0)
    return [w.p(u,0,v)[:2] for u,v in ((0,0),(w.n,0),(w.n+bias*width,width),(0,width))]


CAP=[(14.54,-14.14),(22.28,-14.14),(22.28,-10.39),(14.54,-10.39)]
BLOCKS=[(outline(c.NORTH),6.83),(outline(c.SOUTH),6.43),(CAP,4.84)]


def mass(b,items,col):
    for plan,h in BLOCKS:
        b.solid(*[[(x,y,z) for x,y in plan] for z in (-1.84,h)],WASH)
    b.box((.02,.46),(-21.03,-7.76),(-1.84,2.89),STONE)
    if col:
        b.box((25.68,27.85),(-8.57,-8.13),(-.32,.328),OAK)
        b.box((23.72,25.6),(-8.27,-7.87),(-.48,.01),CUT)
        b.box((15.67,17.29),(-10.49,-10.13),(-.38,.09),CUT)
        return
    for k,o in items.items():
        if o['role']=='cover':mat=OAK if k.startswith('BellSkin') else TILE
        elif k.startswith(('BellPost','BellHead','BellSole')):mat=OAK
        else:continue
        b.add(o['pts'],o['tri'],mat,age=tile_age(k) if mat==TILE else None)
    for (plan,h),ridge in zip(BLOCKS,(12.48,14.55,7.85)):
        for i,j in ((0,3),(2,1)):
            a,d=plan[i],plan[j]
            ring=[(*a,h),(*d,h),((a[0]+d[0])/2,(a[1]+d[1])/2,ridge)]
            w=Wall(a,d,0)
            b.solid(ring,[(x+w.dy*.31,y-w.dx*.31,z) for x,y,z in ring],WASH)


def quoins(b):
    rng=Random(1340)
    for plan,cap in BLOCKS:
        for i,(x,y) in enumerate(plan):
            vectors=[(Vector((*plan[j],0))-Vector((x,y,0))).normalized() for j in (i-1,(i+1)%4)]
            h=-.07
            while h<cap-.08:
                r,d=rng.uniform(.36,.59),rng.uniform(.21,.32)
                if rng.random()<.54:r,d=d,r
                z=min(cap,h+rng.uniform(.23,.41))
                p=Vector((x,y,0))-.036*(vectors[0]+vectors[1])
                a,v=vectors[0]*r,vectors[1]*d
                b.solid(*[[k+Z*t for k in (p,p+a,p+a+v,p+v)] for t in (h,z-.009)],CUT)
                h=z


def joinery(b,lod):
    # Подвес и бронзовый силуэт колокола внутри открытой клетки.
    b.box((16.29,17.23),(-12.35,-12.18),(9.992,10.164),OAK)
    for a,h,r,t in ((9.41,9.49,.309,.28),(9.49,9.69,.28,.19),(9.69,9.9,.19,.16),(9.9,10.02,.16,.057)):
        b.rod((16.76,-12.265,a),(16.76,-12.265,h),r,IRON,10,t)
    for x,y,h in ((7.77,-4.88,13.07),(34.52,-21.6,15.46),(10.42,-27.07,15.89)):
        b.box((x-.35,x+.35),(y-.38,y+.38),(h-4.18,h),WASH)
        if lod:continue
        b.box((x-.42,x+.42),(y-.45,y+.45),(h-.31,h-.19),CUT)
        b.box((x-.405,x+.405),(y-.43,y+.43),(h-.09,h+.04),CUT)
        b.box((x-.282,x+.282),(y-.307,y+.307),(h+.04,h+.05),IRON)
    if lod:return
    b.rod((16.76,-12.265,9.28),(16.76,-12.265,9.46),.046,IRON,7)
    for (plan,h),ridge,key in zip(BLOCKS,(12.48,14.55,7.85),('North','South','CapCover')):
        a,d=[(Vector(plan[i])+Vector(plan[j]))*.5 for i,j in ((0,3),(1,2))]
        count=round((d-a).length/.66)
        prev=b.age
        b.age=tile_age(key+'1')
        for j in range(count):
            p=a.lerp(d,j/count)
            q=a.lerp(d,(j+1)/count)
            b.rod((*p,ridge+.116),(*q,ridge+.116),.099,TILE,6,.114)
        b.age=prev
        for i,j in ((0,1),(3,2)):
            b.beam((*plan[i],h-.095),(*plan[j],h-.095),.139,.183,OAK)


def paving(b,col):
    # Две затёртые ступени. Для капсулы подъём без вертикальной кромки.
    for x,y,s,h,z in ((16.48,-10.39,1,.09,-.18),(24.66,-7.94,-1,0.,-.15)):
        if col:
            top=[(x+u,y+s*v,k) for u,v,k in ((-.79,.18,h),(.79,.18,h),(.79,1.05,z),(-.79,1.05,z))]
            b.solid([(a,d,k-.41) for a,d,k in top],top,CUT)
        else:
            rng=Random(int(x))
            for j in range(2):
                v=.27+.36*j
                for i in range(3):
                    a=x-.828+.554*i
                    d=y+s*v
                    k=(h+z)*.5 if not j else z+.046
                    ring=[(a+u,d+s*t) for u,t in ((0,0),(.52,0),(.55,.28),(.456,.345),(.05,.35),(-.008,.29))]
                    b.solid(*[[(p,q,r+rng.uniform(-.005,.005)) for p,q in ring] for r in (k-.23,k)],CUT)


def courtyard(b):
    rng=Random(151307)
    # Крапива и широколистные травы из сада. По краям дорожек и у стен.
    for plan,_ in BLOCKS:
        for i,a in enumerate(plan):
            w=Wall(a,plan[(i+1)%4],0)
            for k in range(round(1.38*w.n)):
                u=rng.uniform(.08,w.n-.08)
                x,y,_=w.p(u,0,-rng.uniform(.14,.41))
                if any(hypot(x-p,y-q)<r for p,q,r in
                       [(16.48,-10.39,1.18),(24.66,-7.94,1.32),(26.87,-8.4,1.32),
                        (31.7,-15.52,1.71),(18.7,-17.67,1.45),(6.9,-8.45,1.17)]):continue
                h=SITE.height(x,y)
                for j in range(rng.choice((1,1,1,2,4))):
                    base=Vector((x+rng.uniform(-.14,.14),y+rng.uniform(-.13,.13),h-.042))
                    t=rng.random()*pi
                    high=rng.uniform(.16,.42)
                    cell=rng.choice((8,13,12,15))
                    for f in (t,t+pi/2):
                        v=Vector((cos(f),sin(f),0))*high*.58
                        b.leaves[len(b.faces)]=cell
                        b.add([base-v,base+v,base+v+Z*high,base-v+Z*high],[(0,1,2,3)],'Foliage')
                if k%4==0:
                    t=u+rng.uniform(-.42,.42)
                    r=rng.uniform(.14,.55)
                    z=rng.uniform(.29,1.04)
                    b.stain([w.p(v,k,-.005) for v,k in ((t-r,0),(t+r,0),(t+r,z),(t-r,z))],8)
    # Деревянное ведро рядом с сенями, дуга на двух проушинах.
    x,y=23.11,-8.32
    z=SITE.height(x,y)-.006
    def pt(i,k,r):
        a=i*pi/8
        return (x+r*cos(a),y+r*sin(a),z+k)
    for i in range(16):
        h=.414+rng.uniform(-.004,.005)
        b.solid(*[[pt(j,t,r) for t,r in ((0,.144),(0,.169),(h,.2),(h,.176))]
                  for j in (i,i+.989)],BOARD,Z)
    for h in (.06,.325):
        b.rod((x,y,z+h),(x,y,z+h+.032),.18+.075*h,IRON,16)
    b.rod((x,y,z+.312),(x,y,z+.358),.177,OAK,16)
    for i in range(12):
        def loop(j):return (x+.207*cos(j*pi/12),y+.08*sin(j*pi/12),z+.363+.285*sin(j*pi/12))
        b.rod(loop(i),loop(i+1),.012,IRON,5)
    # Под карнизом ложатся отдельные плитки, попеременно перекрывая кромку.
    for (plan,h),ridge,key in zip(BLOCKS,(12.48,14.55,7.85),('North','South','CapCover')):
        slope=(ridge-h)*2/hypot(plan[0][0]-plan[3][0],plan[0][1]-plan[3][1])
        for i,j in ((0,1),(2,3)):
            w=Wall(plan[i],plan[j],0)
            count=round(w.n/.192)
            for k in range(count):
                x=k*w.n/count
                y=(k+1)*w.n/count
                r=rng.uniform(-.31,-.27)
                skin=[w.p(u,h+.141+slope*v,v) for u,v in
                      ((x,-.157),(x,r+.033),(x+.046,r),(y-.049,r),(y,r+.033),(y,-.157))]
                b.add(skin+[(p,q,t-.037) for p,q,t in skin],[(0,1,2,3,4,5),(1,7,8,2),(2,8,9,3),(3,9,10,4)],TILE,
                      age=tile_age(key+('-1' if i==0 else '1')))


def plant_uv(ob,b):
    uv=ob.data.uv_layers[0].data
    for i,k in b.leaves.items():
        foot=(236,236,236,236,235,235,234,234,234,236,233,233,233,233,233,234)[k]
        for j,(u,v) in zip(ob.data.polygons[i].loop_indices,((0,0),(1,0),(1,1),(0,1))):
            uv[j].uv=((k%4*256+9+238*u)/1024,1-(k//4*256+foot+.75-(foot-9)*v)/1024)


def build(src,dest):
    items=json.loads(src.read_text())
    frame=bpy.data.scenes[c.ID+' | 1513']
    frame.use_fake_user=True
    lights=json.loads(frame['openings'])
    scene=bpy.data.scenes.new(c.ID)
    bpy.context.window.scene=scene
    scene.unit_settings.system='METRIC'
    scene.collection.objects.link(frame.objects['ANCHOR_place__hospital'])
    for lod in (0,1,2,-1):
        b=Batch(c.ID+'_Shell_LOD'+str(lod),'Game_'+('COL' if lod<0 else 'LOD'+str(lod)),transform(c))
        b.leaves={}
        if lod in (0,1):
            envelope(b,items,lights,lod)
            openings(b,lights,lod)
            joinery(b,lod)
            if not lod:
                quoins(b)
                courtyard(b)
                paving(b,False)
        else:mass(b,items,lod<0)
        if lod==1:
            b.tags=[(OAK if k==BOARD else k,g,a) for k,g,a in b.tags]
        if lod<0:paving(b,True)
        # На старшей палате и у её конька самая тёмная партия обжига.
        for i,(mat,_,age) in enumerate(b.tags):
            if mat==TILE and age==1.:
                _,shift,wet,soot=b.pieces[i]
                b.pieces[i]=(.805,shift,wet,soot)
        ob=b.finish()
        plant_uv(ob,b)
        if lod<0:
            ob.name='COL_'+c.ID
            ob.data.materials.clear()
            ob.display_type='WIRE'
        ob.hide_set(lod!=0)
        ob.hide_render=lod!=0
        print(ob.name,len(ob.data.loop_triangles),len(ob.data.materials),[s.name for s in ob.data.materials])
    bpy.context.window.scene=scene
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)


if __name__=='__main__':build(*map(Path,sys.argv[-2:]))
