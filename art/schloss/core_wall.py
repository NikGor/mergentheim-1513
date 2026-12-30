"""Участки ядра по перегибам плана 1513. Глубина от наружной плоскости внутрь."""
import numpy as np
import shapely as sh
from core_form import ROOFS, CUTS


def layers(length,base,seed):
    """Потеря обмазки по швам. Ряд переходит в ряд с неповторяющимися разрывами."""
    rng=np.random.default_rng(seed)
    sx,sz=.052,.042
    x=np.arange(-.5,length+.62,sx)
    z=np.arange(-.52,base+2.6,sz)
    xx,zz=np.meshgrid(x,z)
    field=base*.52-zz
    for scale,amp in [(2.49,.72),(.91,.42),(.38,.235),(.142,.117),(.061,.098)]:
        # Непрерывное поле трения. Вдоль постелей волна протяжённее.
        u,v=(xx+.5)/scale,(zz+.52)/scale*1.65
        grid=rng.uniform(-1,1,(int(v.max())+2,int(u.max())+2))
        j,k=u.astype(int),v.astype(int)
        a,b=u-j,v-k
        values=(1-a)*((1-b)*grid[k,j]+b*grid[k+1,j])+a*((1-b)*grid[k,j+1]+b*grid[k+1,j+1])
        field+=amp*values
    for _ in range(round(length*.3)):
        u=rng.uniform(.25,length-.25)
        h=rng.uniform(.48,1.52)
        # Постепенный отрыв по краям более сырого пятна.
        field+=h*np.exp(-((xx-u)/rng.uniform(.27,1.19))**2-((zz-base*.64)/1.44)**2)
    if base>4:
        # Два языка, гладкий участок и самостоятельное обнажение над ним.
        field-=.86*np.exp(-((xx-8.6)/3.2)**2)
        field+=3.72*np.exp(-((xx-4.86)/1.07)**2-((zz-3.5)/1.81)**2)
        field+=.57*np.exp(-((xx-12.31)/1.47)**2-((zz-3.37)/1.41)**2)
    mask=(field>0)|(zz<.16)
    edges=np.diff(np.pad(mask.astype(int),((0,0),(1,1))),axis=1)
    lo=np.where(edges==1)
    hi=np.where(edges==-1)
    assert np.array_equal(lo[0],hi[0])
    dx=np.r_[x,x[-1]+sx]
    dz=np.r_[z,z[-1]+sz]
    chips=sh.box(dx[lo[1]],dz[lo[0]],dx[hi[1]],dz[lo[0]+1])
    rough=sh.union_all([sh.coverage_union_all(chips),sh.box(-.4,-9,length+.4,0)])
    # Снимаем одиночные зубцы, сохраняем постели и трещины высотой в камень.
    rough=rough.buffer(-.067,quad_segs=2).buffer(.134,quad_segs=2).buffer(-.067,quad_segs=2)
    if base>4 and length>12:
        def loss(u,z,scale):
            profile=[(-.36,-.57),(.36,-.54),(.36,-.36),(.67,-.34),(.68,-.13),
                     (.46,-.1),(.41,.19),(.17,.18),(.14,.28),(-.28,.27),
                     (-.27,.14),(-.54,.12),(-.62,-.21),(-.36,-.28)]
            return sh.Polygon(np.array(profile)*scale+[u,z]).buffer(.032,quad_segs=2)
        rough|=loss(7.81,3.54,.93)|loss(7.58,4.14,.36)|loss(11.98,2.1,.68)
    parts=sh.get_parts(rough)
    broken=sh.union_all(parts[sh.area(parts)>.012])
    def chip(pts):
        u,z=pts.T
        return np.column_stack((u+.014*np.sin(7*u+15*z),z+.025*np.cos(5*u-3*z)))
    return sh.set_precision(sh.make_valid(sh.transform(broken.simplify(.021),chip)),.002)


