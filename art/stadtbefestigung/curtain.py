"""Лента по ломаной. Смещения в плане считаются до укладки настила и кровли."""
import math
import random

from stonework import rubble
from mesh import Batch, CUT, OAK, NEW, BOARD, STONE, TILE, V, Z

DECK = 4.72
HALF = .80
RIDGE = 8.0


def corners(points, start=None, end=None):
    """Вектор среза на 1 м выноса. На торце start/end задаёт направление стены здания."""
    line = [V(p).to_2d() for p in points]
    directions = [(b - a).normalized() for a, b in zip(line, line[1:])]
    normals = [V((-d.y, d.x)) for d in directions]
    cuts = []
    for i, p in enumerate(line):
        n = normals[min(i, len(normals) - 1)]
        if i == 0:
            s = V(start) if start is not None else n
        elif i == len(line) - 1:
            s = V(end) if end is not None else n
        else:
            s = n + normals[i - 1]
        if abs(s.normalized().dot(n)) < .42:
            raise ValueError('Острый излом или косое примыкание требует отдельного узла')
        cuts.append(s / s.dot(n))
    return line, cuts


def curtain(name, points, ground, start=None, end=None, seed=1513, lod=0, group='Curtain', history=None, passages=(), bond=False):
    """Точки с запада на восток, город справа по ходу. ground(x,y) даёт локальный уровень земли."""
    line, cuts = corners(points, start, end)
    rnd = random.Random(seed)
    schotten = group=="SchottenNord" and not passages
    sanzen = group in ('SanzenSued','SanzenNord')
    rear = group=='CurtainTower'
    inner = -.8 if rear else -1.32
    eave = -.8 if rear else -1.57
    stone = Batch(name + '_Wall', group)
    oak = Batch(name + '_Walk', group)
    roof = Batch(name + '_Roof', group)
    length = 0
    for j, (a, b) in enumerate(zip(line, line[1:])):
        span = (b - a).length
        # Ширина щёк задаёт отдельные срезы на обоих концах башенного хода.
        through = j in passages or (sanzen and abs((a.x+b.x)*.5)<2.5)
        if schotten:
            through = j==1 and lod!=2
        if sanzen or schotten or passages:
            inner = -.8 if through else -1.32
            eave = -1.43 if a.x>0 else -1.59
        for offset in (-1.6, 1.16):
            if (b - a + (cuts[j+1] - cuts[j]) * offset).dot(b - a) <= 0:
                raise ValueError('Сопряжения перекрылись. Убрать слишком короткое звено у угла')
        # Шаг по оси ограничен и на пологом участке, и возле перелома склона.
        count = max(1, round(span / 2.45))
        if schotten and lod==2: count=1
        stations = [a.lerp(b, i / count) for i in range(count + 1)]
        grade = [ground(p.x, p.y) for p in stations]

        def point(u, offset, z):
            t = u / span
            p = a.lerp(b, t) + cuts[j].lerp(cuts[j+1], t) * offset
            if history and z>5.75:
                # Настил остаётся на отметке хода. Проседает только верх и сидящая на нём крыша.
                z-=history[4]*max(0.,1-abs(length+u-history[3])/5.)*min(1.,(z-5.75)/.81)
            k = min(count - 1, max(0, math.floor(t * count)))
            return V((p.x, p.y, z + grade[k] + (grade[k+1] - grade[k]) * (t * count - k)))

        def strip(batch, l, r, section, key, age=None):
            batch.solid(*[[point(u, y, z) for y, z in section] for u in (l, r)], key, b.to_3d() - a.to_3d(), age)

        def course(l, r, y, z, key=STONE, age=None):
            strip(stone, l, r, [(y[0], z[0]), (y[1], z[0]), (y[1], z[1]), (y[0], z[1])], key, age)

        # Северный навес кончается за два шага стоек до полого поворота.
        covered=(0,count)
        if (j in passages and name!="WestKnie") or (group=='CurtainWest' and j==1) or group=='WestSued' or (sanzen and (through or a.x>14)):
            covered=(0,0)
        elif schotten and j<len(line)-2:
            covered=(0,0)
        elif group=='SanzenSued' and j==0:
            covered=(2,count)
        elif group=='SanzenNord' and j==1:
            covered=(0,count-2)
        for i in range(count):
            open_top = not covered[0]<=i<covered[1]
            door = name=='ErkerGang' and j==2
            watch = through and name in ('Wacht','ZehnBogen','ErkerGang','WestKnie','Ufer','PostZwolf')
            opening = (group in ('CurtainEast','OberOst','BurgSued') and j==0 and i==count-2) or (group=='WestSued' and j==0 and i==count-3)
            l, r = i * span / count, (i + 1) * span / count
            mid = (l + r) / 2
            patched=blocked=False
            if history:
                age,repairs,stop,renew,_=history
                stone.age=age
                roof.age=age
                roof.tone=None
                blocked=length+l<=stop<length+r
                patched=any(length+l<=k<length+r for k in repairs)
                if not bond and length+l<=renew<length+r:
                    roof.age=.13
                    roof.tone=1.21
                if bond and not lod:
                    if patched:
                        from stonework import ashlar
                        for z,h in ((.8,.21),(1.01,.14),(1.15,.28)):
                            u=l+rnd.uniform(.07,.37)
                            end=r-rnd.uniform(.05,.46)
                            while end-u>.13:
                                v=min(u+rnd.uniform(.33,.72),end)
                                ashlar(stone,u+.004,v-.004,z,z+h-.007,-.009,.055,rnd,
                                       lambda q:point(q[0],HALF-q[1],q[2]),rnd.uniform(.98,1.055),.43,False,STONE)
                                u=v
                    # Переход захваток прячется в разбежке постелей. Тычки разной длины.
                    if i==0 and span>1.5:
                        z=.13
                        while z<5.55:
                            h=rnd.uniform(.17,.335)
                            course(0,rnd.uniform(.16,1.41),(.767,.805),(z,z+h-.006),STONE,.59)
                            z+=h
                    if not open_top and length+l<=renew<length+r:
                        for k in range(5):
                            for jx in range(-2,3):
                                if abs(jx)+k*.57>rnd.uniform(1.83,3.8):continue
                                u=mid+.19*jx+.092*(k%2)
                                if u<l or u+.19>r:continue
                                def tile(t,delta):
                                    return (1.13-1.35*t,6.8+1.20*t+delta)
                                t=.055+k*.112
                                roof.tone=rnd.uniform(1.06,1.18)
                                strip(roof,u,u+.186,[tile(t,-.024),tile(t+.115,-.024),
                                      tile(t+.115,.006),tile(t,.019)],TILE,.26)
                        roof.tone=None
                elif not lod and patched:
                    for low,h,dx in [(.92,.26,.23),(1.18,.14,.08),(1.32,.22,.33)]:
                        rubble(stone,l+dx,r-dx,low,[h],seed+23*i+int(100*h),
                               lambda q:point(q[0],HALF-q[1],q[2]),back=.14,fresh=True)
            if rear and lod==2:
                if not i:
                    course(0,span,(-HALF,HALF),(-1.65,4.72))
                    course(0,span,(.36,HALF),(4.72,6.94))
                    strip(oak,1.6,span,[(inner,7.55),(.39,7.55),(.39,7.65),(inner,7.65)],OAK)
                continue
            if rear:
                # Участок внутри башни. Одна бойница против высокой ветви.
                course(l,r,(-HALF,HALF),(-1.65,4.52))
                if lod:
                    strip(oak,l,r,[(inner,4.51),(.36,4.51),(.36,4.72),(inner,4.72)],OAK)
                else:
                    for k in range(6):
                        y=inner+(.36-inner)*k/6
                        v=y+(.36-inner)/6-.004
                        strip(oak,l,r,[(y,4.65),(v,4.65),(v,4.72),(y,4.72)],BOARD)
                    strip(oak,l,r,[(inner,4.49),(.36,4.49),(.36,4.65),(inner,4.65)],OAK)
                if i==count-1:
                    u=span-2.5+.64
                    course(l,r,(.36,HALF),(4.5,6.03))
                    course(l,r,(.36,HALF),(6.69,6.94))
                    for side,edge in ((-1,l),(1,r)):
                        outline=[(edge,.36),(u+side*.24,.36),(u+side*.09,HALF),(edge,HALF)]
                        stone.solid(*[[point(x,y,z) for x,y in outline] for z in (6.03,6.69)],STONE)
                else:
                    course(l,r,(.36,HALF),(4.50,6.94))
                if not i:
                    # Открытый западный отрезок перед плечом. С края настила место под поручень.
                    strip(oak,0,1.6,[(-.86,5.63),(-.78,5.63),(-.78,5.73),(-.86,5.73)],OAK)
                    for x in (.06,1.53):
                        oak.beam(point(x,-.84,4.52),point(x,-.84,5.69),.10,.10)
                strip(oak,max(l,1.6),r,[(inner,7.55),(.39,7.55),(.39,7.65),(inner,7.65)],OAK)
                continue
            if door:
                strip(oak,l,r,[(inner,4.49),(.36,4.49),(.36,4.72),(inner,4.72)],OAK if lod else BOARD)
                continue
            soffit=len(roof.tags)
            if through and name=='Ufer':
                # Подрезка внутреннего ската у круглого ствола № 5.
                # На оси марша край кровли остаётся за спиной дозорного.
                for k in range(6):
                    def rim(u):
                        y=max(eave,math.sqrt(max(0,1.96**2-(u-span*.5)**2))-2.56)
                        z=7.88+1.20*(y+.22)/(-eave-.22)
                        return [point(u,d,h) for d,h in ((y,z),(-.22,7.88),(-.22,8.),(y,z+.12))]
                    roof.solid(rim(l+(r-l)*k/6),rim(l+(r-l)*(k+1)/6),TILE)
            under_oriel=name=='ErkerGang' and j in (1,3)
            if lod:
                if not under_oriel:course(l, r, (-HALF, HALF), (-1.65, 4.64))
                if lod == 2:
                    # Прямые длиннее 2,5 м объединяются по узлам исходного плана.
                    if i == 0:
                        y0,y1=[span*k/count for k in covered]
                        if y0<y1:
                            strip(roof, y0, y1, [(eave,6.69), (1.13,6.69), (-.22,8)], TILE)
                        for u,v,h in [(0,y0,6.32),(y0,y1,6.69),(y1,span,6.32)]:
                            if v>u:
                                course(u,v,(.36,HALF),(4.64,h))
                        if not rear and not through:
                            course(0, span, (-1.22,-1.06), (4.64,5.67))
                    continue
                course(l, r, (.36, HALF), (4.64,5.76))
                if open_top and not watch:
                    course(l,r,(.36,HALF),(5.76,6.32))
                else:
                    course(l, r, (.36, HALF), (6.43,6.94))
                    if r-l > 1 and not blocked and name=='PostZwolf' and through:
                        for u,s in ((l,-1),(r,1)):
                            xy=[(u,.36),(mid+s*.235,.36),(mid+s*.082,HALF),(u,HALF)]
                            stone.solid(*[[point(x,y,z) for x,y in xy] for z in (5.76,6.43)],STONE)
                        course(mid-.28,mid+.28,(.55,.836),(6.43,6.56),CUT)
                        course(mid-.24,mid+.24,(.38,.836),(5.68,5.76),CUT)
                    elif r-l > 1 and not blocked:
                        course(l, mid-.09, (.36, HALF), (5.76,6.43))
                        course(mid+.09, r, (.36, HALF), (5.76,6.43))
                    else:
                        course(l, r, (.36, HALF), (5.76,6.43))
                strip(oak, l, r, [(inner,4.52),(.36,4.52),(.36,4.72),(inner,4.72)], OAK)
                for z in (() if rear or ((schotten or passages) and through) else (5.70,) if open_top else (5.70,6.86)):
                    for u,v in ([(l,mid-.58),(mid+.58,r)] if opening and z<6 else [(l,r)]):
                        strip(oak, u, v, [(-1.21,z-.08),(-1.05,z-.08),(-1.05,z+.08),(-1.21,z+.08)], OAK)
                if opening:
                    strip(oak,mid-.58,mid+.58,[(-2.5,4.55),(-1.31,4.55),(-1.31,4.71),(-2.5,4.71)],OAK)
                    oak.solid(*[[point(x,y,z) for y,z in ((-2.46,h-.15),(-1.34,h-.15),(-1.34,h),(-2.46,h))]
                               for x,h in ((mid-6.49,0),(mid-.58,DECK-.01))],OAK)
                if not rear and not through:
                    oak.beam(point(l+.08, -1.13, DECK), point(l+.08, -1.13, 5.76 if open_top else 6.84), .15, .16)
                    oak.beam(point(l+.08, -1.23, 4.51), point(l+.08, -.76, 3.64), .155, .14)
                for y in ((1.13,) if through and name in ('ZehnBogen','Ufer') else () if open_top else (eave, 1.13)):
                    strip(roof, l, r, [(y,6.68),(-.22,7.88),(-.22,8),(y,6.8)], TILE)
                continue
            # Уступы при двух подъёмах. Заплата у ног раскрывается на 220 мм.
            fixed = not rear and count>=4 and i==count-2
            if history:fixed=patched
            if sanzen:
                fixed = i in ((2,5) if j==0 else (1,count-2)) and count>3
            campaign=(i>=count//2) != bool(j%2)
            if not under_oriel:course(l,r,(-HALF,HALF),(-1.65,.015))
            stone.age=history[0] if history else (.73 if campaign else .58)
            if under_oriel:pass
            elif rear or r-l<1.10:
                course(l,r,(-HALF,HALF),(.015,4.49))
            else:
                def mapper(p):
                    return point(p[0],p[1]-HALF,p[2])
                levels=[.302,.112,.156,.286,.123] if campaign else [.175,.26,.105,.305,.134]
                if fixed:
                    levels=[.126,.238,.174,.259,.182]
                if sanzen or history:
                    stone.wet=.24+.17*math.sin(1.7*mid+j)**2
                    course(l,r,(-HALF,HALF),(.015,.994),STONE,.81)
                else:
                    course(l,r,(-.58 if fixed else -.75,HALF),(.015,.994))
                    # Раствор в глубине постели. Выступ — всего несколько сантиметров.
                    course(l,r,(-.792,-.58 if fixed else -.75),(.015,.994),STONE,.47 if fixed else .71)
                    if schotten: stone.wet=.18+.19*math.sin(1.7*mid+j)**2
                    rubble(stone,l,r,.015,levels[:3],seed+i*23+j,mapper,back=.22 if fixed else .05,
                           rich=False,fresh=fixed)
                stone.wet=0.
                # Настоящий глухой карман на месте пальца лесов.
                u=mid+rnd.uniform(-.24,.24)
                z=1.65 if campaign else 1.48
                if i%2: z+=1.38
                course(l,r,(-HALF,HALF),(.994,z))
                course(l,u-.081,(-HALF,HALF),(z,z+.15))
                course(u+.081,r,(-HALF,HALF),(z,z+.15))
                course(u-.081,u+.081,(-.49,HALF),(z,z+.15))
                course(l,r,(-HALF,HALF),(z+.15,4.49))
                if sanzen:
                    # Старые пальцы вынуты, у заплаты часть карманов забита камнем.
                    if (i+j)%3:
                        course(u-.076,u+.073,(-.793,-.53),(z+.008,z+.142),'Limestone',.37)
                course(u-.132,u+.145,(-.838,-.68),(z+.15,z+.237),CUT)
                if i==count//2 and not j and not schotten and not history:
                    v=1.132 if z>2 else 1.94
                    rubble(stone,l,r,v,[.226,.115,.294],seed+33+i,mapper,rich=False,back=.157)
            stone.age=history[0] if history else .6
            if name=='KalkGang' and j==0 and 1<=i<=2:
                # Обмазка обходит бойницы. Под отливами край выбит водой.
                chips=random.Random(761+i)
                stone.tone=.83
                for k in range(12):
                    u,v=l+(r-l)*k/12,l+(r-l)*(k+1)/12
                    low=4.27+.41*math.cos(u*1.73)+.21*math.sin(11*u)+chips.uniform(-.16,.22)
                    high=5.56+chips.uniform(-.21,.09) if abs((u+v)*.5-mid)<.36 else 6.32+chips.uniform(-.24,.27)
                    wear=max(0.,abs((u+v)*.5-span*.5)-1.51)
                    low+=wear*.95
                    high-=wear*.81
                    if high-low<.2: continue
                    def tongue(a,b,z,t):
                        stone.solid(*[[point(x,y,q) for y,q in [(.787,z),(.811,z+dz),(.811,t-dz),(.787,t)]]
                                      for x,dz in ((a,.012),(b,min((t-z)*.32,chips.uniform(.05,.21))))],'Lime',age=.84)
                    tongue(u,v,low,high)
                    if lod==0 and chips.random()<.54:tongue(u+.02,v-.04,low-.27,low-.13)
                stone.tone=None
            course(l, r, (.36, HALF), (4.49, 5.76))
            if open_top and not watch:
                course(l,r,(.36,HALF),(5.76,6.32))
            else:
                course(l, r, (.36, HALF), (6.43, 6.94))
                # Короткий участок без бойницы, на обычном две щеки расширяются внутрь.
                if blocked:
                    course(l,r,(.36,HALF),(5.76,6.43))
                    for k in range(3):
                        h=5.76+.22*k
                        w=.14 if k%2 else .108
                        course(mid-w,mid+w,(.68,.814),(h,h+.211),'Limestone',.43)
                    course(mid-.25,mid+.245,(.62,.825),(6.43,6.55),CUT)
                elif r - l < 1:
                    course(l, r, (.36, HALF), (5.76, 6.43))
                else:
                    for u, s in ((l, -1), (r, 1)):
                        xy = [(u, .36), (mid + s * .235, .36), (mid + s * .082, HALF), (u, HALF)]
                        stone.solid(*[[point(x, y, z) for x, y in xy] for z in (5.76, 6.43)], STONE)
                    course(mid - .28, mid + .28, (.55, .836), (6.43, 6.56), CUT)
                    course(mid - .24, mid + .24, (.38, .836), (5.68, 5.76), CUT)
            # Настил лежит на поперечных выпусках, снаружи опирается на парапет.
            boards=6 if group in ('CurtainEast','OberOst','BurgSued') else 8
            for k in range(boards):
                y=inner+(.36-inner)*k/boards
                edge=inner+(.36-inner)*(k+1)/boards-.004
                def top(q):
                    return DECK+.011*(q+.46)
                strip(oak,l,r,[(y,top(y)-.07),(edge,top(edge)-.07),(edge,top(edge)),(y,top(y))],BOARD)
            if not rear and not through:
                # Поручни между стойками. В створе выхода лестницы разрыв 1,16 м.
                for z,w,h in ((5.23,.065,.10),(5.70,.12,.12)):
                    for left,right in ([(l+.15,mid-.58),(mid+.58,r)] if opening else [(l+.15,r-.008)]):
                        if right>left:
                            strip(oak,left,right,[(-1.13-w/2,z-h/2),(-1.13+w/2,z-h/2),
                                  (-1.13+w/2,z+h/2),(-1.13-w/2,z+h/2)],OAK)
            if through and name in ('ZehnBogen','Ufer'):
                # Закрыть наружный скат вплоть до цилиндра, не пересекая лестницу.
                strip(roof,l,r,[(1.13,6.68),(-.22,7.88),(-.22,8),(1.13,6.80)],TILE)
                strip(oak,l,r,[(.5,6.92),(.66,6.92),(.66,7.09),(.5,7.09)],OAK)
            if through and name=='Ufer':
                for t in range(soffit,len(roof.tags)):
                    face=[roof.pts[v] for v in roof.faces[t]]
                    normal=(face[1]-face[0]).cross(face[2]-face[0]).normalized()
                    if normal.z<-.15:
                        roof.tags[t]=(OAK,(b-a).to_3d().normalized(),.54)
                        roof.pieces[t]=(.96,.24,0.,0.)
            if not open_top:
                for y,z,w,h in [(-.67 if rear else -1.13,6.86,.16,.18),(.58,7.01,.16,.14),(-.22,7.72,.12,.16)]:
                    strip(oak,l,r,[(y-w/2,z-h/2),(y+w/2,z-h/2),(y+w/2,z+h/2),(y-w/2,z+h/2)],OAK)
                for y in (eave,1.13):
                    k=len(roof.tags)
                    strip(roof,l,r,[(y,6.68),(-.22,7.88),(-.22,8),(y,6.80)],TILE)
                    # Изнутри видна подшивка, вид сетки определяется нормалью после поворота секции.
                    for t in range(k,len(roof.tags)):
                        pts=[roof.pts[v] for v in roof.faces[t]]
                        n=(pts[1]-pts[0]).cross(pts[2]-pts[0]).normalized()
                        if n.z<-.15:
                            roof.tags[t]=(BOARD,(b-a).to_3d().normalized(),.54)
                    strip(oak,l,r,[(y,6.61),(y+.056,6.61),(y+.056,6.71),(y,6.71)],OAK)
                    for u in (.22,.74):
                        p=y-(y+.22)*u
                        z=6.68+1.20*u
                        strip(oak,l,r,[(p-.033,z-.069),(p+.033,z-.069),(p+.033,z+.018),(p-.033,z+.018)],OAK)
                strip(roof, l, r, [(-.331, 7.92), (-.27, 8.005), (-.17, 8.005), (-.109, 7.92), (-.22, 7.85)], TILE)
                for u in (mid, l):
                    for y in (eave+.04, 1.09):
                        oak.beam(point(u, y, 6.66), point(u, -.22, 7.81), .115, .12)
            if opening:
                stairs(oak,point,mid)
            if rear or through:
                # Напротив входа балка лежит на стене. Шаг через порог свободен.
                strip(oak,l,r,[(-.799,4.49),(.36,4.49),(.36,4.65),(-.799,4.65)],OAK)
                continue
            # Светлый подкос на оси опоры у переложенного участка.
            for u in ([l + .085] if i or j else [l + min(.10, (r-l)*.4)]) + ([r - .095] if i == count-1 and j == len(line)-2 and span > .5 else []):
                if u >= r:
                    continue
                oak.beam(point(u,-1.37,4.56),point(u,.42,4.580),.18,.16)
                oak.beam(point(u,-1.13,DECK-.0074),point(u,-1.13,5.76 if open_top else 6.78),.146,.16)
                oak.beam(point(u, -1.23, 4.46), point(u, -.76, 3.64), .155, .14, NEW if fixed else OAK)
                if open_top and not watch:
                    continue
                # На коротком заднем скате торец затяжки входит в гнездо стойки.
                tie=6.92 if bond else (6.96 if name=="SanzenNord" else 7.03)
                oak.beam(point(u,-1.19,tie),point(u,.66,tie),.125,.145)
                oak.beam(point(u, -.22, 7.08), point(u, -.22, 7.70), .115, .115)
                for s in (-1, 1):
                    reach = min(.67, (u if s < 0 else span - u) - .035)
                    if reach > .22:
                        oak.beam(point(u, -1.13, 6.15), point(u+s*reach, -1.13, 6.79), .105, .105)
                course(max(l, u - .13), min(r, u + .13), (-.954, -.76), (3.5, 3.74), STONE)
        length += span
    if bond:
        from weathering import splash
        bank=name in ('Ried','Ufer','Fischer','Weiden','Rain','Winkel','NordSteg')
        splash(stone,lod,ground,bank or name=='FlussEck')
        if bank and lod==0:
            silt(line,passages,ground,seed,group)
    base = stone.finish()
    base['length_m'] = length
    base['seed'] = seed
    if oak.pts:
        oak.finish()
    if roof.pts:
        roof.finish()
    return base


def stairs(oak,point,u):
    """Поворот на площадке. Левый марш вдоль стены, 24 подъёма, доски по тетивам."""
    start=u-6.49
    right=u-.58
    y0,y1=-2.46,-1.34
    n=24
    for i in range(n):
        a,b=[start+(right-start)*k/n for k in (i,i+1)]
        h=(DECK-.010)*(i+1)/n
        oak.solid(*[[point(x,y,z) for y,z in ((y0,h-.065),(y1,h-.065),(y1,h),(y0,h))]
                    for x in (a-.028,b)],BOARD,point(a,y1,h)-point(a,y0,h))
    for k in range(5):
        a=u-.58+k*.232
        oak.beam(point(a+.115,-2.5,DECK-.044),point(a+.115,-1.305,DECK-.044),.229,.068,BOARD)
    for y in (y0+.085,y1-.085):
        oak.beam(point(start,y,-.026),point(right,y,DECK-.13),.128,.208)
        oak.beam(point(u-.66,y,DECK-.175),point(u+.63,y,DECK-.175),.133,.194)
        for q in (u-.51,u+.51):
            oak.beam(point(q,y,-.22),point(q,y,DECK-.27),.15,.158)
            oak.beam(point(q,y,DECK-1.08),point(q-(.45 if q>u else -.45),y,DECK-.23),.112,.113)
        for i in range(5):
            x=start+(right-start)*i/4
            z=(DECK-.01)*i/4
            oak.beam(point(x,y,z-.13),point(x,y,z+1.04),.08,.085)
        oak.beam(point(start,y,1.02),point(right,y,DECK+1.02),.085,.102)
    oak.beam(point(u+.5,y0,DECK),point(u+.5,y0,DECK+1.02),.095,.095)
    oak.beam(point(u-.58,y0,DECK+1.02),point(u+.5,y0,DECK+1.02),.095,.095)
    oak.beam(point(u+.5,y0,DECK+1.02),point(u+.5,-1.13,DECK+1.02),.095,.095)


def silt(line,passages,ground,seed,group):
    """Местные наносы под влажной кладкой. Осока по договору art/gruen/graben.py."""
    rng=random.Random(seed+713)
    drift=Batch(group+'_Bank',group)
    def bed(xy,h):
        return V((*xy,ground(*xy)+h))
    for j,(a,b) in enumerate(zip(line,line[1:])):
        if j in passages:continue
        u=(b-a).normalized()
        v=V((-u.y,u.x))
        t=rng.uniform(1.7,3.8)
        while t<(b-a).length-1.6:
            c=a+u*t+v*rng.uniform(1.09,1.42)
            t+=rng.uniform(2.5,7.4)
            r=rng.uniform(.8,1.5)
            rim=[]
            for k in range(10):
                phi=k*math.tau/10
                q=c+u*(r*math.cos(phi))+v*rng.uniform(.28,.62)*math.sin(phi)
                rim.append(bed(q,-.009))
            drift.tone=.715
            drift.add([bed(c,.036),*rim],[(0,1+k,1+(k+1)%10) for k in range(10)],'Earth',age=.46)
            for i in range(len(drift.faces)-10,len(drift.faces)):
                drift.paints[i]=lambda p,c=c: (.24,.65) if (p.xy-c).length<.05 else (0.,0.)
            for k in range(rng.randint(6,15)):
                foot=bed(c+u*rng.uniform(-r,r)+v*rng.uniform(-.17,.37),-.067)
                angle=rng.random()*math.pi
                h=rng.uniform(.25,.68)
                for phi in (angle,angle+1.49):
                    side=(u*math.cos(phi)+v*math.sin(phi)).to_3d()*(h*.41)
                    tip=foot+Z*h+v.to_3d()*.048
                    drift.add([foot-side,foot+side,tip+side,tip-side],[(0,1,2,3)],'Foliage')
    if drift.pts:drift.finish()
