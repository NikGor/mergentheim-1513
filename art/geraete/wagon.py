"""Основная телега. Кривизна железа задана по наружной грани деревянных косяков."""
from math import pi, sin, cos, radians
import bpy
from mathutils import Vector
from parts import (part, moved, loft, cylinder, circles, block, box, sector, tube, beam, rx, ry, rz)
from spec import (HUB, WIDTH, BACK, FRONT, FRONT_R, REAR_R, CROSSES, BED, POLE,
                  ARC, STOP_PIN, STOP_R)
from bodies import body


def spoke(r,hand):
    # Местная +X направлена из ступицы наружу. При корне шип прямоугольный.
    h=r-.092
    rings=[]
    for dist,w,t in ((.086,.024,.032),(.132,.024,.032),(.132,.052,.054),
                     (.165,.052,.054),(.23,.044,.048),(h-.042,.039,.037),(h,.041,.039)):
        a,b=w/2,t/2
        e=min(.005,a*.20)
        rings.append([(dist,y,z) for y,z in ((a-e,b),(-a+e,b),(-a,b-e),(-a,-b+e),(-a+e,-b),
                                              (a-e,-b),(a,-b+e),(a,b-e))])
    for depth in (0,.044):
        rings.append([(h+depth*cos(pi/12),.014*cos((j+.5)*pi/4)+hand*depth*sin(pi/12),
                       .014*sin((j+.5)*pi/4)) for j in range(8)])
    return loft(rings)


def shoe(r, patched):
    # Две наклонные линии кузнечной сварки — рельеф самой полосы на месте заплаты.
    end=pi/6-.001/r
    samples=[(end*(i/24-1),0.,0.) for i in range(49)]
    if patched:
        for mid,slope in ((-.10,.021),(.10,-.018)):
            samples=[q for q in samples if abs(q[0]-mid)>.045]
            samples.extend((mid+u,slope,depth) for u,depth in
                           ((-.017,0.),(-.008,.002),(.002,.003),(.010,.0015),(.017,0.)))
    rows=[]
    for a,slope,depth in sorted(samples):
        row=[]
        for rad,side in ((r-.01,-1),(r-depth*.42,-1),(r-depth*.42,1),(r-.01,1)):
            angle=a+slope*side
            row.append((rad*cos(angle),rad*sin(angle),side*(.041+depth)))
        rows.append(row)
    return loft(rows)


