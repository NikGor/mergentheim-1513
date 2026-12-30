"""Западное крыло. Местные оси из layout, размеры и датировка с листа 19."""
import numpy as np
import shapely as sh
from wing_form import EAVES, RIDGES, LIGHTS, YEARS, LUCARNES

# Сечение общего ската по стыку с соседним крылом. Последняя точка
# лежит на оси стыка двух домов, вторая даёт общий перелом конька.
ENDS={"north":(0,-20.56),"palas":(5,19.74)}


def seam(key):
    i,_=ENDS[key]
    h=EAVES[i]+.14
    r=RIDGES[i]
    return h,r,.34


def tile(m,*vertices):
    tri=np.asarray(vertices)
    assert sh.Polygon(tri[:,:2]).area>1e-6
    m.loft("Tile",tri-[0,0,.19],tri,"012","slope")


def adjoining(m,key,q,h,ridge,join,rise):
    """Общая вершина и общий лоток от неё до двора. Без наложения двух вальм."""
    e,r,t=seam(key)
    peak=q[0]*(1-t)+q[-1]*t
    z=np.full(len(q),h+.12)
    z[0]=z[-1]=e
    # Тело закрыто снизу, наружные грани идут по той же ломаной карниза.
    for tri in m.triangles(sh.Polygon(q)):
        zz=[z[np.argmin(np.linalg.norm(q-pt,axis=1))] for pt in tri]
        m.loft("Lime",np.column_stack([tri,np.full(3,4.4)]),np.column_stack([tri,np.array(zz)-.10]))
    # Порядок обхода рёбер сохраняет исходные оси коньков соседних простых объёмов.
    areas=[]
    for j in range(len(q)-1):
        a,b=q[j:j+2]
        u,v=join[j:j+2]
        step=1 if u>=v else -1
        face=[[*a,z[j]],[*b,z[j+1]],*([*ridge[k],h+.12+rise] for k in range(v,u+step,step))]
        for k in range(1,len(face)-1):
            tri=np.array([face[0],face[k],face[k+1]])
            areas.append(sh.Polygon(tri[:,:2]))
            tile(m,*tri)
        m.beam("Tile",[*a,z[j]],[*b,z[j+1]],.21,.13,"01")
    start=[*ridge[0],h+.12+rise]
    for j in [0,-1]:
        tri=np.array([[*q[j],e],[*peak,r],start])
        areas.append(sh.Polygon(tri[:,:2]))
        tile(m,*tri)
    assert abs(sum(p.area for p in areas)-sh.Polygon(q).area)<.001
    assert (sh.Polygon(q)-sh.union_all(areas)).area<.001
    m.beam("Tile",[*peak,r],start,.22,.16,"01")
    m.beam("Tile",[*peak,r],[*q[0],e],.22,.16,"01")
    m.beam("Dark",[*peak,r-.055],[*q[-1],e-.055],.17,.145,"01")
    for a,b in zip(ridge,ridge[1:]):
        m.beam("Tile",[*a,h+.12+rise],[*b,h+.12+rise],.29,.21,"01")


def timber(m,a,b,w,h,lod="01"):
    """Ребро отклонено в плоскости лица. Сечения общие, торцы на осях опор."""
    a,b=np.array(a),np.array(b)
    d=m.unit(b-a)
    v=m.unit(np.cross(d,[0,1,0]))
    if lod=="01" and np.linalg.norm(b-a)<2 and abs(b[1]-a[1])<.001:
        # Изгиб короткого бруса виден только на ближнем уровне.
        timber(m,a,b,w,h,"1")
        lod="0"
    n=1 if lod=="1" else max(3,int(np.linalg.norm(b-a)/.86))
    rings=[]
    for t in np.linspace(0,1,n+1):
        shift=min(.009,h*.057)*np.sin(t*np.pi)*np.sin(5.62*t+1.23*a[0]+a[2])
        c=a+t*(b-a)+shift*v
        rings.extend(c+[0,i*w*.5,0]+j*h*.5*v for i,j in [(1,1),(-1,1),(-1,-1),(1,-1)])
    faces=[[0,1,2,3],list(range(4*n,4*n+4))]
    for j in range(n):
        for k in range(4):
            i=j*4+k
            l=j*4+(k+1)%4
            faces.append([i,l,l+4,i+4])
    m.add(m.OAK,rings,faces,lod)


