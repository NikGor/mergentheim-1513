"""Видимый слой по принятой коллизии. Все расстояния и карта высот в метрах."""
import numpy as np
from PIL import Image
import shapely as geo
from surface import HERE
from dinge.layout import traces
from stadtaufbau.geometry import Surface


def drift(x):
    return .16*np.sin(x*.43)+.12*np.cos(x*.17)


def channel(x,axis):
    return axis(x)-1.82+.07*np.sin(x*.65)+.035*np.sin(x*2.7)


def profiles(city,keys):
    for b in city['buildings']:
        if b['id'] in keys:
            i = b['door']['edge']
            points = b['outline']
            a,b = np.array([points[i],points[(i+1)%len(points)]])
            yield a,b
    yield np.array([-114.2174,59.3102]),np.array([-106.7466,60.4678])
    yield np.array([-51.593,62.5801]),np.array([-36.388,65.824])


DUNG = ((-141.688,30.744),(-113.4,82.96),(-100.45,84.83))


def path_to_barn(city):
    barn = next(b for b in city['buildings'] if b['id']=='barn_-1116_860')
    return geo.LineString([[-112.465,72.686],[-112.85,77.9],[-106.45,79.7],
                           [-108.1,81.9],*barn['door']['path'][1::-1]])


def visible(m,base,area,sills,axis,city,sample):
    rng = np.random.default_rng(2831)
    left,_,right,_ = area.bounds
    walls = list(profiles(city,{k for k,*_ in sills}))
    wall = geo.MultiLineString(walls)
    path = path_to_barn(city)
    extra = []
    # Две пары бортов и дно. В ближнем плане земля разбита чаще.
    for u in np.arange(left+.31,right-.25,.43):
        for v in [-.23,-.145,-.057,0,.057,.145,.23]:
            x = u+rng.uniform(-.081,.081)
            extra.append([x,channel(x,axis)+v+rng.uniform(-.018,.018)])
    for a,b in walls:
        vec = b-a
        normal = np.array([-vec[1],vec[0]])/np.linalg.norm(vec)
        if normal[1]*(axis(a[0])-a[1])<0:
            normal = -normal
        for p in np.linspace(a,b,int(np.linalg.norm(vec)*2.65)):
            for offset in [.035,.26,.43,.58,.76]:
                extra.append(p+offset*normal+rng.uniform(-.047,.047,2))
    for p in geo.get_coordinates(geo.segmentize(path,.23)):
        extra.extend(p+rng.uniform(-.9,.9,(11,2)))
    pools = []
    for u in [-145,-134.3,-122.7,-110.04,-106.5,-95.6,-80.2,-69,-59.2,-48.3,-39.8]:
        if not left+1.5<u<right-1.5:
            continue
        z = channel(u,axis)
        length = rng.uniform(.56,1.04)
        width = rng.uniform(.19,.35)
        pools.append((u,z,length,width,base.height([u,z])-.005))
        for _ in range(85):
            dx,dz = rng.uniform(-1.16,1.16,2)*[length,width]
            extra.append([u+dx,z+.16*dx+dz])
    # Ответвление от изношенной дорожки к дровам.
    path = geo.MultiLineString([list(path.coords),[[-106.,79.1],[-104.5,80.8],[-102.4,84.63]]])
    for p in geo.get_coordinates(geo.segmentize(path.geoms[1],.27)):
        extra.extend(p+rng.uniform(-.9,.9,(9,2)))
    for p in DUNG:
        if area.buffer(-1.).contains(geo.Point(p)):
            extra.extend(p+rng.uniform(-.82,.82,(113,2)))
    # Реальный отпечаток читается в рельефе и маске грязи.
    stamp = np.asarray(Image.open(HERE/'hoof.png').convert('RGBA'),float)/255
    marks = []
    for u in np.arange(left+2,right-1.8,6.45):
        for j in range(3):
            x = u+.75*j
            z = axis(x)+drift(x)+rng.uniform(-.13,.13)
            marks.append([x,z])
            extra.extend([x,z]+rng.uniform(-.29,.29,(25,2)))
    p = np.unique(base.triangles[:,:,[0,2]].reshape(-1,2),axis=0)
    # Одни и те же станции по обе стороны канавки. Иначе диагонали
    # перескакивают через её дно и пропадает глубина между отсчётами.
    px,pz = p.T
    keep = (abs(abs(pz-axis(px)-drift(px))-.79)>.214)|(px<left+.3)|(px>right-.3)
    p = p[keep]
    for u in np.arange(left+.33,right-.30,.233):
        for sign in (-1,1):
            center = axis(u)+drift(u)+sign*.79
            width = 1+.115*np.sin(4.3*u+sign)+.065*np.cos(13.2*u)
            for v in [-.139,-.055,0,.055,.139]:
                extra.append([u,center+v*width])
    detail_rng = np.random.default_rng(907)
    for name,origin,t,n,r in traces(city):
        for u,v in detail_rng.uniform([-r-.37,-.31],[r+.37,1.04],(43,2)):
            extra.append(origin+t*u+n*v)
    extra = np.array(extra)
    extra = extra[geo.contains_xy(area.buffer(-.30),*extra.T)]
    pts = np.vstack([p,extra])
    a,b = geo.STRtree(geo.points(pts)).query(geo.points(pts),predicate='dwithin',distance=.019)
    pts = np.delete(pts,np.unique(a[(a>b)&(a>=len(p))]),axis=0)
    x,z = pts.T
    h = sample(base,pts)
    d = z-axis(x)
    offset = d-drift(x)
    wheel = abs(abs(offset)-.79)/(1+.115*np.sin(4.3*x+np.sign(offset))+.065*np.cos(13.2*x))
    trough = abs(z-channel(x,axis))
    cloud = .44*np.sin(x*1.35+z*.44)+.28*np.cos(2.6*z-x)+.28*np.sin(.62*x-.9*z)
    speck = rng.uniform(-1,1,len(h))
    rut = np.exp(-(wheel/.071)**2)
    lip = np.exp(-((wheel-.132)/.046)**2)
    wet = .085+.13*cloud+.055*speck
    dirt = .21+.17*cloud+.12*speck
    tone = 1.07+.13*cloud+.09*speck
    # Валик над мелкой колеёй COL, без ступеней для капсулы.
    height = (-.026*rut+.015*lip)*(1+.105*cloud+.07*speck)
    height += (.005+.003*lip)*speck+.0025*np.sin(x*4.62-z*5.4)
    wet += rut*(.31+.09*cloud)+lip*.05
    dirt += .28*lip+.13*rut
    tone -= .135*rut-.095*lip+.13*speck*lip
    # Ил и промытая канавка между двумя неровными щёчками.
    bank = np.exp(-((trough-.169)/.061)**2)
    seam = np.exp(-(trough/.064)**2)
    height += .022*bank*(1+.4*speck)-.022*seam
    mud = np.exp(-(trough/.29)**2)
    wet += .54*mud
    dirt += .46*mud
    tone -= .09*mud
    for u,v,rx,rz,level in pools:
        dx = x-u
        r = np.hypot(dx/rx,(z-v-.16*dx)/rz)
        r += .075*np.sin(17*x+12*z)+.045*speck
        bowl = np.clip((1.18-r)*2.2,0,1)
        height += bowl*(level-.021+.012*r+.003*speck-h-height)
        wet += .61*np.clip(1.7-r,0,1)
        tone -= .13*np.clip(1.8-r,0,1)
    foot = geo.distance(geo.points(pts),wall)
    drip = np.exp(-((foot-.44-.036*np.sin(x*4))/.087)**2)
    shade = np.clip(1-foot/.59,0,1)
    height += -.012*drip+.009*shade
    wet += .33*drip+.24*shade
    dirt += .47*shade
    tone -= .22*shade
    # Глинистые брызги под свесом.
    dirt += shade*(.19+.24*speck)
    tone -= .1*drip*speck
    # Брызги у цоколя переходят в пятна земли, высохшей неравномерно.
    humid = np.clip(1-foot/(1.03+.29*cloud+.19*speck),0,1)
    mottled = np.clip(.7+.43*np.sin(3.2*x-1.6*z)+.26*speck,0,1)
    soot = .065+.05*speck+.38*humid*mottled
    wet += .47*humid*mottled
    tone -= .27*humid*mottled
    # Широкие линзы глины у раскатанной середины. Крупный рельеф
    # сходит к нулю у стен, на проходах к порогам и перед бровкой.
    bench = np.clip((abs(offset)-1.04)*2.8,0,1)*np.clip((5.6-abs(d))*.72,0,1)
    bench *= np.clip((foot-.71)*2,0,1)*np.clip((trough-.39)*3,0,1)
    vein = np.sin(.93*x-.74*z+.26*np.sin(2.1*z))+.74*np.cos(.66*x+1.79*z)
    vein += .32*np.sin(3.21*x-2.57*z)+.27*speck
    hollow = np.clip((vein+.13)*1.03,0,1)
    dry = np.clip((-vein+.03)*1.16,0,1)
    apron = np.clip((6.2-abs(d))*.63,0,1)
    height += bench*(.025*dry-.024*hollow+.018*speck+.009*np.cos(5.4*x+z*2.83))
    dirt += apron*(.92-.26*hollow+.13*cloud)
    wet += apron*(.245*hollow-.16*dry-.054)*(1-.81*mud)
    soot = np.maximum(0,soot-.062*apron)
    tone += apron*(.34*dry-.125*hollow+.128*speck+.092)
    for name,p,t,n,r in traces(city):
        u,v = (pts-p) @ t,(pts-p) @ n
        radius = np.hypot(u/(r+.24), (v-.15)/.64)
        patch = np.clip((1.29-radius+.18*speck+.13*np.sin(x*11+z*4))*2,0,1)
        if name.startswith('Bench'):
            # Каблуки под передней кромкой и светлый истёртый край.
            scuff = np.exp(-((v-.43)/.23)**2)*patch
            dirt += .41*scuff
            wet -= .39*scuff
            tone += .52*scuff
            soot *= 1-.85*scuff
        elif name in ('FireBarrel','Trough'):
            spill = np.exp(-((u-.17*np.sin(6*v))/(.16+.1*mottled))**2-((v-.76)/.55)**2)
            soaked = np.maximum(patch,spill)
            wet += soaked
            tone -= .37*soaked
            soot += .49*soaked
        else:
            wet += .37*patch
            soot += .23*patch
            tone -= .25*patch
    # Сбита трава на пути к амбару, бровки сырые.
    dist = geo.distance(geo.points(pts),path)
    trail = np.clip((.83+.14*speck+.09*cloud-dist)*2,0,1)
    height -= .019*trail
    dirt += .28*(1-trail)*np.clip((z-76)/3,0,1)
    tone += .48*trail-.26*np.clip((z-72)/6,0,1)
    wet += .23*np.exp(-((dist-.69)/.27)**2)
    for u,v in DUNG:
        r = np.hypot((x-u)*1.23,(z-v)*1.83)
        mass = np.clip(1-r**1.6+.12*cloud+.15*speck,0,1)
        height += mass*.24
        tone -= .35*mass
        dirt += .66*mass
        wet += .71*mass
    a,b = np.array(city['drives']['ochsengasse-13']['path'])
    side = (b-a)/np.linalg.norm(b-a)
    t = (pts-a)@side
    q = (pts-a)@[-side[1],side[0]]
    cart = np.exp(-((abs(q)-.79)/.14)**2)*np.clip(np.minimum(t+1,23-t),0,1)
    wet += .32*cart
    tone -= .18*cart
    height -= .009*cart
    for u,v in marks:
        ids = np.flatnonzero((abs(x-u)<.31)&(abs(z-v)<.31))
        i,j = (((pts[ids]-[u,v])/.62+.5)*stamp.shape[:2]).astype(int).T
        rgba = stamp[i,j]
        ink = rgba[:,3]
        height[ids] += np.clip(rgba[:,1]-.32,-.23,.22)*.032*ink
        dirt[ids] += .48*ink
        tone[ids] -= .16*ink
    safe = np.clip(np.minimum(x-left,right-x)*1.25,0,1)
    for _,u,v,_ in sills:
        safe *= np.clip((np.hypot(x-u,z-v)-.20)*2,0,1)
    safe *= np.clip((np.hypot(x+112,z-59)-1.06)*2,0,1)
    safe[geo.distance(geo.points(pts),area.boundary)<.005] = 0
    pos = np.c_[pts,h+height*safe]
    wear = np.clip(np.c_[dirt,soot,wet,.31+.45*wet-.23*apron],0,1)
    piece = np.c_[np.clip(tone,.69,1.23),np.full(len(x),2.)]
    lookup = {tuple(p):i for i,p in enumerate(pts)}
    faces = geo.get_parts(geo.delaunay_triangles(geo.MultiPoint(pts)))
    faces = faces[geo.area(faces)>1e-8]
    idx = np.array([lookup[tuple(p)] for p in geo.get_coordinates(faces)]).reshape(-1,4)[:,:3]
    # Измеряем по граням, поскольку между станциями диагональ может
    # пересечь борозду наискось. Поправка меняет только видимый низ.
    stations = np.arange(left+1,right-1,.10)
    for iteration in range(5):
        measured = Surface(pos[idx][:,:,[0,2,1]])
        for sign in (-1,1):
            center = axis(stations)+drift(stations)+sign*.79
            lo,mid,hi = [sample(measured,np.c_[stations,center+v]) for v in [-.14,0,.14]]
            depth = (lo+hi)*.5-mid
            if iteration==4:
                print('rut mm',sign,np.percentile(depth*1000,[0,50,100]))
                if right-left>100:
                    assert depth.min()>=.030 and depth.max()<=.060
                continue
            residual = np.clip(depth,.0354,.053)-depth
            residual = np.maximum.reduce([np.roll(residual,i) for i in (-1,0,1)]) + np.minimum.reduce([np.roll(np.minimum(residual,0),i) for i in (-1,0,1)])*.5
            change = np.interp(x,stations,residual)
            pos[:,2] -= .72*change*np.exp(-((offset-sign*.79)/.081)**2)*safe
    for ids in idx:
        m.add('Earth',pos[ids],'Earth',wear[ids],piece=piece[ids])
    # Единая лента ниже бровки. В каждой впадине зеркало горизонтально.
    # За краем зеркала вода продолжается под грунтом, без второго листа.
    last = None
    for u in np.arange(left+.7,right-.7,.164):
        v = channel(u,axis)
        level = base.height([u,v])-.009
        radius = .16
        for x,z,rx,rz,y in pools:
            t = np.clip((1.68-abs(x-u)/rx)*3.2,0,1)
            level += t*(y-level)
            radius += t*(1.68*rz-.16)
            v += t*(z+.16*(u-x)-v)
        row = [[u,v-radius,level],[u,v+radius,level]]
        if last:
            m.add('Water',[last[0],*row,last[1]],'Bed')
        last = row
    return Surface(pos[idx][:,:,[0,2,1]]),walls,marks,stamp


