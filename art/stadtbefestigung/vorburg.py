"""Burggassentor. Оси от городского порога башни. Сдаётся одной строкой переправы."""
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector as V, geometry

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from torzwinger import dressed_jamb, coping, span, COAT
from weathering import clip, grid
from stonework import ashlar
from mesh import Batch, X,Y,Z, STONE, CUT, OAK, TILE, BLACK, IRON, BOARD, frame
from arches import head, locus
from gate_plan import site
from layout import BRIDGES
from members import Assembly
from timber import assemble

SPEC=BRIDGES['B']
A,B=map(V,site('B')[1])
TO_GATE=frame(A,math.atan2(A.x-B.x,B.y-A.y))
PITCH=SPEC.rise/SPEC.length
EDGE=(13.50-A.y)/TO_GATE[1][1]
NAME='Vorburg'


def crossing(b):
    """Те же пять осей опор и две подсыпки. Начало перил в гнёздах передней стены."""
    b.mat=TO_GATE
    def board(left,right,y0,y1,z0,z1):
        def cross(t):
            return [(x,t,z+t*PITCH) for x,z in [(left,z0),(right,z0),(right,z1),(left,z1)]]
        b.solid(cross(y0),cross(y1),OAK,Y)
    for p in assemble(Assembly(),'B',min(2,b.lod)):
        if p.group=='Banks':
            if not p.name.startswith('Ramp'): continue
            key,axis='Earth',None
        elif b.lod>=2:
            continue
        else:
            if p.group=='Rails':
                t=p.verts[:,1]
                if max(t)<=EDGE:continue
                if min(t)<EDGE:
                    assert p.name.startswith(('Hand','Knee'))
                    for v in p.verts:
                        if v[1]<EDGE:
                            v[2]+=(EDGE-v[1])*PITCH
                            v[1]=EDGE
            key={'base':STONE,'iron':IRON}.get(p.role,OAK)
            lengths=p.verts.max(0)-p.verts.min(0)
            axis=(X,Y,Z)[lengths.argmax()]
            if p.role=='deck':
                b.tone=b.rng.uniform(.72,1.005)
                b.wet=.22
                b.age=.18 if int(p.name[5:]) in SPEC.repairs else .71
        if p.name.startswith('Hand') and not b.lod:
            # Скруглённая ладонями верхняя часть поручня. Стыки над стойками.
            x=p.verts[:,0].mean()
            b.tone=b.rng.uniform(.85,1.06)
            def grip(t):
                return [(x+u,t,t*PITCH+z) for u,z in
                        ((-.07,.94),(.07,.94),(.07,1.049),(.058,1.068),(.032,1.079),
                         (-.033,1.077),(-.057,1.065),(-.07,1.044))]
            first=len(b.faces)
            b.solid(grip(min(t)),grip(max(t)),OAK,Y,.87)
            for i in range(first,len(b.faces)):
                if geometry.normal([b.pts[j] for j in b.faces[i]]).z>.62:
                    b.pieces[i]=(1.20,b.pieces[i][1],.01,0.)
        else:b.solid(p.verts[:4],p.verts[4:],key,axis)
        b.age=.42
        b.tone=None
        b.wet=0.
    w=SPEC.half
    if b.lod>=2:board(-w,w,0,SPEC.length,-.10,0)
    for sign in (-1,1):
        x=sign*(w+.09)
        if b.lod==3:
            board(x-.07,x+.07,EDGE,SPEC.length,-.13,1.08)
        elif b.lod==2:
            board(x-.07,x+.07,EDGE,SPEC.length,.94,1.08)
            for y in SPEC.bents[1:4:2]:
                board(x-.09,x+.09,y-.09,y+.09,-.46,.94)
        if b.lod<2:
            board(x-.08,x+.08,EDGE,EDGE+.16,-.32,.94)
            board(x-.12,x+.12,EDGE,EDGE+.19,-.49,-.32)
    if b.lod==2:
        for t in SPEC.bents[1:-1]:
            b.box((-2.21,2.21),(t-.2,t+.2),(t*PITCH-.8,t*PITCH-.49),OAK)
            for sign in (-1,1):
                b.box(span(1.43*sign,1.72*sign),(t-.15,t+.15),(-4.25,t*PITCH-.8),OAK)
        board(-1.91,1.91,0,SPEC.length,-.49,-.10)
    b.mat=Matrix.Identity(4)


