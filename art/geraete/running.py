"""Общий ход двух возов для игры. Колесо и ремонтная полоса есть также по отдельности."""
from math import cos,sin,pi,radians
from mathutils import Vector
from parts import moved, loft, rx, ry, rz
from game_mesh import IRON, OAK, NEW, BOARD
from bodies import body
from spec import BACK,FRONT,HUB,REAR_R,FRONT_R,POLE,DECK,BED


def shoe(r,patched,n=7):
    angles=[(i/n*2-1)*(pi/6-.0015) for i in range(n+1)]
    # Поперечные полосы сварки отделены цветом металла и косыми боковыми фасками.
    samples=[(a,0,0) for a in angles if not patched or abs(abs(a)-.10)>.043]
    if patched:
        for mid,slope in ((-.10,.021),(.10,-.018)):
            samples.extend((mid+u,slope,h) for u,h in ((-.02,0),(-.009,.004),(.006,.004),(.02,0)))
    rows=[]
    for a,slope,extra in sorted(samples):
        rows.append([(rad*cos(a+slope*d),rad*sin(a+slope*d),d*(.043+extra))
                     for rad,d in ((r-.013,-1),(r,-1),(r,1),(r-.013,1))])
    return loft(rows)


def wheel(m,p,r,sign,patch=False):
    x,y,z=p
    frame=rx(pi/2)
    if m.lod in (-1,2):
        m.bar((x,y-.048,z),(x,y+.048,z),r,OAK,8)
        return
    close=m.lod==0
    m.ring(p,r-.092,r-(.011 if close else 0),.090,BOARD,32 if close else 16,frame)
    if close:
        for j in range(6):
            a=pi/4+j*pi/3
            patched=patch and j==1
            m.add(moved(shoe(r,patched),p,frame@rz(a)),IRON,
                  ('hoop',Vector((0,-1,0)),Vector(p)),age=.12 if patched else .70)
            for tilt in (-.295,.295):
                u=Vector((cos(a+tilt),0,sin(a+tilt)))
                m.bar(Vector(p)+u*(r-.006),Vector(p)+u*r,.012,IRON,4,age=.24)
        m.lathe(p,[(-.16,.094),(-.092,.099),(-.047,.133),(.047,.133),(.092,.099),(.16,.094)],OAK,12,frame)
        for i in (-1,1):
            m.ring((x,y+i*.127,z),.094,.109,.032,IRON,12,frame)
        m.bar((x,y+sign*.16,z),(x,y+sign*.24,z),.05,OAK,10)
        m.bar((x,y+sign*.195,z-.078),(x,y+sign*.195,z+.068),.012,IRON,5)
    else:
        m.bar((x,y-.19,z),(x,y+.19,z),.12,OAK,8)
    for j in range(12):
        # Длинная ось бруска идёт по радиусу.
        a=j*pi/6
        m.box((x+.5*r*cos(a),y,z+.5*r*sin(a)),(r-.166,.046,.048),BOARD,ry(-a),age=.31+.15*cos(j*2.39))


def weather_wagon(p,normal):
    """Дождь на облучке и боковинах. Смазка на ободе и у оси."""
    side=abs(p.y)
    axle,r=min(((FRONT,FRONT_R),(BACK,REAR_R)),key=lambda pair:abs(p.x-pair[0]))
    radius=((p.x-axle)**2+(p.z-r)**2)**.5
    wheel_zone=abs(side-HUB)<.254 and radius<=r+.014
    tar=0.
    if wheel_zone:
        if radius<.18:
            tar=.83
        elif radius>r-.104:
            tar=.56
    outside=min(1.,max(0.,(side-.30)*3.3,(abs(p.x)-1.48)*3.8,(p.z-DECK+.02)*4.))
    exposure=.11+outside*(.55+.18*normal.y*(1 if p.y>0 else -1))+.32*normal.z
    if p.z<DECK and outside<.1:
        exposure=.095
    return max(.06,min(.97,exposure-.49*tar)),tar


