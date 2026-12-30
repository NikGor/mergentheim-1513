"""Полые каменные объёмы. Стороны обходятся против часовой стрелки, +Y смотрит в здание."""
import math
import random

from mesh import Batch, X, Y, Z, V, CUT, OAK, BOARD, IRON, BLACK, STONE, TILE, frame

from arches import BORE, BARREL, RADIUS, SPRING, ARCH, THICK, DECK_GATE, gateway, passage, head, ring
from stonework import ashlar, rubble
from framing import interior, roof
import outlet


def panel(b, l, r, lo, hi, holes, depth=THICK, key=STONE):
    """Вырезать прямоугольные проёмы из оболочки разбиением на простенки."""
    marks = {lo, hi}
    for _, _, sill, head, _ in holes:
        marks.update((sill, head))
    if lo < .78 < hi:
        marks.add(.78)
    if b.name.startswith(('Hadertor','Muehlwehrtor')) and b.col and hi>6.:
        # Захватки разной высоты. Смена рисунка по горизонтальной постели.
        marks.update(z for z in (1.24,2.81,4.14,5.63,7.77,9.23,11.06,12.41,14.18,15.65)
                     if lo+.05<z<hi-.05 and all(abs(q-z)>.045 for q in marks))
    stops = sorted(marks)
    for z, h in zip(stops, stops[1:]):
        left = l
        for x, w, sill, head, _ in sorted(holes):
            if z >= sill and h <= head:
                if x - w/2 < left or x + w/2 > r:
                    raise ValueError(f'Проём выходит из простенка {b.name}: {x}, {w}, {l}, {r}')
                if x-w/2 > left:
                    b.box((left, x-w/2), (0, depth), (z, h), key)
                left = x + w/2
        if r > left:
            b.box((left, r), (0, depth), (z, h), key)


def opening(b, hole, lod):
    x, w, sill, head, kind = hole
    l, r = x-w/2, x+w/2
    if kind in ('guard','repair'):
        if kind=='repair':
            b.tone=.78
            b.soot=.21
        b.box((l-.11,r+.09),(-.013,.19),(head,head+.139),STONE)
        b.box((l-.06,r+.08),(-.017,.16),(sill-.11,sill),STONE)
        if kind=='guard':
            # Щёки расширяются к наблюдателю, свет в узком устье сохраняет размер листа.
            b.tone=.71
            for sign in (-1,1):
                q=sign*w/2+x
                profile=[(q,0),(q+.24*sign,0),(q+.24*sign,THICK),(q+.18*sign,THICK),(q,.12)]
                b.solid(*[[(u,v,z) for u,v in profile] for z in (sill,head)],STONE)
            b.tone=None
        if kind=='repair':
            # Завести глухую забутовку под оба откоса и обе постели.
            b.box((l-.06,r+.06),(.093,THICK-.02),(sill-.04,head+.04),STONE)
            b.tone=.69
            b.soot=.30
            for q in (l-.103,r):
                for i in range(3):
                    b.box((q-.006,q+.109),(-.016+.002*i,.17),(sill+.286*i,sill+.286*i+.282),STONE)
            b.tone=None
            b.soot=0
            if not lod:
                b.soot=.43
                rubble(b,l,r,sill,[.19,.107,.243,.138,.182],81,face=.064,back=.19,fresh=True)
                b.soot=0
        return
    if kind == 'entry':
        return
    if kind == 'blocked':
        # Пониженный проём раньше был дверью. Довести закладку до самой шелыги.
        radius=w/2
        spring=head-radius
        b.box((l,r),(.063,.76),(sill,head),STONE,age=.32)
        save=b.mat
        b.mat=save@frame((x,0,0))
        ring(b,radius,spring,.149,10,(-.072,.063),detail=False)
        b.mat=save
        for side in (-1,1):
            a,c=sorted((x+side*radius,x+side*(radius+.149)))
            for i in range(5):
                b.box((a,c),(-.084,.185),(sill+i*(spring-sill)/5,sill+(i+1)*(spring-sill)/5-.006),CUT)
        if not lod:
            rubble(b,l,r,sill,[.233,.101,.21,.128,.296,.127,.18,.13],137,face=.058,back=.24,fresh=True)
            z=sill+1.405
            for i in range(4):
                h=(head-z)/(4-i)
                u=math.sqrt(max(.002,radius**2-(z+h*.74-spring)**2))
                rubble(b,x-u,x+u,z,[h],522+i,face=.058,back=.25,fresh=True)
                z+=h
        return
    door = kind == 'walk'
    if kind not in ('walk','slit','look','cell'):
        b.box((l,r),(.39,.412),(sill,head),BLACK)
    slit = kind == 'slit'
    edge = .105 if slit else .14
    b.box((l-edge-.052, r+edge+.052), (-.11, .13), (sill-.13, sill+.008), STONE)
    b.box((l-edge, r+edge), (-.07, .08), (head, head+.15), STONE)
    for q in (l-edge, r):
        b.box((q, q+edge), (-.056, .063), (sill, head), STONE)
        if not (lod or slit):
            b.box((q+.038, q+edge-.038), (-.082, -.056), (sill+.012, head-.008), STONE)
    if slit:
        return
    if door:
        return
    if kind == 'pair':
        b.box((x-.06, x+.06), (-.052, .20), (sill, head), CUT)
        b.box((l, r), (-.025, .154), (head-.39, head-.28), CUT)
    if lod:
        return
    if kind in ('cell', 'look'):
        for i in range(1, 5):
            u = l + i*w/5
            b.rod((u, .064, sill), (u, .064, head), .016, sides=6)
        for z in (sill+.26, head-.26):
            b.rod((l, .083, z), (r, .083, z), .018, sides=6)
    else:
        for i in range(1, 4):
            q = l+i*w/4
            b.box((q-.016, q+.016), (.217, .255), (sill, head), OAK)
    if kind in ('cell', 'pair'):
        for sign in (-1, 1):
            # Створки окна у каморки и верхней пары раскрыты на стену.
            p = x + sign*(w/2 + edge + .018)
            for i in range(3):
                a, c = sorted((p + sign*i*w/6, p + sign*(i+1)*w/6))
                b.box((a+.004, c-.004), (-.132, -.083), (sill+.024, head-.02), BOARD, Z, .50+.07*i)
            for z in (sill+.17, head-.18):
                a, c = sorted((p-.067*sign, p+sign*w*.43))
                b.box((a, c), (-.155, -.132), (z, z+.049), IRON)
                h = p-.065*sign
                b.rod((h, -.143, z-.045), (h, -.143, z+.095), .023)
                b.rod((h, .02, z-.032), (h, -.148, z-.032), .019)


