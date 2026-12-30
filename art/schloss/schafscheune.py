"""D38. Зернохранилище с заложенным южным щипцом. Две закрытые створки на каждом въезде."""
import numpy as np

HALF=10.29
LENGTH=42.37
EAVE=2.50
BANDS=((7.50,5.),(5.06,8.52))
HIP=11.50
RIDGE=15.88
GATES=(10.65,29.)
SLITS=(3.4,6.9,15.9,20.33,24.7,34.4,39.6)
CLEAR=3.12
RECESS=1.62
# Метровые оси торца. Решётки и ставни поставлены по обратной проекции снимка 01.
GRILLES=((-3.72,2.55,.68,.51),(.23,3.04,.78,.54),(5.33,3.04,.69,.52))
SHUTTERS=((-3.13,6.47,.62,.75),(3.33,6.29,.58,.72))
ARCHES=((-4.88,1.76,1.91),(.06,1.79,2.08),(5.23,1.71,2.11))
PROFILE=[(10.29,2.50),(7.94,4.57),(3.08,HIP),(0,RIDGE)]


def placement(m):
    nw,ne,se,sw=np.array(m.C["wirtschaft-2"]["outline"])
    u=m.unit(se-sw)
    v=np.array([u[1],-u[0]])
    origin=se-HALF*u+.5*(np.linalg.norm(ne-se)-LENGTH)*v
    return origin,u,v


def approaches(m):
    import shapely as sh
    import plan1513 as p
    from yard_form import roads
    origin,u,v=placement(m)
    def spot(x,y):
        return origin+u*x+v*y
    # С полевой дороги у огорода через проход южнее склада бочек.
    # Кривая начинается на колее с её касательной и заканчивается по оси ворот.
    paths=roads()
    field=paths[1]
    def at_road(s):
        return np.array(field.interpolate(s).coords[0])
    def curve(a,b,c,d):
        q=np.linspace(0,1,201)[:,None]
        return (1-q)**3*a+3*(1-q)**2*q*b+3*(1-q)*q*q*c+q**3*d
    start=at_road(125)
    fork=spot(-HALF-19,-9)
    first=curve(start,start+12*p.unit(at_road(125.1)-start),fork-15*u,fork)
    for t in GATES:
        bend=spot(-HALF-8,t-7)
        approach=curve(fork,fork+10*u,bend-9*v,bend)
        final=curve(bend,bend+4*v,spot(-HALF-6,t),spot(-HALF-2,t))
        paths.append(sh.LineString(np.vstack([first,approach[1:],final[1:],spot(-HALF-.25,t)])))
    return paths


def check(m):
    """Включая подачу порожнего воза к закрытым воротам. За створку не заходим."""
    import shapely as sh
    import plan1513 as p
    from yard_form import plots,garden,WELL
    origin,u,v=placement(m)
    def spot(x,y):
        return origin+u*x+v*y
    outline=sh.Polygon([spot(x,y) for x,y in [(-HALF,0),(HALF,0),(HALF,LENGTH),(-HALF,LENGTH)]])
    blocks=plots()
    blocks.pop(1)
    blocks.extend([sh.Point(WELL).buffer(1.4),garden(),p.G["burggraben"],p.G["schloss"],
                   sh.Point(239,-170).buffer(2.46),sh.box(225.18,-139.8,226.53,-134.9),
                   *[p.wall_strip(k) for k in p.WALLS]])
    print("Контур",np.array(outline.exterior.coords).round(3))
    distance=min(b.distance(outline) for b in blocks)
    print("До преграды",distance)
    assert distance>.6
    spec=p.R["cart"]
    paths=approaches(m)
    for j,line in enumerate(paths):
        steps=np.linspace(0,line.length,int(np.ceil(line.length/.05))+1)
        def at(offset):
            return sh.get_coordinates(sh.line_interpolate_point(line,np.clip(steps+offset,0,line.length)))
        axis=p.unit(at(.5*spec["chord"])-at(-.5*spec["chord"]))
        a=axis*spec["length"]*.5
        b=axis[:,::-1]*[-1,1]*spec["width"]*.5
        carts=sh.polygons(np.stack([-a-b,a-b,a+b,-a+b],axis=1)+at(0)[:,None,:])
        obstacles=[outline]
        if j>=3:
            t=GATES[j-3]
            opening=sh.Polygon([spot(-HALF+x,t+y) for x,y in
                [(-.1,-CLEAR/2),(RECESS,-CLEAR/2),(RECESS,CLEAR/2),(-.1,CLEAR/2)]])
            obstacles=[outline-opening,*blocks]
        dist=min(sh.distance(carts,b).min() for b in obstacles)
        print(["Город","Поле","Сено","Ворота 1","Ворота 2"][j],len(carts),round(dist,3))
        assert dist>.1


