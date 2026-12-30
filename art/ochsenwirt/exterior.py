"""Наружные детали и подвижные полотна. В локальных координатах Z вверх."""
from math import hypot, sin, cos, pi, atan2
from dataclasses import replace
from frame import *


def rod(group,name,a,b,r,mat=IRON,n=8,**meta):
    v = [q-p for p,q in zip(a,b)]
    length = hypot(*v)
    d = [x/length for x in v]
    t = hypot(*d[:2])
    u = (-d[1]/t,d[0]/t,0) if t else (1,0,0)
    w = [d[i-2]*u[i-1]-d[i-1]*u[i-2] for i in range(3)]
    ring = [tuple(a[j]+r*(u[j]*cos(i*2*pi/n)+w[j]*sin(i*2*pi/n)) for j in range(3)) for i in range(n)]
    return extrusion(group,name,ring,v,mat,**meta)


def arch(group,name,c,r,t,mat=IRON,side=False,n=12,**meta):
    x,y,z = c
    for i in range(n):
        def at(j):
            a = 2*pi*j/n
            return (x if side else x+r*cos(a),y+r*cos(a) if side else y,z+r*sin(a))
        yield rod(group,name+str(i),at(i),at(i+1),t,mat,6,**meta)


def cover(lod):
    # Перелом у карниза: поверх пятки добавлено пологое короткое стропильце.
    y0,y1 = -.52,D+.25
    for s,edge in zip((-1,1),EAVE):
        w = abs(edge)
        k = 3.25
        h = RIDGE-k*PITCH
        z = h-(w-k)*.64
        shape = [(0,RIDGE),(s*k,h),(edge,z),(edge,z+.104),(s*k,h+.104),(0,RIDGE+.104)]
        yield panel('Cover',f'Skin{s}',shape,y0,y1,TILE,age=.52 if s<0 else .61)
        yield panel('Cover',f'Kick{s}',[(s*k,h),(s*OUTER,FOOT),(s*3.62,FOOT),(s*3.62,h-.37*.64)],
                    -.24,D,OAK)
        if lod==2:
            continue
        for b,y in enumerate((y0-.045,y1)):
            for j,(a,t,q,v) in enumerate([(0,RIDGE,s*k,h),(s*k,h,edge,z)]):
                yield panel('Cover',f'Verge{s}_{b}_{j}',[(a,t-.168),(q,v-.168),(q,v+.072),(a,t+.072)],
                            y,y+.045,BOARD,grain=(q-a,v-t),age=.58)
        trim = edge-s*.060
        yield panel('Cover',f'Drip{s}',[(edge-s*.016,z+.01024),(trim,z+.0384),
                    (trim,z-.070),(edge-s*.016,z-.070)],y0,y1,BOARD)
        if lod==0:
            # Видимые торцы лат. Над серединой ската их передаёт общая карта.
            for j in range(32):
                u = .09+.098*j
                for b,(a,e) in enumerate(((y0,-.22),(D-.02,y1))):
                    z0 = RIDGE-u*PITCH
                    # За лобовой доской наружу выходит лишь низ обрешётки.
                    ring = [(s*q,y,RIDGE-q*PITCH-.047) for q,y in ((u,a),(u,e),(u+.04,e),(u+.04,a))]
                    yield Part('Cover',f'Lath{s}_{b}_{j}',ring if s==1 else ring[::-1],
                               [[0,1,2,3]],BOARD,(0,1,0))
            for i,y in enumerate(Y):
                yield panel('Cover',f'Tail{s}_{i}',[(s*3.62,h-.37*.64),(trim,z+.0384),(trim,z-.0616),
                            (s*3.62,h-.37*.64-.10)],y-.061,y+.061,OAK,grain=(s,-.64))
    if lod!=2:
        n = 36 if lod==0 else 1
        for i in range(n):
            a,b = y0+(y1-y0)*i/n,y0+(y1-y0)*(i+1)/n
            radius = .144 if i%2 else .153
            cap = [(radius*cos(j*pi/7),RIDGE+.048+radius*sin(j*pi/7)) for j in range(8)]
            # Выемка точно по вершине обоих скатов.
            cap += [(-.056/PITCH,RIDGE+.048),(0,RIDGE+.104),(.056/PITCH,RIDGE+.048)]
            yield panel('Cover','Ridge'+str(i),cap,a,b,TILE,age=.37+(i%5)*.043)