def lime(b,first,base):
    # Одна маска от мокрого подножия до зубцов. Починка видна над шелыгой,
    # подтёки ложатся под швами наверший и у полевой бойницы.
    def patina(p):
        x,y,h=p
        u=x if abs(y-13.5)<.1 or abs(y-34.4)<.1 or abs(y-29.9)<.1 or abs(y-9)<.1 else y
        z=h-base
        wet=clip(1.-z/(.96+.24*math.sin(3*u)))
        patch=.13*math.cos(1.82*u-1.14*z)+.115*math.sin(3.43*z+1.8*math.cos(u*2.7))+.10*math.sin(u*5.4)
        drip=0.
        if abs(y-13.5)<.1:
            for a,k in [(-3.23,8.35),(-1.7,7.48),(.47,7.48),(2.4,5.48),(3.16,8.35)]:
                d=k-h
                if d>=0:drip+=clip(1.-d/3.45)*math.exp(-((x-a+.06*math.sin(5*d))/(.19+.048*d))**2)
        age=clip((z-.89)/3.35)
        runoff=clip((z-5.3)/1.84)*(.5+.5*math.sin(3.21*u+z))
        cover=.24+.465*age+1.24*patch-.37*drip-.12*runoff-.23*wet
        return clip(.65*wet+.08*drip),clip(.79*wet+.75*drip+.23*runoff+.145),clip(cover)
    for i in range(first,len(b.faces)):
        pts=[b.pts[j] for j in b.faces[i]]
        if b.tags[i][0]!=STONE or len(pts)!=4:continue
        n=geometry.normal(pts)
        if abs(n.z)>.01:continue
        # Под прижимными плитами есть горизонтальные и внутренние грани.
        if abs(pts[0].y-9.)<.001 and n.y<-.99:continue
        if not (abs(n.x)>.99 and abs(pts[0].x)>2.59 or abs(n.y)>.99):continue
        w=max((p-q).xy.length for p,q in zip(pts,pts[1:]+pts[:1]))
        h=max(p.z for p in pts)-min(p.z for p in pts)
        step=2.15 if b.lod else .65
        b.tags[i]=(COAT,*b.tags[i][1:])
        grid(b,i,max(1,math.ceil(w/step)),max(1,math.ceil(h/step)),patina)


def arch(b,far):
    """Два свода на самостоятельных береговых устоях. Середина из бута, торцы тёсаные."""
    y0,y1,r,a,h,spring=(29.9,34.4,1.68,2.625,6.02,B.z+2.65) if far else (9.,13.50,1.76,3.90,5.30,2.98)
    footing=-2.56
    if b.lod>=2:
        for sign in (-1,1):
            b.box(span(sign*r,sign*a),(y0,y1),(footing,h),STONE)
        head(b,r,spring,h,(y0,y1),6 if b.lod==2 else 12)
        return
    t=.34
    shoulder=r+t
    base=(B.z if far else .34)
    outer=y1+.051
    inner=y0-.043 if far else y0
    start=len(b.faces)
    for sign in (-1,1):
        b.box(span(sign*shoulder,sign*a),(y0,y1),(footing,h),STONE)
        b.box(span(sign*r,sign*shoulder),(y0,y1),(footing,spring-2.8),STONE)
    # Две наружные перемычки. Поверхности за кольцом ограничены его внешней дугой.
    arc=[locus(shoulder,spring,j/10.-1.) for j in range(21)]
    for (x,z),(u,k) in zip(arc,arc[1:]):
        b.profile([(x,z),(u,k),(u,h),(x,h)],(y0,y1),STONE)
    lime(b,start,base)
    for sign in (-1,1):
        if b.lod==1:
            dressed_jamb(b,sign,inner,outer,r,spring,t)
            continue
        for d0,d1 in [(inner,y0+.95),(y1-.99,outer)]:
            dressed_jamb(b,sign,d0,d1,r,spring,t)
        # Камни по внутренним откосам между двумя тёсаными торцами.
        for j in range(8):
            z=spring-2.8+.35*j
            count=3 if j%2 else 4
            for k in range(count):
                dl=y0+.95+(y1-y0-1.94)*k/count
                dr=y0+.95+(y1-y0-1.94)*(k+1)/count
                inset=b.rng.uniform(.004,.024)
                b.box(span(sign*(r+inset),sign*shoulder),(dl+.004,dr-.004),(z+.004,z+.348),CUT)
        # Постель под швами без сквозных щелей.
        b.box(span(sign*(r+.10),sign*(shoulder+.07)),(y0,y1),(spring-2.8,spring),STONE)
    layers=((inner,outer,CUT),) if b.lod else ((inner,y0+.82,CUT),(y0+.82,y1-.84,STONE),(y1-.84,outer,CUT))
    for i in range(20):
        def joint(radius):return [locus(radius,spring,j/10-1.) for j in (i,i+1)]
        for d0,d1,key in layers:
            if d1==outer and not b.lod:
                # Обтёсанные клинья в утопленной растворной постели.
                def wedge(p):
                    u,d,z=p
                    x,k=locus(r+z,spring,(i+u/.289)/10.-1.)
                    return (x,d1-d,k)
                ashlar(b,.002,.287,.003,t-.002,b.rng.uniform(-.027,-.004),.134,
                       b.rng,wedge,tone=b.rng.uniform(.77,1.05))
                d1-=.096
                key=STONE
            b.tone=b.rng.uniform(.76,1.05) if key==CUT else None
            b.profile(joint(r)+joint(shoulder)[::-1],(d0,d1-.008*(i%3) if d1==outer else d1),key)
    b.tone=None