def surround(m,x,z,w,h,back=False,blocked=False):
    """Тёсаные щеки заходят в кладку. Сверху отлива уклон от четверти к улице."""
    a,b=x-w*.5,x+w*.5
    k=-1 if back else 1
    y=12.510 if back else 0
    side,low,head=(.18,.15,.23) if blocked else (.117,.117,.117)
    proud=.007+.004*np.sin(7*x+z)
    drip=.043+.008*np.cos(x)
    for edge,d in [(a,-1),(b,1)]:
        u=edge+d*side
        m.prism(m.STONE,[(u,y-k*proud),(edge+d*.022,y-k*proud),(edge,y+k*.016),
                         (edge,y+k*.274),(u,y+k*.274)],z,z+h,"01")
    def span(profile,extra):
        m.prism(m.STONE,[(y+k*s,t) for s,t in profile],a-side-extra,b+side+extra,"01",axis=0)
    span([(-proud,z+h+.022),(.016,z+h),(.274,z+h),(.274,z+h+head),
          (-proud,z+h+head)],0)
    # Скат от дубовой рамы, снизу у носика треугольная канавка.
    span([(.274,z-low),(.274,z),(.032,z),(-drip+.005,z-.022),
          (-drip,z-.029),(-drip,z-low+.012),(-drip+.009,z-low+.012),
          (-drip+.015,z-low+.021),(-drip+.021,z-low+.009),(-proud,z-low)],0)


def footing(m,l,r):
    """Ряды имеют одну линию постели. Край каждого камня сводится к раствору."""
    rng=np.random.default_rng(814+round((l+32)*100))
    n=round((r-l)/.78)
    xs=np.linspace(l,r,n+1)
    xs[1:-1]+=rng.uniform(-.135,.135,n-1)
    caps=.326+.106*np.sin(xs*.92)+.062*np.cos(xs*2.15)+rng.uniform(-.065,.065,n+1)
    depth=.138+.022*np.cos(xs*.71)
    for lod in ("0","1"):
        v,faces=[],[]
        for j,(a,b) in enumerate(zip(xs,xs[1:])):
            # Два лица и раствор в одном непрерывном профиле, без боковых щелей.
            bulge=rng.uniform(.004,.014)
            for x,k in ([(a,0),(a+.036,1),(b-.034,1)] if lod=="0" else [(a,0)]):
                z=np.interp(x,xs,caps)
                d=np.interp(x,xs,depth)+k*bulge
                v.extend([[x,.038,-1.34],[x,-d,-1.34],[x,-d,z-.121],
                          [x,-d+.012,z-.101],[x,.026,z],[x,.038,z]])
        v.extend([[r,.038,-1.34],[r,-depth[-1],-1.34],[r,-depth[-1],caps[-1]-.121],
                  [r,-depth[-1]+.012,caps[-1]-.101],[r,.026,caps[-1]],[r,.038,caps[-1]]])
        for j in range(0,len(v)-6,6):
            for i in range(6):
                a,b=j+i,j+(i+1)%6
                faces.append([a,b,b+6,a+6])
        faces.extend([list(range(6)),list(range(len(v)-6,len(v)))])
        m.add("Rubble",v,faces,lod,"foot")