def eye(group,name,axis,z,angle,inner,outer,height):
    # Замкнутые секторы железной втулки. У описанного восьмиугольника есть запас под палец.
    for k in range(8):
        def ring(j,r):
            return (axis[0]+r*cos(j*pi/4),axis[1]+r*sin(j*pi/4),z-height)
        yield extrusion(group,name+str(k),[ring(k,inner),ring(k,outer),ring(k+1,outer),ring(k+1,inner)],
                        (0,0,2*height),IRON,pivot=axis,swing=angle)


def boards(left,right,ratios):
    # Две крайние доски прирезаны к проёму. У каждой створки свой набор.
    a = left
    for i,ratio in enumerate(ratios):
        b = a+(right-left)*ratio/sum(ratios)
        yield i,a,b
        a = b


def door(back):
    """Двери открываются внутрь. Палец за внутренней кромкой косяка."""
    lo,hi = DOOR
    side = 'B' if back else 'F'
    f,d = (D,-1) if back else (0,1)
    def depth(a,b):
        return sorted([f+d*a,f+d*b])
    pivot = (hi-.007,f+d*.228,.044)
    def board(name,l,r,a,b,h,t,mat=BOARD,**meta):
        return box('door',side+name,l,r,*depth(a,b),h,t,mat,pivot=pivot,swing=-90*d,**meta)
    widths = (161,135,195,118,184,158,129,172)
    for i,a,b in boards(lo+.014,hi-.014,widths[::-1] if back else widths):
        yield board('Leaf'+str(i),a,b,.134,.18,.049,2.146,bevel=.0028+(i%3)*.0009,age=.39+(i%3)*.105)
    for i,z in enumerate((.34,1.83)):
        yield board('Batten'+str(i),lo+.055,hi-.04,.18,.222,z-.066,z+.066,OAK)
        yield board('Band'+str(i),lo+.44,hi-.008,.119,.134,z-.033,z+.033,IRON)
        yield board('Tail'+str(i),hi-.014,hi-.008,.134,.208,z-.022,z+.022,IRON)
        for k,x in enumerate((lo+.47,1.35,1.67)):
            yield rod('door',side+f'Nail{i}{k}',(x,f+d*.109,z),(x,f+d*.119,z),.015,
                      pivot=pivot,swing=-90*d)
        yield from eye('door',side+f'Eye{i}_',pivot,z,-90*d,.012,.024,.043)
        yield box('Iron',side+f'Hook{i}',hi-.021,hi+.106,*depth(.2,.242),z-.067,z-.043,IRON)
        yield rod('Iron',side+f'Pin{i}',(*pivot[:2],z-.043),(*pivot[:2],z+.052),.010)
    yield board('Escutcheon',lo+.088,lo+.192,.112,.134,.98,1.179,IRON,bevel=.008)
    yield rod('door',side+'Staple',(lo+.14,f+d*.051,1.106),(lo+.14,f+d*.112,1.106),.021,
              pivot=pivot,swing=-90*d)
    yield from arch('door',side+'Ring',(lo+.14,f+d*.055,1.022),.078,.011,n=12,pivot=pivot,swing=-90*d)
    for i,(l,r) in enumerate(((lo,lo+.035),(hi-.035,hi))):
        gaps = [(.306,.374),(1.796,1.864)] if i else []
        for j,(a,b) in enumerate(spans(.035,2.16,gaps)):
            yield box('Iron',side+f'Stop{i}_{j}',l,r,*depth(.104,.134),a,b,OAK)
    yield box('Iron',side+'StopTop',lo+.035,hi-.035,*depth(.104,.134),2.125,2.16,OAK)
    # Глухая подложка за полотном только в копии для прогулки D17.
    yield box('Mask',side+'Blind',lo,hi,*depth(.245,.251),.035,2.16,DARK)