def sides(matrix, width, depth):
    for i, (x, y) in enumerate(((0, -depth/2), (width/2, 0), (0, depth/2), (-width/2, 0))):
        yield i, matrix @ frame((x, y, 0), i * math.pi/2), (depth if i % 2 else width) / 2



def quoins(b,half,h,face,lod,seed,gate):
    """Перевязка на двух лицах. Длинный зуб заходит за ось угла, торец виден на второй грани."""
    n=round(h/(.383 if not lod else .78))
    for sign in (-1,1):
        # Обе грани читают один ряд постелей. Меняется только направление длинного зуба.
        corner=(face+(sign>0))%4
        rng=random.Random(seed-face+107*corner)
        beds=[rng.uniform(.68,1.31) for _ in range(n)]
        scale=h/sum(beds)
        low=0.
        for k,bed in enumerate(beds):
            high=low+scale*bed
            if (k+face)%2==0:
                end=half+rng.uniform(.005,.010)
                length=rng.uniform(.44,.81)
                if gate and face==0 and sign<0 and low<2.1:
                    length=min(length,.51)
                a,c=sorted((sign*end,sign*(half-length)))
                b.wet=.22 if high>h-.74 else 0
                ashlar(b,a,c,low+.003 if k else -.03,high-.005,-rng.uniform(.006,.011),
                       rng.uniform(.30,.49),rng,tone=rng.uniform(.91,.995),
                       age=rng.uniform(.46,.69),trim=not lod,key=STONE if lod else 'Limestone')
                b.wet=0.
            low=high


def bonded_edge(b,half,h,face):
    """На двух гранях один камень. Чередование длинной постели и тычка."""
    rng=random.Random(137+face)
    z=0.
    k=0
    while h-z>.04:
        dz=min(h-z,rng.uniform(.22,.47))
        if h-z-dz<.05:
            dz=h-z
        wide,short=rng.uniform(.36,.54),rng.uniform(.17,.24)
        w,t=(wide,short) if k%2 else (short,wide)
        b.tone=rng.uniform(.92,1.026)
        b.box((half-w,half+rng.uniform(.010,.025)),(-rng.uniform(.010,.025),t),
              (z+.003,z+dz-.004),STONE)
        k+=1
        z+=dz
    b.tone=None