def build(m):
    import shapely as sh
    from barn_ground import Apron
    from barn_wall import Face
    check(m)
    origin,u,v=placement(m)
    apron=Apron(m)
    m.frame("schloss_barn_2","SchlossBarn2","complex",["wirtschaft-2"],origin,v,apron.floor,
            oak_finish="silver_grey",house_tone=.25)
    apron.sweepings(m)
    rng=np.random.default_rng(1406)

    def extrusion(material,poly,front,back,tag="",axis=1,lod="01"):
        # У всей стены одна сетка с отверстиями, клинья и коробки входят в проём.
        pts=[]
        edges=[]
        for ring in [poly.exterior,*poly.interiors]:
            i=len(pts)
            pts.extend(ring.coords[:-1])
            edges.extend((j,j+1 if j+1<len(pts) else i) for j in range(i,len(pts)))
        n=len(pts)
        ids={pt:i for i,pt in enumerate(pts)}
        triangles=[[ids[tuple(q)] for q in t] for t in m.triangles(poly)]
        faces=triangles+[[i+n for i in f] for f in triangles]+[[a,b,b+n,a+n] for a,b in edges]
        m.add(material,np.vstack([np.insert(np.array(pts),axis,s,axis=1) for s in (front,back)]),faces,lod,tag)

    def block(mat,x,z,X,Z,y,Y,tag="",axis=1,lod="01"):
        m.prism(mat,[(x,z),(X,z),(X,Z),(x,Z)],y,Y,lod,axis,tag)

    def rect_frame(x,z,w,h,depth):
        l,r=x-w*.5,x+w*.5
        a,b=z-h*.5,z+h*.5
        for L,R in [(l-depth,l),(r,r+depth)]:
            block("Limestone",L,a,R,b,-.006,.39,"trim")
        for A,B in [(a-depth,a),(b,b+depth)]:
            block("Limestone",l-depth,A,r+depth,B,-.009,.39,"trim")
        return sh.box(l-depth,a-depth,r+depth,b+depth)

    panels=[]
    def panel(poly,front,n):
        l,a,r,b=poly.bounds
        extrusion("Dark",poly,front+.005,front+.12)
        # Отбор заготовок по всей ширине, включая обрезку по дуге люка.
        # Номер партии сохраняется и при смене уровня детализации.
        lot=len(panels)
        panels.append(poly)
        timber=np.random.default_rng(rng.integers(0,2**32,size=2*n))
        count=9 if r-l<.7 else 10
        widths=timber.uniform(.72,1.31,count)
        edges=np.r_[l,l+(r-l)*np.cumsum(widths)/widths.sum()]
        joints=timber.uniform(.0072,.0098,count+1)
        for i,(left,right) in enumerate(zip(edges,edges[1:])):
            blank=sh.box(left+joints[i]/2,a+.004,right-joints[i+1]/2,b)
            board=poly&blank
            extrusion("Board",board,front+timber.uniform(-.0015,.0015),front+.044,f"plank/{lot}/{i}")
        for h in [a+.17*(b-a),a+.7*(b-a)]:
            block("Iron",l+.083,h-.018,r+.044,h+.018,front-.023,front+.012)
            block("Iron",r-.026,h-.05,r+.049,h+.05,front-.036,front+.022,lod="0")

    def arched(x,z,r,spring,rise,width,closed=False):
        def loop(delta):
            cap=m.arch(r+delta,spring,rise+delta,12)+[x,0]
            return np.vstack([[x+r+delta,z],cap,[x-r-delta,z]])
        inner,outer=loop(0),loop(width)
        for i in range(len(inner)-1):
            a,b=inner[i:i+2]
            c,d=outer[i:i+2]
            m.band("Limestone",[a,b,d,c],-rng.uniform(.002,.012),.36,"01")
        block("Limestone",x-r-width,z-width,x+r+width,z,-.038,.36,"trim")
        if closed:
            extrusion("Rubble",sh.Polygon(inner),.042,.4,"infill")
        else:
            panel(sh.Polygon(inner),.062,6)
        return sh.Polygon(outer)|sh.box(x-r-width,z-width,x+r+width,z)

    def gable():
        right=PROFILE[:-1]
        face=sh.Polygon([(-HALF,-1.62),(HALF,-1.62),*right,*[(-x,z) for x,z in reversed(right)]])
        voids=[arched(-8.52,.10,.55,1.94,.72,.21,True)]
        for x,z,w,h in GRILLES:
            voids.append(rect_frame(x,z,w,h,.14))
            l,r=x-w/2,x+w/2
            a,b=z-h/2,z+h/2
            block("Dark",l,a,r,b,.32,.4)
            for t in np.linspace(l+.11,r-.11,4):
                block("Iron",t-.013,a,t+.013,b,.048,.077)
            for t in (z-.094,z+.094):
                block("Iron",l,t-.012,r,t+.012,.032,.055)
        for x,z,w,h in SHUTTERS:
            voids.append(rect_frame(x,z,w,h,.128))
            panel(sh.box(x-w/2,z-h/2,x+w/2,z+h/2),.049,4)
        for x,z in [(.18,5.27),(.14,8.81)]:
            voids.append(arched(x,z,.41,z+1.54,.41,.162))
        for half,h in BANDS:
            # Сток с уклоном наружу. Камень лежит в сквозном горизонтальном пазу.
            voids.append(sh.box(-half,h-.087,half,h+.087))
            m.prism("Limestone",[(.36,h-.087),(-.112,h-.087),(-.157,h-.03),
                (-.157,h+.023),(-.011,h+.087),(.36,h+.087)],-half,half,"01",0,"ledge")
        holes=sh.union_all(voids)
        assert abs(holes.area-sum(p.area for p in voids))<1e-6 and face.contains(holes), (holes-face,holes.area-sum(p.area for p in voids))
        # Силуэт глухого северного торца и южная стена до линии полувальмы.
        south=Face(m,1,0,-1,rng)
        south.gable(face-holes)
        Face(m,1,LENGTH,1,rng).plain(face,False)

    gable()
    sides(m,rng,Face)
    for t in GATES:
        gate(m,rng,t)
    roof(m)
    distant_and_solid(m)
    for level,limit in zip("0123",(45000,12000,1200,512)):
        cost=sum(len(f)-2 for _,_,ff,l,_ in m.parts if level in l for f in ff)
        print("SchlossBarn2",level,cost,flush=True)
        assert cost<=limit,(level,cost)