def bonds(cuts):
    """Пятна у трёх заделанных швов, с перевязкой длинной и короткой стороны."""
    patches=[]
    for x,d,lo,heights in [(cuts[1],-1,1.35,[.55,.46,.61]),
                           (cuts[4],1,3.55,[.48,.67,.43]),(cuts[5],1,.55,[.61,.48])]:
        for j,h in enumerate(heights):
            a,b=sorted((x-d*[.36,.62,.22][j],x+d*[.76,.29,.58][j]))
            poly=sh.Polygon([(a+.06,lo-.05),(b-.11,lo-.019),(b,lo+.09),
                (b-.04,lo+h-.076),(b-.18,lo+h+.03),(a+.12,lo+h),(a,lo+h-.14)])
            patches.append(poly)
            lo+=h
    return sh.union_all(patches)


def window(m,x,z,w,h,back=False):
    a,b=x-w*.5,x+w*.5
    k=-1 if back else 1
    y=12.510 if back else 0
    def block(mat,l,v,lo,r,V,hi,lod="01"):
        u,U=sorted((y+k*v,y+k*V))
        m.box(mat,l,u,lo,r,U,hi,lod)
    surround(m,x,z,w,h,back)
    block("Dark",a,-.012,z,b,.02,z+h,"2")
    if w<=.25:
        block("Dark",a,.099,z,b,.224,z+h)
        return
    for u,v in [(a,a+.032),(b-.032,b)]:
        block(m.STONE,u,.036,z,v,.058,z+h,"0")
    for lo,hi in [(z,z+.032),(z+h-.032,z+h)]:
        block(m.STONE,a+.032,.036,lo,b-.032,.058,hi,"0")
    for u,v in [(a,a+.074),(b-.074,b)]:
        timber(m,[(u+v)/2,y+k*.096,z],[(u+v)/2,y+k*.096,z+h],.082,.074)
    for lo in (z+.037,z+h-.037):
        timber(m,[a+.068,y+k*.096,lo],[b-.068,y+k*.096,lo],.082,.074)
    block("Glass",a+.069,.109,z+.069,b-.069,.151,z+h-.069)
    if w>1:
        timber(m,[x,y+k*.088,z+.07],[x,y+k*.088,z+h-.07],.066,.094)
        for l,r in [(a+.07,x-.044),(x+.044,b-.07)]:
            timber(m,[l,y+k*.088,z+h*.63],[r,y+k*.088,z+h*.63],.066,.078)
        for u in (-.287,.287):
            block("Iron",x+u-.009,.095,z+.07,x+u+.009,.112,z+h-.07,"0")


def lights(m,field,holes,back=False):
    for x,z,w,h in holes:
        field-=sh.box(x-w*.5-.117,z-.117,x+w*.5+.117,z+h+.117)
        window(m,x,z,w,h,back)
    return field


