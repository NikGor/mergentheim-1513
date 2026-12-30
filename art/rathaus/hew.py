"""Общий пропил рёбер стены, размеры в метрах. Только видимый ближний уровень."""
from math import floor, sin
from workshop import OAK, NEW, BOARD, GLASS, IRON, LIME


def subdivide(solid,n,side,pitch):
    # Сечение только у наружного лица. За ним остаётся цельная щека бруса.
    # Новые точки добавляются к обеим граням ребра, индекс у них общий.
    pts=solid.vertices
    e=max(side*q[n] for q in pts[:6]) if len(pts)%2 else max(side*q[n] for q in pts)
    edges={}
    faces=[]
    for face in solid.faces:
        loop=[]
        for i,j in zip(face,face[1:]+face[:1]):
            loop.append(i)
            a,b=pts[i],pts[j]
            if min(side*a[n],side*b[n])<e-.00001:
                continue
            if (j,i) in edges:
                loop.extend(reversed(edges[j,i]))
                continue
            cuts=set()
            for u in (1-n,2):
                lo,hi=sorted((a[u],b[u]))
                if hi-lo<.001:
                    continue
                for k in range(floor(lo/pitch)+1,floor(hi/pitch)+1):
                    if lo+.001<k*pitch<hi-.001:
                        cuts.add(round((k*pitch-a[u])/(b[u]-a[u]),7))
            edges[i,j]=[]
            for t in sorted(cuts):
                edges[i,j].append(len(pts))
                loop.append(len(pts))
                pts.append(tuple(x+(y-x)*t for x,y in zip(a,b)))
        if len(face)==len(loop):
            faces.append(face)
        elif any(side*pts[v][n]<e-.00001 for v in loop):
            # Щёку веером ведём от задней вершины. Иначе автоматическая
            # триангуляция может вырезать у кромки тот же треугольник, что на лице.
            j=min(range(len(loop)),key=lambda i:side*pts[loop[i]][n])
            order=loop[j:]+loop[:j]
            faces.extend((order[0],a,b) for a,b in zip(order[1:],order[2:]))
        else:
            centre=len(pts)
            pts.append(tuple(sum(pts[i][a] for i in face)/len(face) for a in range(3)))
            faces.extend((centre,i,j) for i,j in zip(loop,loop[1:]+loop[:1]))
    solid.faces=faces


def hew(s,name):
    start,amp={"Rathaus":(4.,.0065),"Gewuerz":(4.08,.004),"Tuchhaus":(3.90,.0095)}[name]
    # В пределах каждой полосы сдвиг линейный. Даже если длинная стойка
    # встречает несколько коротких, общая линия не расходится у шипа.
    pitch=.579 if name=="Rathaus" else .461
    def wave(x,phase):
        k=floor(x/pitch)
        def value(j):
            return sin(j*1.41+phase+.36*sin(j*.8+phase))
        return amp*(value(k)+(value(k+1)-value(k))*(x/pitch-k))
    from frame import Y
    # Узлы у балок перекрытия, пят стен и углов зафиксированы.
    r,d,levels,peak={"Rathaus":(7.5,18.75,(4.18,7.36,7.68,8.),17.),
                     "Tuchhaus":(5.107,16.56,(3.90,7.55,10.64),19.12),
                     "Gewuerz":(4.17,18.64,(4.08,7.53,11.02),16.59)}[name]
    def clamp(v):
        return min(1.,max(0.,v))
    for p in s.pieces:
        key=p.solid.key
        if p.material not in (OAK,NEW,BOARD,LIME,GLASS,IRON):
            continue
        vs=p.solid.vertices
        if min(q[2] for q in vs)<start-.001:
            continue
        if hasattr(p,'wall_side'):
            n,side=p.wall_side
        elif key.startswith(('Post_','Stud_','Rail_','EndFoot_','EndHead_','SideStud_','LongHead_','LongFoot_','SideRail_','CrossPlate_','CrossSill_','Sill_','Plate_')):
            n=0 if key.startswith(('Side','Long','Plate_','Sill_')) else 1
            side=-1 if vs[0][n]<(9 if n else 0) else 1
        else:
            continue
        u=1-n
        if key in ('verge','verge-end','hood','handrail','newel','stairwell','stairwell-post','cap','board'):
            continue
        phase=side*.87+n*1.6
        subdivide(p.solid,n,side,pitch)
        p.hewn=True
        for k,q in enumerate(vs):
            v=list(q)
            x,y,z=q
            edge=r-abs(x)
            joint=min(abs(z-h) for h in levels)
            if name=="Rathaus":
                margin=min(abs(y-h) for h in Y)-.15 if not n else edge-.48
            else:
                margin=min(y-.23,d-y-.23) if not n else edge-.22
            roof=clamp((peak-abs(x)*(peak-levels[-1])/r-z-.28)/.55) if n and z>levels[-1] else 1.
            v[u]+=wave(z,phase)*clamp(margin/.38)*roof
            lift=clamp((joint-.225)/.31)
            v[2]+=wave(q[u],phase+.71)*lift*roof*(.34 if name=="Tuchhaus" else .85)
            vs[k]=tuple(v)