def decorate(m,skin,area,walls,marks,stamp,axis,city):
    rng = np.random.default_rng(413)
    left,_,right,_ = area.bounds
    height = skin.height
    assert abs(geo.area(skin.polygons).sum()-area.area)<.001

    def decal(points,slot,tint=0.):
        x,y = slot%4/4+.0078125,1-(slot//4+1)/4+.0078125
        uv = np.array([x,y])+.234375*np.array([[0,0],[1,0],[1,1],[0,1]])
        m.add('Sign',points,'Earth',(0,tint,0,.25),uv)

    def tuft(p,size):
        # Ячейка 11, земля у нижнего края листьев, карточки с двух сторон.
        for theta in rng.uniform(0,np.pi,3):
            along = np.array([np.cos(theta),np.sin(theta)])
            a,b = p-size*along,p+size*along
            ha,hb = height(a),height(b)
            pts = [[*a,ha-size*.20],[*b,hb-size*.20],[*b,hb+size*1.7],[*a,ha+size*1.7]]
            decal(pts,11,.17)
            decal([pts[i] for i in [1,0,3,2]],11,.26)

    def pebble(q):
        # Полузарытая галька с двумя вершинами над землёй.
        h = height(q)
        r = rng.uniform(.015,.047)
        a = rng.uniform(0,6.28)+np.arange(5)*np.pi*.4
        xy = r*np.c_[np.cos(a),np.sin(a)*rng.uniform(.61,.95)]
        rim = np.c_[q+xy,np.full(5,h-.14*r)]
        cap = np.c_[q+xy*.63,h+r*rng.uniform(.25,.55,5)]
        tone = (rng.uniform(.85,1.14),2.)
        stain = (rng.uniform(.13,.74),rng.uniform(.04,.31),rng.uniform(.05,.46),.65)
        # Семь граней на камень. На двух сторонах видны обе вершины.
        for i in range(5):
            a,b = cap[0 if (i-1)%5<2 else 3],cap[0 if i<2 else 3]
            face = [rim[i-1],rim[i],b]
            if i in (0,2):
                face.append(a)
            m.add('Limestone',face,'Gravel',stain,piece=tone)

    pale = np.argwhere((stamp[:,:,3]>.57)&(stamp[:,:,0]>.64)&(stamp[:,:,2]<.67))
    def straw(p,amount,size):
        # Сгустки соломы следуют светлым волокнам созданного отпечатка.
        for xy in pale[rng.integers(len(pale),size=amount)]:
            q = p+size*(xy/stamp.shape[:2]-.5)
            a = rng.uniform(0,6.28)
            u = np.array([np.cos(a),np.sin(a)])
            v = np.array([-u[1],u[0]])
            r = q+u*rng.uniform(.047,.23)
            width = v*rng.uniform(.005,.016)
            pts = [[*s,height(s)+.005] for s in (q,r,r+width*.64,q+width)]
            m.add('Straw',pts,'Earth',(.065,.026,.008,.072),piece=(rng.uniform(1.05,1.22),2))

    for x,z in marks:
        for i in [-1,1]:
            q = np.array([x+.124*i,z+.10*i])
            a = rng.uniform(-.12,.34)
            u = np.array([np.cos(a),np.sin(a)])*.082
            v = np.array([-u[1],u[0]])*.85
            corners = [q-u-v,q-u+v,q+u+v,q+u-v]
            decal([[*p,height(p)+.003] for p in corners],15,.38)
    for a,b in walls:
        vec = b-a
        normal = np.array([-vec[1],vec[0]])/np.linalg.norm(vec)
        if normal[1]*(axis(a[0])-a[1])<0:
            normal = -normal
        for frac in sorted(rng.uniform(.035,.38,2).tolist()+rng.uniform(.64,.97,2).tolist()):
            p = a+vec*frac+normal*rng.uniform(.11,.29)
            if not area.buffer(-.63).contains(geo.Point(p)):
                continue
            for _ in range(2):
                tuft(p+rng.uniform(-.12,.12,2),rng.uniform(.11,.29))
            straw(p,4,.69)
    for _ in range(36):
        x = rng.uniform(left+.75,right-.75)
        z = rng.choice([channel(x,axis)+rng.choice([-.21,.19]),axis(x)+drift(x)+rng.choice([-.97,.61,.94])])
        for p in [x,z]+rng.normal(0,[.18,.075],(4,2)):
            pebble(p)
    for x in [-113,-112,-111.1,-110.2,-109,-108,-107,-106.5,-105,-104]:
        for _ in range(7):
            pebble([x+rng.uniform(-.33,.33),axis(x)+rng.choice([-1.96,-1.59,-.60,.92])+rng.uniform(-.12,.12)])
    for p in [[-111.,59.24],[-109,59.15],[-102.9,60.9],[-106.2,79.8],[-103,83.8],[-112.1,83.1]]:
        straw(p,65,1.96)
    # Занозы под свежим привозом и солома у дворовой и уличной дверей трактира.
    for name,p,t,n,r in traces(city):
        if not area.buffer(-2).contains(geo.Point(p)):
            continue
        if name.startswith('Wood'):
            for _ in range(68):
                q = p+t*rng.uniform(-.97,.97)+n*rng.uniform(.25,.91)
                a = rng.uniform(-3.14,3.14)
                u = np.array([np.cos(a),np.sin(a)])
                v = np.array([-u[1],u[0]])*rng.uniform(.004,.023)
                end = q+u*rng.uniform(.037,.193)
                pts = [[*s,height(s)+h] for s,h in [(q,.003),(q+v,.009),(end+v*.35,.016),(end,.005)]]
                m.add('Oak_Fresh',pts,'Board',(.07,0,.03,.19),piece=(rng.uniform(.89,1.23),2.3))
        if name in ('Trough','Barrel','Dung') or (name=='FireBarrel' and p[0]<-120):
            straw(p+n*.62,54,1.6)
        for side in (-1,1):
            q = p+t*side*(r+.09)
            tuft(q,rng.uniform(.085,.18))
            straw(q+n*.18,4,.48)
    for a,b in walls:
        u = b-a
        n = np.array([-u[1],u[0]])/np.linalg.norm(u)
        if n[1]*(axis(a[0])-a[1])<0:
            n *= -1
        q = a+u*rng.choice([.08,.87])+n*rng.uniform(.26,.64)
        if area.buffer(-1).contains(geo.Point(q)):
            for _ in range(3):
                tuft(q+rng.uniform(-.26,.26,2),rng.uniform(.095,.21))
            straw(q,6,.83)
    # Сбившиеся вдоль хода обломки, перенос с мокрой полосы на сухую.
    saved = rng
    rng = np.random.default_rng(12871)
    for x in np.linspace(left+2,right-2,24)+rng.uniform(-1.6,1.6,24):
        side = rng.choice([-1,1])
        q = np.array([x,axis(x)+side*rng.uniform(1.19,3.43)])
        for p in q+rng.normal(0,[.48,.20],(4,2)):
            if area.buffer(-.44).contains(geo.Point(p)):
                pebble(p)
        straw(q,14,1.19)
    rng = saved
    # Выход из проезда и сарай за двором. Подпорка из расколотой древесины.
    split_logs(m,height,rng)
    for x in [-104.4,-103.7,-103.55,-101.34,-100.9]:
        tuft(np.array([x,85.04+.14*(x+104)]),.27)
        straw(np.array([x,84.42+.14*(x+104)]),26,1.35)
    for p in DUNG:
        if not area.buffer(-1.).contains(geo.Point(p)):
            continue
        p = np.array(p)
        straw(p,45,1.94)
        for _ in range(6):
            tuft(p+rng.uniform(-.76,.76,2),rng.uniform(.14,.31))


def split_logs(m,height,rng):
    # Стена сарая от (-104.1,85.5) до (-95.9,86.7). В торце сектор полена.
    along = np.array([8.2,1.2])/np.hypot(8.2,1.2)
    back = np.array([-along[1],along[0]])
    origin = np.array([-104.1,85.5])+along*.37-back*.45
    def face(pts,uv,tone,wear):
        # В отличие от поверхности дороги нужны и обращённые вниз сколы.
        for k in range(1,len(pts)-1):
            ids = [0,k,k+1]
            tri = np.array(pts)[ids]
            m.add('Oak_Fresh',tri,'Board',wear,np.array(uv)[ids],tone)
            row = m.data['Oak_Fresh'][-1][0]
            if not np.array_equal(row[1,:3],tri[1]):
                row[[1,2]] = row[[2,1]]
    for j in range(6):
        for i in range(14-j):
            center = origin+along*((i+j*.5)*.177+rng.uniform(-.011,.011))
            h = height(center)+.043+j*.127+rng.uniform(-.011,.011)
            tilt = rng.uniform(-.22,.22)
            size = rng.uniform(.90,1.09)
            cross = np.array([[-.089,-.05],[.085,-.055],[.076,.023],
                              [.018,.08],[-.049,.066],[-.083,.022]])*size
            cross += rng.uniform(-.012,.012,cross.shape)
            if rng.random()<.5:
                cross *= -1
            cross = cross@np.array([[np.cos(tilt),np.sin(tilt)],[-np.sin(tilt),np.cos(tilt)]])
            ends = []
            for sign in (-1,1):
                q = center+sign*back*rng.uniform(.235,.34)
                ring = np.c_[q+cross[:,0,None]*along+rng.uniform(-.017,.017,(6,1))*back,h+cross[:,1]]
                ends.append(ring)
                face(ring[::sign],cross[::sign]+rng.uniform(-.095,.095,2),(rng.uniform(.96,1.23),2.3),(.07,0,.02,.21))
            for k in range(6):
                edge = [ends[a][b] for a,b in [(0,k-1),(1,k-1),(1,k),(0,k)]]
                face(edge[::-1],[[0,0],[.57,0],[.57,.097],[0,.097]],(rng.uniform(.71,1.21),rng.uniform(2,2.95)),(.29,0,.11,.5))
