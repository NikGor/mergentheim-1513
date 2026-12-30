"""Blender 5.3, из корня проекта. Параметры запуска в README."""
import math
import sys
from pathlib import Path
from math import cos, sin, tau

import bpy
import bmesh
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import layout as L
import joinery

# Цвет в Workbench по функции, без материалов.
STONE=(.43,.5,.53,1)
BEAM=(.61,.41,.22,1)
FRAME=(.74,.61,.41,1)
ROOF=(.38,.46,.39,1)
DARK=(.14,.20,.23,1)
FAST=(.73,.19,.075,1)
SLOW=(.87,.42,.13,1)
GATE=(.22,.55,.53,1)
CREW=(.55,.50,.40,1)
KEY=(.91,.73,.38,1)
X,Y,Z=(Vector(v) for v in [(1,0,0),(0,1,0),(0,0,1)])
V=Vector
ZERO=V((0,0,0))

# Для взрыв-схемы детали разъезжаются по семействам, каждая остаётся отдельной.
GROUPS = (
    "01_Piers", "02_Race", "03_Sluice", "04_Bearings", "05_Shaft",
    "06_Waterwheel", "07_Crown", "08_Lantern", "09_Bridge", "10_Stones",
    "11_Frames", "12_Roof", "13_Falsework", "14_Boring", "15_Windlass",
    "16_Intake", "17_Splitter",
)
MESHDATA = {}
BASIS = (X,Y,Z)


def scene(name, first=False):
    sc=bpy.context.scene if first else bpy.data.scenes.new(name)
    sc.name=name
    sc.unit_settings.system="METRIC"
    sc.render.engine="BLENDER_WORKBENCH"
    sc.render.fps=L.FPS
    sc.render.threads_mode='FIXED'
    sc.render.threads=3
    sc.world=bpy.data.worlds.new("World_"+name)
    sc.world.color=(.94,.94,.92)
    shade=sc.display.shading
    shade.light="STUDIO"
    shade.color_type='OBJECT'
    shade.show_cavity=True
    shade.cavity_type='BOTH'
    shade.curvature_ridge_factor=1.3
    shade.curvature_valley_factor=1.35
    shade.show_object_outline=False
    shade.show_shadows=True
    shade.show_specular_highlight=False
    sc.display.shadow_shift=.18
    sc.display.shadow_focus=.8
    sc.view_settings.view_transform="Standard"
    sc.render.resolution_percentage=100
    sc.render.film_transparent=True
    sc.display.render_aa='16'
    return sc


def camera(sc,point,offset,scale,ratio=1.5):
    cam=bpy.data.cameras.new("CAM_"+sc.name)
    ob=bpy.data.objects.new(cam.name,cam)
    sc.collection.objects.link(ob)
    ob.location=V(point)+V(offset)*3.0
    ob.rotation_euler=(-V(offset)).to_track_quat("-Z","Y").to_euler()
    cam.type="ORTHO"
    cam.ortho_scale=scale
    cam.clip_end=400
    sc.render.resolution_x=1800
    sc.render.resolution_y=round(1800/ratio)
    sc.camera=ob
    return ob


def col(sc,idx):
    name=f"{sc.name[:2]}_{GROUPS[idx-1]}"
    if name not in bpy.data.collections:
        c=bpy.data.collections.new(name)
        sc.collection.children.link(c)
    return bpy.data.collections[name]


def obj(name,group,position,data=None,color=FRAME,parent=None,rot=None):
    ob=bpy.data.objects.new(name, data)
    col(active,group).objects.link(ob)
    ob["order"]=group
    if parent:
        ob.parent=parent
    ob.location=V(position)-(parent.location if parent else ZERO)
    if rot is not None:
        ob.rotation_mode="QUATERNION"
        ob.rotation_quaternion=rot.to_quaternion()
    ob.color=color
    return ob


def element(name,g,p,verts,faces,colr,parent=None,rot=None):
    key=(tuple(tuple(round(v,7) for v in pt) for pt in verts),tuple(tuple(f) for f in faces))
    if key not in MESHDATA:
        me=bpy.data.meshes.new("GEO_"+name)
        me.from_pydata(verts,[],faces)
        mesh=bmesh.new()
        mesh.from_mesh(me)
        bmesh.ops.recalc_face_normals(mesh,faces=mesh.faces[:])
        mesh.to_mesh(me)
        mesh.free()
        me.update()
        MESHDATA[key]=me
    return obj("SM_"+asset+"_"+name,g,p,MESHDATA[key],colr,parent,rot)