def parapet(b):
    # Низкий проход на тыльной стороне из запертой верхней двери башни.
    top=7.48
    floor=5.30
    if b.lod<2:
        for j in range(17):
            x=-3.09+6.18*j/17
            b.box((x,x+6.18/17-.004),(9.,12.65),(floor,floor+.052),CUT)
        # От порога поста вниз на боевую площадку.
        for j in range(4):
            y=9.0+j*.32
            b.box((-.79,.79),(y,y+.32),(floor+.05,6.025-j*.168),CUT)
        # Ступень вдоль бруствера для наблюдения между зубцами.
        for s in (-1,1):
            b.box(span(2.40*s,3.09*s),(9.05,12.58),(floor+.05,floor+.295),STONE)
            b.box(span(2.64*s,3.09*s),(9.05,12.58),(floor+.295,floor+.53),CUT)
    start=len(b.faces)
    for s in (-1,1):
        b.box(span(s*3.90,s*3.09),(9.,12.65),(floor,top),STONE)
    # Щель смотрит на подход к мосту. Широкое устье со стороны площадки.
    for l,r in [(-3.9,2.295),(2.505,3.90)]:
        lo=l+.19 if l>0 else l
        hi=r-.19 if r<3.9 else r
        b.solid(*[[(lo,12.65,z),(hi,12.65,z),(r,13.50,z),(l,13.50,z)] for z in (floor,top)],STONE)
    def gap(z):return [(2.105,12.65,z),(2.695,12.65,z),(2.505,13.5,z),(2.295,13.5,z)]
    for l,r in ([(floor,top)] if b.lod==2 else [(floor,5.48),(6.12,top)]):
        b.solid(gap(l),gap(r),STONE)
    segments=[]
    for i in range(4):
        x=-3.9+i*2.15
        segments.append(((x,13.075),(x+1.35,13.075),.85))
    for sign in (-1,1):
        for y in (9.,10.89):
            segments.append(((sign*3.495,y),(sign*3.495,y+1.25),.81))
    for (x,y),(u,v),thick in segments:
        dx=thick/2 if x==u else 0
        dy=thick/2 if y==v else 0
        b.box((x-dx,u+dx),(y-dy,v+dy),(top,8.35 if b.lod>=2 else 8.16),STONE)
        if b.lod<2: coping(b,(x,y,8.16),(u,v,8.16))
    if b.lod<2:
        lime(b,start,.34)
        for i in range(3):
            x=-2.55+i*2.15
            b.tone=.76 if i==1 else .83
            b.wet=.45
            b.box((x,x+.80),(12.614,13.553),(top-.04,top+.036),CUT)
            b.wet=0.
            b.tone=None


