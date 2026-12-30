"""Hadertor. С поля длинный скат, с запада усечённый щипец. Размеры листа 66."""
import math

import bpy
from mathutils import geometry
from mesh import Batch, V, X, Y, Z, STONE, IRON, OAK, TILE, BOARD, frame, put
from weathering import clip, grid
from gate_plan import GATES, site
from muehl import span, tile, cross, window, distant_frame, plaster_edges, close_edges
import setting as s

NAME,WIDTH,DEPTH,EAVE,RIDGE,BORE,MID=GATES['H']
BASE=EAVE-3.15
LEVELS=(9.31,11.86,BASE)
A,D=WIDTH/2+.24,DEPTH/2+.23


def windows(face):
    """Отсчёт уличных проёмов от города, полевых от развёрнутой на π оси."""
    return {
        0:[(1.01,.36,7.46,8.22,'guard'),(-.48,.46,12.92,13.68,'guard'),
           (-2.26,.43,1.52,2.38,'repair')],
        1:[(-1.31,.21,9.84,10.60,'guard'),(.62,.27,12.86,13.58,'guard')],
        2:[(1.22,.19,9.65,10.37,'guard'),(-1.32,.37,9.57,10.43,'repair'),
           (1.13,.32,12.68,13.48,'guard'),(-.87,.29,12.77,13.53,'guard')],
        3:[(-1.31,.21,9.84,10.60,'guard'),(.85,.26,12.72,13.51,'guard')],
    }[face]


def coat(b,lod,trim=False):
    """Два слоя извести на кладке. Смытую кромку задаёт та же сетка, что и камень."""
    def sample(p):
        x,y,z=p
        u=x if y<.13 or y>DEPTH-.13 else y-DEPTH/2
        foot=clip(1.-(z-1.11)/(.78+.18*math.sin(1.43*u)))
        def run(x0,z0,width,fall):
            down=z0-z
            if down<-.001:return 0.
            drift=.038*math.sin(4*down+x0)+.017*math.sin(11*down)
            return math.exp(-((u-x0+drift)/width)**2)*clip(1-down/fall)
        # Косой дождь ниже выноса и по углам, более длинный след из-под средней балки.
        edge=clip((abs(u)-2.84)*2.65)
        damp=clip(1.-(BASE-z)/.76)
        water=sum(run(k,BASE,w,d) for k,w,d in
                  [(-3.14,.20,2.92),(-1.82,.20,2.45),(.19,.239,2.67),(1.79,.245,3.35),(3.16,.19,3.8)])
        if y>DEPTH-.13:
            water+=run(-1.22,9.65,.145,1.46)+run(.87,12.77,.16,1.25)
        # Просвет старой извести у закладки. Разрыв слоя идёт по кромке заплаты.
        rough=.07*math.sin(3.52*u+math.cos(z*2.35))+.056*math.cos(z*3.23-1.6*u)+.03*math.sin(z*9.52+u*7.82)
        old=clip((1.1-((u-1.46)/1.62)**2-((z-9.15)/2.34)**2+rough*3)*1.6) if y>DEPTH-.13 else 0
        return (clip(.035+.62*foot+.17*damp+.265*water+.12*old),
                clip(.055+.66*foot+.67*damp+1.26*water+.57*old),
                clip(.833+rough-.145*edge-.442*water-.207*old-.70*foot))

    quads=[i for i,f in enumerate(b.faces) if len(f)==4]
    for i in range(len(b.faces)):
        key,grain,age=b.tags[i]
        if key not in (STONE,'Limestone'):continue
        pts=[b.pts[j] for j in b.faces[i]]
        n=geometry.normal(pts)
        if trim:
            # Побелка заходит на угловые тычки, верх цоколя и устья окон.
            # Глубокие откосы остаются тёмными. Свежая закладка не закрашена.
            margin=min(min(v.y,DEPTH-v.y,WIDTH/2-abs(v.x)) for v in pts)
            if margin>.001:continue
            if max(v.z for v in pts)<1.17:continue
            if abs(n.z)<.1 and max(v.z for v in pts)>7.8 and max(
                    min(v.y,DEPTH-v.y,WIDTH/2-abs(v.x)) for v in pts)>.46:
                tone,phase,wet,soot=b.pieces[i]
                b.pieces[i]=tone,phase,wet,.79
                continue
        elif not (n.y>.99 and min(p.y for p in pts)>=DEPTH-.009 or
                  n.y<-.99 and max(p.y for p in pts)<=.009 or
                  abs(n.x)>.99 and min(abs(p.x) for p in pts)>=WIDTH/2-.001):
            if min(p.z for p in pts)>6. and lod!=2:
                # Обратная сторона кладки в глубине поста не освещена небом.
                tone,phase,wet,soot=b.pieces[i]
                b.pieces[i]=tone,phase,wet,.83
            continue
        b.tags[i]=('Lime' if lod==2 else 'Lime_Rubble',grain,age)
        if lod==2:continue
        b.paints[i]=sample
        if trim or len(pts)!=4:continue
        width=max((p-q).xy.length for p in pts for q in pts)
        height=max(p.z for p in pts)-min(p.z for p in pts)
        if min(width,height)<.06:continue
        step=(1.35 if n.y>.99 else 3.) if lod else (.27 if n.y>.99 else .53)
        across=.165 if not lod and n.y>.99 and min(p.z for p in pts)>10. else step
        grid(b,i,max(1,math.ceil(width/across)),max(1,math.ceil(height/step)),sample,'Lime_Rubble')
    close_edges(b,quads)