class Panel:
    surface=-.024
    def __init__(self,m,l,r,sign,lod):
        self.m=m
        self.l=l
        self.u=m.unit(r-l)
        self.length=np.linalg.norm(r-l)
        self.sign=sign
        self.d=sign*np.array([-self.u[1],self.u[0]])
        self.lod=lod

    def project(self,pts,depth):
        pts=np.asarray(pts)
        return np.column_stack([self.l+pts[:,:1]*self.u+depth*self.d,pts[:,1]])

    def slab(self,mat,poly,d,e,tag=""):
        self.m.loft(mat,self.project(poly,d),self.project(poly,e),self.lod,tag)

    def block(self,mat,x,z,X,Z,d,e,tag=""):
        self.slab(mat,[(x,z),(X,z),(X,Z),(x,Z)],d,e,tag)

    def face(self,mat,poly,depth,kind=""):
        tris=sh.get_coordinates(sh.constrained_delaunay_triangles(poly))
        if not len(tris):
            return
        a=tris.reshape(-1,4,2)[:,:3]
        u,v=(a[:,1:]-a[:,:1]).transpose(1,0,2)
        det=(u[:,0]*v[:,1]-u[:,1]*v[:,0])*self.sign
        a[det<0]=a[det<0,::-1]
        a=a[abs(det)>2.e-8]
        if len(a):
            tag=f"skin/bed/{kind}/{self.u[0]}/{self.u[1]}" if kind else "skin/plane"
            self.m.add(mat,self.project(a.reshape(-1,2),depth),
                       np.arange(len(a)*3).reshape(-1,3).tolist(),self.lod,tag)

    def reveal(self,poly,d,e,mat="Limestone"):
        # Петля идёт против часовой стрелки, нормали смотрят в пустоту.
        for part in sh.get_parts(sh.orient_polygons(poly)):
            if part.geom_type!="Polygon":
                continue
            for loop in [part.exterior,*part.interiors]:
                xy=np.asarray(loop.coords[:-1])
                n=len(xy)
                faces=[[j,j+n,(j+1)%n+n,(j+1)%n] for j in range(n)]
                if self.sign>0:
                    faces=[f[::-1] for f in faces]
                self.m.add(mat,np.vstack([self.project(xy,d),self.project(xy,e)]),
                           faces,self.lod,"skin/return")

    def socket(self,x,z,w=.20,h=.22):
        hole=sh.box(x-w/2,z-h,x+w/2,z)
        self.reveal(hole,self.surface,.29,"Rubble")
        self.face("Dark",hole,.289)
        return hole

    def trace(self,wall):
        # В гнёзда входили балки. Крайние ещё лежали на каменных консолях.
        # Крайнее гнездо должно пройти за щекой schlossmauer-tor.
        for a,b in zip([8.021,8.678,9.203,10.537,11.426,12.08],
                       [8.678,9.203,10.537,11.426,12.08,12.615]):
            top=3.264 if a<10.537 and b>9.203 else 3.324+.015*np.cos(23*a)
            recess=sh.box(a,3.192,b,top)
            self.reveal(recess,-.024,.042,"Rubble")
            self.face("Rubble",recess,.042,"recess")
            wall-=recess
        for i,x in enumerate(np.linspace(8.27,12.41,5)):
            z=3.176+.012*np.sin(2.4*x)
            wall-=self.socket(x,z,.20+.018*np.sin(x),.229)
            if i in (0,4):
                profile=[(.18,z-.281),(-.49,z-.281),(-.49,z-.365),
                         (-.43,z-.41),(-.36,z-.41),(-.31,z-.51),(-.29,z-.55),
                         (-.22,z-.57),(-.15,z-.71),(.18,z-.735)]
                def side(a):
                    return [[*(self.l+a*self.u+t*self.d),h] for t,h in profile]
                self.m.loft("Limestone",side(x-.146),side(x+.146),self.lod,"support")
        return wall

    def lean_to(self,wall):
        # Черепичный навес до 1507 года (игровая дата F). Верхняя кромка
        # заводилась в борозду, стропила сидели в четырёх отдельных гнёздах.
        def line(x):
            return 4.35-(x-8.)/3.39
        points=[(x,line(x)+.012*np.cos(9*x)) for x in np.linspace(8.,11.39,17)]
        slot=sh.LineString(points).buffer(.047,cap_style="flat",join_style="mitre")
        self.reveal(slot,-.024,.055,"Rubble")
        self.face("Rubble",slot,.055,"recess")
        wall-=slot
        for x in [8.29,9.23,10.22,11.09]:
            hole=self.socket(x,line(x)-.096,.158,.185)
            assert wall.covers(hole)
            wall-=hole
        return wall

    def hall_light(self,x,z,w,h):
        # Небольшой косой откос заканчивается четвертью с дубовым переплётом.
        # Верхний камень на двух косяках. Лицевая фаска и капля отлива открыты.
        a,b=x-w/2,x+w/2
        stop=z+h
        if self.lod=="2":
            return self.window(x,z,w,h,"light")
        r=.148
        def return_sill(t):
            return [[*(self.l+t*self.u+depth*self.d),level] for depth,level in
                    [(-.114,z-r+.044),(-.114,z-.049),(-.092,z-.041),
                     (.083,z-.004),(.31,z),(.31,z-r),(-.065,z-r)]]
        self.m.loft("Limestone",return_sill(a-r),return_sill(b+r),self.lod,"step")
        self.block("Limestone",a-r,stop,b+r,stop+r,-.051,.34)
        for side in (-1,1):
            t=x+side*w/2
            def checker(level):
                return [[*(self.l+(t+side*dx)*self.u+depth*self.d),level] for dx,depth in
                        [(r,-.046),(.032,-.046),(.0,-.013),(-.049,.101),
                         (-.014,.101),(-.014,.31),(r,.31)]]
            for low,high in zip([z-.043,z+h*.31,z+h*.69],[z+h*.31,z+h*.69,stop]):
                self.m.loft("Limestone",checker(low),checker(high),self.lod)
        self.face("Dark",sh.box(a,z-.061,b,stop),.293)
        self.face("Glass",sh.box(a+.044,z+.01,b-.044,stop-.021),.212)
        for l in [a+.023,x-.032,b-.085]:
            self.block("Oak_Old",l,z-.011,l+.062,stop,.105,.225)
        for l,u in [(a+.084,x-.032),(x+.03,b-.084)]:
            for y in [z,z+h*.64,stop-.069]:
                self.block("Oak_Old",l,y,u,y+.069,.11,.223)
            if self.lod=="0":
                for y in np.arange(z+.27,stop-.12,.283):
                    self.block("Iron",l,y,u,y+.012,.167,.189)
        return sh.box(a-r,z-r,b+r,stop+r)

    def window(self,x,z,w,h,use):
        # Прямые косяки. Отдельная плита подоконника входит в стену.
        half=w*.5
        a,b=x-half,x+half
        r=.114 if use=="light" else .095
        stop=z+h
        opening=sh.box(a,z,b,stop)
        surround=sh.box(a-r,z-r,b+r,stop+r)
        if self.lod=="2":
            self.face("Dark",opening,0)
            return opening
        self.block("Limestone",a-r,z-r,b+r,z,-.052,.32)
        self.block("Limestone",a-r,stop,b+r,stop+r,-.027,.32)
        for t in (a-r,b):
            self.block("Limestone",t,z,t+r,stop,-.025,.32)
        self.face("Dark",opening,.302)
        if use=="light":
            self.face("Glass",sh.box(a+.024,z+.021,b-.024,stop-.021),.236)
            k="Oak_Old"
            for t in (a,b-.032):
                self.block(k,t,z,t+.032,stop,.17,.253)
            for s in (z,stop-.038,z+h*.66):
                self.block(k,a+.032,s,b-.032,s+.038,.17,.253)
            if w>.52:
                self.block(k,x-.016,z,x+.016,stop,.164,.236)
            if self.lod=="0":
                for t in np.arange(a+.10,b-.052,.135):
                    self.block("Iron",t-.008,z-.028,t+.008,stop+.028,.056,.075)
                for pos in (.27,.72):
                    t=z+pos*h
                    self.block("Iron",a-.025,t,b+.025,t+.018,.048,.067)
        return surround

    def ironwork(self,x,z,w,h):
        # Крюк уходит в левый косяк. На пальце сидит проушина полосовой петли.
        left=x-w*.5
        for height in (.21,.68):
            a=z+h*height+.031
            end=x+w*(.237 if height<.5 else .185)
            self.slab("Iron",[(left+.016,a-.039),(end-.064,a-.019),(end,a-.044),
                              (end+.078,a),(end,a+.044),(end-.064,a+.019),
                              (left+.016,a+.039)],.158,.19)
            self.block("Iron",left-.081,a-.066,left+.029,a-.035,.12,.166)
            if self.lod=="0":
                for rad,l,u in [(.014,-.056,.059),(.029,-.035,.037)]:
                    a0=np.linspace(0,2*np.pi,8,endpoint=False)
                    def ring(dz):
                        return [self.project([[left+.024+rad*np.cos(i),a+dz]],
                                             .146+rad*np.sin(i))[0] for i in a0]
                    self.m.loft("Iron",ring(l),ring(u),self.lod)
                for t in np.linspace(left+.105,end-.084,5):
                    self.block("Iron",t-.013,a-.013,t+.013,a+.013,.146,.16)
        cx,cz=x+w*.336,z+1.031
        plate=[(0,-.153),(.058,-.064),(.058,.071),(0,.129),(-.058,.071),(-.058,-.064)]
        self.slab("Iron",np.array(plate)+[cx,cz],.154,.19)
        if self.lod=="0":
            self.block("Iron",cx-.018,cz+.027,cx+.018,cz+.066,.088,.173)
            t=np.linspace(0,2*np.pi,15)
            loop=self.project(np.column_stack([cx+.071*np.cos(t),cz-.019+.071*np.sin(t)]),.111)
            for a,b in zip(loop,loop[1:]):
                u=self.m.unit(b-a)
                self.m.beam("Iron",a-u*.003,b+u*.003,.019,.019,self.lod,.005)

    def arch(self,x,z,w,h,use,crafted=False):
        # Две дуги с общей пятой, угол каждого клина направлен к центру своей дуги.
        r=.182 if w<1.6 else .235
        n=8 if self.lod=="0" else 4
        spring=z+h-.613*w
        off=(.613**2-.25)*w
        angle=np.arccos(off/(w*.5+off))
        def curve(side,breadth):
            t=np.linspace(0,angle,n+1)
            return np.column_stack([x+side*((w*.5+off+breadth)*np.cos(t)-off),
                                    spring+(w*.5+off+breadth)*np.sin(t)])
        def outline(breadth):
            left=curve(-1,breadth)
            right=curve(1,breadth)
            return np.vstack([[left[0,0],z-r],left,right[::-1],[right[0,0],z-r]])
        outer=sh.Polygon(outline(r))
        inner=sh.Polygon(outline(0)).buffer(0)&sh.box(x-w,z,x+w,z+h+.1)
        if self.lod=="2":
            self.face("Dark" if use=="door" else "Rubble",inner,0)
            return inner
        self.block("Limestone",x-w/2-r,z-r,x+w/2+r,z,-.073,.28,"step")
        for side in (-1,1):
            t=x+side*w*.5
            seq=np.linspace(z,spring,5)
            for i,(l,u) in enumerate(zip(seq,seq[1:])):
                self.block("Limestone",min(t,t+side*r),l,max(t,t+side*r),u,-.028-.008*(i%2),.31)
            p=curve(side,0)
            q=curve(side,r)
            for j in range(n):
                poly=[p[j],p[j+1],q[j+1],q[j]]
                if j==n-1:
                    poly.insert(2,[x,q[j+1,1]])
                self.slab("Limestone",poly,-.024-.006*((j+side)%3),.31)
        if use=="fill":
            self.face("Rubble",inner,.067,"fill")
            return outer
        self.face("Dark",inner,.249)
        count=round(w/.175)
        edges=np.linspace(x-w/2,x+w/2,count+1)
        if crafted:
            edges[1:-1]+=.026*np.sin(23*edges[1:-1])
        for l,u in zip(edges,edges[1:]):
            p=inner&sh.box(l+.003,z+.012,u-.003,z+h+.1)
            self.slab("Oak_Old",p.exterior.coords[:-1],.181+.005*np.sin(13*l),.242,"plank/door")
        if crafted:
            self.ironwork(x,z,w,h)
            return outer
        for height in (.21,.68):
            a=z+h*height
            self.block("Iron",x-w*.5-.064,a,x+w*.24,a+.062,.158,.19)
            if self.lod=="0":
                for t in np.arange(x-w*.43,x+w*.23,.188):
                    self.block("Iron",t,a+.018,t+.023,a+.042,.146,.16)
        self.block("Iron",x+w*.31,z+.90,x+w*.36,z+1.12,.154,.19)
        return outer

    def finish(self,wall,base,seed,losses=None,top=12.):
        # Шов старой стены под новой обмазкой. Где обмазка ушла выше,
        # видна и другая кладка мелким камнем.
        limit=sh.box(-2,-9,self.length+2,base)
        if self.lod=="2":
            self.face("Rubble",wall&limit,0,"old")
            self.face("Lime",wall-limit,0,"lime")
            return
        bare=layers(self.length,base,seed)
        if losses is not None:
            bare=bare|losses
        if self.lod=="1":
            bare=bare.simplify(.105)
        stone=wall&bare
        plaster=wall-bare
        if self.lod=="0":
            # Обратная сторона тонкого слоя, на торцах и в утрате виден срез.
            self.reveal(plaster,.001,-.024,"Lime")
            rim=bare.buffer(.061,quad_segs=2).simplify(.021)-bare
        cuts=[-8,-.08,.14,.395,.72,1.16,1.68,3.98,7.,12.]
        if self.lod=="1":
            cuts=[-8,.02,.72,1.58,4.,12.]
        if top>cuts[-1]:
            cuts.append(top)
        for a,b in zip(cuts,cuts[1:]):
            strip=sh.box(-1,a,self.length+1,b)
            if a<1.68 and self.lod=="0":
                xx=np.linspace(0,self.length,round(self.length/.84)+1)
                strips=[sh.box(l,a,u,b) for l,u in zip(xx,xx[1:])]
            else:
                strips=[strip]
            for piece in strips:
                st=stone&piece
                self.face("Rubble",st&limit,0,"old")
                self.face("Rubble",st-limit,0,"new")
                skin=plaster&piece
                if self.lod=="0" and not skin.is_empty and rim.intersects(skin):
                    self.face("Lime",skin&rim,-.024,"rim")
                    skin-=rim
                self.face("Lime",skin,-.024 if self.lod=="0" else 0,"lime")