def rig(m,kind):
    if m.lod<0:
        m.box((0,0,.62),(3.48,1.67,1.24))
        m.box((0,0,1.49),(3.12,1.14,.58 if kind=='Leiter' else 1.17))
        m.box((2.96,0,.66),(2.64,.18,.16))
        m.box((4.36,0,.74),(.20,.9,.13))
        for x,r in ((FRONT,FRONT_R),(BACK,REAR_R)):
            m.box((x,0,r),(.24,2.06,.22))
        return
    m.weather=weather_wagon
    close=m.lod==0
    for x,r in ((FRONT,FRONT_R),(BACK,REAR_R)):
        for s in (-1,1):
            wheel(m,(x,s*HUB,r),r,s)
        if m.lod<2:
            m.box((x,0,r),(.156,1.26,.14))
            m.box((x,0,(r+.07+.866)/2),(.235,.87,.866-r-.07))
    if m.lod<2:
        for s in (-1,1):
            m.box((0,s*.308,.9185),(3.24,.088,.105))
            m.bar((FRONT+.075,s*.43,FRONT_R),(2.12,s*.076,.638),.045,OAK,6 if close else 4)
        m.box((0,0,.9185),(2.64,.148,.105))
        for x in (-1.48,-.74,0,.74,1.48):
            m.box((x,0,1.002),(.092,.86,.062))
    if close:
        for j in range(7):
            m.box((0,(j-3)*.12,DECK-.021),(BED,.119,.042),BOARD,age=.44+.054*j)
        m.ring((FRONT,0,.75),.026,.108,.020,IRON,12)
        m.bar((FRONT,0,.46),(FRONT,0,.991),.023,IRON,8)
        for side in (-1,1):
            m.ring((POLE+.041,side*.37,.74),.022,.037,.019,IRON,10)
            m.bar((POLE-.116,side*.37,.74),(POLE+.012,side*.37,.74),.011,IRON)
    else:
        m.box((0,0,DECK-.05),(BED,.84,.10),BOARD)
    m.box((2.76,0,.665),(3.13,.098,.103),BOARD,ry(-.048))
    m.box((POLE-.05,0,.74),(.10,.9,.09))
    if close and kind=='Wagon':
        # Перехваты верхнего прута и крепление боковой жерди.
        for s in (-1,1):
            for i in range(7):
                x=(i-3)*.466
                m.bar((x,s*.631,2.012),(x+.012,s*.631,2.074),.009,BOARD,4,age=.18)
            for x in (BACK,0,FRONT):
                m.bar((x,s*.516,1.34),(x,s*.647,1.34),.017,NEW,4,age=.27)
    for step,part,role,geometry in body(kind,m.lod):
        if close and part.startswith('Weave'):
            # Наращиваем прут за стойкой, а не у угла. Тон меняется в месте стыка.
            row=int(part[-2:])
            h=1.122+row*.043
            joints=[0,5+row%4,13+row%2,18+(row*3)%5,28]
            samples=[]
            for j,(x,y,z) in enumerate(geometry[0]):
                node=j//3
                r=.0043*sin(1.43*node+.63*row)+.0023*cos(row*2.39+node)
                k=1.248+.105*cos(12.37*row+.53*node)+.088*sin(9.51*row+node)
                samples.append((x+(.0027*sin(node+row) if abs(x)>1.24 else .0),
                                y+.006*sin(1.7*row+node),h+(z-h)*k+r))
            for piece,(start,end) in enumerate(zip(joints,joints[1:])):
                # Один участок сохраняет развёртку и Piece на всех гранях.
                idx=(row*41+piece*13)*2.39996323
                shift=(sin(.391*idx)*274.543)%1.
                points=samples[3*start:3*end]+samples[(end%28)*3:(end%28)*3+3]
                faces=[tuple((v-3*start)%84 for v in f) for f in geometry[1][start*3:end*3]]
                m.add((points,faces),BOARD if shift<.2 else NEW,
                      ('hoop',Vector((0,0,1)),Vector()),age=.53+.19*shift,
                      tone=.79+.395*((cos(idx*1.35)*164.7)%1.),wet=.27 if row<6 else 0.)
            continue
        mat={'support':OAK,'board':BOARD,'hub':OAK,'spoke':NEW}[role]
        grain=2 if part.startswith(('Brace','Stake','Rung')) else 0
        if part.startswith(('Lip','Weave')):
            grain=('hoop',Vector((0,0,1)),Vector((0,0,0)))
        m.add(geometry,mat,grain,age=.38)


def loose_wheel(m):
    if m.lod<0:
        m.box((0,0,.62),(1.24,.36,1.24))
        return
    wheel(m,(0,0,REAR_R),REAR_R,-1)


def rim(m):
    if m.lod<0:
        m.box((0,0,.046),(.61,.084,.093))
        return
    m.add(moved(shoe(.62,m.lod==0,(9,5,3)[m.lod]),(0,0,-.52),rx(pi/2)@rz(pi/2)),
          IRON,0,age=.13)
