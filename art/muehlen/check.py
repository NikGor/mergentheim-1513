"""Проверка сохранённой модели, зацепления, просветов и игровых сеток. Blender 5.3."""
from collections import Counter
import math
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import layout as L

M="SM_Pfaffenmuehle_"
E="SM_Engineer_"
W="SM_Stadtbach_"
all_objects=bpy.data.objects


def points(ob):
    return np.array([ob.matrix_world @ v.co for v in ob.data.vertices])


def bounds(name,prefix=M):
    p=points(all_objects[prefix+name])
    return np.array([p.min(0),p.max(0)])


def widths(a,b,prefix=M):
    p,q=bounds(a,prefix),bounds(b,prefix)
    return np.minimum(p[1],q[1])-np.maximum(p[0],q[0])


def report(label,*values):
    print("MEASURE",label,*[np.round(v,5) if isinstance(v,(float,np.ndarray)) else v for v in values])


def mesh_checks():
    for me in {obj.data for scene in bpy.data.scenes if scene.name[:2] in ("01","03","05","06") for obj in scene.objects if obj.type=="MESH"}:
        bm=bmesh.new()
        bm.from_mesh(me)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges), me.name
        assert bm.calc_volume(signed=True)>0,me.name
        bm.free()
    for scene in sorted(bpy.data.scenes,key=lambda s:s.name):
        objects=[o for o in scene.objects if o.type=="MESH"]
        triangles=sum(sum(len(f.vertices)-2 for f in o.data.polygons) for o in objects)
        print("SCENE",scene.name,"bodies",len(objects),"triangles",triangles)
        assert objects
    mill=bpy.data.scenes["01_Mill"]
    exploded=bpy.data.scenes["06_Assembly"]
    bpy.context.window.scene=mill
    mill.frame_set(1)
    bpy.context.view_layer.update()
    original={o.name:points(o) for o in mill.objects if o.type=="MESH"}
    bpy.context.window.scene=exploded
    exploded.frame_set(1)
    bpy.context.view_layer.update()
    expected=Counter(o.name for o in mill.objects if o.type=="MESH")
    moved=Counter(o["source"] for o in exploded.objects if "source" in o)
    assert expected==moved,(expected-moved,moved-expected)
    max_error=0.
    for o in exploded.objects:
        if "source" not in o:
            continue
        src=all_objects[o["source"]]
        assert o.data==src.data and o["order"]==src["order"]
        residual=points(o)-np.asarray(o["delta"])-original[src.name]
        if np.abs(residual).max()>1e-5 and max_error<1e-5:
            print("MISMATCH",o.name,points(o)[0],o["delta"][:],original[src.name][0])
        max_error=max(max_error,np.abs(residual).max())
    report("exploded bodies / residual (microns)",len(expected),max_error*1e6)
    assert max_error<1e-5


