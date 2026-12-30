"""Врезка в землю по точкам макета. Воду, опоры и доски в COL земли не добавляем."""
from math import sin,exp
from mathutils import Vector as V
from surface import Batch, root, X,Y,Z,GROUND,WATER,STONE,OAK,WOOD,DARK
import layout as L


def xyz(q):
    return V((q[0],-q[1],q[2]))


def pt(row,x,h):
    p,n=row["p"],row["n"]
    return V((p[0]+x*n[0],-p[1]-x*n[1],h))


def ribbon(mesh,points,uv):
    # Передаём истинный пикет и поперечный размер. На колене уклона U не прыгает.
    if (points[1]-points[0]).cross(points[2]-points[0]).z<0:
        points=points[::-1]
        uv=uv[::-1]
    mesh.mapped(points,WATER,uv,age=0.)


def strip(b,a,c,x,y,h,k,m):
    left=pt(a,x,h)
    end=pt(c,x,k)
    ribbon(b,[left,pt(a,y,h),pt(c,y,k),end],[(a["u1"],x),(a["u1"],y),(c["u1"],y),(c["u1"],x)])


def port(b,water,rows,feed,lod):
    length=rows[-1]["s"]
    previous=-2.
    for a,c in zip(rows,rows[1:]):
        if not (a["deep"] and c["deep"]):
            continue
        def timber(r):
            return not feed or length-r["s"]<=13.
        w=.30 if feed else .30+.1*a["s"]/length
        u=.30 if feed else .30+.1*c["s"]/length
        h,k=a["bed"],c["bed"]
        p,q=pt(a,0,h),pt(c,0,k)
        if lod==0:
            ribbon(water,[pt(a,-w,h+.105),pt(a,w,h+.105),pt(c,u,k+.105),pt(c,-u,k+.105)],
                   [(a["u0"],-w),(a["u0"],w),(c["u0"],u),(c["u0"],-u)])
        # Ящик забора заменяет, в том числе под водой, пол и обе щеки.
        # Торцы дна у степеней, внешняя щека на всю ширину ящика.
        delta=abs(length-(a["s"]+c["s"])*.5-L.TAP_FROM_GATE)
        if feed and not lod and delta<1.29:
            if delta>.95:
                for s in (-1,1):
                    loop=[pt(a,w*s,h-.08),pt(a,.44*s,h-.08),pt(c,.44*s,k-.08),pt(c,u*s,k-.08)]
                    b.prism(loop,Z*.33,STONE,(q-p).normalized())
            continue
        side=WOOD if timber(a) else STONE
        b.face([pt(a,-w,h),pt(a,w,h),pt(c,u,k),pt(c,-u,k)],side,(q-p).normalized(),True)
        if timber(a) and lod==0:
            b.face([pt(a,-w,h-.075),pt(a,w,h-.075),pt(c,u,k-.075),pt(c,-u,k-.075)],WOOD,(q-p).normalized())
        for s in (-1,1):
            wid=.076 if timber(a) else .14
            x0,x1=w*s,u*s
            # Торцы отдельных досок встречаются в общем поперечнике.
            loop=[pt(a,x0,h-.08),pt(a,x0+s*wid,h-.08),pt(c,x1+s*wid,k-.08),pt(c,x1,k-.08)]
            if lod==0:
                b.prism(loop,Z*.33,side,(q-p).normalized())
            else:
                b.face([loop[0],loop[3],loop[3]+Z*.33,loop[0]+Z*.33],side,(q-p).normalized())
        if timber(a) and h-a["land"]>.29 and a["s"]-previous>2.3:
            previous=a["s"]
            base=a["land"]-.15
            b.beam(pt(a,-.55,h-.15),pt(a,.55,h-.15),.17,.14,OAK,damp=.42)
            for s in (-1,1):
                b.beam(pt(a,.44*s,base),pt(a,.34*s,h-.22),.138,.14,OAK)
            if h-base>.78 and not lod:
                b.beam(pt(a,-.44,base+.14),pt(a,.40,h-.29),.088,.105,OAK)
                b.beam(pt(a,.44,base+.14),pt(a,-.40,h-.29),.088,.105,OAK)
    if feed and not lod:
        # Врезка для трубы на правом берегу. Ноль сцены водозабора на 175 мм ниже общего дна.
        import bpy
        from mathutils import Matrix
        row=min(rows,key=lambda a:abs(length-a["s"]-L.TAP_FROM_GATE))
        u=V((row["n"][0],-row["n"][1],0)).normalized()
        v=Z.cross(u)
        b.transform=Matrix((u,v,Z)).transposed()
        b.offset+=pt(row,.3,row["bed"]-L.TAP_DROP)
        for item in bpy.data.scenes["05_Stadtbach"].objects:
            if item.type=="MESH" and item["order"]==16:
                b.copy(item,OAK if "Line" not in item.name else WOOD,damp=.52)
        water.transform=b.transform
        water.offset=pt(row,.3,row["bed"]-L.TAP_DROP)
        z=L.TAP_DROP+L.STREAM_DEPTH
        # Вход 0,64 м, стык по отметкам основного потока.
        dz=.0015485*.32
        water.mapped([(0,-.32,z+dz),(.9,-.32,z+dz),(.9,.32,z-dz),(0,.32,z-dz)],
                     WATER,[(0.,-.32),(.9,-.32),(.9,.32),(0.,.32)],X)


