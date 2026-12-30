"""Перекрытия, площадки над пазухами и вальма. Отметки чистого пола относятся к верху досок."""
from math import ceil
from mesh import Batch, CUT, OAK, BOARD, TILE, V, X, Y, Z
from arches import DECK_GATE


def deck(b, xmin, xmax, ymin, ymax, top, lod, hatch=False, bay=0, ladder_height=3.04):
    """Продольный вымен у лаза опирается на две поперечные балки."""
    z=top-.068
    count=max(2,ceil((xmax-xmin)/.83))
    dx=(xmax-xmin)/count
    front=ymin+.20
    left=xmin+.20
    A=left
    B=xmin+dx+.20
    end=front+1.00
    for i in range(count+1):
        x=xmin+.12+(xmax-xmin-.24)*i/count
        if i==bay:
            A=x+.08
        if i==bay+1:
            B=x-.08
        b.box((x-.08,x+.08),(ymin,ymax),(z-.214,z),OAK,Y)
    if hatch:
        b.box((A,B),(end,end+.13),(z-.17,z),OAK,X)
    count=1 if lod and not hatch else ceil((ymax-ymin-.4)/.226)
    for i in range(count):
        y=front+i*(ymax-ymin-.4)/count
        stop=front+(i+1)*(ymax-ymin-.4)/count
        spans=[(left,xmax-.2)]
        if hatch and y<end:
            spans=([(left,A)] if bay else [])+[(B,xmax-.2)]
        for l,r in spans:
            b.box((l,r),(y,stop-.003),(z,top),BOARD,X)
    if hatch:
        # Две тетивы входят под перемычку. Верхняя ступень чуть ниже чистого пола.
        # Длину тетивы отмеряем до настила под лазом. Уклон постоянный.
        run=(ladder_height+.13)*1.24/3.17
        for x in (A+.07,B-.07):
            b.beam((x,front+.68+run,top-ladder_height),(x,front+.68,top+.13),.067,.095,OAK,X)
        for i in range(1+int((ladder_height-.38)/.291)):
            z=top-ladder_height+.19+.291*i
            y=front+.68+(top+.13-z)*1.24/3.17
            b.rod((A+.07,y,z),(B-.07,y,z),.032,OAK,7)


def landings(b,walk,collider=False):
    """Запад и восток поднимаются на общий мост поперёк внешнего конца свода."""
    for side,sign in ((3,-1),(1,1)):
        floor=walk[side][1]
        l,r=sorted((sign*2.20,sign*2.94))
        start=2.98
        end=5.28
        rise=(DECK_GATE-floor)/11
        if collider:
            b.box((l,r),(.69,start),(floor-.2,floor),OAK)
            b.solid(*[[(x,start,floor-.2),(x,start,floor),(x,end,DECK_GATE),
                       (x,end,DECK_GATE-.2)] for x in (l,r)],OAK)
        else:
            for i in range(4):
                y=.94+i*.616
                b.box(tuple(sorted((sign*2.14,sign*3.11))),(y-.078,y+.078),(floor-.24,floor-.065),OAK)
            for i in range(4):
                b.box((l+.185*i,l+.185*(i+1)-.003),(.76,start),(floor-.065,floor),BOARD)
            for x in (l+.075,r-.075):
                b.beam((x,start-.12,floor-.21),(x,end+.06,DECK_GATE-.145),.095,.177,OAK,X)
            for i in range(11):
                y=start+i*(end-start)/11
                z=floor+(i+1)*rise
                b.box((l,r),(y-.026,y+(end-start)/11),(z-.067,z),BOARD,X)
            x=sign*2.202
            for y,z in ((start-.07,floor),(end+.04,DECK_GATE)):
                b.box((x-.043,x+.043),(y-.043,y+.043),(z-.14,z+.87),OAK)
            b.beam((x,start-.07,floor+.87),(x,end+.04,DECK_GATE+.87),.081,.075)
    b.box((-2.94,2.94),(5.28,6.26),(DECK_GATE-.096,DECK_GATE),BOARD)
    b.box((-2.20,2.20),(.74,5.28),(DECK_GATE-.096,DECK_GATE),BOARD)
    if not collider:
        for i in range(8):
            y=.81+.64*i
            b.box((-2.20,2.20),(y-.068,y+.068),(DECK_GATE-.23,DECK_GATE-.096),OAK)
        for y in (5.36,5.83,6.18):
            b.box((-3.09,3.09),(y-.071,y+.071),(DECK_GATE-.23,DECK_GATE-.096),OAK)