def distant_and_solid(m):
    # Замкнутые поперечные сечения до самого ската. У коллизии западная
    # грань проходит по створке, у дальнего уровня сдвинута за доски.
    x,z=PROFILE[-2]
    m.add("Tile",[(-x,0,z),(x,0,z),(0,1.59,RIDGE),(-x,LENGTH,z),(x,LENGTH,z),(0,LENGTH-1.59,RIDGE)],
          [[0,1,2],[3,4,5],[0,1,4,3],[1,2,5,4],[2,0,3,5]],"3")
    intervals=[(0,GATES[0]-CLEAR/2),(GATES[0]+CLEAR/2,GATES[1]-CLEAR/2),(GATES[1]+CLEAR/2,LENGTH)]
    def profile(left):
        return [(left,-1.62),(HALF,-1.62),*PROFILE[:-1],(-3.08,HIP),(-7.94,4.57),
                (left,2.50+(HALF+left)*.88)]
    for a,b in intervals:
        m.prism("Rubble",profile(-HALF),a,b,"23",1)
    for half,h in BANDS:
        m.box("Rubble",-half,-.15,h-.083,half,.018,h+.083,"2","ledge")
    for x,z,w,h in GRILLES+SHUTTERS:
        m.box("Dark",x-w/2,-.024,z-h/2,x+w/2,.006,z+h/2,"2")
    for x,z in [(.18,5.27),(.14,8.81)]:
        cap=m.arch(.41,z+1.54,.41,6)+[x,0]
        m.band(m.OAK,np.vstack([[x+.41,z],cap,[x-.41,z]]),-.027,.025,"2")
    for t in GATES:
        x=-HALF+RECESS
        m.prism("Rubble",profile(x),t-CLEAR/2,t+CLEAR/2,"3",1)
        m.prism("Rubble",profile(x+.12),t-CLEAR/2,t+CLEAR/2,"2",1)
        m.box(m.OAK,x,t-CLEAR/2,-.2,x+.125,t+CLEAR/2,4.03,"2","barn_door")


