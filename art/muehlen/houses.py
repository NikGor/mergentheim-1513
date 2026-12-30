"""Наружный фахверк. Та же сетка поперечных рам, уклон и высоты, что у остова."""
import math
from mathutils import Matrix, Vector as V
from surface import Batch,X,Y,Z,OAK,FRESH,WOOD,IRON,STONE,LIME,TILE,DARK
import layout as L


def window(b,x,z,side,mill):
    level=b.level
    w,h=(1.03,1.05) if mill else (.93,1.01)
    b.box((x,.235 if not level else .035,z),(w,.045,h),DARK)
    if level:
        return
    for s in (-1,1):
        b.box((x+s*(w+.07)/2,-.01,z),(.075,.16,h+.12),OAK)
        b.box((x,-.045,z+s*(h+.073)/2),(w+.25,.22,.076),OAK)
    for s in (-1,1):
        b.face([(x+s*w/2,y,z+dy) for y,dy in ([(.075,-h/2),(.215,-h/2),(.215,h/2),(.075,h/2)] if s<0
                     else [(.075,h/2),(.215,h/2),(.215,-h/2),(.075,-h/2)])],OAK,Z)
    b.box((x,-.027,z-h/2-.063),(w+.31,.355,.079),OAK)
    if side%4==0:
        for i in range(5):
            p=x+.125+.056*i
            b.face([(p,.14+.024*(i%2),z-h*.475),(p+.057,.14+.024*((i+1)%2),z-h*.475),
                    (p+.057,.16+.024*((i+1)%2),z+.42),(p,.16+.024*(i%2),z+.42)],LIME,Z)
    for r in (-.175,.175):
        b.box((x+r,-.018,z),(.046,.039,h),OAK)
    b.box((x,-.018,z+.135),(w,.046,.048),OAK)
    if side%3!=1:
        # Две ставни на разных углах. Прямой край прикрывает петлю.
        for s in (-1,1):
            t=-s*(.20 if side%3==0 else .70)
            rot=Matrix.Rotation(t,3,"Z")
            base=V((x+s*(w/2+.065),-.12,z))
            offset=rot@V((s*.24,0,0))
            for n in range(3):
                b.box(base+rot@V((s*(.08+.16*n),0,0)),(.157,.055,h-.003*n),OAK if mill else WOOD,rot,grain=Z,age=.32)
            for k in (-1,1):
                b.box(base+offset+rot@V((0,-.04,.32*k)),(.49,.026,.057),IRON,rot)
    else:
        for i in range(5):
            b.box((x+(i-2)*.199,-.091,z),(.195,.058,h-.02),OAK if mill else WOOD)
        b.beam((x-.48,-.134,z-.43),(x+.48,-.134,z+.43),.055,.052,OAK)


