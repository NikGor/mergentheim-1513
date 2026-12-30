"""Рынок, well_06. Локальный X на восток, Y к Burgstraße. Короб, ворот, колпак и отвод."""
import json,sys,random
from math import sin,cos,tau,pi
from pathlib import Path
import bpy
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from mesh import Batch,V,X,Y,Z,OAK,NEW,CUT,IRON,BLACK,BOARD,SWATCH,frame
from sanzen import save_col

SWATCH.update(Water='2b3d39',Shingle='735e4a')
NAME='Marktbrunnen'
ROW=dict(id='well_06',kind='complex',asset=NAME,source='art/stadtbefestigung/Marktbrunnen.blend',
         origin=[12,-6,.032],street=[12,-2],replaces=['SM_well_06'],status='accepted')

def rings(b,loops,key,grain=None):
    n=len(loops[0])
    faces=[tuple(range(n-1,-1,-1))]
    for j in range(len(loops)-1):
        for i in range(n):
            l,r=j*n+i,j*n+(i+1)%n
            faces.append((l,r,r+n,l+n))
    faces.append(tuple(range(len(loops)*n-n,len(loops)*n)))
    b.add(sum(loops,[]),faces,key,grain)

def octagon(x,y,w,d,h,c):
    return [(x+u,y+v,h) for u,v in ((-w+c,-d),(w-c,-d),(w,-d+c),(w,d-c),(w-c,d),(-w+c,d),(-w,d-c),(-w,-d+c))]

def block(b,l,r,a,c,h,k,wear=False):
    x,y=(l+r)/2,(a+c)/2
    w,d=(r-l)/2,(c-a)/2
    top=.022 if wear else .009
    loops=[octagon(x,y,w-s,d-s,z,m) for s,z,m in
           [(.004,h,.013),(0,h+.012,.009),(0,k-top,.012),(top*.77,k,.02)]]
    rings(b,loops if wear else [octagon(x,y,w,d,h,.009),*loops[2:]],CUT)

def lip(b,l,r):
    # Канавка в кромке и две плавные потёртости, с опорными площадками под стойки.
    shapes=[]
    for x,sink in [(l,0),(-.39,0),(-.286,.011),(-.135,.006),(-.078,.011),(-.048,.032),
                   (-.024,.034),(.007,.009),(.123,.007),(.266,.014),(r,0)]:
        k=.805-sink
        shapes.append([(x,y,z) for y,z in [(-.617,.596),(-.404,.596),(-.395,.607),(-.395,k-.036),
                                          (-.409,k-.009),(-.43,k),(-.589,k),(-.612,k-.007),(-.628,k-.029),(-.628,.608)]])
    rings(b,shapes,CUT)

