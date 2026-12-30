"""Маски на существующих лицах кладки. На каждом поле общие UV и сдвиг."""
import math
from mathutils import geometry
from mesh import STONE


def clip(t):
    return min(1.,max(0.,t))


def grid(b,i,nu,nv,sample,key=None):
    """Деление четырёхугольника по горизонтали и высоте без накладных плоскостей."""
    face=b.faces[i]
    p,q,r,s=[b.pts[j] for j in face]
    if abs(q.z-p.z)>abs(s.z-p.z):
        p,q,r,s=q,r,s,p
        face=(*face[1:],face[0])
    tag=b.tags[i]
    if key:tag=(key,*tag[1:])
    b.tags[i]=tag
    b.paints[i]=sample
    if nu==nv==1:return
    # Внешний контур оставляем из четырёх исходных рёбер. Узкий обод
    # связывает его с сеткой, сохраняя на соседних плоскостях замкнутую оболочку.
    def emit(f):
        b.paints[len(b.faces)]=sample
        b.faces.append(f)
        b.tags.append(tag)
        b.pieces.append(b.pieces[i])
    if key=='Lime_Rubble':
        # Маска должна дойти до постели. Не растягиваем её между двумя
        # углами длинной детали. Смежную грань делим по тем же вершинам.
        def split(l,r,steps):
            if steps==1:return [l,r]
            line=[l]
            for k in range(1,steps):
                line.append(len(b.pts))
                b.pts.append(b.pts[l].lerp(b.pts[r],k/steps))
            line.append(r)
            j=next(j for j,f in enumerate(b.faces) if j!=i and l in f and r in f)
            f=b.faces[j]
            a=f.index(r)
            assert f[(a+1)%len(f)]==l
            rest=f[a:]+f[:a]
            b.faces[j]=(*line[::-1],*rest[2:])
            return line
        low=split(face[0],face[1],nu)
        high=split(face[2],face[3],nu)[::-1]
        left=split(face[3],face[0],nv)[::-1]
        right=split(face[1],face[2],nv)
        prev=low
        for j in range(1,nv+1):
            row=high if j==nv else [left[j]]
            if j<nv:
                for k in range(1,nu):
                    row.append(len(b.pts))
                    b.pts.append(b.pts[left[j]].lerp(b.pts[right[j]],k/nu))
                row.append(right[j])
            for k in range(1,nu+1):
                f=(prev[k-1],prev[k],row[k],row[k-1])
                if j==k==1:b.faces[i]=f
                else:emit(f)
            prev=row
        return
    ring=[]
    for j in range(nv+1):
        a,c=p.lerp(s,.017+.966*j/nv),q.lerp(r,.017+.966*j/nv)
        row=[]
        for k in range(nu+1):
            row.append(len(b.pts))
            b.pts.append(a.lerp(c,.017+.966*k/nu))
            if not j or not k:continue
            prev=ring[-1]
            f=(prev[k-1],prev[k],row[k],row[k-1])
            if j==k==1:b.faces[i]=f
            else:emit(f)
        ring.append(row)
    for k,line in enumerate((ring[0],[r[-1] for r in ring],ring[-1][::-1],[r[0] for r in ring[::-1]])):
        l,r=face[k],face[(k+1)%4]
        emit((l,r,line[-1]))
        for x,y in zip(line,line[1:]):emit((l,y,x))


def drip(b,first,center,sill,beam,lod):
    def rain(p):
        x=p.x-center
        t=max(0.,sill-p.z)
        run=math.exp(-((x+.022*math.sin(9*t+center))/.125)**2)*clip(1-t/.7)**1.35
        low=clip(1.-(p.z-beam)/.14)*(.53+.22*math.sin(14*p.x))
        return .03+.12*low+.27*run, .10+.76*run+.30*low
    for i in range(first,first+6):
        pts=[b.pts[k] for k in b.faces[i]]
        if geometry.normal(pts).y>.99:
            grid(b,i,12 if not lod else 7,7 if not lod else 4,rain)


def plaster(b,lod):
    """На двух открытых гранях № 8 целая известь уцелела под свесом."""
    for i in range(len(b.faces)):
        if len(b.faces[i])!=4 or b.tags[i][0]!=STONE:continue
        pts=[b.pts[k] for k in b.faces[i]]
        n=geometry.normal(pts)
        side=n.x<-.999
        if not (side or n.y>.999):continue
        if min(-p.x if side else p.y for p in pts)<1.998:continue
        if max(p.z for p in pts)<7.1:continue
        if max((p-q).length for p in pts for q in pts)<.54:continue
        def cover(p,side=side):
            u=p.y if side else p.x
            z=p.z
            edge=7.92 if side else 10.1
            keep=.52+(z-edge)*.34+.20*math.sin(2.94*u+.93*z)+.14*math.cos(3.83*z-1.6*u)
            keep+=.08*math.sin(7.23*u+3.1*z)
            keep-=.66*clip((abs(u)-1.21)/.65)
            return .04,.13,clip(keep)
        step=(.22,.42,1.)[lod]
        width=max(p.y if side else p.x for p in pts)-min(p.y if side else p.x for p in pts)
        height=max(p.z for p in pts)-min(p.z for p in pts)
        grid(b,i,max(1,math.ceil(width/step)),max(1,math.ceil(height/step)),cover,'Lime_Rubble')


def splash(b,lod,ground,river=False):
    """Отметка берётся на грунте, в том числе по обе стороны стыка у № 11."""
    def water(p):
        x,y=p.x,p.y
        z=p.z-ground(x,y)
        crest=.87+.23*math.sin(x*1.63+y*1.04)+.13*math.cos(3.35*x-2.85*y)
        if river:crest+=.29
        damp=clip((crest+.21-z)/.79)
        wet=.05+.62*damp+.15*int(river)
        stain=.6*damp
        if b.col in ('ErkerGang','Tower11') and y>1.3 and abs(x)<1.55:
            # Две струйки с разных уступов выноса, с полутенью между ними.
            wet+=.31*clip((z-.84)/1.9)*clip((3.45-z)/.74)*(
                math.exp(-((x+.65)/.43)**2)+.74*math.exp(-((x-.59)/.32)**2))
        return stain,min(1.,wet)
    for i in range(len(b.faces)):
        if len(b.faces[i])!=4 or b.tags[i][0]!=STONE:continue
        pts=[b.pts[k] for k in b.faces[i]]
        n=geometry.normal(pts)
        if abs(n.z)>.05:continue
        if min(p.z for p in pts)>2.05:continue
        if b.col=='Tower11' and max(p.z for p in pts)>4.69:continue
        if b.col in ("Tower11","ErkerGang") and n.y>.99:
            tone,_,wet,soot=b.pieces[i]
            b.pieces[i]=(tone,.32,wet,soot)
        b.paints[i]=water
        if n.y<.5:continue
        width=max((p-q).xy.length for p in pts for q in pts)
        height=max(p.z for p in pts)-min(p.z for p in pts)
        if height<.34 or width<.17 or max(p.z for p in pts)<.1:continue
        near=b.col in ('Tower11','ErkerGang') and min(abs(p.x) for p in pts)<2. and n.y>.8
        if min(p.z for p in pts)>.85 and not near:continue
        nu=max(1,round(width/(.19 if near else .65 if not lod else 1.3)))
        nv=5 if lod else max(2,round(height/.34))
        grid(b,i,nu,nv,water)