def dress_low(b,half,face,gate,seed):
    """Наружные ряды у земли. Мелкий камень в зазорах, несколько систем постелей на одном фасаде."""
    if gate:
        if face in (0,2):
            for sign in (-1,1):
                a,c=sorted((sign*(RADIUS+ARCH),sign*(half-.014)))
                rubble(b,a,c,-.024,[.293,.132,.262,.145,.218,.14,.302],seed+sign)
                if face or sign>0:
                    rubble(b,a,c,1.468,[.121,.265,.134,.18,.285],seed+sign+41,rich=False)
        else:
            # Стена пересекает боковую грань у хода. Кладку дороги не вести в толщу куртины.
            a,c=(-half+.45,half-.33)
            rubble(b,a,c,-.04,[.30,.238,.16,.29,.12,.19],seed,rich=False)
    elif face!=2:
        margin=.49
        rubble(b,-half+margin,half-margin,-.04,[.258,.151,.093,.37,.11,.24,.25,.13],seed)
        if face==0:
            rubble(b,-half+margin,half-margin,2.92,[.163,.28,.12,.197,.31],seed+107,rich=False)
            rubble(b,.29,half-.51,1.58,[.282,.095,.22,.11,.293,.123,.19],seed+3,fresh=True)


def facade(name, collection, matrix, width, depth, height, rise, lod, walk, gate=False, seed=1513):
    body = Batch(name + '_Shell', collection)
    dress = Batch(name + '_Dress', collection)
    top = Batch(name + '_Crown', collection)
    if gate:
        import hader
        assert height==hader.EAVE and height+rise==hader.RIDGE
    cap=hader.BASE if gate else height-.47
    band=DECK_GATE-.23 if gate else 4.12
    for face,m,half in sides(matrix,width,depth):
        body.mat=dress.mat=m
        edge=half-(THICK if face%2 else 0)
        thick=.26 if gate and face%2 else THICK
        if lod==2:
            if gate and not face%2:
                for a,c in ((-edge,-RADIUS),(RADIUS,edge)):
                    bottom=outlet.TOP if face==2 and a>0 else -1.68
                    body.box((a,c),(0,THICK),(bottom,cap),STONE)
                head(body,RADIUS,SPRING,cap,(0,THICK),10)
            else:
                body.box((-edge,edge),(0,thick),(-1.68,cap),STONE)
            if gate:
                for x,w,z,h,kind in hader.windows(face):
                    if kind=='guard':
                        dress.tone,dress.wet,dress.soot=.69,1.,1.
                        dress.box((x-w/2,x+w/2),(-.032,0),(z,h),STONE)
                        dress.tone,dress.wet,dress.soot=None,0.,0.
            else:
                for x in (-half*.42,half*.42):
                    dress.box((x-.32,x+.32),(-.038,0),(height-3.1,height-1.82),BLACK)
            continue
        holes=hader.windows(face) if gate else []
        if face in walk:
            x,z=walk[face]
            holes.append((x,1.08,z,z+2.06,'walk'))
        if not gate:
            if face!=2:
                holes.append((-.56,.168,1.86,2.67,'slit'))
            if not face%2:
                holes.extend([(sg*half*.57,.208,band+1.10,band+2.05,'slit') for sg in (-1,1)])
            holes.extend([(x,.76 if not face else .43,height-3.16,height-1.94,
                           'pair' if face==0 else 'look') for x in (-.41*half,.41*half)])
        # Сохранённые гнёзда пальцев лесов. За глубоким устьем — закладка.
        if not lod:
            for x in ((-2.55,2.37) if gate and not face%2 else (-.56*edge,.50*edge)):
                for z in ((5.06,9.72) if gate and not face%2 else (3.18,7.53) if gate else (2.788,4.91)):
                    if any(abs(u-x)<w/2+.18 and lo-.16<z<hi+.20 for u,w,lo,hi,_ in holes):
                        continue
                    holes.append((x,.151,z,z+.146,'putlog'))
        if gate and not face%2:
            for a,c in ((-edge,-RADIUS-ARCH),(RADIUS+ARCH,edge)):
                low=outlet.TOP if face==2 and a>0 else -1.68
                panel(body,a,c,low,band,[q for q in holes if a<q[0]<c and q[2]<band])
            if not face:
                body.box((-RADIUS-ARCH,-RADIUS),(0,THICK),(-1.68,outlet.TOP),STONE)
                body.box((RADIUS,RADIUS+ARCH),(0,THICK),(-1.68,outlet.TOP),STONE)
            else:
                body.box((-RADIUS-ARCH,-RADIUS),(0,THICK),(-1.68,outlet.TOP),STONE)
            gateway(body,face==2,lod,bed=0.)
            upper=[(u,w+.48 if k=='guard' else w,z,h,k) for u,w,z,h,k in holes if z>=band]
            panel(body,-edge,edge,band,cap,upper)
        else:
            slots=[(u,w+.48 if k=='guard' else w,z,h,k) for u,w,z,h,k in holes] if gate else holes
            panel(body,-edge,edge,-1.68,cap,slots,thick)
        if not gate:
            body.box((-edge,edge),(-.108,thick+.132),(-1.71,-.906),STONE)
        for hole in holes:
            u,w,z,h,kind=hole
            if kind=='putlog':
                dress.box((u-w/2,u+w/2),(min(.27,thick-.084),thick),(z,h),STONE)
                dress.box((u-w*.66,u+w*.65),(-.041,.16),(h,h+.078),CUT)
            else:
                opening(dress,hole,lod)
        if gate:
            if not lod:
                bonded_edge(dress,half,cap,face)
                dress_low(dress,half,face,gate,seed+face)
            continue
        quoins(dress,half,cap,face,lod,seed+face,gate)
        # Каменный слезник. Полка разбита на звенья с заглублёнными концами.
        n=1 if lod else max(4,round(half*2/1.26))
        for i in range(n):
            l,r=[-half+i0*2*half/n for i0 in (i,i+1)]
            for z in ([cap] if face in walk else [band-.06,cap]):
                dress.wet=.11
                dress.solid(*[[(x,.18,z-.20),(x,-.035,z-.20),(x,-.151,z-.119),
                                (x,-.151,z-.036),(x,-.072,z),(x,.18,z)] for x in (l+.003,r-.003)],CUT)
                dress.wet=0
        if not lod:
            dress_low(dress,half,face,gate,seed+face)
            if face!=2 or gate:
                for x,z,w,h in [(-half*.73,band-.17,.48,1.43),(.72*half,height-.62,.76,1.91)]:
                    dress.stain([(x-w,-.003,z-h),(x+w,-.003,z-h),(x+w,-.003,z),(x-w,-.003,z)])
                if not face:
                    z=3.10 if gate else 3.85
                    u=-2.75 if gate else .87
                    dress.stain([(u-.28,-.003,z),(u+.28,-.003,z),(u+.28,-.003,z+.8),(u-.28,-.003,z+.8)],9)
    if gate:
        body.mat=frame((0,0,0))
        outlet.bridge(body,lod)
        if not lod:
            outlet.grille(body)
        hader.coat(body,lod)
        if lod!=2:
            hader.coat(dress,lod,trim=True)
        hader.station(top,lod)
        hader.roof(top,lod)
    else:
        roof(top,matrix,width,depth,height,rise,lod)
    interior(name,collection,matrix,width,depth,walk,lod,gate)
    body.finish()
    dress.finish()
    top.finish()