def roofs(m,key,q,h,ridge,join,rise):
    # Две четырёхугольные грани на переломах нельзя делить одной диагональю.
    # Интерполируем ряды от карниза к коньку, сохраняя три ребра стыка с западом.
    from west import adjoining,seam
    start=len(m.parts)
    adjoining(m,key,q,h,ridge,join,rise)
    eaves=np.full(len(q),h+.12)
    eaves[0]=eaves[-1]=seam(key)[0]
    spans=[]
    for i,(l,r) in enumerate(zip(join,join[1:])):
        if abs(l-r)==1:
            spans.append(np.array([[*q[i],eaves[i]],[*q[i+1],eaves[i+1]],
                                   [*ridge[l],h+.12+rise],[*ridge[r],h+.12+rise]]))
    def reuse(part):
        if part[0]=="Lime":
            return False
        if part[4]=="slope":
            top=np.array(part[1][3:])
            for span in spans:
                if np.max(np.min(np.linalg.norm(top[:,None,:]-span,axis=2),axis=1))<.0001:
                    return False
        return True
    m.parts[start:]=[part for part in m.parts[start:] if reuse(part)]
    for a,b,c,d in spans:
        along=m.unit((b-a)[:2])
        for lod,n in (("0",12),("1",6),("2",3)):
            verts=[]
            faces=[]
            for j,u in enumerate(np.linspace(0,1,n+1)):
                for k,v in enumerate(np.linspace(0,1,n+1)):
                    p=(1-v)*((1-u)*a+u*b)+v*((1-u)*c+u*d)
                    idx=len(verts)
                    verts.append(p)
                    if j*k:
                        faces.append([idx-n-2,idx-1,idx,idx-n-1])
            if np.cross(b-a,c-a)[2]<0:
                faces=[f[::-1] for f in faces]
            sign=np.sign(np.cross(b-a,c-a)[2])
            m.add("Tile",verts,faces,lod,f"skin/slope/{sign*along[0]}/{sign*along[1]}")
    return eaves