def jet(water,a,b):
    # Непрерывная поверхность струи. Сход под щит на его передней грани.
    # За ним струя сжата. Небольшие валы на линии смешения дают блики на перегибах.
    def at(r,x):
        y=r["s"]-10
        h=r["water"][0]
        if -5.84<y<-.15:
            weight=exp(-((y+4.25)/1.21)**2)
            h+=weight*(.032*sin(y*13.8+3.1*x)+.016*sin(19*x-9*y))
        return pt(r,x,h)
    for i in range(-4,4):
        p,q=at(a,i*.2),at(a,(i+1)*.2)
        r,s=at(b,(i+1)*.2),at(b,i*.2)
        left,right=i*.2,(i+1)*.2
        ribbon(water,[p,q,r],[(a["u0"],left),(a["u0"],right),(b["u0"],right)])
        ribbon(water,[r,s,p],[(b["u0"],right),(b["u0"],left),(a["u0"],left)])


def split(tri,cuts):
    ring=[]
    for a,c in zip(tri,tri[1:]+tri[:1]):
        ring.append(a)
        ring.extend(cuts.get((tuple(a),tuple(c)),()))
    if len(ring)==3:
        yield tri
    else:
        hub=(tri[0]+tri[1]+tri[2])/3
        for a,b in zip(ring,ring[1:]+ring[:1]):
            yield [hub,a,b]