def sides(m,rng,face):
    import shapely as sh
    for k in (-1,1):
        x=k*HALF
        wall=sh.box(0,-1.62,LENGTH,EAVE)
        if k<0:
            for t in GATES:
                w=CLEAR/2+.315
                wall-=sh.box(t-w,-2,t+w,5)
        for t in SLITS:
            l,r=t-.071,t+.071
            wall-=sh.box(l,1.23,r,2.21)
            for a,b in [(l-.04,l),(r,r+.04)]:
                m.prism("Rubble",[(a,1.23),(b,1.23),(b,2.21),(a,2.21)],x-k*.001,x-k*.18,"01",0)
            for a,b in [(1.19,1.23),(2.21,2.25)]:
                m.prism("Rubble",[(l,a),(r,a),(r,b),(l,b)],x-k*.001,x-k*.18,"01",0)
            m.prism("Dark",[(l,1.23),(r,1.23),(r,2.21),(l,2.21)],x-k*.052,x-k*.21,"01",0)
        face(m,0,x,k,rng).plain(wall,k<0)


def gate(m,rng,centre):
    x=-HALF+RECESS
    l,r=centre-CLEAR/2,centre+CLEAR/2
    for edge,k in [(l,-1),(r,1)]:
        a,b=sorted([edge,edge+k*.315])
        # Избитый камень огибает угол, на тычках скол глубже. Между
        # ним и началом стены нет ступени. Раствор закрывает стыки.
        z=-1.62
        while z<2.495:
            top=min(2.5,z+rng.uniform(.22,.41))
            if top>2.34:
                top=2.5
            chip=rng.uniform(.014,.075)
            def corner(d):
                return [(-HALF,edge+k*.315),(-HALF,edge+k*d),(-HALF+.36*d,edge+k*.4*d),
                        (-HALF+d,edge),(-HALF+.37,edge),(-HALF+.37,edge+k*.315)]
            bottom,cap=corner(chip),corner(chip*rng.uniform(.46,1.62))
            m.loft("Limestone",[[*p,z] for p in bottom],[[*p,top] for p in cap],"0","cheek")
            z=top
        m.box("Limestone",-HALF,a,-1.62,-HALF+.37,b,2.5,"1","cheek")
        m.prism("Rubble",[(-HALF+.37,-1.62),(x+.27,-1.62),(x+.27,4.05),
            (x,3.86),(-HALF+.37,2.79)],a,b,"01",1,"masonry")
        m.prism("Limestone",[(-HALF,2.5),(-HALF+.37,2.5),(-HALF+.37,2.79)],a,b,"01",1,"cheek")
        a,b=sorted([edge,edge+k*.18])
        m.prism("Rubble",[(x-.49,3.32),(-7.94,4.57),(x-.49,4.032)],a,b,"01",1,"masonry")
    m.box(m.OAK,x-.496,l-.198,3.77,x+.19,r+.198,4.03,"01","barn_beam")
    # Подкладка в четверти за лицом досок. Под калиткой она отступает
    # вместе с полотном. Щель остаётся тёмной и при взгляде сбоку.
    for a,b in [(l-.23,l+.465),(centre-.18,r+.23)]:
        m.box("Dark",x+.004,a,-.01,x+.16,b,4.23,"01")
    m.box("Dark",x+.004,l+.465,1.9,x+.16,centre-.18,4.23,"01")
    m.box("Dark",x+.012,l+.465,-.01,x+.16,centre-.18,1.9,"01")
    m.box(m.OAK,x-.498,l-.211,4.02,x+.127,r+.211,4.094,"01","barn_beam")
    # Две створки. На правой нижняя часть шести досок выпилена под калитку.
    def plank_edges(start,finish,n):
        weights=rng.uniform(.69,1.34,n)
        return start+(finish-start)*np.cumsum(weights)/weights.sum()
    cuts=np.r_[l,plank_edges(l,l+.465,3),plank_edges(l+.465,centre-.18,6),centre,
               plank_edges(centre,r,9)]
    door_l,door_r=cuts[3],cuts[9]
    lot=4+GATES.index(centre)
    joints=np.random.default_rng(1496+lot).uniform(.0081,.0099,len(cuts))
    joints[10]=.01
    def board(a,b,low,top,face,index):
        # Одна доска, общая кромка для фаски и лица. Промежуточный
        # поперечник ограничивает полосу брызг у самого порога.
        bevel=.0026
        contour=[(face,a+bevel),(face,b-bevel),(face+bevel,b),
                 (face+.049,b),(face+.049,a),(face+bevel,a)]
        heights=[low,top] if low>1 else [low,.47+.073*np.sin(index*2.7),top]
        points=[[*q,h] for h in heights for q in contour]
        faces=[list(range(6)),list(range(len(points)-6,len(points)))]
        for row in range(len(heights)-1):
            for j in range(6):
                u,w=row*6+j,row*6+(j+1)%6
                faces.append([u,w,w+6,u+6])
        m.add("Board",points,faces,"01",f"plank/{lot}/{index}")

    for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
        face=x+rng.uniform(-.002,.0015)
        sill=1.913 if 3<=i<9 else rng.uniform(.033,.048)
        a+=joints[i]/2
        b-=joints[i+1]/2
        board(a,b,sill,3.78,face,i)
        if sill>1:
            board(a+(.019 if i==3 else 0),b-(.017 if i==8 else 0),.061,1.879,face+.008,i)
    def strap(a,b,z,depth):
        m.box("Iron",depth-.016,a,z-.027,depth+.019,b,z+.027,"01")
        for t in np.linspace(a+.048,b-.048,3):
            m.beam("Iron",[depth-.028,t,z],[depth-.014,t,z],.029,.029,"0",.008)
    for z in (.36,1.76,3.42):
        strap(l,l+(.414 if z<2 else .65),z,x-.014)
        strap(r-.63,r,z,x-.014)
        if z<2:
            strap(door_l-.021,door_r-.185,z,x-.005)
    m.box("Iron",x-.046,door_r-.077,.90,x+.026,door_r+.053,1.036,"01")
    m.box("Iron",x-.065,door_r-.04,.94,x-.04,door_r+.022,1.01,"0")
    # Оттянутая серьга под скобой, отдельный шпенёк.
    ring=np.linspace(0,2*np.pi,13)
    for a,b in zip(ring,ring[1:]):
        def link(t):
            return [x-.071+.021*np.cos(t),door_r-.01+.047*np.sin(t),.904+.062*np.cos(t)]
        m.beam("Iron",link(a),link(b),.012,.013,"0")
    for a,b in [(l,centre),(centre,r)]:
        m.box("Limestone",x-.41,a,-.21,x+.18,b,.016,"013","trim")