def shutters(x0,x1,bt,tp,face,idx,front):
    # У внешних ставней угол отсчитывается от закрытого положения. Пара свободна от соседей.
    for sign in (-1,1):
        cx = x0+.006 if sign<0 else x1-.006
        width = (x1-x0)*.5-.011
        axis = (cx,front-.087,bt)
        angle = sign*(154 if sign<0 else 119)
        prefix = face+str(idx)+('L' if sign<0 else 'R')
        def leaf(tag,u,v,a,b,h,t,mat):
            return box('shutter',prefix+tag,*sorted((cx-sign*u,cx-sign*v)),front+a,front+b,h,t,mat,
                       pivot=axis,swing=angle,bevel=.003 if mat==BOARD else 0)
        widths = (163,122,134,168) if sign<0 else (146,168,113,160)
        for j,a,b in boards(.012,width,widths):
            yield leaf('Wood'+str(j),a,b,-.064,-.027,bt+.014,tp-.014,BOARD)
        for i,z in enumerate((bt+.18,tp-.18)):
            yield leaf('Cleat'+str(i),.032,width-.015,-.027,-.004,z-.046,z+.046,OAK)
            yield leaf('Iron'+str(i),.012,width*.76,-.076,-.064,z-.025,z+.025,IRON)
            for j,u in enumerate((.058,width*.62)):
                x = cx-sign*u
                yield rod('shutter',prefix+f'Nail{i}_{j}',(x,front-.084,z),(x,front-.076,z),
                          .011,IRON,5,pivot=axis,swing=angle)
            yield from eye('shutter',prefix+f'Eye{i}_',axis,z,angle,.011,.019,.032)
            yield box('Iron',prefix+f'Hook{i}',*sorted([cx+sign*.087,cx-sign*.012]),front-.098,front,z-.053,z-.032,IRON)
            yield rod('Iron',prefix+f'Pin{i}',(*axis[:2],z-.032),(*axis[:2],z+.04),.009)


def windows(lod):
    for k in range(2):
        for back in (False,True):
            face = 'B' if back else 'F'
            f,d = (D,-1) if back else (-.24*k,1)
            def depth(a,b):
                return sorted((f+d*a,f+d*b))
            for i in (1,2,3):
                l,r = X[i]+.10,X[i+1]-.10
                lo,hi = window(k,face,i)
                label = f'{face}{k}_{i}'
                if not lo:
                    if lod==0:
                        yield from door(back)
                    else:
                        yield box('Inlay',label,l,r,*depth(.06,.12),.035,hi,OAK)
                    continue
                vent = not k and back and i==1
                glazing = GLASS if not k and not back else DARK
                yield box('Inlay',label,l,r,*depth(.158,.176),lo,hi,glazing)
                if lod and k and ((back and i==2) or (not back and i==3)):
                    yield box('Inlay',label+'Boards',l,r,*depth(-.043,-.004),lo,hi,OAK)
                if vent:
                    if not lod:
                        for j in range(3):
                            z = 2.01+j*.139
                            yield panel('Iron',f'Vent{j}',[(D-.05,z),(D+.09,z-.068),(D+.09,z-.044),(D-.05,z+.024)],
                                        l+.005,r-.005,BOARD,side=True)
                    continue
                mid = (l+r)/2
                if lod==0:
                    sill = panel('Inlay',label+'Sill',[(f+d*.08,lo),(f+d*.08,lo+.058),
                            (f-d*.132,lo+.027),(f-d*.132,lo)],l,r,OAK,side=True)
                    yield replace(sill,grain=(1,0,0))
                    for j,x in enumerate((l+.026,mid,r-.026)):
                        yield box('Inlay',label+f'Jamb{j}',x-.026,x+.026,*depth(.082,.158),lo,hi,OAK)
                    for j,z in enumerate((lo+.028,hi-.325,hi-.028)):
                        for q,(u,v) in enumerate(((l+.052,mid-.026),(mid+.026,r-.052))):
                            yield box('Inlay',label+f'Cross{j}_{q}',u,v,*depth(.093,.158),z-.028,z+.028,OAK)
                    if k and not back and i==1:
                        yield from shutters(l,r,lo+.06,hi,face,i,f)
                    elif (k and back and i==2) or (k and not back and i==3):
                        widths = (167,213,147,176,248,203)
                        for j,a,b in boards(l+.01,r-.01,widths if back else widths[::-1]):
                            yield box('Inlay',label+'Board'+str(j),a,b,*depth(-.043,-.004),lo+.062,hi-.009,
                                      BOARD,bevel=.004,age=.54 if j!=4 else .18)
                        for j,z in enumerate((lo+.255,hi-.194)):
                            yield box('Inlay',label+'Latch'+str(j),l+.018,r-.018,*depth(-.063,-.043),z-.019,z+.019,IRON)
                elif lod==1:
                    yield box('Inlay',label+'Mullion',mid-.036,mid+.036,*depth(.05,.158),lo,hi,OAK)
                    yield box('Inlay',label+'Cross',l,r,*depth(.051,.092),hi-.36,hi-.29,OAK)
                    yield box('Inlay',label+'Sill',l,r,*depth(-.113,.068),lo,lo+.059,OAK)
            if not k:
                continue
            yield box('Inlay',face+'Head',.32,.52,*depth(0,.18),7.84,8.04,OAK,axis=1)
            yield box('Inlay',face+'Loft',-.525,.525,*depth(.078,.127),FOOT,7.40,DARK)
            if lod:
                yield box('Inlay',face+'LoftLid',-.525,.525,*depth(.026,.075),FOOT,7.40,OAK,axis=2)
            else:
                for j in range(7):
                    l = -.52+j*.149
                    yield box('Inlay',face+'Lid'+str(j),l,l+.149,*depth(.020,.075),FOOT+.012,7.39,BOARD,bevel=.003)
                for j,z in enumerate((6.01,7.19)):
                    yield box('Inlay',face+'Hinge'+str(j),-.565,.25,*depth(.002,.020),z-.028,z+.028,IRON)