def tower(name, matrix, walk, width=5, depth=4, height=10.25, rise=3.75, lod=0, seed=1513):
    if min(width,depth)<3.7 or height<10 or rise<=0:
        raise ValueError('Недостаточно места для двух ярусов башни')
    facade(name,'Tower03',matrix,width,depth,height,rise,lod,walk,seed=seed)


def watch_stair(b, level, lod, collider=False):
    """От города к правой двери, затем поворот на настил. Обе тетивы на стойках."""
    x0,x1=-5.38,.53
    y0,y1=-3.16,-2.04
    if collider or lod:
        b.box((x1,1.69),(y0,-1.92),(level-.16,level),OAK)
        b.solid(*[[(x,y,h-d) for y,d in ((y0,.16),(y1,.16),(y1,0),(y0,0))]
                  for x,h in ((x0,0),(x1,level))],OAK)
        if collider:
            for y in (y0,y1):
                b.solid(*[[(x,y+a,h+z) for a,z in ((-.04,.02),(.04,.02),(.04,1.06),(-.04,1.06))]
                          for x,h in ((x0,0),(x1,level))],OAK)
            b.box((x1,1.69),(y0-.04,y0+.04),(level,level+1.05),OAK)
            b.box((1.64,1.73),(y0,-2.),(level,level+1.05),OAK)
            return
    if not lod:
        for i in range(24):
            h=level*(i+1)/24
            b.box((x0+(x1-x0)*i/24-.024,x0+(x1-x0)*(i+1)/24),(y0,y1),(h-.065,h),BOARD,Y)
        for i in range(5):
            b.box((x1+i*.232,x1+i*.232+.229),(y0,-1.94),(level-.068,level),BOARD,Y)
    for y in (y0+.06,y1-.06):
        b.beam((x0,y,-.04),(x1,y,level-.14),.14,.20)
        b.beam((x0,y,1.02),(x1,y,level+1.02),.085,.11)
        for k in range(5):
            x=x0+(x1-x0)*k/4
            z=level*k/4
            b.box((x-.04,x+.04),(y-.04,y+.04),(z-.11,z+1.05),OAK,Z)
        b.box((.45,1.73),(y-.07,y+.07),(level-.24,level-.067),OAK)
        for x in (.59,1.59):
            b.box((x-.075,x+.075),(y-.075,y+.075),(-.46,level-.22),OAK,Z)
            if not lod:
                b.beam((x,y,level-1.10),(1.09,y,level-.22),.12,.14)
    b.box((1.55,1.66),(y0,-2.03),(level+.97,level+1.06),OAK)
    b.box((x1,1.66),(y0,y0+.1),(level+.97,level+1.06),OAK)
    b.box((1.55,1.66),(y0,y0+.1),(level-.1,level+1.06),OAK,Z)