def roof(m):
    # Волна лежней гаснет к перелому крыши. Нижний ряд черепицы опирается
    # на общую кромку. Сток идёт к ней, а не к коньку.
    rng=np.random.default_rng(1408)
    def tile(points,lod="012"):
        q=np.array(points)
        m.loft("Tile",q-[0,0,.139],q,lod,"tiles")
    def wave(y):
        return .032*np.sin(y*.91)+.017*np.sin(2.16*y+.71)+.011*np.cos(1.37*y)
    def lip(k,l,r):
        for left,right in zip(np.arange(l,r-.11,.20),np.arange(l+.2,r+.09,.20)):
            right=min(right,r)
            bottom=rng.uniform(-.041,-.017)
            shift=rng.uniform(-.012,.013)
            def point(a,y):
                # Сдвиг вдоль ската. У нижнего края выступает закруглённый нос.
                return [k*(HALF+.24-a),y,2.435+.874*a+wave(y)+shift+.013-.205*a]
            top=[point(a,left+(right-left)*b) for a,b in
                 [(.118,.012),(.007,.012),(bottom+.009,.205),(bottom,.5),
                  (bottom+.009,.79),(.007,.986),(.118,.986)]]
            m.loft("Tile",np.array(top)-[0,0,.034],top,"0","lip")
    a,b=-.09,LENGTH+.09
    for k in (-1,1):
        for i,((x,z),(X,Z)) in enumerate(zip(PROFILE,PROFILE[1:])):
            if i==2:
                tile([(k*x,a,z+.14),(k*x,b,z+.14),(0,LENGTH-1.59,RIDGE),(0,1.59,RIDGE)])
                continue
            if i==0:
                x+=.24
                z-=.205
            intervals=[(a,b)]
            if not i and k==-1:
                intervals=[(a,GATES[0]-CLEAR/2),(GATES[0]+CLEAR/2,GATES[1]-CLEAR/2),(GATES[1]+CLEAR/2,b)]
                for t in GATES:
                    l,r=t-CLEAR/2,t+CLEAR/2
                    tile([(-HALF+RECESS-.52,l-.21,4.16),(-HALF+RECESS-.52,r+.21,4.16),
                          (-X,r+.21,Z+.14),(-X,l-.21,Z+.14)])
            for l,r in intervals:
                tile([(k*x,l,z+.14),(k*x,r,z+.14),(k*X,r,Z+.14),(k*X,l,Z+.14)],"2")
                if not i:
                    lip(k,l,r)
                for lod,step in [("0",.77 if not i else 3.8),("1",2.5 if not i else 5.3)]:
                    ys=np.linspace(l,r,int((r-l)/step)+2)
                    for left,right in zip(ys,ys[1:]):
                        def pt(y,q):
                            return [k*(x+(X-x)*q),y,z+.14+q*(Z-z)+(1-q)*(wave(y) if not i else 0.)]
                        qs=[0,.21,1] if not i else [0,1]
                        for lo,hi in zip(qs,qs[1:]):
                            tile([pt(left,lo),pt(right,lo),pt(right,hi),pt(left,hi)],lod)
        for y,Y in [(a,1.59),(b,LENGTH-1.59)]:
            m.beam("Tile",[k*3.08,y,HIP+.17],[0,Y,RIDGE],.17,.155,"012")
    for y,Y in [(a,1.59),(b,LENGTH-1.59)]:
        tile([(-3.08,y,HIP+.14),(3.08,y,HIP+.14),(0,Y,RIDGE)])
    m.beam("Tile",[0,1.59,RIDGE],[0,LENGTH-1.59,RIDGE],.226,.19,"012")