def seating():
    for k,(a,b) in enumerate(((-3.1,-.26),(2.08,3.39))):
        for j in range(2):
            yield box('Street',f'Seat{k}_{j}',a,b,-.54+j*.199,-.345+j*.199,.424,.489,OAK,bevel=.009,age=.22)
        for j,x in enumerate((a+.18,b-.18)):
            yield box('Street',f'Trestle{k}_{j}',x-.056,x+.056,-.503,-.182,-.034,.424,BOARD,bevel=.009,axis=2)
        yield box('Street',f'Brace{k}',a+.236,b-.236,-.38,-.306,.163,.24,OAK,bevel=.006)


# Ячейка 960 × 640 в общей карте 2048². Порядок от нижнего левого угла.
OX_UV = ((.015625,.59375),(.484375,.59375),(.484375,.90625),(.015625,.90625))


def sign(lod):
    """Три плахи в обвязке. Один слой краски с каждой стороны, без рельефа."""
    x,y,z = 1.90,-1.070,2.625
    yield box('Street','Arm',x-.065,x+.065,-1.622,-.24,3.271,3.402,OAK,bevel=.009 if not lod else 0)
    yield panel('Street','Strut',[(-.24,2.81),(-.24,2.948),(-.534,3.271),(-.66,3.271)],x-.047,x+.047,
                OAK,side=True,grain=(.65,-.83))
    for j,u in enumerate((-.314,.314)):
        yield rod('Street',f'Catch{j}',(x,y+u,z+.39),(x,y+u,3.271),.014,IRON)
    if lod:
        yield box('Street','Board',x-.039,x+.039,y-.55,y+.55,z-.39,z+.39,OAK)
        return
    for j,(a,b) in enumerate(zip((-.338,-.128,.104),(-.128,.104,.338))):
        yield box('Street',f'Plank{j}',x-.023,x+.023,y-.5,y+.5,z+a,z+b,OAK,
                  axis=1,bevel=.003,age=(.26,.19,.28)[j])
    for s in (-1,1):
        yield box('Street',f'End{s}',x-.039,x+.039,*sorted((y+s*.5,y+s*.55)),z-.338,z+.338,
                  OAK,axis=2,bevel=.004,age=.75)
        yield box('Street',f'Rail{s}',x-.039,x+.039,y-.55,y+.55,*sorted((z+s*.338,z+s*.39)),
                  OAK,axis=1,bevel=.004,age=.68)
        # 2,5 мм перед доской. На обороте меняется направление U и нормаль.
        face = [(x+s*.0255,y+s*u,z+v) for u,v in ((-.48,-.32),(.48,-.32),(.48,.32),(-.48,.32))]
        yield Part('Street',f'Paint{s}',face,[[0,1,2,3]],'Sign',(0,s,0),age=.34)