def bare_stone(m,cuts,back=False):
    """Маска в метрах вдоль всей стены. Шероховатость и швы с карты самого бута."""
    from PIL import Image
    grain=np.asarray(Image.open(m.ROOT/"art/materials/maps/rubble_color.png").convert("L"),float)
    z,x=np.mgrid[-.186:2.55:.024,-32:32:.024]
    texture=grain[(-z*grain.shape[0]/2).astype(int)%grain.shape[0],
                  (x*grain.shape[1]/4).astype(int)%grain.shape[1]]
    # Сырость стоит на участке кладки, в углах и у стоков поднимается выше.
    # Разная длина левого и правого края у следов, идущих поперёк рядов.
    level=.19+.105*np.sin(1.7*x)+.069*np.sin(3.21*x)
    sources=[(-32,-30.8,.87,1.37),(-27.6,-24.4,.51,.63),
            (-21.07,-20.36,.41,2.13),(-16.42,-12.8,.75,.88),(-12.72,-9.6,.24,.43),
            (-4.2,-1.23,.57,.62),(-1.26,-.81,.32,.93),(2.21,3.8,.59,.48),
            (9.42,9.85,.37,2.06),(10.1,13.63,1.42,.71),(18.7,19.74,.44,.91),
            (23,24.47,.38,.83),(24.65,27.61,.48,.56),(30.6,32,1.16,1.43)]
    if back:
        # Вода растекается под тремя стоками и в тупиках двора. Повышенный
        # износ камня вдоль бывшего проезда отделён от полосы у рва.
        sources=[(-19.33,-18.54,.42,1.68),(-18.91,-16.2,.72,.68),
                 (-14.6,-12.6,.47,.39),(-10.2,-8.51,.49,1.31),
                 (-9.21,-8.58,.27,.68),(-8.99,-5.75,.65,.59),
                 (-3.81,-2.61,.39,.45),(.16,2.4,.51,.89),
                 (2.12,2.64,.24,1.01),(2.76,4.7,.67,.47),
                 (7.64,8.48,.21,.76),(9.35,12.41,.63,.79),
                 (11.43,12.35,.24,.63)]
    for left,right,fade,rise in sources:
        level+=rise*.5*(np.tanh((x-left)/fade)-np.tanh((x-right)/(fade*.65)))
    mask=z<level+.078*np.sin(x*11+z*2)+.066*np.sin(z*16-x*7)+.006*(texture-grain.mean())
    # Кодируем границу маски общими рёбрами двух материалов, без второго слоя
    # и без прорезания стены. Вдали оставляем только крупные утраты.
    runs=[]
    for j,row in enumerate(mask):
        ends=np.flatnonzero(np.diff(np.r_[False,row,False]))
        runs.extend([(u,j,v,j+1) for u,v in ends.reshape(-1,2)])
    # Отсечь мелкие островки, замкнуть провалы меньше ладони и скруглить
    # выступы. Маска шва продолжает то же поле бута, нет накладных плит.
    raw=sh.union_all(sh.box(*np.array(runs).T))
    raw=sh.transform(raw,lambda points:points*.024+[-32,-.186])
    if not back:
        raw|=bonds(cuts)
    rounded=raw.buffer(.098).buffer(-.18).buffer(.082)
    bare=sh.union_all([sh.Polygon(p.exterior) for p in sh.get_parts(rounded) if p.area>.12])
    result=[]
    for lod,tol in ([("0",.014),("1",.066)] if back else [("0",.008),("1",.044)]):
        stone=bare.simplify(tol)
        edge=stone.buffer(.052,quad_segs=2).simplify(tol*.39)
        result.append((lod,stone,edge))
    return result


def plaster(m,field,i,bare=None,y=0):
    l,_,r,H=field.bounds
    levels=[field.bounds[1],.84,1.45,2.3,3.8,5.5,7.2,H]
    cuts=[l,l+.16,l+.36,*np.linspace(l+.65,r-.65,6),r-.36,r-.16,r]
    for lod,stone,edge in bare:
        if lod=="1":
            levels=[field.bounds[1],.84,2.3,5.5,H]
            cuts=[l,l+.36,(l+r)*.5,r-.36,r]
        layers={"Lime":[],"Rubble":[]}
        for a,b in zip(levels,levels[1:]):
            for u,v in zip(cuts,cuts[1:]):
                cell=field&sh.box(u,a,v,b)
                for mat,part in [("Lime",cell-edge),("Lime",cell&(edge-stone)),("Rubble",cell&stone)]:
                    for tri in m.triangles(part):
                        if sh.is_ccw(sh.LinearRing(tri))==bool(y):
                            tri=tri[::-1]
                        layers[mat].extend([[x,y,z] for x,z in tri])
        for mat,vertices in layers.items():
            if vertices:
                tag=f"west/{YEARS[i]}" if mat=="Lime" else "exposed"
                v=np.array(vertices)
                if y:
                    v[:,1]-=.016*np.clip(1.-sh.distance(sh.points(v[:,[0,2]]),stone)/.048,0,1)
                else:
                    # Бут заглублён от плоскости затирки на 16 мм. Его лицо
                    # волной поднимается до 14 мм от постели прямо в сетке стены.
                    points=sh.points(v[:,[0,2]])
                    if mat=="Lime":
                        v[:,1]=.016*np.clip(1-sh.distance(points,stone)/.048,0,1)
                    else:
                        x,_,z=v.T
                        rise=.009+.005*np.sin(9*x+7*z)
                        v[:,1]=.016-rise*np.clip(sh.distance(points,stone.boundary)/.05,0,1)
                m.add(mat,v,np.arange(len(v)).reshape(-1,3).tolist(),lod,tag)