def weather(tag,material,v,t,seed):
    """Тон детали и линейные каналы Wear на каждом уровне. Вызов из Blender."""
    x,y,z=v.T
    result=np.zeros((len(v),4))
    dirt,smoke,wet,age=result.T
    if material=="Tile":
        # На длинном скате ориентация UV одна, включая выпуски волнистого карниза.
        if tag in ("tiles","lip") and np.ptp(y)>.06 and np.ptp(x)<6:
            t[:,7]=np.sign(np.mean(x))*y
            pitch=np.where(z<4.71,.66,.82)
            t[:,8]=(z-4.71)/pitch+.05
            t[:,10]=-1.
        t[:,0:2]=[.73,2.]
        if tag=="lip":
            t[:,0]=.69+.23*seed
        north=np.clip((y-26.)/16.,0.,1.)
        low=np.clip((4.83-z)/1.94,0.,1.)
        patch=.58+.24*np.cos(.92*y+.61*x)+.23*np.sin(2.42*y+.62*z)
        clear=np.clip((15.48-z)/5.7,0.,1.)
        wet[:]=clear*(.055+(.85*low+.64*north)*patch)
        age[:]=.36+.19*clear+(.53*low+.27*north)*patch
    elif material in ("Rubble","Limestone","Lime"):
        # Углы и сколы различаются по камню без окраски всей постройки в жёлтое.
        t[:,1]=2.
        s=x-y
        noise=.5+.24*np.sin(1.13*s+.79*z)+.26*np.cos(2.22*s-.4*z)
        tone=1.084
        age[:]=.23+.18*noise
        if tag=="skin/arch":
            t[:,7:9]=v[:,[0,2]]
            t[:,10]=-1.
            tone=.764+.26*seed
            age[:]=.61+.28*seed
            dirt[:]=.32*seed
        elif tag=="skin/ochre":
            tone=.93
            dirt[:]=.72+.24*noise
            age[:]=.12
        elif tag=="skin/lime":
            tone=.72
            age[:]=.62+.2*noise
        elif tag in ("infill","skin/fill"):
            tone=1.01
            # Другие ряды бута в поздней забутовке. Проекция только на торце.
            t[:,7:9]=v[:,[0,2]]*1.14+[.86,-1.15]
            t[:,10]=-1.
            dirt[:]=.18
        elif tag=="cheek":
            tone=1.044+.184*seed
            age[:]=.18+.16*seed
        elif tag in ("trim","ledge"):
            tone=.84+.26*seed
        elif tag=="grit":
            tone=.71+.43*seed
        t[:,0]=tone
        smoke[:]=.11*(1.-noise)
        if tag=="skin/arch":
            smoke[:]+=.16+.096*seed
        # Брызги поднимаются выше в ложбинах под свесом. Внизу нет рядов
        # мокрых досок или регулярных штрихов на сетке отдельных камней.
        foot=.465+.117*np.cos(2.25*s)+.06*np.sin(4.56*s+.28)+.08*np.cos(.82*s)
        ground=-.007*y-.005*x
        splash=np.clip((foot-z+ground)/.32,0.,1.)
        dirt[:]+=splash*.5
        wet[:]=splash*.62
        if tag.startswith("skin/") and np.max(np.abs(y))<.001:
            for c,w,end,top,amount in [(.53,.148,5.65,8.52,.97),(4.97,.123,7.27,8.52,.58),
                                       (-7.36,.167,3.75,5.,.74)]:
                drift=.024*np.sin(3.21*z+c)+.018*(top-z)
                flow=np.exp(-((x-c+drift)/w)**2)*np.clip((z-end)/.64,0,1)*np.clip((top-z)/.105,0,1)
                wet[:]+=amount*flow
                dirt[:]+=.21*flow
                smoke[:]+=.18*flow
    elif tag.startswith("plank/"):
        # По обе стороны пропила калитки идёт то же волокно. Починка
        # двух досок у ближних ворот F. У каждой свой тон и сдвиг карты.
        _,lot,i=tag.split("/")
        lot,i=int(lot),int(i)
        number=lot*20+i
        recent=lot==4 and i in (5,15)
        phase=(number*.618033989+.273)%1
        t[:,1]=2.+phase
        t[:,0]=1.14 if recent else .72+.401*((number*.3871+.25)%1)
        age[:]=.34 if recent else .73+.24*phase
        water=np.clip(1.-z/.55,0.,1.)
        wet[:]=.044+.86*water
        dirt[:]=.69*water
    elif tag in ("barn_door","barn_beam"):
        t[:,0]=.69+.36*seed
        age[:]=.70+.29*seed
        wet[:]=.38*np.clip(1.-z/.65,0,1)+.055
        dirt[:]=.21*np.clip(1.-z/.49,0,1)
    elif material=="Iron":
        age[:]=.83
        dirt[:]=.14+.09*seed
    elif material=="Straw":
        age[:]=.26
        dirt[:]=.13
    return np.clip(result,0,1)