def back_yard(lod):
    # Простой дымник с выпуском в задней стене. В проход под ним не ведёт дверь.
    for i,x in enumerate((-2.295,-1.005)):
        yield box('Yard','Cheek'+str(i),x-.04,x+.04,D,D+.452,1.916,2.396,OAK)
    yield panel('Yard','SmokeRoof',[(D,2.55),(D+.538,2.39),(D+.538,2.454),(D,2.614)],
                -2.443,-.858,TILE,True)
    if not lod:
        for i,x in enumerate((-2.295,-1.005)):
            yield panel('Yard','Gusset'+str(i),[(D,2.396),(D+.452,2.396),(D+.452,2.4156),(D,2.55)],
                        x-.04,x+.04,BOARD,True)
        # Дрова на двух подкладках, часть ещё не расколота.
        for j,x in enumerate((-2.31,-.99)):
            yield box('Yard','Sleeper'+str(j),x-.07,x+.07,D+.089,D+.633,-.044,.093,OAK)
        for j,n in enumerate((3,2,1)):
            for i in range(n):
                y = D+.165+j*.095+i*.19
                z = .188+j*.164
                yield rod('Yard',f'Log{j}_{i}',(-2.772+.072*(i%3),y,z),(-.715-.04*((i+j)%3),y,z),.095,
                          BOARD if i%2 else OAK,8,age=.10+i*.09)
    yield panel('Yard','Porch',[(D,2.65),(D+.92,2.312),(D+.92,2.373),(D,2.711)],.29,2.06,BOARD,True)
    for i,x in enumerate((.408,1.91)):
        yield panel('Yard','PorchArm'+str(i),[(D,2.52),(D+.822,2.218),(D+.822,2.348),(D,2.65)],
                    x-.064,x+.064,OAK,True,grain=(.82,-.302))
        yield panel('Yard','PorchKnee'+str(i),[(D,1.75),(D,1.95),(D+.476,2.345),(D+.61,2.295)],
                    x-.046,x+.046,OAK,True,grain=(.50,.52))


def pivot_transform(p,angle):
    co,si = cos(angle*pi/180),sin(angle*pi/180)
    a,b,_ = p.pivot
    return replace(p,points=[(a+(x-a)*co-(y-b)*si,b+(x-a)*si+(y-b)*co,z) for x,y,z in p.points],
                   grain=(p.grain[0]*co-p.grain[1]*si,p.grain[0]*si+p.grain[1]*co,p.grain[2]))


def facing(p):
    """На среднем уровне оставляем только видимые продольные грани оболочки."""
    for face in p.faces:
        ring = [p.points[i] for i in face]
        x,y,z = [sum(v)/len(v) for v in zip(*ring)]
        x0,y0,z0 = ring[0]
        u,v,w = [c-a for c,a in zip(ring[1],ring[0])]
        i,j,k = [c-a for c,a in zip(ring[2],ring[0])]
        nx,ny,nz = v*k-w*j,w*i-u*k,u*j-v*i
        if ((x*nx>0 and abs(x)>3.59) or (y<.01 and ny<0) or (y>D-.04 and ny>0) or
            (nz<0 and y<0 and z<3.01) or (p.group=='01_Base' and nz>0)):
            yield replace(p,points=ring,faces=[list(range(len(ring)))])
        elif p.group=='06_Daub' and (nx*(x0)>0 and abs(x0)>3.4 or ny*(y0-5)>0 and (y0<.2 or y0>D-.2)):
            yield replace(p,points=ring,faces=[list(range(len(ring)))])