def apron(b):
    # Уложенные на ребро камни и тёмные мокрые промежутки вокруг подставки.
    rng=random.Random(67)
    for x,y,n in [(-.806,-.93,6),(-.494,-1.16,4),(.182,-1.105,3),(.746,-.516,4)]:
        for i in range(n):
            u,v=x+(i%2)*.18+rng.uniform(-.022,.022),y+(i//2)*.211
            h=.024-.012*u+rng.uniform(-.008,.009)
            b.wet=rng.uniform(.31,.82)
            b.tone=rng.uniform(.70,.96)
            rings(b,[octagon(u,v,.092,.107,-.048,.03),octagon(u+.007,v,.072,.089,h,.022)],CUT)
    b.wet=0
    b.tone=None

def curb(b,lod):
    rng=random.Random(606)
    for i in range(4):
        b.mat=frame((0,0,0),i*pi/2)
        b.wet=.27
        b.tone=.70
        b.box((-.586,.586),(-.58,-.405),(-1.51,.77),CUT)
        b.tone=None
        b.wet=0
        for j,(lo,hi) in enumerate([(-.085,.294),(.297,.593),(.596,.805)]):
            w=.627 if j==2 else .602
            l,r=(-w,.395) if j!=1 else (-.395,w)
            a=rng.uniform(-.135,.19)
            for x,y in ([(l,a-.002),(a+.002,r)] if lod==0 and j!=2 else [(l,r)]):
                b.wet=(.18 if i in (0,1) else .055) if j<2 else .04
                b.tone=rng.uniform(.85,1.12) if j<2 else 1.14
                if lod==0 and i==0 and j==2:lip(b,x,y-.002)
                elif lod==0:
                    block(b,x,y-.002,-w+rng.uniform(-.004,.003),-.395,lo,hi,j==2)
                else:b.box((x,y),(-w,-.395),(lo,hi),CUT)
        b.tone=None
        b.wet=0
    b.mat=frame((0,0,0))
    if lod<2:
        b.box((-.41,.41),(-.41,.41),(.011,.028),BLACK)
        b.add([(-.41,-.41,.063),(.41,-.41,.063),(.41,.41,.063),(-.41,.41,.063)],[(0,1,2,3)],'Water',X)
    else:b.box((-.41,.41),(-.41,.41),(.011,.054),CUT)
    if not lod:apron(b)
    b.wet=.34
    if not lod:block(b,-.55,-.075,-1.035,-.603,-.08,.206,True)
    else:b.box((-.55,-.075),(-1.035,-.603),(-.08,.206),CUT)
    b.wet=0

def drain(b,lod):
    # От подставки мимо южного края мостка до ручья. Отметки от COL_Marktplatz.
    if lod==2:return
    stations=[(-.09,-.82),(.36,-.84),(.82,-.79),(1.4,-.79),(1.93,-.824),(2.42,-.836),(3.02,-.88),(3.53,-.90),(3.98,-.92)]
    for i,((x,y),(u,v)) in enumerate(zip(stations,stations[1:])):
        def p(a,c,t,z):
            return a,c+t,.043-.014*a+z
        b.tone=.70+.04*(i%3)
        b.wet=.85
        section=[(-.144,-.084),(.144,-.084),(.144,.024),(.087,.024),(.058,0),(-.058,0),(-.087,.024),(-.144,.024)]
        b.solid(*[[p(a,c,t,z) for t,z in section] for a,c in ((x,y),(u-.002,v))],CUT)
        if not lod:
            b.tone=None
            b.add([p(a,c,t,.003) for a,c,t in [(x,y,-.041),(u,v,-.049),(u,v,.046),(x,y,.039)]],[(0,1,2,3)],'Water',X)
    b.tone=None
    b.wet=0

def frame_and_roof(b,lod):
    rng=random.Random(66)
    for i in range(4):
        b.mat=frame((0,0,0),i*pi/2)
        if lod:b.box((-.57,-.45),(-.57,-.45),(.784,2.025),OAK)
        else:
            rings(b,[octagon(-.51+dx,-.51+dy,w,.061,h,.009) for h,w,dx,dy in
                     [(.785,.062,0,0),(1.224,.06,rng.uniform(-.006,.006),.002),(1.76,.063,.002,-.004),(2.04,.061,0,0)]],OAK,Z)
            b.box((-.58,-.44),(-.58,-.44),(.805,.843),IRON)
            for x in (-.51,.51):b.rod((x,-.588,1.84),(x,-.565,1.84),.014,NEW,7)
        b.box((-.585,.455),(-.578,-.442),(2.01,2.119),OAK,X)
        if lod<2:
            for d in (-1,1):
                b.beam((.5*d,-.51,1.793),(.258*d,-.51,2.044),.073,.092)
        b.beam((-.704,-.704,2.076),(0,0,2.743),.09,.092)
        def panel(l,r,h,k,lift,key):
            def line(t,s,z):
                return (t*(.764-s),s-.764,2.091+s*.918+(lift if s==h else lift*.18)+z)
            pts=[line(t,s,z) for z in (-.037,0) for t,s in [(l,h),(r,h),(r,k),(l,k)]]
            if lift:
                # Верх и видимый торец. Боковые швы темнее из-за сплошной подшивки.
                b.add(pts,[(4,5,6,7),(0,1,5,4)],key,V((0,1,.918)))
            else:b.solid(pts[:4],pts[4:],key,V((0,1,.918)))
        panel(-1,1,0,.751,0,'Shingle')
        if not lod:
            for row in range(7):
                n=12-row if row<4 else 15-2*row
                for j in range(n):
                    h=.105*row+rng.uniform(-.016,.009)
                    k=min(.751,h+.129)
                    b.tone=rng.uniform(.72,1.23)
                    panel(-1+2*j/n,-1+2*(j+.948)/n,h,k,.041+rng.uniform(-.004,.008),'Shingle')
            b.tone=None
            b.beam((-.77,-.77,2.121),(0,0,2.835),.076,.055,OAK)
    b.mat=frame((0,0,0))
    profile=[(2.748,.073),(2.819,.08),(2.854,.048),(2.87,.072),(2.902,.074),(2.919,.038),(2.958,.06),(3.001,.004)]
    if lod:profile=[profile[0],profile[3],profile[-1]]
    rings(b,[[(r*cos(a*pi/5),r*sin(a*pi/5),h) for a in range(10)] for h,r in profile],OAK,Z)

def hoist(b,lod):
    h=1.53
    for s in (-1,1):
        x=s*.511
        b.box((x-.052,x+.052),(-.457,.457),(1.421,1.634),OAK,Y)
        if not lod:
            for y in (-.39,.39):b.rod((x,y,1.615),(x,y,1.648),.016,NEW,7)
            b.rod((x-.07,0,h),(x+.07,0,h),.086,IRON,12)
    b.rod((-.606,0,h),(.691,0,h),.038,IRON,10)
    b.rod((-.434,0,h),(.434,0,h),.088,OAK,16 if not lod else 8)
    b.beam((.667,0,h+.018),(.667,-.109,1.272),.044,.045,IRON)
    b.rod((.638,-.109,1.272),(.888,-.109,1.272),.017,IRON,8)
    b.rod((.701,-.109,1.272),(.87,-.109,1.272),.028,OAK,9,.036)
    if not lod:
        for x in (-.402,.402):b.rod((x-.014,0,h),(x+.014,0,h),.094,IRON,14)
        # Спираль на барабане переходит в вертикальную ветвь у передней касательной.
        b.tone=1.23
        spiral=[]
        for i in range(81):
            a=i*tau/10
            spiral.append([(-.162+.002025*i+.011*cos(t),-(.097+.011*sin(t))*cos(a),h+(.097+.011*sin(t))*sin(a))
                           for t in (tau*k/5 for k in range(5))])
        rings(b,spiral,NEW,X)
    else:b.rod((-.16,0,h),(.01,0,h),.105,NEW,9)
    b.rod((0,-.097,1.096),(0,-.097,h),.011,NEW,7)
    b.tone=None
    if not lod:
        b.eye((0,-.097,1.099),.031,.016,.018,Y,10,NEW)
    n=14 if not lod else 8
    for i in range(n):
        def stave(a,r,z):return r*cos(a),-.097+r*sin(a),z
        angles=[tau*i/n,tau*(i+.98)/n]
        b.solid(*[[stave(a,r,z) for a,r in [(angles[0],w-.019),(angles[0],w),(angles[1],w),(angles[1],w-.019)]]
                  for w,z in ((.122,.657),(.157,.959))],OAK,Z)
    b.rod((0,-.097,.66),(0,-.097,.682),.119,OAK,10)
    for z in (.706,.901):
        r=.123+(z-.657)*.116
        b.eye((0,-.097,z),r+.009,r-.009,.032,Z,n,IRON)
    for s in (-1,1):
        b.rod((s*.156,-.097,.919),(s*.122,-.097,1.023),.008,IRON,6)
        b.rod((s*.122,-.097,1.023),(0,-.097,1.105),.008,IRON,6)

def main(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system='METRIC'
    for i in range(3):
        layer='LOD'+str(i)
        b=Batch(NAME+'_Body_'+layer,layer)
        curb(b,i)
        drain(b,i)
        frame_and_roof(b,i)
        hoist(b,i)
        if i==2:b.tags=[(OAK if key==NEW else key,g,a) for key,g,a in b.tags]
        o=b.finish()
        print(layer,len(o.data.loop_triangles),len(o.data.materials))
        assert len(o.data.loop_triangles)<=6000
    b=Batch(NAME,'Collision')
    b.box((-.625,.625),(-.625,.625),(-1.51,2.13),CUT)
    b.box((-.55,-.075),(-1.035,-.605),(-.09,.206),CUT)
    b.box((.58,.89),(-.155,.045),(1.23,1.57),CUT)
    save_col(b)
    for name in ('Collision','LOD1','LOD2'):
        col=bpy.data.collections[name]
        col.hide_render=col.hide_viewport=True
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Marktbrunnen.blend'),compress=True)
    (out/'brunnen.json').write_text(json.dumps([ROW],indent=2)+'\n')

if __name__=='__main__':
    out=Path(sys.argv[-1]).resolve()
    assert not out.is_relative_to(HERE.parents[1])
    main(out)