def motion():
    scene=bpy.data.scenes["02_Drive"]
    bpy.context.window.scene=scene
    wheel,runner=all_objects["AXLE_Wheel"],all_objects["AXLE_Runner"]
    scene.frame_set(1)
    f=[ob for ob in scene.objects if ob.name.startswith(M+"Float_")]
    cogs=[ob for ob in scene.objects if ob.name.startswith(M+"Cog_")]
    staves=[ob for ob in scene.objects if ob.name.startswith(M+"Stave_")]
    assert (len(f),len(cogs),len(staves))==(L.FLOATS,L.TEETH,L.STAVES)
    assert all(o.parent==wheel for o in [*cogs,*f,all_objects[M+"Shaft"]])
    assert all(o.parent==runner for o in [*staves,all_objects[M+"Runner"]])
    assert all_objects[M+"Bedstone"].parent is None
    fps=scene.render.fps/scene.render.fps_base
    z0=wheel.location.z
    pitch=np.mean([math.hypot(*ob.location[1:]) for ob in cogs])
    pinion=np.mean([math.hypot(*ob.location[:2]) for ob in staves])
    step=math.tau*np.array([pitch/len(cogs),pinion/len(staves)])
    assert abs(step[0]-step[1])<1e-6
    trajectory=[]
    blade=all_objects[M+"Float_12"]
    start=points(blade)
    for frame in range(1,scene.frame_end+2):
        scene.frame_set(frame)
        trajectory.append((wheel.rotation_euler.x,runner.rotation_euler.z))
        if frame==2:
            assert points(blade)[:,1].mean()>start[:,1].mean()
    assert np.abs(points(blade)-start).max()<2e-6
    trajectory=np.array(trajectory)
    omega=np.diff(trajectory,axis=0)*fps
    rpm=np.mean(omega,axis=0)*60/math.tau
    assert np.max(np.abs(rpm-[10,90]))<.001
    mismatch=(trajectory[:,0]*pitch-trajectory[:,1]*pinion)
    report("frames incl. end / rpm / pitch (mm)",len(trajectory),rpm,step*1000)
    report("pitch speeds (m/s) / peak phase slip (mm)",
           np.mean(omega,axis=0)*[pitch,pinion],np.abs(mismatch).max()*1000)
    assert np.abs(mismatch).max()<1e-5
    # Реальный торец имеет переменную ширину. Для вертикальной цевки строим
    # контур XY по парным сечениям профиля и проверяем расстояния до его рёбер.
    samples=161
    gaps=[]
    hits=0
    worst=None
    near=[o for o in cogs if abs(o.location.y)<.45 and o.location.z>0]
    h=bounds("Stave_0")[:,2]
    radius=.023
    for t in np.linspace(1.,1.+L.TURN/len(cogs),samples):
        scene.frame_set(int(t),subframe=float(t%1))
        minimum=10.
        centers=np.array([bar.matrix_world.translation[:2] for bar in staves])
        for tooth in near:
            verts=points(tooth)
            if np.min(verts[:,2])<h[0] or np.max(verts[:,2])>h[1]:
                continue
            # Контуры повторены по +/- Z и +/- Y.
            rings=verts.reshape(2,2,-1,3)
            x=rings[0,0,:,0]
            y=np.stack([rings[:,0,:,1],rings[:,1,::-1,1]])
            polygon=np.column_stack([np.r_[x,x[::-1]],np.r_[y.max(axis=(0,1)),y.min(axis=(0,1))[::-1]]])
            vec=np.roll(polygon,-1,axis=0)-polygon
            delta=centers[:,None,:]-polygon
            fraction=np.clip((delta*vec).sum(2)/(vec**2).sum(1),0,1)
            rem=delta-fraction[:,:,None]*vec
            dist=np.linalg.norm(rem,axis=2)
            j,k=np.unravel_index(dist.argmin(),dist.shape)
            gap=dist[j,k]-radius
            minimum=min(minimum,gap)
            if worst is None or gap<worst[0]:
                worst=(gap,float(t),tooth.name,staves[j].name,polygon,centers[j])
            def tree(o):
                return BVHTree.FromPolygons(points(o),[p.vertices[:] for p in o.data.polygons])
            for index in np.where(dist.min(axis=1)<.025)[0]:
                if tree(staves[index]).overlap(tree(tooth)):
                    hits+=1
        gaps.append(minimum)
    report("mesh hits / gap mm / worst phase",hits,min(gaps)*1000,max(gaps)*1000,*worst[1:4])
    assert hits==0 and min(gaps)>0 and max(gaps)<.001
    if "--" in sys.argv:
        import json
        out=Path(sys.argv[sys.argv.index("--")+1])
        out.write_text(json.dumps(dict(clearance=list(map(float,gaps)),phase=worst[1],polygon=worst[4].tolist(),
                      center=worst[5].tolist(),hits=hits,radius=radius)))
    scene.frame_set(1)
    # Радиус до крайнего ребра, а не до оси доски.
    radius=max(np.linalg.norm((points(o)[:,1:]-np.array(wheel.location[1:])),axis=1).max() for o in f)
    bed=bounds("Bottom_3")[1,2]
    report("wheel max radius / bottom clearance (mm) / edge speed",radius,(z0-radius-bed)*1000,
           radius*np.mean(omega[:,0]))
    assert z0-radius>bed
    report("left, right wheel flank clearances (mm)",
           (bounds("Float_00")[0,0]-bounds("Side_-1_0")[1,0])*1000,
           (bounds("Side_1_0")[0,0]-bounds("Float_00")[1,0])*1000)