def station(b,lod):
    """Четыре стены верхнего поста на выносных балках. Один глазок к настилу."""
    z,h=BASE+.22,EAVE-.22
    for side in (0,-1,1,2):
        a=D-.22 if side%2 else A
        b.mat=frame((0,DEPTH/2,0),-side*math.pi/2)@frame((0,A if side%2 else D,0))
        posts=(-a+.1,-.53*a,.19,.52*a,a-.1)
        look=-.86 if side in (0,-1) else .83
        if lod==2:
            distant_frame(b,a,posts,z,h,BASE,EAVE,.28)
            b.box((look-.18,look+.18),(-.012,.013),(BASE+1.54,BASE+2.32),OAK,Z)
            if side==0:
                for k in (0,3):
                    l,r=posts[k:k+2]
                    for i,(p,q) in enumerate([(l,r),(r,l)]):
                        w=math.copysign(.09,q-p)
                        b.profile([(p+w,z),(p+3*w,z),(q-w,h),(q-3*w,h)],
                                  (-.017,.005+i*.006),OAK,V((q-p,0,h-z)))
            continue
        first=len(b.faces)
        b.box((-a,a),(-.22,0),(BASE,z),OAK,X)
        b.box((-a,a),(-.22,0),(h,EAVE),OAK,X)
        for x in posts:
            b.box((x-.10,x+.10),(-.22,0),(z,h),OAK,Z)
            if not lod:
                for level in (z+.065,h-.065):
                    b.rod((x,0,level),(x,.009,level),.019,OAK,7)
        for i,(p,q) in enumerate(zip(posts,posts[1:])):
            l,r=p+.1,q-.1
            if i in (0,3):
                cross(b,l,r,z,h,lod)
            else:
                window(b,l,r,z,h,[look] if l<look<r else [],lod,BASE)
        plaster_edges(b,first,b.mat.to_3x3()@Y)
        # Затяжка над стеной и концы поперечин перекрытия под выпуском.
        b.box((-a,a),(-.43,-.054),(BASE-.147,BASE),OAK,X)
        for x in posts:
            b.box((x-.112,x+.112),(-.87,.067),(BASE-.35,BASE-.147),OAK,Y)