def box(name,g,p,d,c=FRAME,parent=None,rot=None):
    a,b,h=V(d)*.5
    assert min(a,b,h)>0, name
    vertices=[(i*a,j*b,k*h) for k in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    return element(name,g,p,vertices,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],c,parent,rot)


def post(name,g,x,y,a,b,w,d,c=FRAME):
    return box(name,g,(x,y,(a+b)*.5),(w,d,b-a),c)


def strut(name,g,a,b,w,d,c):
    v=V(b)-V(a)
    normal=Y if abs(v.y)<.00001 else X
    mat=Matrix((normal, v.normalized().cross(normal), v.normalized())).transposed()
    return box(name,g,(V(a)+V(b))*.5,(w,d,v.length),c,rot=mat)


def prism(name,g,pts,axis,depth,c=FRAME,parent=None):
    """Профиль без уклона торцов. Подходит для подрезки раскосов и стропил."""
    n=len(pts)
    p=sum(map(V,pts),V((0,0,0)))/n
    v=[V(q)-p + axis*depth*s for s in (-.5,.5) for q in pts]
    faces=[tuple(range(n)),tuple(range(n,2*n))]
    faces += [(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    return element(name,g,p,v,faces,c,parent)


def roundpart(name,g,p,axis,length,r,c,parent=None,*,hole=0,square=False,n=32,arc=None):
    """Втулка с круглым или квадратным отверстием либо часть обода."""
    u,v = {0:(Y,Z),1:(Z,X),2:(X,Y)}[axis]
    ax=BASIS[axis]
    start,stop=arc or (0,tau)
    angles=[start+(stop-start)*i/n for i in range(n+int(arc is not None))]
    rays=[u*cos(t)+v*sin(t) for t in angles]
    outer=[d*r for d in rays]
    inner=[d*hole/(max(abs(j) for j in d) if square else 1.) for d in rays]
    k=len(angles)
    ring=outer+inner if hole else outer
    h=len(ring)
    verts=[d+ax*length*s for s in (-.5,.5) for d in ring]
    faces=[]
    for i in range(n):
        j=(i+1)%k
        faces.append((i,j,h+j,h+i))
        if hole:
            faces += [(k+i,h+k+i,h+k+j,k+j),(i,k+i,k+j,j),(h+i,h+j,h+k+j,h+k+i)]
    if not hole:
        faces.extend([tuple(range(k)),tuple(range(k,2*k))])
    if arc:
        assert hole
        faces.extend((i,h+i,h+k+i,k+i) for i in (0,k-1))
    return element(name,g,p,verts,faces,c,parent)


def rotor(name,g,position,axis,ratio):
    ob=obj(name,g,position)
    ob.empty_display_size=.22
    ob.empty_display_type="PLAIN_AXES"
    ob.rotation_mode="XYZ"
    for frame,angle in ((1,0),(1+L.TURN,tau*ratio)):
        ob.rotation_euler[axis]=angle
        ob.keyframe_insert("rotation_euler",index=axis,frame=frame)
    for curve in ob.animation_data.action.fcurve_ensure_for_datablock(ob, "rotation_euler", index=axis).keyframe_points:
        curve.interpolation="LINEAR"
    ob.rotation_euler[axis]=0
    return ob


def timberwork():
    for row,y in enumerate(L.YROWS):
        for i,x in enumerate(L.XROWS):
            low=-4.98 if abs(x)<=6 else -1.60
            if row==0 and i in (3,4):
                x=(-4.65,.85)[i-3]
            post(f"Pillar_{row}_{i}",1,x,y,low,-.56,.60,.68,STONE)
        # Стыки над опорами. Водяная машина стоит независимо от мостовых балок.
        seams=(-12,-4.65,.85,6,12) if row==0 else (-12,-6,0,6,12)
        for i,(l,r) in enumerate(zip(seams,seams[1:])):
            box(f"Bearer_{row}_{i}",9,((l+r)/2,y,-.42),(r-l,.28,.28),BEAM)
    for j in range(17):
        x=max(-11.86,min(11.86,1.5*j-12))
        if j==7:
            box("HatchTail",9,(x,8.25,-.16),(.21,5.50,.24),FRAME)
        else:
            box(f"Joist_{j:02}",9,(x,5.5,-.16),(.21,11,.24),FRAME)
    for row,y in enumerate(L.YROWS):
        for i,(x0,x1) in enumerate(zip((-12,-6,0,6),(-6,0,6,12))):
            box(f"Packing_{row}_{i}",9,((x0+x1)/2,y,-.02),(x1-x0,.23,.04),BEAM)
    # Две несущие рамки под камнем. Остальной настил в остов не входит.
    for sign in (-1,1):
        box(f"BedBeam_{sign}",10,(2.25,L.WY+sign*.43,.055),(1.72,.155,.19),BEAM)
    obj("ANCHOR_pfaffenmuehle",11,(7.50,0,0)).empty_display_size=.28


def race():
    for i,y in enumerate((-8.80,-6.50,-4.1,-1.7,.50,2.85,5.25,7.50,9.80)):
        for s in (-1,1):
            post(f"Punt_{i}_{s}",2,L.WX+.78*s,y,-4.98,L.BED-.27,.17,.17,STONE)
        box(f"RaceTie_{i}",2,(L.WX,y,L.BED-.195),(1.92,.17,.15),BEAM)
    for j in range(8):
        box(f"Bottom_{j}",2,(L.WX+(j-3.5)*.22,.50,L.BED-.06),(.22,19,.12),GATE)
    for s in (-1,1):
        x=L.WX+s*.84
        for j in range(6):
            end=10 if j<2 else L.GATE+.25
            box(f"Side_{s}_{j}",2,(x,(-9+end)/2,L.BED+.135+.27*j),(.08,9+end,.27),GATE)
        for i,d in enumerate((-.14,.14)):
            post(f"Guide_{s}_{i}",3,x,L.GATE+d,-2.69,-1.68,.15,.15,BEAM)
            post(f"Cleat_{s}_{i}",3,L.WX+s*.757,L.GATE+d,L.BED,-2.69,.086,.15,BEAM)
    for s in (-1,1):
        box(f"GateLintel_{s}",3,(L.WX,L.GATE+s*.20,-1.59),(1.98,.10,.18),BEAM)
    # Нижний край щита можно ставить в упор в дно. Текущее рабочее положение.
    lift=obj("GATE_Lift",3,(L.WX,L.GATE,L.BED+L.OPEN))
    lift.empty_display_size=.13
    lift.lock_location=(True,True,False)
    for j in range(6):
        box(f"GateBoard_{j}",3,(L.WX,L.GATE,L.BED+L.OPEN+.13+j*.26),(1.588,.10,.26),GATE,lift)
    for s in (-1,1):
        post_ob=box(f"Pull_{s}",3,(L.WX+s*.47,L.GATE-.091,-2.365),(.087,.082,2.85),BEAM,lift)
        post_ob["open_m"]=L.OPEN
    box("PullBar",3,(L.WX,L.GATE-.091,-.94),(1.22,.084,.085),KEY,lift)
    # Боковой свободный сброс. В плане показано направление воды.
    for side in (-1,1):
        post(f"WeirCheek_{side}",2,-4.48+side*1.04,L.GATE,-4.98,-2.56,.22,.52,STONE)
    post("BypassSill",2,-4.48,L.GATE,-4.98,-3.05,1.86,.52,STONE)


def bearings():
    for k,x in enumerate((-3.22,3.25)):
        post(f"Pier_{k}",4,x,L.WY,-4.98,-2.64,.64,.76,STONE)
        post(f"Sleeper_{k}",4,x,L.WY,-2.64,-2.47,.56,.63,BEAM)
        post(f"Bearing_{k}",4,x,L.WY,-2.47,-2.38,.42,.25,KEY)
        for s in (-1,1):
            post(f"Jaw_{k}_{s}",4,x,L.WY+s*.176,-2.47,-2.215,.42,.102,BEAM)
    for s in (-1,1):
        post(f"Foot_{s}",4,L.PX,L.WY+s*.95,-4.98,-1.70,.22,.27,STONE)
    box("ToeBeam",4,(L.PX,L.WY,-1.59),(.22,2.22,.22),BEAM)
    post("Toe",4,L.PX,L.WY,-1.48,-1.4,.15,.15,DARK)


def wheel():
    y,z=L.WY,L.WZ
    axle=rotor("AXLE_Wheel",5,(0,y,z),0,1)
    box("Shaft",5,(.015,y,z),(5.99,.38,.38),BEAM,axle)
    for k,(a,b) in enumerate(((-3.52,-2.67),(2.70,3.54))):
        roundpart(f"Journal_{k}",5,((a+b)/2,y,z),0,b-a,.08,DARK,axle)
        for s in (-1,1):
            box(f"Strap_{k}_{s}",5,((-2.87 if k==0 else 2.90),y+s*.201,z),(.11,.022,.38),DARK,axle)
    for i,x in enumerate((L.WX-.59,L.WX+.59,L.CROWN)):
        g=6 if i<2 else 7
        rad=(1.49,1.69) if i<2 else (1.27,1.53)
        start=V((x,y,z))
        roundpart(f"Hub_{i}",g,start,0,.26,.32,BEAM,axle,hole=.19,square=True)
        for j in range(8):
            t=tau*j/8
            roundpart(f"Felloe_{i}_{j}",g,start,0,.15 if i<2 else .17,rad[1],SLOW,axle,
                      hole=rad[0],n=8,arc=(t-tau/16,t+tau/16))
            r=Matrix.Rotation(t,3,"X")
            box(f"Spoke_{i}_{j}",g,start+r@Z*((.283+rad[0]+.043)/2),
                (.116,.127,rad[0]+.043-.283),BEAM,axle,r)
    for j in range(L.FLOATS):
        t=tau*j/L.FLOATS
        mat=Matrix.Rotation(t,3,"X")
        pos=V((L.WX,y,z))
        box(f"Float_{j:02}",6,pos+mat@Z*1.815,(L.WIDTH,.048,.25),SLOW,axle,mat)
        for k,x in enumerate((-.59,.59)):
            box(f"Bracket_{j:02}_{k}",6,pos+mat@V((x,-.066,1.792)),(.115,.084,.204),BEAM,axle,mat)
    vertices,faces=joinery.tooth()
    for j in range(L.TEETH):
        t=tau*j/L.TEETH
        mat=Matrix.Rotation(t,3,"X")
        p=V((1.725,y,z))+mat@Z*L.PITCH
        element(f"Cog_{j:02}",7,p,vertices,faces,KEY,axle,mat)


def lantern():
    x,y,z=L.PX,L.WY,L.PZ
    spindle=rotor("AXLE_Runner",8,(x,y,0),2,L.RATIO)
    roundpart("Spindle",8,(x,y,-.43),2,1.94,.035,DARK,spindle)
    for j in (-1,1):
        roundpart(f"Disc_{j}",8,(x,y,z+j*.19),2,.064,.218,FAST,spindle,hole=.035)
    for j in range(L.STAVES):
        t=(j+.5)*tau/L.STAVES
        p=(x+L.PINION*cos(t),y+L.PINION*sin(t),z)
        roundpart(f"Stave_{j}",8,p,2,.404,.023,KEY,spindle,n=32)
    roundpart("Bedstone",10,(x,y,.265),2,.23,.68,STONE,hole=.09,n=64)
    roundpart("Runner",10,(x,y,.502),2,.24,.68,CREW,spindle,hole=.13,n=64)
    box("Rynd",10,(x,y,.495),(.38,.095,.060),DARK,spindle)

def wall_frame(width,depth,eave,ridge,break_at,axes,*,mill):
    """Поэтажные рамы. Координаты в системе фасада, для мастерской конёк идёт в глубину."""
    w=width/2
    # Внутренние a,b вдоль и поперёк конька. Для щипцового фасада a=y, b=−x.
    amax,bmax=(w,depth/2) if mill else (depth/2,w)
    def p(a,b,z):
        return V((a,b+depth/2,z)) if mill else V((-b,a+depth/2,z))
    def beam(name,g,a,b,z,da,db,dz,c):
        sizes=(da,db,dz) if mill else (db,da,dz)
        return box(name,g,p(a,b,z),sizes,c)
    rail=bmax-.14
    sy=(-rail,0,rail)
    # Две наружные стены и опоры середины. Крюк ворота остаётся под открытым проёмом.
    for floor,(lo,hi) in enumerate(((0,break_at),(break_at,eave))):
        for row,b in enumerate(sy):
            tag=f"{floor}_{row}"
            for i,(l,r) in enumerate(zip(axes,axes[1:])):
                bay=f"{tag}_{i}"
                # Вход у мельницы со стороны улицы между осями 6 и 9.
                gate=mill and not floor and row==0 and l==6
                if not gate:
                    a0=l-(.115 if i==0 else 0)
                    a1=r+(.115 if i==len(axes)-2 else 0)
                    if mill or row!=1 or floor or i:
                        beam("Sill_"+bay,11,(a0+a1)/2,b,lo+.09,a1-a0,.23,.18,BEAM)
                else:
                    for side,t in enumerate((l+.06,r-.06)):
                        beam(f"JambSeat_{side}",11,t,b,lo+.09,.12,.22,.18,BEAM)
                p0=l+(.115 if not mill and row==1 and not floor and i==0 else 0)
                beam("Plate_"+bay,11,(p0+r)/2,b,hi-.32,r-p0,.23,.20,BEAM)
                if gate or (row==1 and not mill and i==0):
                    continue
                sign=1 if (i+floor+row)%2==0 else -1
                u,v=(l+.115,r-.115) if sign==1 else (r-.115,l+.115)
                if row!=1 and (i+floor)%3==1:
                    for j,h in enumerate((lo+.96,hi-.75)):
                        beam(f"Rail_{bay}_{j}",11,(l+r)/2,b,h,r-l-.23,.15,.13,FRAME)
                elif row!=1 or i%3==0:
                    # Торцы в одной вертикальной плоскости с боком стойки.
                    pts=[p(a,b,z) for a,z in [(u,lo+.22),(v,hi-.62),(v,hi-.44),(u,lo+.40)]]
                    prism("Brace_"+bay,11,pts,Y if mill else X,.154,FRAME)
            for i,a in enumerate(axes):
                if not mill and row==1 and i==0 and floor==0:
                    continue
                beam(f"Post_{tag}_{i}",11,a,b,(lo+.18+hi-.42)/2,.23,.23,hi-lo-.60,FRAME)
        for i,a in enumerate(axes):
            # Балки-затяжки идут поперёк коробки.
            beam(f"Tie_{floor}_{i}",11,a,0,hi-.11,.202,2*bmax,.22,BEAM)
            if i not in (0,len(axes)-1):
                continue
            for sign in (-1,1):
                if not mill and not floor and i==0:
                    continue
                b=sign*rail
                end=sign*.115
                start=b-sign*.115
                pts=[p(a,r,t) for r,t in ((start,lo+.28),(end,hi-.65),(end,hi-.47),(start,lo+.46))]
                prism(f"EndBrace_{floor}_{i}_{sign}",11,pts,X if mill else Y,.16,FRAME)
        if not mill and floor==0:
            # Щипец. Вместо нижней средней стойки над воротами нужна перемычка.
            for s in (-1,1):
                beam(f"GatePost_{s}",11,axes[0],s*1.48,(hi-.22)/2,.23,.23,hi-.22,FRAME)
            beam("GateHead",11,axes[0],0,hi-.32,.23,2.73,.20,BEAM)
    # Стропильные пары с плоской посадкой. Ригель подрезан у обеих ног.
    slope=(ridge-eave)/rail
    for i,a in enumerate(axes):
        for s in (-1,1):
            points=[p(a,b,t) for b,t in [(s*rail,eave),(s*(rail-.22),eave),(0,ridge-.22*slope),(0,ridge)]]
            prism(f"Rafter_{i}_{s}",12,points,X if mill else Y,.165,ROOF)
        bottom=eave+.44*(ridge-eave)
        reach=(ridge-bottom)/slope-.22
        pts=[p(a,b,t) for b,t in [(-reach,bottom),(reach,bottom),(reach-.18/slope,bottom+.18),(-reach+.18/slope,bottom+.18)]]
        prism(f"Collar_{i}",12,pts,X if mill else Y,.156,ROOF)
        if i in (0,len(axes)-1):
            for j in (-1,0,1):
                b=j*.365*rail
                top=bottom-(.20 if j else 0)
                beam(f"Gable_{i}_{j}",12,a,b,(eave+top)/2,.16,.155,top-eave,ROOF)
    # Прогоны под ригелями с собственными стойками и укосинами.
    for side in (-1,1):
        offset=side*.365*rail
        for i,(a,b) in enumerate(zip(axes,axes[1:])):
            beam(f"Purlin_{i}_{side}",12,(a+b)/2,offset,bottom-.10,b-a,.18,.20,ROOF)
        for i in range(1,len(axes)-1,2):
            a=axes[i]
            beam(f"Stool_{i}_{side}",12,a,offset,(eave+bottom-.20)/2,.17,.18,bottom-.2-eave,ROOF)
            for sign in (-1,1):
                pts=[p(a+sign*t,offset,z) for t,z in ((.085,bottom-1.42),(.085,bottom-1.20),(.96,bottom-.20),(1.16,bottom-.20))]
                prism(f"Knee_{i}_{side}_{sign}",12,pts,Y if mill else X,.135,ROOF)


def workshop():
    # Габарит SM_Haus_236. Ворота к Mühlwehrgasse, оборудование за линией порога.
    axes=(-5.53,-2.75,0,2.75,5.53)
    for i,y in enumerate(axes):
        for s in (-1,0,1):
            if not (i==0 and s==0):
                post(f"Base_{i}_{s}",1,s*4.06,y+5.67,-1.55,0,.53,.53,STONE)
    for s in (-1,1):
        post(f"JambBase_{s}",1,s*1.48,.14,-1.55,0,.45,.45,STONE)
    wall_frame(8.40,11.34,5.66,12.472,3.32,axes,mill=False)
    obj("ANCHOR_place__engineer",11,(0,0,0)).empty_display_size=.22
    x=0.0
    for j,y in enumerate((3.45,6.12)):
        box(f"HorseFoot_{j}",14,(x,y,.05),(1.15,.42,.1),BEAM)
        for k in (-1,1):
            post(f"HorsePost_{j}_{k}",14,x+.39*k,y,.1,.72,.125,.18,FRAME)
            post(f"Chock_{j}_{k}",14,x+.19*k,y,.8,.99,.10,.18,BEAM)
            strut(f"HorseBrace_{j}_{k}",14,(x+.07*k,y,.12),(x+.34*k,y,.62),.146,.078,BEAM)
        box(f"Horse_{j}",14,(x,y,.76),(1.1,.29,.08),FRAME)
    roundpart("Pipe",14,(x,4.8,.94),1,3.6,.14,KEY,hole=.032)
    roundpart("Auger",14,(x,2.165,.94),1,2.53,.017,DARK,n=16)
    roundpart("Spoon",14,(x,3.485,.94),1,.11,.031,DARK,hole=.023,n=14,arc=(0,math.pi))
    roundpart("Handgrip",14,(x,.90,.94),2,.78,.038,BEAM,n=16)
    for i,y in enumerate((3.5,6.1)):
        box(f"Rack_{i}",14,(1.03,y,.075),(.62,.24,.15),BEAM)
    for i in range(2):
        roundpart(f"Blank_{i}",14,( .885+.29*i,4.8,.29),1,3.6,.14,FRAME,hole=.032)
    windlass()


def windlass():
    x,y=2.34,4.79
    for s in (-1,1):
        xx=x+s*.60
        box(f"Skid_{s}",15,(xx,4.655,.065),(.20,2.55,.13),BEAM)
        post(f"Tower_{s}",15,xx,y,.13,2.62,.18,.18,FRAME)
        post(f"WinchPost_{s}",15,xx,4.03,.13,.925,.18,.22,BEAM)
        for j in (-1,1):
            strut(f"TowerBrace_{s}_{j}",15,(xx+.16*s,y+j*1.03,.13),
                  (xx+.16*s,y+j*.07,1.88),.14,.11,BEAM)
    box("Head",15,(x,y,2.71),(1.56,.25,.18),BEAM)
    for s in (-1,1):
        post(f"Cheek_{s}",15,x+s*.087,y,2.23,2.62,.052,.23,BEAM)
    roundpart("Sheave",15,(x,y,2.34),0,.10,.16,SLOW,hole=.03)
    roundpart("SheavePin",15,(x,y,2.34),0,.245,.03,DARK)
    roundpart("BarrelPin",15,(x+.11,4.03,.98),0,1.72,.055,DARK)
    roundpart("Barrel",15,(x,4.03,.98),0,.91,.145,SLOW,hole=.055)
    for s in (-1,1):
        roundpart(f"Flange_{s}",15,(x+s*.48,4.03,.98),0,.05,.195,BEAM,hole=.055)
    box("Crank",15,(x+.93,4.03,1.18),(.08,.084,.51),DARK)
    roundpart("Grip",15,(x+1.11,4.03,1.408),0,.28,.036,KEY)
    # Один канат. Две касательные и дуга верхнего блока.
    d=V((0,y-4.03,2.34-.98))
    phi=math.atan2(d.z,d.y)+math.acos(-.015/d.length)
    def ray(t):
        return V((0,cos(t),sin(t)))
    nodes=[V((x,4.03,.98))+.157*ray(phi)]
    nodes.extend(V((x,y,2.34))+.172*ray(phi*(1-i/16)) for i in range(17))
    nodes += [V((x,y+.172,.65)),V((x,y+.24,.56)),V((x,y+.31,.61))]
    for i,(a,b) in enumerate(zip(nodes,nodes[1:])):
        strut(f"Rope_{i:02}",15,a,b,.023,.023,DARK)

def waterworks():
    # Местный отбор из открытого лотка в трубу. На плане колодец ведёт другая задача.
    box("InletFloor",16,(.15,0,-.04),(1.72,1.9,.08),STONE)
    box("InletStep",16,(-.30,-1.12,.0475),(.60,.34,.255),STONE)
    box("OutletStep",16,(-.30,1.12,.0475),(.60,.34,.255),STONE)
    post("LeftBank",16,-.65,0,0,.42,.1,1.9,STONE)
    for s in (-1,1):
        post(f"RightBank_{s}",16,.05,s*.635,0,.42,.1,.63,STONE)
        post(f"BoxSide_{s}",16,.50,s*.365,0,.42,.80,.09,BEAM)
        for k in (-1,1):
            post(f"GateRunner_{s}_{k}",16,.04+k*.085,s*.30,0,.75,.065,.09,GATE)
    box("TapGate",16,(.04,0,.525),(.08,.63,.71),GATE)
    box("TapHandle",16,(.04,0,.914),(.103,.42,.068),BEAM)
    for j in range(9):
        post(f"GrateBar_{j}",16,.295,(j-4)*.073,0,.39,.03,.021,DARK)
    box("GrateCap",16,(.295,0,.415),(.05,.70,.05),GATE)
    # Выходная плита собрана вокруг круглой проходки. Два звена труб со стыком.
    for s in (-1,1):
        post(f"PipeSide_{s}",16,.945,.23*s,0,.42,.09,.18,BEAM)
    post("PipeTop",16,.945,0,.28,.42,.09,.28,BEAM)
    # Замкнутые четверти выреза, торцы подогнаны по тем же 32 рёбрам, что втулка.
    for i in range(4):
        a,b=i*tau/4,(i+1)*tau/4
        def border(t,r):
            return (.945,r*cos(t),.14+r*sin(t))
        pts=[border(a+(b-a)*j/8,.14) for j in range(9)]
        pts.append(border((a+b)*.5,.14*math.sqrt(2)))
        prism(f"Infill_{i}",16,pts,X,.09,BEAM)
    roundpart("Socket",16,(.945,0,.14),0,.09,.14,BEAM,hole=.032)
    for j in range(2):
        roundpart(f"Line_{j}",16,(1.89+j*1.80,0,.14),0,1.8,.12,KEY,hole=.032)
        for k in (-1,1):
            box(f"LineRest_{j}_{k}",16,(1.89+j*1.80+k*.62,0,-.03),(.18,.37,.10),STONE)
    roundpart("Collar",16,(2.79,0,.14),0,.16,.133,DARK,hole=.12)
    # Две трубы по общей образующей с уклоном 1 %. Срез остаётся вертикальным.
    for part in col(active,16).objects:
        if part.name.split("_")[2] in ("Line","LineRest","Collar"):
            part.data=part.data.copy()
            for v in part.data.vertices:
                v.co.z-=.01*v.co.x
            part.location.z-=.01*(part.location.x-.99)
    # Створы делителя показаны рядом, не на продолжении служебной трубы.
    x=2.70
    box("SplitFloor",17,(x,2.4,-.05),(1.78,2.35,.10),STONE)
    for s in (-1,1):
        post(f"Outer_{s}",17,x+s*.80,2.40,0,.36,.18,2.35,STONE)
    post("Divider",17,x,2.85,0,.36,.22,1.45,STONE)
    for i,dx in enumerate((-.41,.41)):
        for side in (-1,1):
            for k in (-1,1):
                post(f"Slot_{i}_{side}_{k}",17,x+dx+side*.30,2.81+k*.09,0,.69,.08,.08,BEAM)
        post(f"Leaf_{i}",17,x+dx,2.81,.10,.55,.592,.082,GATE)
        post(f"Lever_{i}",17,x+dx,2.81,.55,.86,.06,.077,BEAM)
        box(f"Handle_{i}",17,(x+dx,2.81,.89),(.28,.067,.06),KEY)
    obj("ANCHOR_stadtbach__branch",17,(x,2.125,0)).empty_display_size=.10


def configure_view(sc):
    bpy.context.window.scene=sc
    for area in bpy.context.screen.areas:
        if area.type=="VIEW_3D":
            space=area.spaces.active
            space.overlay.show_overlays=False
            space.shading.color_type='OBJECT'
            space.shading.light='STUDIO'
            space.shading.show_cavity=True
            space.shading.cavity_type="BOTH"
            space.shading.show_specular_highlight=False
            space.clip_end=400
            space.region_3d.view_distance=14
            space.region_3d.view_perspective="CAMERA"


def make():
    global asset,active
    bpy.ops.wm.read_factory_settings(use_empty=True)
    asset="Pfaffenmuehle"
    mill=active=scene("01_Mill",True)
    mill["source"]="SM_pfaffenmuehle / L70"
    mill["evidence"]="1386 A / structure C / grain demonstration F"
    mill.frame_end=L.TURN
    timberwork()
    race()
    bearings()
    wheel()
    lantern()
    wall_frame(24,11,5.50,12.65,2.75,L.XROWS,mill=True)
    joinery.machine(mill,asset)
    camera(mill,(0,5.5,3.8),(9,-17,8),35,1.4)
    mill.frame_set(1)
    drive=scene("02_Drive")
    for group in (2,3,4,5,6,7,8,10):
        drive.collection.children.link(col(mill,group))
    drive.frame_end=L.TURN
    camera(drive,(-.70,3.25,-2.14),(12,-20,8),14.6,1.46)
    drive["rotation"]="48 fps / one turn = 288 frames / 10 -> 90 rpm"
    drive.frame_set(1)
    asset="Engineer"
    active=scene("03_Workshop")
    workshop()
    joinery.machine(active,asset)
    camera(active,(0,5.5,5.1),(8,-18,6),24.8,1.35)
    demo=scene("04_Tools")
    for group in (14,15):
        demo.collection.children.link(col(active,group))
    camera(demo,(.24,3.92,.93),(8,-15,10),9.55,1.35)
    asset="Stadtbach"
    active=scene("05_Stadtbach")
    waterworks()
    camera(active,(1.8,1.17,.23),(6,-13,10),7.3,1.42)
    configure_view(drive)
    return mill


if __name__=="__main__":
    output=Path(sys.argv[sys.argv.index("--")+1]).resolve()
    if output.exists():
        raise FileExistsError("Папка назначения должна быть свободна от одноимённого файла")
    # assembly.py использует те же функции генерации, без второй копии состояния.
    sys.modules["build"]=sys.modules[__name__]
    from assembly import explode
    built=make()
    exploded=explode(built)
    configure_view(exploded)
    if len(sys.argv)>sys.argv.index("--")+2:
        from exterior import game_scene
        configure_view(game_scene(Path(sys.argv[sys.argv.index("--")+2])))
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True)