def field_roof(b):
    """На дальнем берегу щипец обращён к дороге. Затяжки и выпуски ниже кровли."""
    a,eave,ridge=2.625,6.02,9.
    b.profile([(-a,eave),(a,eave),(0,ridge-.19)],(29.90,34.40),'Lime')
    for s in (-1,1):
        b.profile([(0,ridge-.19),(s*2.89,5.75),(s*2.89,5.92),(0,ridge-.02)],(29.63,34.67),TILE)
        if b.lod==2:continue
        for y in (29.76,34.54):
            b.beam((0,y,8.69),(s*2.84,y,5.615),.135,.145,OAK)
        b.box(span(s*2.6,s*2.76),(29.74,34.56),(5.63,5.77),OAK)
        if b.lod==0:
            for j in range(7):
                y=30.12+j*.68
                b.beam((s*2.48,y,6.05),(s*2.80,y,5.72),.121,.122,OAK)
    if not b.lod:
        # Выступающий нижний ряд, выпуски на торцах по одной-две ладони.
        for s in (-1,1):
            for j in range(19):
                y=29.63+j*5.04/19
                d=b.rng.uniform(.016,.052)
                b.tone=b.rng.uniform(.78,1.08)
                b.profile([(s*2.83,5.975),(s*(2.89+d),5.91-d),
                           (s*(2.89+d),5.846-d),(s*2.83,5.914)],(y,y+.263),TILE)
                b.tone=None
    if b.lod<2:b.rod((0,29.58,8.92),(0,34.72,8.92),.08,TILE)


def distant_finish(b):
    # На уровне 2 сохраняем четыре поверхности. Пропадают швы, остаётся
    # светлая масса над цоколем и тёмные откосы, те же UV и цвет обмазки.
    for i,(key,axis,age) in enumerate(b.tags):
        if key!=STONE:continue
        pts=[b.pts[j] for j in b.faces[i]]
        n=geometry.normal(pts)
        exterior=abs(n.y)>.99 or (abs(n.x)>.99 and abs(pts[0].x)>2.59)
        b.tags[i]=(COAT,axis,age)
        def wash(p,exposed=exterior):
            base=B.z if p.y>20. else .34
            z=p.z-base
            wet=clip(1.-z/.9)
            mask=.26+.53*clip(z/4.)+.055*math.cos(3.2*p.x) if exposed else 0.
            return .65*wet,.15+.68*wet,clip(mask)
        b.paints[i]=wash


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for lod in range(4):
        col=lod==3
        key='Collision' if col else 'LOD'+str(lod)
        b=Batch(NAME if col else NAME+'_Bridge_'+key,key)
        b.lod=lod
        b.age=.42
        crossing(b)
        for far in [False,True]:arch(b,far)
        if not col:
            parapet(b)
            field_roof(b)
        if lod:
            alias={IRON:OAK,BOARD:OAK,BLACK:OAK}
            if lod>=2:alias.update({CUT:STONE,'Lime':STONE})
            b.tags=[(alias.get(k,k),g,t) for k,g,t in b.tags]
        if lod==2:distant_finish(b)
        ob=b.finish()
        mesh=ob.data
        mesh.transform(TO_GATE.inverted())
        if col:
            ob.name=ob.data.name='COL_'+NAME
            ob.display_type='WIRE'
            mesh.materials.clear()
        if lod:
            bpy.data.collections[key].hide_viewport=True
            bpy.data.collections[key].hide_render=True
        count=len(mesh.loop_triangles)
        print(NAME,key,count,[m.name for m in mesh.materials],flush=True)
        assert count<=[25000,6000,600,512][lod],count
        assert min(f.area for f in mesh.polygons)>1.e-9
    row=next(i for i in json.loads((HERE.parent/'bruecken/city.json').read_text())
             if i['id']=='burggassentor_steg')
    row.pop('scene')
    row.update(asset=NAME,source='art/stadtbefestigung/Vorburg.blend',status='accepted',house_tone=.91)
    (out/'vorburg.json').write_text(json.dumps([row],indent=2)+'\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Vorburg.blend'),compress=True)


if __name__=='__main__':
    out=Path(sys.argv[-1]).resolve()
    assert not out.is_relative_to(HERE.parents[1])
    build(out)