def build(m,key,q):
    h,r,points,join=ROOFS[key]
    ridge=m.local(np.array(points)*[1,-1])
    eaves=np.full(len(q),h+.12)
    m.ROWS[-1].update(oak_finish="natural" if key=="palas" else "silver_grey",house_tone=.26)
    if key=="northeast":
        from inner_gate import Passage
        passage=Passage(m,q,h)
        m.hip(q,h+.12,ridge,r,join,.266)
    else:
        eaves=roofs(m,key,q,h,ridge,join,r)
        m.prism("Lime",q,-7.5,h,"3")
    sign=1 if sh.Polygon(q).exterior.is_ccw else -1
    if key=="north":
        weeds(m,q,sign)
    for i,(l,t) in enumerate(zip(q,np.roll(q,-1,axis=0))):
        length=np.linalg.norm(t-l)
        for lod in "012":
            p=Panel(m,l,t,sign,lod)
            wall=sh.Polygon([(0,-7.5),(length,-7.5),(length,eaves[(i+1)%len(q)]-.045),
                             (0,eaves[i]-.045)])
            for x,z,w,height,use in CUTS[key].get(i,[]):
                if use=="pass":
                    hole=passage.mouth(p,i)
                elif key=="palas" and use=="light" and w>.88:
                    hole=p.hall_light(x,z,w,height)
                elif use in ("door","fill"):
                    hole=p.arch(x,z,w,height,use,crafted=key=="palas")
                else:
                    hole=p.window(x,z,w,height,use)
                assert wall.covers(hole),(key,i,x,hole.bounds)
                wall-=hole
            if (key,i)==("north",1) and lod!="2":
                wall=p.trace(wall)
            if (key,i)==("palas",3) and lod!="2":
                wall=p.lean_to(wall)
            base=4.09 if key=="north" and i<6 else 1.31
            p.finish(wall,base,157*i+round(length*10))
            if lod!="2":
                a,b=eaves[i],eaves[(i+1)%len(q)]
                m.beam("Oak_Old",[*l,a-.21],[*t,b-.21],.205,.151,lod)

