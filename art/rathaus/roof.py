"""Два ската, укороченная вальма, щипцы с лестничным или погрузочным люком."""
from math import hypot
from rooms import attic
from workshop import OAK, BOARD, BLOCK, LIME, TILE, DARK, IRON, axis
from frame import Part


def plane(s,key,pts,thickness=.115,grain=None):
    """Цельная плоскость кровли с нижней стороной и кромками. Порядок проверяем в плане."""
    n = len(pts)
    if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(pts,pts[1:]+pts[:1]))<0:
        pts = pts[::-1]
    vertices = [(x,y,z-thickness) for x,y,z in pts]+pts
    faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    s.add(Part(key,0,"",vertices,faces),TILE,grain or axis(1))


def cover(s,r,d,z,peak,hip=False,hall=False,overhang=.22,bell=None,hip_drop=2.6):
    slope = (peak-z)/r
    v = .25 if hall else .215
    edge = r+(.58 if hall else overhang)
    low = z-.06 if hall else peak-slope*edge+.09
    lip = peak+.105
    start = 1.80 if hip else -v
    for side in (-1,1):
        turn = 6.68 if hall else bell[0] if bell else edge
        h = peak-turn*slope+.105
        pts = [(0,start,lip),(0,d+v,lip),(side*turn,d+v,h),(side*turn,-v,h)]
        if hip:
            pts.append((side*(hip_drop/slope),-v,lip-hip_drop))
        plane(s,"pitched",pts)
        if hall or bell:
            low_edge = low+.185 if hall else h-(edge-turn)*bell[1]
            plane(s,"bellcast",[(side*turn,-v,h),(side*turn,d+v,h),
                                  (side*edge,d+v,low_edge),(side*edge,-v,low_edge)])
            if bell:
                # Клиновидная кобылка поверх прямой ноги. Низ до кромки стены.
                foot=h-(r-turn)*bell[1]-.105
                s.box("eave-seat",OAK,*sorted((side*(r-.18),side*r)),.20,d-.20,z-.01,foot)
                for y in (0,d-.20):
                    s.cut("bell-end",OAK,1,y,y+.20,
                          [(side*turn,h-.105),(side*r,z),(side*r,foot)])
        else:
            low_edge = h
        if s.lod==2:
            continue
        x = side*edge
        s.box("fascia",BOARD,x-.032,x+.032,-v,d+v,low_edge-.245,low_edge-.075)
        # Ветровая доска под кромкой, обрешётка видна снизу у торцов.
        for y,sign in ((-v,-1),(d+v,1)):
            face = s.wall(1,y,sign)
            stop = hip_drop/slope if hip and sign==-1 else 0
            face.beam("verge",OAK,side*stop,lip-stop*slope-.161,side*turn,h-.161,.14,-.095,-.022)
            if hall or bell:
                face.beam("verge-end",OAK,side*turn,h-.161,x,low_edge-.161,.14,-.095,-.022)
        if not s.lod:
            for j in range(1,10):
                u = edge-.02*j
                if j%3==0:
                    s.box("eave-course",TILE,side*u-.034,side*u+.034,-v,d+v,
                          low_edge+.015*j-.062,low_edge+.015*j+.026)
    if hip:
        w = hip_drop/slope
        plane(s,"half-hip",[(0,start,lip),(-w,-v,lip-hip_drop),(w,-v,lip-hip_drop)],grain=axis(0))
        if s.lod<2:
            for side in (-1,1):
                s.rod("hip-rafter",OAK,(0,start,lip-.26),(side*w,-v,lip-hip_drop-.17),.115,6)
                s.rod("hip-cover",TILE,(0,start,lip),(side*w,-v,lip-hip_drop),.105,7)
            s.box("hip-foot",OAK,-w+.14,w-.14,-v,-v+.18,lip-hip_drop-.30,lip-hip_drop-.08)
    if s.lod<2:
        n = round((d+v-start)/(.48 if hall else 1.35)) if s.lod==0 else 1
        for i in range(n):
            a,b = start+(d+v-start)*i/n,start+(d+v-start)*(i+1)/n
            def ridge(y):
                return lip-(.048*4*(y-start)*(d+v-y)/(d+v-start)**2 if hip else 0)
            s.rod("ridge-cover",TILE,(0,a,ridge(a)), (0,b-.001,ridge(b)),.142,7)
            if not s.lod:
                s.rod("ridge-lap",TILE,(0,a,ridge(a)),(0,a+.042,ridge(a+.042)),.159,5)