def wheel(x,r,side,label):
    # Плоскость колеса XZ. Железо перекрывает деревянный стык на 30° в обе стороны.
    group='03_Wheels_'+label
    c=Vector((x,side*HUB,r))
    plane=rx(pi/2)
    prefix='Wagon_'+label+'_'
    profile=[(-.160,.052),(-.160,.088),(-.147,.098),(-.100,.098),(-.071,.122),
             (-.048,.132),(.048,.132),(.071,.122),(.100,.098),(.147,.098),(.160,.088),(.160,.052)]
    holes=[]
    for j in range(12):
        turn=rz(j*pi/6)
        holes.append(moved(block(.076,.025,.033),turn@Vector((.122,0,0)),turn))
    part(group,prefix+'Hub','hub',loft(circles(profile,72),True),c,plane,'Hub',holes)
    for sign in (-1,1):
        part(group,prefix+('BandIn' if sign==side else 'BandOut'),'iron',tube(.098,.106,.034),
             c+Vector((0,-sign*.127,0)),plane,'Band')
    for j in range(12):
        part(group,prefix+f'Spoke_{j:02}','spoke',spoke(r,(-1)**j),c,plane@rz(j*pi/6),('spoke',r,j%2))
    for j in range(6):
        # Оба гнезда проходят параллельно биссектрисе. У каждой пары шипов тот же сдвиг.
        holes=[]
        for a in (-pi/12,pi/12):
            holes.append(moved(cylinder(.0145,.060,16),rz(a)@Vector((r-.092,0,0))+Vector((.021,0,0)),ry(pi/2)))
        for a in (-23,-8,8,23):
            angle=radians(a+30 if a<0 else a-30)
            holes.append(moved(cylinder(.0045,.055,12),rz(angle)@Vector((r-.027,0,0)),rz(angle)@ry(pi/2)))
        part(group,prefix+f'Felloe_{j:02}','rim',sector(r-.092,r-.01,.090,pi/6),c,
             plane@rz(pi/12+j*pi/3),('felloe',r),holes)
        patched=(label=='NearRear' and j==1)
        rot=plane@rz(pi/4+j*pi/3)
        holes=[]
        for i,degrees in enumerate((-23,-8,8,23)):
            loc=rz(radians(degrees))
            nail=rot@loc
            holes.append(moved(loft(circles([(-.024,.0045),(-.0052,.0045),(-.0052,.0085),
                                                (.005,.0085)],16)),loc@Vector((r,0,0)),loc@ry(pi/2)))
            shape=loft(circles([(-.051,.0028),(-.006,.004),(-.005,.008),(-.002,.008),(-.0002,.005)],10))
            part(group,prefix+f'Nail_{j:02}_{i}','iron',shape,c+nail@Vector((r,0,0)),nail@ry(pi/2),'Nail')
        p=part(group,prefix+f'Shoe_{j:02}','pin' if patched else 'iron',shoe(r,patched),c,rot,
               ('shoe',r,patched),holes)
        if patched:
            p['item_id']='item.rim'
            p['seams']=2


def axle(height):
    # Волокна непрерывны от одного торца до другого. Переход на круг в плоскости заплечика.
    def ring(y,round_part):
        row=[]
        for i in range(32):
            a=pi*i/16
            u,w=cos(a),sin(a)
            if round_part:
                x,z=.05*u,.05*w
            else:
                x,z=.078*u/max(abs(u),abs(w)),height*.5*w/max(abs(u),abs(w))
            row.append((x,y,z))
        return row
    return loft([ring(y,s) for y,s in ((-1.03,1),(-.63,1),(-.63,0),(.63,0),(.63,1),(1.03,1))])