def interior(name,collection,mat,w,d,walk,lod,gate):
    if lod==2:
        return
    b=Batch(name+'_Levels',collection,mat)
    if gate:
        old=b.mat
        from mesh import frame
        b.mat=old@frame((0,-d/2,0))
        landings(b,walk)
        b.mat=old
        from hader import LEVELS
        levels=LEVELS
    else:
        levels=(walk.get(2,(0,4.72))[1],7.76)
    for i,z in enumerate(levels):
        hx=w/2-(.06 if gate else .56)
        hy=d/2-.56
        deck(b,-hx,hx,-hy,hy,z,lod,i>0 or gate,bay=1 if gate else 0,
             ladder_height=z-(levels[i-1] if i else 6.85) if gate else 3.04)
    b.finish()


def roof(b,matrix,w,d,h,rise,lod,gate=False,apron=False,hip_drop=0.):
    """Четыре тонких ската с тыльным деревом и двумя концами конька."""
    b.mat=matrix
    a,c=w/2,d/2
    over=.34 if apron else .24 if gate else .45
    ridge=.21*w if gate else max(.39,a-c+.18)
    peak=h+rise-.045
    corners=[V((u*(a+over),v*(c+(.24 if apron and v<0 else over)),h-.05)) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))]
    # Короткий скат круче над выносом. Стойки конька стоят на затяжках.
    crown=1.46 if apron else 0.
    tops=[V((u*ridge,crown,peak)) for u in (-1,1,1,-1)]
    for i,p in enumerate(corners):
        j=(i+1)%4
        poly=[p,corners[j],tops[j]]+([tops[i]] if i%2==0 else [])
        k=len(b.tags)
        b.solid([v-Z*.094 for v in poly],poly,TILE)
        b.tags[k]=(BOARD,X,.63)
        if lod==2:
            continue
        b.rod(p+Z*.018,tops[i],.091,TILE,7,.069)
        b.beam(p-Z*(.183+hip_drop),tops[i]-Z*(.171+hip_drop),.16,.19)
    if lod==2:
        return
    b.rod(tops[0],tops[1],.081,TILE,8)
    # Обвязка идёт кольцом. Сквозные затяжки над противолежащими стенами.
    for sign in (-1,1):
        y=sign*(c-.22)
        b.box((-a+.13,a-.13),(y-.10,y+.1),(h-.47,h-.29),OAK)
        x=sign*(a-.22)
        b.box((x-.09,x+.09),(-c+.32,c-.32),(h-.47,h-.29),OAK)
        b.beam((sign*(a+over),crown,h-.19-hip_drop),(sign*ridge,crown,peak-.19-hip_drop),.14,.18)
    count=max(4,ceil((w-.44)/.67))
    for k in range(count+1):
        x=-a+.22+(w-.44)*k/count
        b.box((x-.076,x+.076),(-c-(.24 if apron else over)+.08,c+over-.08),(h-.29,h-.095),OAK,Y)
        if apron:
            # 34 см до латы, ещё 13,8 см до носика черепицы. Пятка врезана в обвязку.
            b.beam((x,c-.28,h+.24),(x,c+.405,h-.32),.125,.17,OAK,X)
        if lod:
            continue
        # У нарожников верх на ближайшем диагональном ребре.
        t=max(0,(abs(x)-ridge)/(a+over-ridge))
        for sign in (-1,1):
            y=sign*(c+(.24 if apron and sign<0 else over))
            b.beam((x,y,h-.165-hip_drop),(x,crown+t*(y-crown),peak-(peak-h+.05)*t-.166-hip_drop),.104,.13,OAK,X)
    if not lod:
        b.box((-ridge-.075,ridge+.075),(crown-.082,crown+.082),(peak-.34,peak-.16),OAK,X)
        for x in (-ridge+.04,ridge-.04):
            b.box((x-.072,x+.072),(crown-.072,crown+.072),(h-.29,peak-.34),OAK,Z)
            b.box((x-.105,x+.105),(-c+.075,c-.075),(h-.29,h-.09),OAK,Y)
            for sign in (-1,1):
                b.beam((x,sign*(c-.27),h-.10),(x,crown,h+rise*.64),.134,.144,OAK,X)
        for p,q in zip(corners,corners[1:]+corners[:1]):
            b.beam(p-Z*(.11+hip_drop),q-Z*(.11+hip_drop),.076,.175)
            # У карниза видны отдельные свешенные носики нижнего ряда.
            diff=q-p
            run=diff.normalized()
            count=round(diff.length/.20)
            across=Z.cross(run)
            for i in range(count):
                pt=p+(i+.5)*diff/count
                angle=(peak-p.z)/(abs(p.y-crown) if abs(run.x)>.5 else a+over-ridge)
                vec=across+Z*angle
                b.tone=.76+.40*b.rng.random()
                b.solid(*[[pt+run*u+vec*v+Z*z for u,v in ((-.094,.02),(-.094,-.093),(-.054,-.138),
                         (.046,-.138),(.094,-.093),(.094,.02))] for z in (-.037,0)],TILE)
                b.tone=None