def mosaic(p):
    # У дальней мозаики только лицевая часть, с припуском за соседний брус.
    from finish import centre, contour, outside
    for f in p.faces:
        n = outside(p,f)
        if not n or n[2]:
            continue
        ring = contour(p,f)
        c = centre(ring)
        pts = [tuple(x+.012*(x-y)-.001*d for x,y,d in zip(a,c,n)) for a in ring]
        yield replace(p,points=pts,faces=[list(range(len(pts)))])


def head_return(name,left,right,plane,height,depth):
    # Верхнее плечо бруса уходит за обмазку (1 мм) и перекрывает её край в глубине.
    a,b = sorted((plane,plane+depth))
    ring = [(left,a,height),(right,a,height),(right,b,height),(left,b,height)]
    return Part('Far',name,ring,[[0,1,2,3]],OAK,(1,0,0))


def far_shell():
    # Каждый крайний пролёт сохраняет запил и оба поля ближней рамы.
    for face in 'FBWE':
        side = face in 'WE'
        reverse = face in 'BW'
        for k,(front,low,top) in enumerate(((0,.34,2.52),(-.24,3.14,5.34))):
            plane = dict(F=front,B=D,W=-3.62,E=3.62)[face]
            def piece(name,poly,mat=OAK,grain=(1,0)):
                ring = [(plane,u,z) if side else (u,plane,z) for u,z in poly]
                if reverse:
                    ring.reverse()
                g = (0,*grain) if side else (grain[0],0,grain[1])
                p = Part('06_Daub' if mat==LIME else 'Far',name,ring,[list(range(len(ring)))],mat,g)
                return next(mosaic(p)) if mat==LIME or "light" in name or "boards" in name else p
            def rect(name,a,b,h,t,mat=OAK,grain=(1,0)):
                return piece(f'{k}{face}'+name,[(a,h),(b,h),(b,t),(a,t)],mat,grain)
            l,r = (front,D) if side else (-3.62,3.62)
            if not k:
                # Светлый цоколь в трёхматериальной палитре. Разрывы UV по участкам кладки.
                count = 4 if side else 3
                for j in range(count):
                    yield rect('foot'+str(j),l+(r-l)*j/count,l+(r-l)*(j+1)/count,-1.55,.16,LIME)
            yield rect('base',l,r,.16 if not k else 2.52,low)
            if side and k:
                # Полка нижней обвязки замыкает Т-стыки стоек и консоли.
                x = plane
                inside = x*.95
                pts = [(x,l,2.52),(inside,l,2.52),(inside,r,2.52),(x,r,2.52)]
                yield Part('Far','return'+face,pts[::(1 if x>0 else -1)],[[0,1,2,3]],OAK,(0,1,0))
            if k:
                yield rect('eave',l,r,top,FOOT)
            axes = [front+.10,Y[3],(Y[3]+Y[15])/2,Y[15],Y[17]] if side else X
            for i,x in enumerate(axes):
                yield rect('post'+str(i),x-.1,x+.1,low,top,OAK,(0,1))
            for name,mat,poly,grain in drawing()[str(k)+face]:
                if name[2] in ('07' if side else '04'):
                    yield piece(name,poly,mat,grain)
            for i in range(1,len(axes)-2):
                a,b = axes[i]+.1,axes[i+1]-.1
                if side:
                    yield rect(str(i)+'field0',a,b,low,top,LIME)
                    continue
                sill,head = window(k,face,i)
                if sill:
                    yield rect(str(i)+'field0',a,b,low,sill,LIME)
                # Дверь и закрытая створка остаются дубовыми. В световых проёмах
                # сохраняем читаемый со 145 м средник между тёмными половинами.
                closed = not sill or k and (face,i) in (("F",3),("B",2))
                if closed:
                    yield rect('boards'+str(i),a,b,sill or low,head,OAK,(0,1))
                elif face=="F":
                    mid = (a+b)/2
                    yield rect('lightLeft'+str(i),a,mid-.052,sill,head,OAK,(0,1))
                    yield rect('mullion'+str(i),mid-.052,mid+.052,sill,head,OAK,(0,1))
                    yield rect('lightRight'+str(i),mid+.052,b,sill,head,OAK,(0,1))
                else:
                    yield rect('light'+str(i),a,b,sill,head,OAK,(0,1))
                if head<top:
                    yield rect(str(i)+'field1',a,b,head,top,LIME)
        if not side:
            h = RIDGE-3.25*PITCH
            for s in (-1,1):
                poly = [(s*OUTER,FOOT),(s*3.62,FOOT),(s*3.62,h-.37*.64),(s*3.25,h)]
                yield piece(f'kick{face}{s}',poly[::s])
            yield rect('hatch',-.525,.525,FOOT,7.40,OAK,(0,1))
            yield rect('head',.32,.52,7.84,COLLAR,OAK,(0,1))
            yield head_return('HatchRail'+face,-.525,.525,plane,7.54,.012 if face=='F' else -.012)
            if face=='F':
                # Одно плечо общей перемычки над двумя открытыми окнами верхнего этажа.
                # Заходим на 0,7 мм ниже торцов, чтобы не оставить Т-стык в растре.
                yield head_return('WindowRail',X[1]+.1,X[3]-.1,plane,window(1,face,1)[1]-.0007,.012)
    # Из щипца ближней рамы остаётся по одной наружной грани каждой детали.
    for p in roof(True):
        if p.use=='shell':
            if p.mat==LIME:
                yield from mosaic(p)
            else:
                yield from facing(p)
    x = 3.62*.95
    yield Part('Far','under',[(-x,-.24,2.52),(-x,0,2.52),(x,0,2.52),(x,-.24,2.52)],
               [[0,1,2,3]],OAK,(1,0,0))
    for s,edge in zip((-1,1),EAVE):
        h = RIDGE-3.25*PITCH
        for j,(a,b,c,d) in enumerate(((0,RIDGE,s*3.25,h),(s*3.25,h,edge,h-(abs(edge)-3.25)*.64))):
            pts = [(a,-.52,b),(c,-.52,d),(c,D+.25,d),(a,D+.25,b)]
            yield Part('Cover',f'Skin{s}_{j}',pts[::s],[[0,1,2,3]],TILE,(0,1,0))
        pts = [(s*3.62,-.24,FOOT),(s*3.62,D,FOOT),(s*3.62,D,h-.37*.64),(s*3.62,-.24,h-.37*.64)]
        yield Part('Cover',f'Kick{s}',pts[::s],[[0,1,2,3]],OAK,(0,1,0))