def street_view():
    # Только собственное здание. Мост, почва и другие дома могут закрыть ещё часть вида.
    from plates import channel

    _, _, road = channel()
    mill = bpy.data.scenes["01_Mill"]
    bpy.context.window.scene = mill
    mill.frame_set(1)
    verts, faces, group, targets = [], [], [], []
    for ob in mill.objects:
        if ob.type != "MESH":
            continue
        start = len(verts)
        verts.extend(ob.matrix_world @ v.co for v in ob.data.vertices)
        for f in ob.data.polygons:
            faces.append(tuple(start + i for i in f.vertices))
            group.append(ob["order"])
        if ob.name.startswith(M + "Float_"):
            targets.extend(ob.matrix_world @ Vector((x,0,0)) for x in (-.70,0,.70))
    assert len(targets) == 72 and np.min(np.diff(road[:,0])) > 0
    tree = BVHTree.FromPolygons(verts,faces)
    # При X=6 дубовая обвязка и камень закрывают 22 и 16 из 72 лучей.
    # Оставляем этот ракурс для наблюдения, вид через пролёт проверяем на X=3.
    probes = (-6, 0, 3)
    stations = (-12, *probes, 6, 12)
    for x in stations:
        y = float(np.interp(x, road[:,0], road[:,1]))
        eye = Vector((x,y,1.65))
        hits = Counter()
        for target in targets:
            _,_,index,_ = tree.ray_cast(eye, target-eye)
            assert index is not None
            hits[group[index]] += 1
        report("street eye XY / first hit wheel of 72 / all groups", x, y, hits[6], dict(hits))


    # На игровом варианте снимаем те же лучи. Бьеф и берег из мировой системы
    # переводим в локальные оси порога. Дорожный настил другой задачи здесь отсутствует.
    scene=bpy.data.scenes.get("08_Game")
    if scene is None:
        return
    verts,faces,group=[],[],[]
    for name in (M+"Solid_LOD0",M+"Rotor_LOD0","SM_MillReach_Ditch_LOD0","SM_MillReach_Current_LOD0"):
        ob=scene.objects[name]
        start=len(verts)
        for v in ob.data.vertices:
            x,y,z=v.co
            if name.startswith("SM_MillReach"):
                x,y=L.local(x,-y)
                z-=L.LEVEL
            else:
                x+=L.DOOR_X
            verts.append((x,y,z))
        for tri in ob.data.loop_triangles:
            faces.append(tuple(start+i for i in tri.vertices))
            material=ob.data.materials[tri.material_index].name
            group.append(material if material in ("MAT_Board","MAT_Water","MAT_Oak_Fresh") else "fixed")
    tree=BVHTree.FromPolygons(verts,faces,all_triangles=True)
    stats={}
    for x in stations:
        y=float(np.interp(x,road[:,0],road[:,1]))
        eye=Vector((x,y,1.65))
        def hit(p):
            _,_,i,_=tree.ray_cast(eye,Vector(p)-eye)
            return group[i] if i is not None else "sky"
        count=sum(hit(p)=="MAT_Oak_Fresh" for p in targets)
        gate=sum(hit((L.WX+u,L.GATE,z))=="MAT_Board" for u in (-.6,0,.6) for z in (-2.47,-2.61,-2.78))
        jet=sum(hit((L.WX+u,s,-4.06))=="MAT_Water" for u in (-.6,0,.6) for s in (-5.58,-4.,-1.,1.))
        report("GAME eye / wheel 72 / gate 9 / stream 12",x,count,gate,jet)
        stats[x]=(count,gate,jet)
    assert all(n>=48 and gate and jet for n,gate,jet in (stats[x] for x in probes)),stats
    # Для полного оборота достаточно 45 градусов периодичности спиц.
    # Мишени при повороте переходят на ту же деталь, берег неподвижен.
    from mathutils import Matrix
    rotor_faces=[f for f,m in zip(faces,group) if m=="MAT_Oak_Fresh"]
    still=BVHTree.FromPolygons(verts,[f for f,m in zip(faces,group) if m!="MAT_Oak_Fresh"],all_triangles=True)
    spinning=BVHTree.FromPolygons(verts,rotor_faces,all_triangles=True)
    center=Vector((L.WX,L.WY,L.WZ))
    for x in probes:
        eye=Vector((x,float(np.interp(x,road[:,0],road[:,1])),1.65))
        values=[]
        for frame in range(L.TURN//8):
            turn=Matrix.Rotation(math.tau*frame/L.TURN,3,"X")
            source=center+turn.transposed()@(eye-center)
            count=0
            for target in targets:
                _,_,_,stop=still.ray_cast(eye,center+turn@(target-center)-eye)
                _,_,_,touch=spinning.ray_cast(source,target-source)
                count+=touch is not None and (stop is None or touch<stop)
            values.append(count)
        assert values[0]==stats[x][0]
        report("GAME 36 phases / X / min-max rays",x,min(values),max(values))


def socket(male,female,prefix):
    """Малая проба внутри шипа должна оставаться вне древесины хозяина."""
    a,b=(all_objects[prefix+n] for n in (male,female))
    tree=BVHTree.FromPolygons(points(b),[p.vertices[:] for p in b.data.polygons])
    # Середины и четверти рёбер, включая все образующие посадки.
    v=points(a)
    err=0.
    for edge in a.data.edges:
        p,q=v[list(edge.vertices)]
        for t in (.25,.5,.75):
            r=Vector(p*t+q*(1-t))
            x,n,_,dist=tree.find_nearest(r)
            if (r-x).dot(n)<-1.e-6:
                err=max(err,dist)
    report("socket penetration mm",male,female,err*1000)
    assert err<1e-5,(male,female,err)


def joints():
    mill=bpy.data.scenes["01_Mill"]
    bpy.context.window.scene=mill
    mill.frame_set(1)
    lift=all_objects["GATE_Lift"]
    start=lift.location.z
    for d in np.linspace(0,L.GATE_TRAVEL,25):
        lift.location.z=L.BED+d
        bpy.context.view_layer.update()
        for s in (-1,1):
            for j in (-1,1):
                for member in ("Pull_"+str(s),"PullBar","GateBoard_5"):
                    assert min(widths(member,"GateLintel_"+str(j)))<0,member
    lift.location.z=start
    bpy.context.view_layer.update()
    report("gate travel mm at 25 steps",1000*L.GATE_TRAVEL)
    report("gate aperture / gate side gap (mm)",(bounds("GateBoard_0")[0,2]-bounds("Bottom_3")[1,2])*1000,
           (bounds("Side_1_0")[0,0]-bounds("GateBoard_0")[1,0])*1000)
    packing=bounds("Packing_0_0")
    gaps=[packing[0,2]-bounds("Joist_00")[1,2],bounds("Sill_0_0_0")[0,2]-packing[1,2]]
    report("packing thickness / clearances (mm)",np.ptp(packing[:,2])*1000,np.array(gaps)*1000)
    assert max(abs(g) for g in gaps)<1e-5
    report("post to outer face X setback (mm)",(bounds("Post_0_0_0")[0,0]+12)*1000)
    report("corner sole bearing along X (mm)",widths("Sill_0_0_0","Post_0_0_0")[0]*1000)
    # Непосредственный замер у торцов спицы при нулевой фазе.
    arm=bounds("Spoke_0_0")
    center=all_objects["AXLE_Wheel"].location
    report("spoke socket hub / rim mm",1000*(.32-(arm[0,2]-center.z)),1000*(arm[1,2]-center.z-1.49))
    report("cog embedment X (mm)",1000*widths("Cog_00","Felloe_2_2")[0])
    report("journal embedment L and R (mm)",1000*widths("Journal_0","Shaft")[0],
           1000*widths("Journal_1","Shaft")[0])
    report("stave embedment bottom and top (mm)",1000*widths("Stave_0","Disc_-1")[2],
           1000*widths("Stave_0","Disc_1")[2])
    report("crossbeam to gable support XYZ (mm)",widths("Purlin_0_1","Gable_0_1")*1000)
    report("service lift through joist slot (m)",
           bounds("Joist_08")[0,0]-bounds("Joist_06")[1,0],
           bounds("Bearer_1_1")[0,1]-bounds("Bearer_0_1")[1,1])
    # У пар с общей вырезанной поверхностью проверяем объём пересечения.
    for pair in [("Rynd","Runner"),("Rynd","Spindle"),("Spoke_0_0","Hub_0"),("Spoke_0_0","Felloe_0_2"),
                 ("Journal_0","Shaft"),("Cog_00","Felloe_2_2"),("Stave_0","Disc_1")]:
        socket(*pair,M)
    report("runner clearance (mm)",-widths("Runner","Bedstone")[2]*1000)
    bpy.context.window.scene=bpy.data.scenes["03_Workshop"]
    bpy.context.scene.frame_set(1)
    report("gate header through longitudinal plate XYZ (mm)",widths("GateHead","Plate_0_1_0",E)*1000)
    report("pipe left clearance to right post X (m)",bounds("Pipe",E)[0,0]-bounds("GatePost_1",E)[1,0])
    report("outer grip to wall plane X (m)",4.2-bounds("Grip",E)[1,0])
    socket("SheavePin","Cheek_1",E)
    report("crank radius / barrel radius (m)",
           bounds("Grip",E)[:,2].mean()-bounds("BarrelPin",E)[:,2].mean(),np.ptp(bounds("Barrel",E)[:,2])/2)
    center=np.array(all_objects[E+"Pipe"].location)[[0,2]]
    tool=np.linalg.norm(points(all_objects[E+"Spoon"])[:,[0,2]]-center,axis=1).max()
    pipe=np.linalg.norm(points(all_objects[E+"Pipe"])[:,[0,2]]-center,axis=1).min()
    report("hole-tool radial gap (mm)",(pipe-tool)*1000)
    report("auger handgrip clearance to gate line after withdrawal (m)",
           bounds("Handgrip",E)[0,1]-(bounds("Spoon",E)[1,1]-bounds("Pipe",E)[0,1]))
    bpy.context.window.scene=bpy.data.scenes["05_Stadtbach"]
    bpy.context.scene.frame_set(1)
    # Сечение втулки в проходке. Площадь многоугольника берём по вершинам наружного контура.
    opening=bounds("PipeSide_1",W)[0,1]-bounds("PipeSide_-1",W)[1,1]
    thickness=bounds("PipeTop",W)[0,2]
    ring=points(all_objects[W+"Socket"])[:32,1:]
    area=abs(np.linalg.det(np.stack([ring,np.roll(ring,1,axis=0)],axis=1)).sum())*.5
    filled=0
    for j in range(4):
        me=all_objects[W+f"Infill_{j}"].data
        bm=bmesh.new()
        bm.from_mesh(me)
        filled+=bm.calc_volume()/.09
        bm.free()
    report("void in socket (mm2)",1e6*(opening*thickness-area-filled))
    inner=points(all_objects[W+"Socket"])[32:64,2]
    report("water over bore crown (mm)",1000*(.280-max(inner)))
    report("pipe fall mm",(bounds("Line_0",W)[0,2]-bounds("Line_1",W)[0,2])*1000)
    report("divider openings (m)",bounds("Leaf_0",W)[0,2],bounds("Leaf_1",W)[0,2])
    report("upstream / splitter lane width (m)",bounds("RightBank_1",W)[0,0]-bounds("LeftBank",W)[1,0],
           bounds("Outer_1",W)[0,0]-bounds("Divider",W)[1,0])


def tap_depth():
    """Два вертикальных луча через игровую струю в дно. Ловят лишний настил и грунт."""
    scene=bpy.data.scenes["08_Game"]
    wheel=scene.objects["SM_IntakeTrestles_Solid_LOD0"]
    wet=scene.objects["SM_StadtFeed_Current_LOD0"]
    bank=scene.objects["SM_StadtFeed_Ditch_LOD0"]
    center=Vector((L.FEED[-1][0],-L.FEED[-1][1],L.END_LEVEL-L.STREAM_DEPTH))
    turn=Vector((L.FEED[-2][0],-L.FEED[-2][1],0))
    upto=(turn-center).xy.length
    direction=(turn-Vector((L.FEED[-3][0],-L.FEED[-3][1],0))).normalized()
    normal=direction.cross(Vector((0,0,1)))
    axis=turn-direction*(L.TAP_FROM_GATE-upto)
    axis.z=L.END_LEVEL+.0015485*L.TAP_FROM_GATE
    def cast(ob,p,offset):
        verts=[v.co+offset for v in ob.data.vertices]
        tree=BVHTree.FromPolygons(verts,[f.vertices[:] for f in ob.data.polygons])
        loc=tree.ray_cast(p,Vector((0,0,-1)),5.)[0]
        assert loc is not None, ob.name
        return loc.z
    for point in (axis,axis+.89*normal):
        surface=cast(wet,point+Vector((0,0,.4)),Vector())
        start=Vector((point.x,point.y,surface-.001))
        depth=surface-max(cast(wheel,start,center),cast(bank,start,Vector()))
        report("GAME sump point XY / water / depth mm",np.array(point.xy),surface,depth*1000)
        assert abs(depth-L.STREAM_DEPTH-L.TAP_DROP)<.00015,depth


if __name__=="__main__":
    mesh_checks()
    motion()
    street_view()
    joints()
    tap_depth()
    print("CHECK COMPLETE")