def cracks(m,cuts,rng):
    # Короткие трещины в затёртом нахлёсте. На концах сходят на нет.
    for j,z,h in [(1,2.58,2.46),(2,5.91,1.73),(3,.81,2.89),(4,5.65,2.69),(5,2.25,1.37)]:
        coords=[]
        for t in np.linspace(0,1,25):
            x=cuts[j]+.096*np.sin(7*t)+rng.uniform(-.041,.041)
            half=.009*np.sin(t*np.pi)**.37+.001
            coords.extend([[x+d*half,-.003,z+h*t] for d in (-1,1)])
        m.add("Rubble",coords,[[k,k+1,k+3,k+2] for k in range(0,48,2)],"0","crack")


def dormer(m,i,x,H,slope):
    w,y,h={1:(.57,.82,1.02),2:(.45,1.01,.76),4:(.63,.65,1.12)}[i]
    z=H+.14+slope*(y+.22)
    tip=z+h+w*1.35
    rear=y+(tip-z)/slope+.40
    m.band(m.OAK,[(x-w,z-.13),(x+w,z-.13),(x+w,z+h),(x,tip),(x-w,z+h)],y,rear)
    m.box("Dark",x-w+.09,y-.012,z+.09,x+w-.09,y+.09,z+h-.09,"01")
    for u in [-w+.05,w-.05,0]:
        timber(m,[x+u,y-.022,z],[x+u,y-.022,z+h],.079,.088)
    for k in (-1,1):
        m.band("Tile",[(x,tip+.09),(x+k*(w+.13),z+h-.07),(x+k*(w+.13),z+h-.2),(x,tip-.04)],
               y-.16,rear)
        timber(m,[x,y-.087,tip],[x+k*(w+.1),y-.087,z+h-.16],.116,.106)