def gable(f,r,z,peak,kind,back=False,hip_drop=2.6):
    """Сужаем поля к коньку. Подъёмное отверстие остаётся в нижнем ярусе."""
    slope = (peak-z)/r
    hip = kind=="cloth" and not back
    cap = peak-hip_drop*1.80/2.015+.025 if hip else peak
    er = lambda h:max(0,r-(h-z)/slope)
    from infill import rect,fill,half
    # Скаты, ригели и стойки получают один контур с одной линией запила.
    margin=.19
    apex=min(cap,peak-margin*slope)
    def clip(poly):
        for side in (-1,1):
            poly=half(poly,lambda x,y:r-(y-z)/slope-margin-side*x)
        return poly
    for side in (-1,1):
        outline=[(side*r,z),(side*er(cap),cap)]
        if cap>apex:
            outline.append((0,apex))
        else:
            outline.append((side*(er(cap)-margin),cap))
        outline.append((side*(r-margin),z))
        f.poly("gable-rafter",OAK,outline,-.20,0)
        if kind=="hall":
            # Лоб кобылки: верх по излому кровли, низ по наружной щеке стропила.
            f.poly("bell-end",OAK,[(side*6.68,8.984),(side*7.5,8.),
                                   (side*8.08,8.),(side*8.08,8.02)],-.2,0)
    levels=[z]+[z+t for t in (2.55,4.78,6.65) if z+t<apex-.36]+[apex]
    w,bottom,ht=.79,z+.19,z+2.21
    vents=attic(kind,back)
    for i,(h,last) in enumerate(zip(levels,levels[1:])):
        f.poly("gable-rail",OAK,clip(rect(-r,r,h,h+.15)),-.2,0)
        base=h+.15
        hatch=hip and not i
        if hatch:
            if f.lod<2:
                fill(f,rect(-w,w,base,bottom))
                fill(f,rect(-w,w,ht,last))
                f.window(-w,w,bottom,ht,e=-.023,hatch=True)
            else:
                f.box("room-light",OAK,-w,w,bottom,ht,-.10,.004)
                # Сплошная дальняя щека за накладным силуэтом люка.
                fill(f,rect(-w,w,base,last),"gable-fill")
            posts=[(-w-.14,-w),(w,w+.14)]
        else:
            posts=[(-.08,.08)] if er(last)>.35 else []
        if f.lod<2 or not i or kind=="hall":
            for j in range(1,5):
                x=j*1.56
                if x+.08<er(last)-margin:
                    posts.extend([(-x-.08,-x+.08),(x-.08,x+.08)])
        left=-r
        for a,b in sorted(posts)+[(r,r)]:
            if not (hatch and left==-w and a==w):
                poly=clip(rect(left,a,base,last))
                cut=None
                if not i and f.lod<2 and (a==r or left==-r):
                    cut=(left if a==r else a,base,.65 if a==r else -.65,.75,.137)
                holes=[v for v in vents if v[0]==i and left<v[1]<a]
                if cut and not back and kind=="spice" and getattr(f.s,"arc_segments",0):
                    from infill import bowed
                    bowed(f,poly,cut,f.s.arc_segments)
                elif not holes or f.lod==2:
                    fill(f,poly,"gable-fill",cut,True)
                for _,x,sill,width,height,panes in holes:
                    u,v=x-width/2,x+width/2
                    low,high=h+sill,h+sill+height
                    assert not cut and left<u<v<a and max(abs(u),abs(v))<er(high)-margin
                    if f.lod==2:
                        f.box("room-light",OAK,u,v,low,high,-.01,.006)
                        continue
                    assert len(holes)==1
                    # Четыре непересекающиеся щеки, включая подрезку у ската.
                    for field in (half(poly,lambda x,y:low-y),half(poly,lambda x,y:y-high),
                                  clip(rect(left,u,low,high)),clip(rect(v,a,low,high))):
                        fill(f,field,"gable-fill")
                    if f.lod<2:
                        f.window(u,v,low,high,e=-.023,panes=panes)
                    else:
                        f.box("room-light",DARK,u-.008,v+.008,low-.008,high+.008,-.1,-.003)
                        f.s.pieces[-1].outer=(f.i,f.sign)
            if a!=b:
                f.box("gable-stud",OAK,a,b,base,last,-.2,0)
            left=b
    if kind=="cloth" and not back and not f.lod:
        # Балка с противовесным плечом проходит за две поперечные рамы.
        f.box("hoist",OAK,-.096,.096,ht+.19,ht+.38,-3.22,1.14)
        f.s.rod("wheel",OAK,(-.13,-1,ht+.11),(.13,-1,ht+.11),.155,12)
        for x in (-.115,.115):
            f.box("clamp",IRON,x-.019,x+.019,ht+.02,ht+.40,.944,1.050)
        f.s.rod("line",BOARD,(0,-1.15,ht+.13),(0,-1.15,ht-.58),.018,6)
        f.ring(0,ht-.66,1.15,.085)