def reaches(scene,data):
    for name in ("MillReach","StadtFeed","HadertorRun","MillYard","PipeCourt","EngineerPass"):
        obj=root(scene,name)
        earth=Batch(name,0,obj,"Ditch")
        col=Batch(name,0,obj,collision=True)
        water=Batch(name,0,obj,"Current")
        rows=data[name]["rows"]
        if name not in ("MillYard","PipeCourt","EngineerPass"):
            for j in range(2 if name=="MillReach" else 1):
                key=f"u{j}"
                rows[0][key]=0.
                for a,c in zip(rows,rows[1:]):
                    wa,wc=[r["water"][j] if name=="MillReach" else r["water"] for r in (a,c)]
                    c[key]=a[key]+(pt(c,0,wc)-pt(a,0,wa)).length
        cuts={}
        for curve in data[name]["rim"]:
            a,*edge,c=map(xyz,curve)
            cuts[tuple(a),tuple(c)]=edge
            cuts[tuple(c),tuple(a)]=edge[::-1]
        if name=="HadertorRun":
            # Грунт на всём протяжении принадлежит Runoff из gruen. Только струя.
            water.offset=-pt(rows[-1],0,L.OUT_LEVEL)
        for index,(a,b) in enumerate(zip(rows,rows[1:])):
            if name=="HadertorRun" or index>=data[name].get("ground_end",len(rows)):
                continue
            qa,qb=list(map(xyz,a["q"])),list(map(xyz,b["q"]))
            for j in range(len(qa)-1):
                pts=[qa[j],qa[j+1],qb[j+1],qb[j]]
                for tri in (*split(pts[:3],cuts),*split([pts[0],pts[2],pts[3]],cuts)):
                    col.face(tri,GROUND,top=True)
                    if name=="PipeCourt":
                        grow,rut,pad=a["slots"][j]
                        mineral=GROUND
                        if grow:
                            mineral="Grass" if earth.rng.random()<.88 else GROUND
                        elif pad<-.085 and earth.rng.random()<.22:
                            mineral="Cobble"
                        wet=.22+.48*rut if pad>0.1 else .27
                        earth.face(tri,mineral,top=True,damp=wet)
                    elif name=="EngineerPass":
                        mineral="Cobble" if a["s"]<.98 or a["s"]>10.23 or j in (0,17) else GROUND
                        earth.face(tri,mineral,top=True,damp=.58 if j in (3,4,13,14) else .23)
                    elif name=="MillYard":
                        lane=j<20
                        x=a["s"]
                        m=GROUND if lane or (5.85<x<13.45+.23*sin(j*.46)) else "Grass"
                        if (j in (0,19) or (not lane and j in [51,52])) and earth.rng.random()<.51:
                            m="Grass"
                        if x<12 and j>=49 and earth.rng.random()<.54:
                            m="Cobble"
                        wet=.73 if (j in (6,13) or abs(abs(x-7.5)-.78)<.13) else .19
                        earth.face(tri,m,top=True,damp=wet)
                    else:
                        earth.face(tri,GROUND if j in (0,len(qa)-2) else ("Clay" if name!="MillReach" else STONE),
                                   top=True,damp=.7)
            if name=="PipeCourt":
                for j,(grow,rut,pad) in enumerate(a["slots"]):
                    if grow and pad>.34 and earth.rng.random()<.24 and j>1 and j<len(qa)-2:
                        h=earth.rng.uniform(.069,.233)
                        for direct in (X,Y):
                            earth.transfer(13,qa[j]+Z*(h*.39),direct*h*1.56,Z*h,"Foliage")
            if name=="MillYard":
                for j in (0,19,24,46):
                    if earth.rng.random()<.38 and (j<20 or 13.22<a["s"]<14.5):
                        base=qa[j]
                        for direction in (X,Y):
                            h=earth.rng.uniform(.09,.27)
                            earth.transfer(13,base+Z*(h*.38),direction*h*1.52,Z*h,"Foliage")
            if name=="MillReach":
                jet(water,a,b)
                strip(water,a,b,-3.81,-1.95,a["water"][1],b["water"][1],WATER)
                strip(water,a,b,1.72,4.,a["water"][1],b["water"][1],WATER)
        if name in ("StadtFeed","HadertorRun"):
            feed=name=="StadtFeed"
            fixture="IntakeTrestles" if feed else "Outfall"
            stands=root(scene,fixture)
            point=pt(rows[-1],0,rows[-1]["bed"])
            near=[r for r in rows if r["deep"]]
            for lod in range(3):
                body=Batch(fixture,lod,stands)
                body.offset=-point
                chosen=near[::(1,5,20)[lod]]
                if chosen[-1]!=near[-1]:
                    chosen=chosen+[near[-1]]
                port(body,water,chosen,feed,lod)
                body.finish()
            solid=Batch(fixture,0,stands,collision=True)
            solid.offset=-point
            crosses=near[::10]+[near[-1]]
            for a,c in zip(crosses,crosses[1:]):
                if c["s"]-a["s"]>.001:
                    solid.beam(pt(a,0,a["bed"]+.078),pt(c,0,c["bed"]+.078),.80,.315)
            solid.finish()
        if name!="HadertorRun":
            earth.finish()
            col.finish()
        water.finish()