def roofs(m,p,cuts):
    depth=p[-1,1]
    def width(x):
        return min(depth,depth*(x-p[0,0])/(p[3,0]-p[0,0]),depth*(p[1,0]-x)/(p[1,0]-p[2,0]))
    def gable(x,g,h,r,half,outer):
        m.prism("Lime",[(-.19,h-.38),(-.19,h-.055),(half,r-.048),(g+.10,h-.055),
                        (g+.10,h-.38)],x-.075,x+.075,axis=0)
        if outer:
            for y in [-.04,g]:
                m.beam("Tile",[x,y,h+.03],[x,half,r+.035],.226,.145,"01")
    for i,(l,r,H,R) in enumerate(zip(cuts,cuts[1:],EAVES,RIDGES)):
        e=H+.14
        if i==3:
            # За башней скат к двору. Передняя кромка под кровлей башни.
            a,b,c,d=[[l,7.084,15.46],[r,7.084,15.46],[r,depth+.19,e],[l,depth+.19,e]]
            tile(m,a,b,c)
            tile(m,a,c,d)
            for x in (l,r):
                m.prism("Lime",[(7.084,H-.08),(7.084,15.36),(depth,H-.02)],x-.07,x+.07,axis=0)
            timber(m,[l,depth-.123,H+.04],[r,depth-.123,H+.04],.246,.34)
            continue
        half=min(width(l),width(r))*.5
        if i in (0,5):
            key="north" if i==0 else "palas"
            corner,inside=(p[0],p[3]) if i==0 else (p[1],p[2])
            x=r if i==0 else l
            g=width(x)
            h,peak,t=seam(key)
            q=corner*(1-t)+inside*t
            station=(x-corner[0])/(inside[0]-corner[0])
            z=peak+(h-peak)*(station-t)/(1-t)
            top=[x,g*.50,R]
            apex=[*q,R]
            a,b,c=[*corner,e],[x,0,e],[x,g,z]
            tile(m,a,b,apex)
            tile(m,b,top,apex)
            tile(m,top,c,apex)
            m.beam("Tile",top,apex,.25,.19,"01")
            # Торец закрывает высокий соседний щипец. Камни наружного угла
            # поворачивают за угол одной деталью с переменной длиной обеих сторон.
            rng=np.random.default_rng(1337+i)
            side=m.local(m.C[key]["outline"][1])-corner
            side=m.unit(side)
            d=1 if i==0 else -1
            normal=np.array([-side[1],side[0]])*d
            # Непрерывная постель в растворе связывает выпуски за угол.
            m.prism("Lime",[corner-.001*np.array([0,1]),corner+.54*side+.001*normal,
                            corner+.54*side-.055*normal,corner+[0,.059]],.16,6.09,"01",tag=f"west/{YEARS[i]}")
            lo=.18
            while lo<H*.74:
                hi=lo+rng.uniform(.39,.61)
                if lo<1.26:
                    reach=rng.uniform(.006,.014)
                    toe=corner+[0,-reach]
                    front=toe+[d*rng.uniform(.36,.79),0]
                    shoulder=corner+normal*reach+side*rng.uniform(.36,.74)
                    # Грань заходит под обе плоскости без просвета в самом углу.
                    m.prism("Rubble",[front,toe,shoulder,shoulder-.071*normal,corner+[0,.071],
                                      front+[0,.071]],lo+.004,hi-.005,"01",tag="join")
                lo=hi
        else:
            a,b=[l,-.22,e],[r,-.22,e]
            c,d=[r,half,R],[l,half,R]
            tile(m,a,b,c)
            tile(m,a,c,d)
            edge=[l,*[x for x in p[2:,0][::-1] if l<x<r],r]
            line=[[x,width(x)+.13,e] for x in edge]
            for u,v in zip(line,line[1:]):
                tile(m,d,u,v)
                if abs(u[1]-v[1])>.001:
                    # Брус повторяет косой обрез стены под лотком.
                    # Запил через общее сечение со следующим брусом, без выступа торца.
                    timber(m,[u[0],u[1]-.13-.114,H+.048],
                           [v[0],v[1]-.13-.114,H+.048],.228,.294)
            tile(m,d,line[-1],c)
            m.beam("Tile",c,d,.29,.206,"01")
            for x in [l,r]:
                if i!=2 or x==r:
                    gable(x,width(x),e,R,half,i in (1,4))
            # Идущий вдоль внутреннего двора брус перекрывает зазор до нижнего ската.
            back_l,back_r=max(l,p[3,0]),min(r,p[2,0])
            timber(m,[back_l,depth-.114,H+.048],[back_r,depth-.114,H+.048],.228,.294)
            for idx,x in LUCARNES:
                if i==idx:
                    dormer(m,i,x,H,(R-e)/(half+.22))
        timber(m,[l,.115,H+.056],[r,.115,H+.056],.23,.33)
        for x in np.arange(l+.31,r-.14,.78):
            if i not in (0,5):
                m.beam(m.OAK,[x,-.211,H+.014],[x,.25,H+.014],.115,.148,"0")