def roof(b,lod):
    a,d,r=A+.22,D+.24,A+.22-1.42
    rise=RIDGE-EAVE
    cut=1.62
    shoulder=RIDGE-cut
    short=d*cut/rise
    for sign in (-1,1):
        b.mat=frame((0,DEPTH/2,0))
        tile(b,[(-a,sign*d,EAVE),(a,sign*d,EAVE),(a,sign*short,shoulder),
                (r,0,RIDGE),(-r,0,RIDGE),(-a,sign*short,shoulder)])
        tile(b,[(sign*a,-short,shoulder),(sign*a,short,shoulder),(sign*r,0,RIDGE)])
        b.box((-a,a),span(sign*d,sign*(d-.092)),(EAVE-.244,EAVE-.039),BOARD,X)
        b.mat=frame((sign*A,DEPTH/2,0),-sign*math.pi/2)
        foot=d-.07*d/rise
        top=shoulder-.07
        if lod==2:
            for k in (-1,1):
                b.profile([(k*foot,EAVE),(k*short,top),(0,top),(0,EAVE)],(-.16,0),'Lime')
            b.box((-.09,.09),(-.035,.012),(EAVE,top),OAK,Z)
            continue
        first=len(b.faces)
        # В щипце затяжка, три стойки, одно малое окно. Щёки доходят до полувальмы.
        for k in (-1,1):
            b.profile([(k*foot,EAVE),(k*short,EAVE),(k*short,top)],(-.16,-.004),'Lime')
            # Пятка опирается на обвязку, голова запилена по нижней грани затяжки.
            b.profile([(k*D,EAVE),(k*(D-.211),EAVE),
                       (k*(short-.211),top-.18),(k*short,top-.18)],
                      (-.18,.002),OAK,V((k*(short-D),0,top-.18-EAVE)))
            b.box(span(k*short,k*(short-.18)),(-.18,0),(EAVE,top-.18),OAK,Z)
        b.box((-short,short),(-.18,0),(top-.18,top),OAK,X)
        b.box((.13,.31),(-.18,0),(EAVE,top-.18),OAK,Z)
        for l,v in ((-short+.18,.13),(.31,short-.18)):
            if l<0:
                b.box((l,v),(-.16,-.004),(EAVE,EAVE+.53),'Lime')
                b.box((l,v),(-.18,0),(EAVE+.53,EAVE+.68),OAK,X)
                for lo,hi in ((l,-.64),(-.23,v)):
                    b.box((lo,hi),(-.16,-.004),(EAVE+.68,EAVE+1.51),'Lime')
                b.box((-.66,-.21),(-.21,-.19),(EAVE+.66,EAVE+1.54),OAK,Z)
            else:
                b.box((l,v),(-.16,-.004),(EAVE,EAVE+1.51),'Lime')
            b.box((l,v),(-.16,-.004),(EAVE+1.68,top-.18),'Lime')
        b.box((-2.54,2.54),(-.17,.003),(EAVE+1.51,EAVE+1.68),OAK,X)
        plaster_edges(b,first,b.mat.to_3x3()@Y)
        b.mat=frame((0,DEPTH/2,0))
        for k in (-1,1):
            b.rod((k*a,sign*short,shoulder),(k*r,0,RIDGE),.074,TILE,7)
            b.beam((k*(a-.06),sign*d,EAVE-.17),(k*(a-.06),sign*short,shoulder-.17),.09,.16,OAK,X)
        for i in range(13):
            x=-A+.09+i*(2*A-.18)/12
            y=max(0.,(abs(x)-r)/(a-r))*short
            b.beam((x,sign*(d-.08),EAVE-.16),(x,sign*y,RIDGE-rise*y/d-.21),.12,.148,OAK,X)
            if sign>0:
                b.box((x-.068,x+.068),(-D,D),(EAVE-.23,EAVE-.06),OAK,Y)
        if not lod:
            for j in range(36):
                x=-a+j*2*a/36
                tile(b,[(x,sign*(d-.036),EAVE+.044),(x+.199,sign*(d-.036),EAVE+.044),
                        (x+.185,sign*(d+.048),EAVE-.05),(x+.015,sign*(d+.048),EAVE-.05)],.07)
    if lod!=2:
        b.rod((-r,0,RIDGE),(r,0,RIDGE),.074,TILE,8)
        b.box((-r,r),(-.096,.096),(RIDGE-.39,RIDGE-.19),OAK,X)
        for sign in (-1,1):
            b.box(span(sign*r,sign*(r-.16)),(-.08,.08),(EAVE-.1,RIDGE-.39),OAK,Z)


def placement():
    """В грунте за устоем, поперёк самого моста. Он отклонён от оси ворот."""
    _,(near,far)=site('H')
    delta=far-near
    at=far+.65*delta/math.hypot(*delta[:2])
    return at,math.atan2(-delta[0],delta[1])