def weeds(m,q,sign):
    """Основания куртин лежат на той же сетке, что COL внешнего двора."""
    from stadtaufbau.geometry import Surface
    rng=np.random.default_rng(349)
    terrain=Surface(np.concatenate([np.array(v)[f][:,:,[0,2,1]]*[1,1,-1]
                                    for _,v,f,lod,_ in m.GEOM["SchlossCourt"] if "3" in lod]))
    for i in [1,2,3,4]:
        l,r=q[i:i+2]
        u=m.unit(r-l)
        out=-sign*np.array([-u[1],u[0]])
        length=np.linalg.norm(r-l)
        for t in rng.uniform(.015,length-.015,round(length*17)):
            # Редкие пропуски на сухих пятнах. У тупика за щекой растёт крапива.
            if i==1 and 6.14<t<7.98:
                continue
            density=.54+.22*np.sin(t*.94)+.16*np.cos(3.92*t)+.06*np.sin(t*7.)
            if rng.random()>density+.12:
                continue
            offset=rng.uniform(.093,.53+1.01*density)
            p=l+t*u+offset*out
            ground=terrain.height(m.origin+p@m.basis)-m.LEVEL
            foot=np.r_[p,ground-.085]
            h=rng.uniform(.40,.81)*(.75+.57*density)*max(.31,1.08-.54*offset)
            nettle=offset<.61 and density>.5 and rng.random()<.23
            for turn in [-.82,.77] if nettle else [rng.uniform(-1.3,1.3)]:
                cell=15 if nettle else int(rng.choice([7,12,12,12,12,13]))
                size=h*(1.34 if nettle else 1.)
                span=(.27 if nettle else .57)*size
                edge=np.r_[span*(np.cos(turn)*u+np.sin(turn)*out),0]
                tip=foot+np.r_[.17*size*out,size]
                m.add("Foliage",[foot-edge,foot+edge,tip+edge,tip-edge],
                      [[0,1,2,3]],"0","plant/"+str(cell))