def annex(m,field):
    """Двускатная сушильня F. После разборки в стене остались пазы и три гнезда."""
    from core_wall import Panel
    peak=-5.01
    # При разборке замазали два отрезка. Известь над бороздой
    # скололась сильнее, снизу уцелела узкая кромка.
    rng=np.random.default_rng(1503)
    runs=[]
    for a,b,n in [(-8.34,-7.16,12),(-7.01,peak,20),(peak,-3.18,19),(-2.87,-1.59,14)]:
        x=np.linspace(a,b,n+1)
        z=4.91+np.minimum((x-peak)*.682,(peak-x)*.673)
        top=rng.uniform(.028,.081,len(x))+.081*(rng.random(len(x))<.15)
        low=rng.uniform(.011,.054,len(x))
        top[x==peak]=.089
        low[x==peak]=.05
        runs.append(sh.Polygon(np.vstack([np.column_stack([x,z+top]),
                                           np.column_stack([x,z-low])[::-1]])))
    groove=sh.union_all(runs).simplify(.015)
    holes=[sh.box(x-.117,z-.232,x+.117,z) for x,z in [(-8.02,2.63),(peak,4.68),(-1.94,2.62)]]
    x=-5.76
    a,b=x-.625,x+.625
    z,h=.94,2.43
    bay=sh.box(a-.156,z-.165,b+.156,h+.196)
    assert field.covers(bay) and field.covers(groove)
    for lod in "01":
        p=Panel(m,np.array([0.,12.51]),np.array([1.,12.51]),-1,lod)
        p.reveal(groove,0,.082,"Rubble")
        p.face("Rubble",groove,.082,"recess")
        for hole in holes:
            assert field.covers(hole) and hole.disjoint(groove)
            p.reveal(hole,0,.23,"Rubble")
            p.face("Dark",hole,.229)
        # Малый проём подачи со стороны бывшей сушильни закрыт мелким
        # бутом за порогом. Оба конца перемычки лежат на старых щеках.
        p.block(m.STONE,a-.156,z-.165,b+.156,z,-.107,.279)
        for t in (a-.156,b):
            n=4 if lod=="0" else 1
            for l,r in zip(np.linspace(z,h,n+1),np.linspace(z,h,n+1)[1:]):
                p.block(m.STONE,t,l,t+.156,r,-.024-.012*np.sin(7*l+t),.279)
        p.block(m.STONE,a-.156,h,b+.156,h+.196,-.042,.277)
        p.face("Rubble",sh.box(a,z,b,h),.125,"fill")
    return field-sh.union_all([groove,bay,*holes])


def side_door(m,x,width,height):
    from core_wall import Panel
    for lod in "210":
        p=Panel(m,np.array([0.,12.51]),np.array([1.,12.51]),-1,lod)
        if lod=="2":
            # Дальний объём уже замкнут, плоскость двери перед ним на 12 мм.
            p.l[1]+=.012
        opening=p.arch(x,.028,width,height,"door",crafted=True)
    return opening