def barrier_row():
    at,angle=placement()
    x,z=s.plan_point(*at[:2])
    p=(x,z,s.GRADE+at[2],math.degrees(angle-s.ANGLE),1.)
    return dict(id='hader_sperre',asset='Hadersperre',source='art/stadtbefestigung/Hadertor.blend',
                kind='prop',status='accepted',distance=165,collision=True,points=[[round(float(n),6) for n in p]])


def barrier():
    """Поднятая застава. Ось проходит через обе щеки, груз висит на коротком плече."""
    root=put(bpy.data.objects.new('Origin_Hadersperre',None),'Origins')
    root.matrix_world=frame(*placement())
    pivot=V((-2.08,0,1.31))
    angle=math.radians(76)
    arm=V((math.cos(angle),0,math.sin(angle)))
    def point(t):
        return pivot+t*arm
    for lod in range(4):
        col=lod==3
        name='Hadersperre' if col else f'Hadersperre_Body_LOD{lod}'
        group='Collision' if col else f'Sperre_LOD{lod}'
        b=Batch(name,group)
        for side in (-1,1):
            x=side*2.08
            h=1.58 if side<0 else 1.53
            # На опоре две независимые щеки. Между ними проходит груз 435 мм.
            if side>0:
                b.box((x-.132,x+.132),(-.205,.205),(-.56,1.235),OAK,Z)
            for k in (-1,1):
                inside,outside=(.246,.398) if side<0 else (.096,.205)
                low=-.56 if side<0 else 1.235
                if lod>=2:
                    b.box((x-.132,x+.132),span(k*inside,k*outside),(low,h),OAK,Z)
                    continue
                b.profile([(x-.132,low),(x+.132,low),(x+.132,h-.065),(x+.062,h),
                           (x-.062,h),(x-.132,h-.065)],span(k*inside,k*outside),OAK,Z)
                b.box((x-.068,x+.068),span(k*(outside-.006),k*(outside+.018)),(.902,1.43),IRON)
                for z in (.967,1.362 if side>0 else 1.095):
                    b.rod((x,k*(outside+.012),z),(x,k*(outside+.037),z),.026,IRON,7,.017)
                for level in (.27,.86):
                    if side>0 and k<0:continue
                    y=span(k*(inside-.012),k*(outside+.012)) if side<0 else (-.217,.217)
                    b.box((x-.142,x+.142),y,(level,level+.058),IRON)
                if not lod:
                    b.beam((x,k*(outside-.022),.68),(x,k*.65,-.04),.12,.126,OAK,X)
                    b.rod((x-.085,k*(outside+.037),.57),(x+.085,k*(outside+.037),.57),.02,IRON,7)
        b.rod(point(-1.09),point(4.33),.093,OAK,9 if lod==0 else 6,.063)
        if lod<2:
            b.rod(pivot-.462*Y,pivot+.462*Y,.052,IRON,10)
            for k in (-1,1):
                b.rod(pivot+k*.418*Y,pivot+k*.443*Y,.089,IRON,10)
                b.rod(pivot+k*.09*Y,pivot+k*.246*Y,.076,IRON,10)
            for t in (.31,1.18,3.98):
                b.rod(point(t),point(t+.068),.109-t*.0056,IRON,9)
            # Шплинт, обод тяжёлого комля и обжатая железом пара каменных щёк.
            b.rod(pivot+.451*Y-.12*Z,pivot+.451*Y+.079*Z,.014,IRON,6)
            for k in (-1,1):
                b.beam(point(-1.064)+k*.141*Y,point(-.43)+k*.141*Y,.13,.348,STONE,Y)
            for t in (-1.,-.57):
                b.beam(point(t),point(t+.064),.435,.369,IRON,Y)
        else:
            b.beam(point(-1.064),point(-.43),.41,.348,STONE,Y)
        ob=b.finish()
        ob.parent=root
        if col:
            ob.name=ob.data.name='COL_Hadersperre'
            ob.data.materials.clear()
            ob.display_type='WIRE'
            ob.hide_render=True
        elif lod:
            bpy.data.collections[group].hide_render=True
            bpy.data.collections[group].hide_viewport=True