def visible(frame_parts,lod):
    if lod==2:
        yield from far_shell()
        return
    for p in frame_parts:
        if p.use=='shell':
            # Внутренние грани обвязки перекрывают Т-стыки четвертей на углах.
            if p.group in ("02_Hall","04_Rooms") and "Rail" in p.name:
                axis = 0 if p.name.startswith("Long") else 1
                for f in p.faces:
                    ring = [p.points[i] for i in f]
                    if axis==0 and len({q[2] for q in ring})==1 and round(ring[0][2],3) in (5.34,2.96,2.72,5.54):
                        yield replace(p,points=ring,faces=[[0,1,2,3]],use="inside")
                    if len({round(q[axis],6) for q in ring})!=1:
                        continue
                    v = ring[0][axis]
                    if (axis==0 and abs(abs(v)-3.42)<.001 or
                        axis==1 and min(abs(v-q) for q in (.2,-.04,D-.2))<.001):
                        yield replace(p,points=ring,faces=[[0,1,2,3]],use="inside")
            if p.name.endswith("Brace") and p.name[1] in "WE":
                # Длинные грани запила нужны при скользящем взгляде вдоль стены.
                for f in p.faces[2:]:
                    ring = [p.points[i] for i in f]
                    if abs(ring[0][2]-ring[1][2])>1:
                        yield replace(p,points=ring,faces=[[0,1,2,3]],use="inside")
            if lod:
                if p.group=="01_Base":
                    yield p
                elif p.name.startswith(("FPost","BPost")) and p.name[-1] in "1234":
                    # Оставляем тыльную грань косяка, четыре откоса задаёт проём ниже.
                    for f in p.faces:
                        ring = [p.points[i] for i in f]
                        if len({q[1] for q in ring})==1:
                            yield replace(p,points=ring,faces=[[0,1,2,3]])
                elif p.mat==LIME:
                    if p.name[1] in 'FB':
                        from finish import shell
                        yield from shell(p)
                    else:
                        yield from mosaic(p)
                elif p.name.startswith(("Beam0_","Beam17_","Stop","Outrigger")):
                    yield p
                else:
                    yield from facing(p)
            else:
                yield p
    yield from windows(lod)
    yield from cover(lod)
    yield from sign(lod)
    yield from back_yard(lod)
    if not lod:
        yield from seating()
        for i,x in enumerate(X):
            if i==4:
                continue
            # Небольшие подбалки на постах. Каркас остаётся читаемым под выносом.
            yield panel('Street','Corbel'+str(i),[(0,2.371),(0,2.72),(-.216,2.72),(-.216,2.65),
                        (-.134,2.603),(-.102,2.531),(-.057,2.419)],x-.07,x+.07,OAK,True,grain=(.22,-.35))
            yield rod('Street','Key'+str(i),(x,-.227,2.681),(x,-.216,2.681),.017,BOARD,7)
    else:
        for i,(l,r) in enumerate(((-3.1,-.26),(2.08,3.39))):
            yield box('Street','Seat'+str(i),l,r,-.54,-.11,.42,.49,OAK)
            for x in (l+.18,r-.18):
                yield box('Street',f'Leg{x}',x-.055,x+.055,-.5,-.153,-.03,.42,OAK)
    if not lod:
        # Видимые торцы нагелей в обвязках. Ось сверления поперёк шипа.
        for k,y in enumerate((0,-.24)):
            for center in X:
                for z in ((.29,2.57) if not k else (3.09,5.39)):
                    x = center
                    if not k and z>1 and x!=1.90:
                        continue
                    if not k and z<1 and x in (.42,1.90):
                        x += -.047 if x==.42 else .047
                    yield rod('Iron',f'Peg{k}_{x}_{z}',(x,y-.012,z),(x,y,z),.015,BOARD,7,age=.32)
    else:
        # Замыкаем откосы каждого проёма до стекла, двери или люка.
        for k in (0,1):
            for face,d in (("F",1),("B",-1)):
                y = -.24*k if d==1 else D
                for i in (1,2,3,4):
                    if i==4 and not k:
                        continue
                    a,b = (X[i]+.1,X[i+1]-.1) if i<4 else (-.525,.525)
                    low,top = window(k,face,i) if i<4 else (FOOT,7.40)
                    low = low or .035
                    plane = y
                    aperture = box("Inlay",f"{face}{k}_{i}Reveal",a,b,*sorted((plane,y+d*.17)),low,top)
                    yield replace(aperture,faces=[f[::-1] for f in aperture.faces
                                  if len({aperture.points[v][1] for v in f})>1])
        for s in (-1,1):
            x = -2.254 if s<0 else -1.046
            item = box('Inlay',f'Shutter{s}',*sorted([x,x-s*.59]),-.30,-.269,3.98,5,OAK,pivot=(x,-.327,3.97))
            yield replace(pivot_transform(item,s*(154 if s<0 else 119)),pivot=())


def game_parts(frame_parts,lod):
    # Уличная столярка этого дома дубовая. Восьмое имя остаётся у росписи.
    merge = {IRON:OAK,BOARD:OAK,GLASS:DARK} if lod else {BOARD:OAK}
    parts = visible(frame_parts,lod)
    if not lod:
        from finish import finish
        parts = finish(parts)
    for p in parts:
        yield replace(p,mat=merge.get(p.mat,p.mat))


def proxy():
    # Отдельные замкнутые объёмы сидений, низ стоек и поленницы.
    yield box('COL','House',-3.62,3.62,0,D,-1.55,5.78)
    for i,(l,r) in enumerate(((-3.1,-.26),(2.08,3.39))):
        yield box('COL','Seat'+str(i),l,r,-.54,-.11,-.06,.49)
    yield box('COL','Wood',-2.77,-.715,D+.08,D+.66,-.06,.63)


if __name__=='__main__':
    from collections import Counter
    for i in range(3):
        costs = Counter()
        for p in game_parts(list(frame(True)),i):
            costs[p.group] += sum(len(f)-2 for f in p.faces)
        print(i, sum(costs.values()),costs)