def old_portal(m,x):
    """Дворовая щека бывшего проезда. Размеры следуют арке со стороны рва."""
    y=12.510
    def shape(w):
        return m.arch(1.62+w,2.50,1.67+w)+[x,0]
    def outline(w):
        return sh.Polygon([*shape(w),(x-1.62-w,-.16),(x+1.62+w,-.16)])
    inner=outline(0)
    # Свод и оба косяка уходят за заполнение. Геометрия проёма вычтена из стены.
    rng=np.random.default_rng(14761)
    for lod in "01":
        n=20
        a=shape(0)
        b=shape(.31)
        for j in range(n):
            key=j in (n//2,n//2-1)
            m.band(m.STONE,[a[j],a[j+1],b[j+1],b[j]],y-.29,
                   y+(.069 if key else rng.uniform(.011,.042)),lod)
        for side in (-1,1):
            t=x+side*1.62
            for j in range(7):
                low,high=(-.16 if j==0 else j*2.50/7),(j+1)*2.50/7
                # Камень у колёс и на высоте оси стёрт наискось.
                wear=.062 if j in (0,2) else .018
                v=y+rng.uniform(.016,.043)
                m.prism(m.STONE,[(t,y-.29),(t+side*.31,y-.29),(t+side*.31,v),
                                 (t+side*wear,v),(t,v-wear)],low,high,lod)
        from core_wall import Panel
        p=Panel(m,np.array([0.,y]),np.array([1.,y]),-1,lod)
        for l,h in [(-.16,.19),(.19,.62),(.62,1.08),(1.08,1.86),(1.86,4.2)]:
            p.face("Rubble",inner&sh.box(x-2,l,x+2,h),.168,"fill")
    m.band("Rubble",inner.exterior.coords[:-1],y-.02,y+.012,"2")
    return outline(.31)


def build(m,p,t):
    plan=sh.Polygon(p)
    a,b=p[0,0],p[1,0]
    cuts=[a,ENDS["north"][1],-8.92,t-3.7,t+3.7,ENDS["palas"][1],b]
    # Закладка старого портала 1476 F и проёма склада 1509 F.
    opening=sh.Polygon([*(m.arch(1.62,2.50,1.67)+[t,0]).tolist(),(t-1.62,-.16),(t+1.62,-.16)])
    rng=np.random.default_rng(1476)
    m.prism("Rubble",p,-7.75,.42,"2")
    m.prism("Rubble",p,-7.75,-.16,"01")
    footing(m,a,t-1.94)
    footing(m,t+1.94,b)
    rear={1:[(-16.94,5.26,.78,1.25),(-15.27,5.26,.78,1.25)],
          2:[(-6.87,4.52,.68,1.05),(-2.87,4.52,.68,1.05)],
          3:[(4.97,6.34,.72,1.31),(7.13,6.34,.72,1.31)],
          4:[(11.13,7.53,.81,1.52)]}
    bare=bare_stone(m,cuts)
    courtyard=bare_stone(m,cuts,True)
    for i,(l,r,H) in enumerate(zip(cuts,cuts[1:],EAVES)):
        section=plan&sh.box(l,-1,r,15)
        col=section-sh.box(t-3.7,-.15,t+3.7,7.112)
        m.prism("Lime",col.exterior.coords[:-1],-7.75,H,"3")
        tag=f"west/{YEARS[i]}"
        m.prism("Lime",section.exterior.coords[:-1],.42,H,"2",tag=tag)
        field=lights(m,sh.box(l,-.16,r,H),LIGHTS[i])
        if i==2:
            field-=sh.box(-1.29,2.23,.67,4.57)
            m.box("Rubble",-1.11,.142,2.38,.49,.274,4.34,"01")
            surround(m,-.31,2.38,1.60,1.96,blocked=True)
        if i==3:
            field-=opening
            m.arch_stones(t,-.007,.147,1.62,2.50,1.67,.33)
            for k in (-1,1):
                x=t+k*1.78
                for j in range(7):
                    m.box(m.STONE,x-.16,-rng.uniform(.004,.016),j*.357 if j else -.16,x+.16,.147,j*.357+.356,"01")
            m.band("Rubble",opening.exterior.coords[:-1],.103,.274)
        plaster(m,field,i,bare)
        core=section&sh.box(l,.273,r,15)
        if i in rear:
            A,B=max(l,p[3,0]),min(r,p[2,0])
            core-=sh.box(A,12.237,B,13)
            field=lights(m,sh.box(A,-.16,B,H),rear[i],True)
            if i==3:
                field-=old_portal(m,t)
            if i==1:
                field-=side_door(m,-11.53,1.55,2.62)
            if i==2:
                field-=side_door(m,-.31,1.24,2.25)
                field=annex(m,field)
            plaster(m,field,i,courtyard,y=12.510)
        m.prism("Lime",core.exterior.coords[:-1],-.16,H,"01",tag=tag)
        # Торцы наружного слоя. Плоскость фасада непрерывна до угла.
        for x in [l,r]:
            if a<x<b:
                m.box("Lime",x-.012,.027,-.16,x+.012,.28,H,"01",tag)
        if i in (0,5):
            corner,inside=(p[0],p[3]) if i==0 else (p[1],p[2])
            dx=(inside[0]-corner[0])*.273/inside[1]
            m.prism("Lime",[corner,corner+[dx,.273],corner+[dx,0]],-.16,H,"01",tag=tag)
    cracks(m,cuts,rng)
    roofs(m,p,cuts)