def chassis():
    group='01_Axles'
    for label,x,r,h in (('Rear',BACK,REAR_R,.16),('Front',FRONT,FRONT_R,.14)):
        bore=[cylinder(.024,.23)] if x==FRONT else []
        bore.extend(moved(cylinder(.010,.142,16),(0,d*.985,0)) for d in (-1,1))
        part(group,'Wagon_'+label+'Axle','support',axle(h),(x,0,r),holes=bore)
        for side in (-1,1):
            ident=('Near' if side<0 else 'Far')+label
            part('04_Keys','Wagon_'+ident+'_Washer','iron',tube(.052,.073,.018,36),
                 (x,side*.961,r),rx(pi/2),'Washer')
            part('04_Keys','Wagon_'+ident+'_Key','pin',
                 loft(circles([(-.081,.006),(.050,.009),(.054,.017),(.066,.017)],16)),
                 (x,side*.985,r),key='Key')
            wheel(x,r,side,ident)
    box(group,'Wagon_PivotBed','support',(FRONT,0,.70),(.266,.97,.08),
        holes=[cylinder(.024,.18),moved(cylinder(STOP_PIN,.06),(0,-STOP_R,.035))])
    part(group,'Wagon_WearRing','iron',tube(.026,.108,.020),(FRONT,0,.75))
    part(group,'Wagon_Stop','pin',cylinder(STOP_PIN,.048,32),(FRONT,-STOP_R,.740))
    group='02_Pivot'
    arc=moved(sector(.323,.357,.056,ARC,36),(0,0,-.055),rz(-pi/2))
    box(group,'Wagon_FrontBolster','support',(FRONT,0,.813),(.33,.87,.106),
        holes=[cylinder(.024,.2),arc])
    box(group,'Wagon_RearBolster','support',(BACK,0,.783),(.22,.91,.166))
    box(group,'Wagon_Reach','hub',(0,0,.9185),(2.64,.148,.105),
        holes=[moved(cylinder(.024,.19),(FRONT,0,0))])
    part(group,'Wagon_Kingpin','pin',loft(circles([(-.288,.018),(-.268,.022),(.221,.022),
                                                  (.221,.041),(.241,.041)],32)),(FRONT,0,.75),
         holes=[moved(cylinder(.007,.08,16),(0,0,-.255),ry(pi/2))])
    part(group,'Wagon_KingWasher','iron',tube(.023,.037,.012),(FRONT,0,.514))
    part(group,'Wagon_KingKey','pin',cylinder(.006,.096,16),(FRONT,0,.495),ry(pi/2))
    group='05_Pole'
    for side in (-1,1):
        beam(group,'Wagon_Fork_'+str(side),'support',(FRONT+.078,side*.43,FRONT_R),
             (2.12,side*.076,.638),.068,.086)
    pole=loft([[(x,y,z+dz) for y,dz in ((-w,-h),(w,-h),(w,h),(-w,h))]
               for x,w,h,z in ((1.198,.059,.059,FRONT_R),(2.16,.053,.052,.64),(4.32,.04,.038,.74))])
    part(group,'Wagon_Pole','board',pole)
    box(group,'Wagon_Yoke','hub',(POLE-.05,0,.74),(.10,.90,.09),
        holes=[moved(cylinder(.010,.16),(0,side*.37,0),ry(pi/2)) for side in (-1,1)])
    for side in (-1,1):
        part(group,'Wagon_EndBand_'+str(side),'iron',tube(.023,.037,.019),
             (POLE+.041,side*.37,.74),key='PoleRing')
        beam(group,'Wagon_Stud_'+str(side),'iron',(POLE-.118,side*.37,.74),
             (POLE+.009,side*.37,.74),.0095)
        part(group,'Wagon_StudHead_'+str(side),'iron',cylinder(.023,.012,16),
             (POLE-.106,side*.37,.74),ry(pi/2),'StudHead')


def build():
    chassis()
    for side in (-1,1):
        box('06_Deck','Wagon_Rail_'+str(side),'support',(0,side*.308,.9185),(3.24,.088,.105))
    for i,x in enumerate(CROSSES):
        box('06_Deck',f'Wagon_Cross_{i}','support',(x,0,1.002),(.092,.86,.062))
    for j in range(7):
        holes=[moved(cylinder(.014,.075,16),(x,0,0)) for x in (-.96,.96)] if j==3 else []
        plank=box('06_Deck',f'Wagon_Plank_{j}','board',(0,(j-3)*.12,1.054),(BED,.119,.042),holes=holes)
        if j==3:
            plank['removable']=True
    for step,name,role,geometry in body('Wagon',-1):
        part({7:'07_Stays',8:'08_Stakes',9:'09_Wicker'}[step],'Wagon_'+name,role,geometry)
    root=bpy.data.objects.new('PIVOT_Front',None)
    root.empty_display_size=.2
    root.location=(FRONT,0,FRONT_R)
    bpy.context.scene.collection.objects.link(root)
    bpy.context.view_layer.update()
    for ob in bpy.context.scene.objects:
        if ob.type=='MESH':
            moving=(ob['step']=='05_Pole' or 'Front_' in ob.name or
                    ob.name in ('SM_Wagon_PivotBed','SM_Wagon_FrontAxle','SM_Wagon_WearRing','SM_Wagon_Stop'))
            ob['steers']=moving
            if moving:
                ob.parent=root
                ob.matrix_parent_inverse=root.matrix_world.inverted()
    stop=root.constraints.new('LIMIT_ROTATION')
    stop.owner_space='WORLD'
    stop.use_limit_z=True
    stop.min_z=-radians(20)
    stop.max_z=radians(20)