def bored_end(b,x,z,depth):
    # Стружка снята с торца. Видим бережок и глубокий канал до другого конца.
    n=14
    def rim(y,r):
        return [V((x+r*math.cos(math.tau*j/n),y,z+r*math.sin(math.tau*j/n))) for j in range(n)]
    def sleeve(front,back,material,reverse):
        faces=[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
        b.add(front+back,[f[::-1] for f in faces] if reverse else faces,material,Y)
    a,c=rim(-depth,.14),rim(-.039,.14)
    d,e=rim(-depth,.036),rim(-.039,.036)
    sleeve(a,c,WOOD,True)
    sleeve(d,e,DARK,False)
    sleeve(a,d,WOOD,False)
    sleeve(c,e,WOOD,True)


def entry(b,x,width,h,mill,back):
    style=OAK if mill else WOOD
    if back:
        return
    if mill:
        b.box((x,.12,h/2),(width,.04,h),DARK)
    if b.level:
        return
    for j in (-1,1):
        b.box((x+j*(width+.17)*.5,.04,h*.5),(.17,.24,h),OAK)
        b.box((x+j*(width+.18)*.5,-.05,.245),(.28,.32,.49),STONE)
    b.box((x,0,h+.075),(width+.48,.24,.15),OAK)
    if mill:
        for j in range(9):
            b.box((x+(j-4)*width/9,.025,h*.5),(width/9-.008,.065,h-.055),style,age=.095 if j==6 else .70)
        for j in (-1,1):
            b.box((x+j*width*.24,-.042,h*.55),(width*.46,.043,.095),IRON)
            b.box((x+j*width*.24,-.042,.26),(width*.46,.043,.095),OAK)
    else:
        # Створки раскрыты наружу. Оставляем весь свет от порога до двора.
        for j in (-1,1):
            x0=x+j*(width/2+.065)
            rot=Matrix.Rotation(j*1.693,3,"Z")
            base=V((x0,-.06,h/2))
            for k in range(7):
                pos=base+rot@V((-j*(k+.5)*width/14,0,0))
                b.box(pos,(width/14-.008,.064,h-.05),style,rot)
            for k in (-1,1):
                b.box(base+rot@V((-j*width/4,-.067,k*.74)),(width/2,.055,.084),IRON,rot)
            for k in (-1,1):
                pin=base+k*.74*Z
                b.cylinder(pin-.114*Z,pin+.114*Z,.028,IRON,8)
                b.beam(pin,pin+.121*Y,.05,.058,IRON)
        # Заказ готов к выдаче у глухого участка стены, вне проезда.
        for k in (-.68,-.185):
            b.box((x-2.67,k,.082),(1.24,.15,.152),OAK)
        for k in range(7):
            px=x-3.10+(k%4)*.286+(k//4)*.143
            z=.291+(k//4)*.246
            bored_end(b,px,z,(.793,.895,.852,.938,.833,.969,.814)[k])
        for x0 in (-3.287,-2.066):
            for y in (-.68,-.185):
                b.prism([(x0-.076,y,.157),(x0+.076,y,.157),(x0,y,.307)],Y*.076,OAK)
        # В проезде камень с колёсной колеёй и разными пороговыми плитами.
        for j in range(7):
            x0=(j-3)*.365
            b.box((x0,-.045,.012),(.356,.475,.062+b.rng.uniform(-.009,.008)),STONE)
        for j in (-1,1):
            # Кованая проушина у места запора ворот. Конические головки заклёпок.
            rot=Matrix.Rotation(j*1.693,3,"Z")
            base=V((x+j*(width/2+.065),-.06,h/2))
            for k in (-1,1):
                for i in (.099,.495,.881,1.245):
                    q=base+rot@V((-j*i,-.091,k*.74))
                    b.cylinder(q,q-rot@Y*.028,.026,IRON,6,r2=.009)
            b.beam(base+rot@V((-j*.123,.065,-.72)),base+rot@V((-j*1.18,.065,.66)),
                   .104,.048,OAK)
        for n in range(3):
            b.transfer(14,(-2.968+.37*n,-1.035,.021),.47*X,.49*Y)
        for m in (-1,1):
            b.transfer(11,(m*3.77,-.026,.129),.68*X,Z*.336)


def side(b,mill,width,depth,axes,break_at,eave,ridge,end,main,back):
    lod=b.level
    w=width/2
    gate=main or (back and not mill)
    center=7.5 if mill else 0
    span=2.40 if mill else 2.73
    h=2.15 if mill else 2.70
    if not mill:
        for a,c in ([(-w,center-span/2),(center+span/2,w)] if gate else [(-w,w)]):
            b.box(((a+c)/2,.136,-.625),(c-a,.27,1.87),STONE)
    for floor,(low,high) in enumerate(((0,break_at),(break_at,eave))):
        hasdoor=gate and not floor
        offset=0 if floor==0 else -.052
        if hasdoor:
            entry(b,center,span,h,mill,back)
        if lod==1:
            for a,c in ([(-w,center-span/2),(center+span/2,w)] if hasdoor else [(-w,w)]):
                b.box(((a+c)/2,.155+offset,(high+low)/2),(c-a,.125,high-low),LIME)
            if hasdoor:
                b.box((center,.155,(h+high)/2),(span,.125,high-h),LIME)
        for i,(l,r) in enumerate(zip(axes,axes[1:])):
            u,v=l+.115,r-.115
            center_x=(l+r)/2
            door_here=hasdoor and l<=center<=r
            opening=not door_here and (i+floor+int(back))%3!=0 and r-l>2.20
            if lod==0:
                z0=low+.18
                z1=high-.42
                fields=[(u,v,z0,z1)]
                if hasdoor:
                    left,right=center-span/2,center+span/2
                    if l<right and r>left:
                        fields=[(u,min(v,left),z0,z1),(max(u,right),v,z0,z1),
                                (max(u,left),min(v,right),h,z1)]
                winz=low+1.29
                if opening:
                    a,c=center_x-.46,center_x+.46
                    fields=[(u,a,z0,z1),(c,v,z0,z1),(a,c,z0,winz-.49),(a,c,winz+.49,z1)]
                for a,c,z,t in fields:
                    if c-a>.001 and t-z>.001:
                        b.box(((a+c)/2,.14+offset,(z+t)/2),(c-a,.10,t-z),LIME)
                if not opening and not door_here:
                    if (i+floor)%2:
                        u,v=v,u
                    b.beam((u,.012+offset,z0+.074),(v,.012+offset,z1-.074),.136,.14,OAK)
            if opening:
                window(b,center_x,low+1.29,i+floor+int(back),mill)
        for x in axes:
            if hasdoor and abs(x-center)<span/2:
                continue
            b.box((x,.065+offset,(low+high-.24)/2),(.23,.179,high-low-.60),OAK)
            if not lod and main:
                for dz in (low+.245,high-.48):
                    for hand in (-1,1):
                        a=V((x+hand*.056,offset-.034,dz))
                        b.cylinder(a,a+.025*Y,.015,OAK,6)
        for z,t in ((low+.09,.18),(high-.315,.21),(high-.105,.21)):
            if lod==1 and t==.18 and floor:
                continue
            ranges=[(-w,w)]
            if hasdoor and z<h:
                ranges=[(-w,center-span/2),(center+span/2,w)]
            for a,c in ranges:
                b.box(((a+c)/2,.055+offset,z),(c-a,.201,t),OAK,age=.23 if low==0 and z<.20 else .60)
        if not lod and main:
            if not floor:
                b.transfer(8,(-width/2+1.29,.081,.57),.88*X,.66*Z)
                b.transfer(13,(width/2-.57,.085,1.74),.54*X,1.18*Z)
            else:
                b.transfer(10,(-width/2+.63,.028,low+.87),.65*X,.72*Z)
        if not lod:
            for x in axes[1:-1]:
                b.box((x,-.038,high-.108),(.192,.34,.201),OAK)
    if end:
        if lod:
            b.prism([(-w,.055,eave),(w,.055,eave),(0,.055,ridge)],(0,.15,0),LIME)
        else:
            # Два отверстия в плоскости щипца. Откосы доходят до тёмной подложки.
            half=lambda z:w*(1.-z/(ridge-eave))
            lo,hi=2.06,3.04
            def panel(x0,x1,x2,x3,z0,z1):
                pts=[(x0,.055,eave+z0),(x1,.055,eave+z0),(x2,.055,eave+z1)]
                if x2!=x3:
                    pts.append((x3,.055,eave+z1))
                b.prism(pts,(0,.15,0),LIME)
            panel(-w,w,half(lo),-half(lo),0.,lo)
            panel(-half(lo),-1.11,-1.11,-half(hi),lo,hi)
            panel(-.21,.21,.21,-.21,lo,hi)
            panel(1.11,half(lo),half(hi),1.11,lo,hi)
            panel(-half(hi),half(hi),0.,0.,hi,ridge-eave)
        step=1.28 if not lod else 1.86
        for i in range(-int(w/step),int(w/step)+1):
            x=i*step
            dz=(ridge-eave)*(1-abs(x)/w)
            b.box((x,.003,eave+dz*.5),(.15,.16,dz),OAK)
        if not lod:
            for dz in (1.75,3.55,5.13):
                half=w*(1-dz/(ridge-eave))
                b.box((0,-.006,eave+dz),(half*2,.18,.15),OAK)
            for k in (-1,1):
                window(b,k*.66,eave+2.55,3,mill)
                b.beam((k*.13,-.055,eave+3.68),(k*1.68,-.055,eave+3.05),.10,.14,OAK)


def covering(b,p,q,u,half,mill,side):
    # Жёсткая кромка каждого ряда и сдвинутые швы на видимом скате.
    # Снизу остаётся настил. Верхняя часть под соседним рядом в игру не попадает.
    slope=q-p
    count=math.ceil(slope.length/(.222 if mill else .247))
    step=slope/count
    coat=TILE if mill else WOOD
    for j in range(count):
        individual=b.level==0 and ((mill and side<0) or j<2)
        n=math.ceil(half*2/.225) if individual else 1
        span=2*half/n
        offset=.5 if j%2 and individual else 0
        for i in range(n+int(offset>0)):
            left=max(-half,(i-offset)*span-half)+.001
            right=min(half,(i+1-offset)*span-half)-.001
            base=p+step*j+Z*.126
            lip=Z*b.rng.uniform(.018,.035)
            front=base+step*b.rng.uniform(-.135,-.036)
            a=front+left*u+lip
            c=front+right*u+lip+Z*b.rng.uniform(-.003,.003)
            d,e=base+step*1.03+right*u,base+step*1.03+left*u
            pts=[a,c,d,e,c-lip,a-lip]
            faces=[(0,1,2,3),(5,4,1,0)]
            if (c-a).cross(d-a).z<0:
                faces=[f[::-1] for f in faces]
            b.add(pts,faces,coat,u if mill else slope.normalized(),age=.51)


def roof(b,mill,width,depth,eave,ridge):
    half=depth*.5 if mill else width*.5
    length=width if mill else depth
    pivot=V((0,depth/2,0))
    u,v=(X,Y) if mill else (Y,-X)
    coat=TILE if mill else WOOD
    lod=b.level
    for s in (-1,1):
        e=half+(.365 if mill else .215)
        low=eave-(e-half)*(ridge-eave)/half
        p=pivot+s*e*v+low*Z
        q=pivot+ridge*Z
        dx=u*(length/2+.22)
        pts=[p-dx,p+dx,q+dx,q-dx]
        if lod==2:
            b.face(pts,coat,u,top=True)
            continue
        b.prism(pts,.125*Z,coat,u)
        covering(b,p,q,u,dx.length,mill,s)
        b.beam(p-dx,p+dx,.146,.16,OAK)
        for d in (-1,1):
            b.beam(p+d*dx,q+d*dx,.145,.16,OAK)
        if lod==0:
            # Видимые торцы стропил, нижняя обрешётка, слоистая кромка покрытия.
            for j in range(1,math.ceil(length/.82)+1):
                along=(j/(math.ceil(length/.82)+1)-.5)*length
                a=p+along*u-.095*Z
                b.beam(a,a+(q-p)*.107,.11,.15,OAK)
            for j in (1,2,3):
                a=p+(q-p)*(.024*j)-.035*Z
                b.beam(a-dx,a+dx,.062,.06,OAK)

    if not lod:
        axis=pivot+(ridge+.137)*Z
        for j in range(math.ceil(length/.51)):
            a=axis+u*(-length/2+j*.51-.15)
            b.cylinder(a,a+.524*u,.103,coat,8)


def envelope(b,mill):
    width,depth,break_at,eave,ridge=(24,11,2.75,5.50,12.65) if mill else (8.40,11.34,3.32,5.66,12.472)
    if b.level==2:
        b.replace.update({STONE:OAK,WOOD:OAK})
        b.box((0,depth/2,eave*.5),(width,depth,eave),LIME)
        for s in (-1,1):
            if mill:
                a,c=(-11.8,-4.65) if s<0 else (.85,11.8)
                b.box(((a+c)/2,depth/2,-1.62),(c-a,depth-.41,3.24),OAK)
            else:
                b.box((s*2.7,depth/2,-.79),(2.6,depth-.41,1.58),OAK)
        for sign in (-1,1):
            for x in (L.XROWS if mill else (-4.05,-1.48,1.48,4.05)):
                layer=depth/2+sign*(depth/2+.035)
                a=V((x-.095,layer,0))
                r=.19*X
                t=eave*Z
                pts=[a,a+r,a+r+t,a+t]
                b.face(pts if sign<0 else pts[::-1],OAK,Z)
        for s in (-1,1):
            w=(depth if mill else width)/2
            axis=V((s*width/2,depth/2,0)) if mill else V((0,depth*(s+1)/2,0))
            u=(Y if mill else -X)*s
            b.face([axis-w*u+Z*eave,axis+w*u+Z*eave,axis+Z*ridge],LIME)
        for z in (.12,break_at,eave-.15):
            b.box((0,depth/2,z),(width+.08,depth+.08,.23),OAK)
        b.box((width*.313 if mill else 0,-.055,1.18),(2.4,.15,2.36),OAK)
        for i in range(-3,4):
            b.box((i*(3 if mill else 1.2),-.056,break_at+1.28),(.72,.15,.86),OAK)
    else:
        for j in range(4):
            w,d=(width,depth) if j%2==0 else (depth,width)
            b.transform=Matrix.Rotation(j*math.pi/2,3,"Z")
            b.offset=V((0,depth/2,0))-b.transform@V((0,d/2,0))
            end=bool(j%2)==mill
            if mill:
                axes=L.XROWS if not end else (-5.36,-2.68,0,2.68,5.36)
            else:
                axes=(-4.06,-1.48,1.48,4.06) if end else (-5.53,-2.75,0,2.75,5.53)
            # Бюджет режем на скрытых за соседями брусьях. Уличный фасад тесаный.
            b.fine=mill or j==0
            side(b,mill,w,d,axes,break_at,eave,ridge,end,j==0,j==2)
            b.fine=True
        b.transform=Matrix.Identity(3)
        b.offset=V()
        if not mill:
            # Боковые устои проезда оставляют проход от порога до двора.
            for s in (-1,1):
                b.box((s*2.7,depth/2,-.812),(2.4,depth-.12,1.56),STONE)
                b.box((s*1.44,depth/2,1.19),(.15,depth-.12,3.14),LIME)
                b.box((s*1.38,depth/2,.132),(.08,depth-.12,.33),STONE)
                if not b.level:
                    for y in (.22,2.77,5.67,8.52,11.11):
                        b.box((s*1.36,y,1.465),(.15,.19,2.35),OAK)
            b.box((0,depth/2,2.901),(2.76,depth-.1,.16),WOOD)
            if not b.level:
                for y in (.22,2.77,5.67,8.52,11.11):
                    b.box((0,y,2.725),(2.89,.19,.19),OAK)
    roof(b,mill,width,depth,eave,ridge)