def watch_tower(matrix,walk,lod):
    """Лист 12. За стволом в 5 × 4 м проходит настил. Верхний пост перекрывает ход."""
    b=Batch('Tower03_Post','Tower03',matrix)
    level=walk[2][1]
    # Полевое лицо первого яруса образует парапет. К верхнему ведёт лаз в настиле.
    for face,m,half in sides(matrix,5.,4.):
        b.mat=m
        if face==2:
            panel(b,-half,half,-1.68,7.45,[(0.,1.08,level,level+2.06,'walk')])
            if lod<2:
                opening(b,(0.,1.08,level,level+2.06,'walk'),lod)
            b.mat=matrix@frame((0,3.6,0),math.pi)
            panel(b,-half,half,6.90,10.66,[(.28,.4,9.04,9.50,'guard')],.44)
            if lod<2:
                opening(b,(.28,.4,9.04,9.50,'slit'),lod)
        elif face==0:
            holes=[(1.11,.98,level,level+2.06,'walk'),(-.905,.49,8.11,8.79,'slit')]
            if not lod:
                holes.append((-.83,.38,1.70,2.56,'repair'))
            panel(b,-half,half,-1.68,10.66,holes)
            if lod<2:
                for hole in holes:
                    opening(b,hole,lod)
            if not lod:
                rubble(b,-2.1,2.06,-.04,[.25,.17,.27,.15,.28,.19,.16],552)
        else:
            b.box((-1.24,1.24),(0,THICK),(-1.68,10.66),STONE)
            b.box(sorted((1.24*(2-face),3.16*(2-face))),(0,THICK),(7.44,10.66),STONE)
        if not lod:
            if face==2:
                b.mat=m
            b.box((-half,half),(-.108,THICK+.132),(-1.71,-.906),STONE)
            if face==2:
                b.mat=matrix@frame((0,3.6,0),math.pi)
            if face==1:
                b.mat=m@frame((1.6,0,0))
            bonded_edge(b,half,10.63,face)
    b.mat=matrix
    for s,span,top in ((-1,1.6,8.17),(1,2.25,8.64)):
        # Наклонный переход по полевой щеке, без выступа на настил.
        a,c=2.5*s,(2.5+span)*s
        b.profile([(a,6.87),(c,6.87),(c,6.98),(a,top)],(3.14,3.60),STONE)
        if lod<2:
            b.profile([(a,top-.04),(c,6.94),(c,7.05),(a,top+.07)],(3.10,3.65),STONE)
            b.box(sorted((s*2.35,s*2.5)),(-2.,3.59),(10.51,10.71),OAK)
    if not lod:
        for x in (-1.88,-1.1,-.38,.34,1.1,1.88):
            b.box((x-.09,x+.09),(1.,3.42),(7.32,7.55),OAK,Y)
    if lod<2:
        from framing import deck
        deck(b,-1.94,1.94,-1.44,1.44,level,lod)
        deck(b,-1.94,1.94,-1.44,3.36,7.76,lod,True,bay=0)
    watch_stair(b,level,lod)
    # № 3. На крутом углу крыши верхнее ребро нарожников выходило на 28 мм.
    roof(b,matrix@frame((0,.8,0)),5.,5.6,10.8,3.2,lod,hip_drop=.066)
    b.finish()
