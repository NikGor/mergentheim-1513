"""Лист 57. Отдельная сцена копии замка. В игре остаётся прежняя геометрия.

Мировые XY Blender в метрах. Отметки от пола ядра. Схема оболочек без интерьера.
Сначала проектный Python с Shapely, затем Blender с тем же каталогом.
"""
import json
from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
SCENE = "04_ChapelStudy"
VIEWS = {"court": [[200.,4.1165,-33.], [223.,9.,-40.8], 53.],
         "moat": [[262.,2.384812,-30.], [239.,7.7,-42.], 59.]}


def unit(p):
    return p/np.linalg.norm(p)


def at(p,h):
    return np.array([*p,h])


def arch(x,z,w,h,kind):
    # Две дуги с вертикальными касательными у пят.
    if kind=="slot":
        return np.array([[x-w/2,z],[x+w/2,z],[x+w/2,z+h],[x-w/2,z+h]])
    rise=w*.79
    radius=(rise*rise+w*w/4)/w
    t=np.linspace(0,np.arcsin(rise/radius),16)
    a=w/2+radius*(np.cos(t)-1)
    b=z+h-rise+radius*np.sin(t)
    return np.array([[x-w/2,z],[x+w/2,z],*zip(x+a,b),*zip(x-a[-2::-1],b[-2::-1])])


class Sketch:
    def __init__(self):
        self.parts={}

    def face(self,key,loop):
        self.parts.setdefault(key,[]).append(np.array(loop).round(7).tolist())

    def plate(self,key,rim,thickness):
        p=np.array(rim)
        q=p-[0,0,thickness]
        self.face(key,p)
        self.face(key,q[::-1])
        for i in range(len(p)):
            self.face(key,[p[i-1],q[i-1],q[i],p[i]])

    def facet(self,key,a,b,h,holes=(),ridge=None,base=-7.5):
        """Выемки в самом поле. За профилем портал замкнут на глубине 56 см."""
        import shapely as sh
        d=unit(b-a)
        n=d[::-1]*[1,-1]
        length=np.linalg.norm(b-a)
        peak=[] if ridge is None else [(length*.5,ridge)]
        plane=sh.Polygon([(0,base),(length,base),(length,h),*peak,(0,h)])
        def project(p,depth):
            return [at(a+d*u+n*depth,v) for u,v in p]
        for x,z,w,height,kind in holes:
            outer=sh.Polygon(arch(x,z,w,height,kind))
            assert plane.contains(outer), (key,x,length,h)
            plane-=outer
            if kind=="portal":
                profile=[(0,0),(.065,-.045),(.065,-.135),(.15,-.17),(.15,-.275),
                         (.24,-.33),(.24,-.56)]
            elif kind=="slot":
                profile=[(0,0),(0,-.49)]
            else:
                profile=[(0,0),(.14,-.27),(.17,-.37),(.17,-.53)]
            last=None
            for margin,depth in profile:
                ring=project(arch(x,z,w-2*margin,height-margin,kind),depth)
                if last is not None:
                    for i in range(len(ring)):
                        self.face("ChapelReveal",[last[i-1],last[i],ring[i],ring[i-1]])
                last=ring
            self.face("ChapelRecess",last)
        for tri in sh.get_parts(sh.constrained_delaunay_triangles(plane)):
            self.face(key,project(sh.orient_polygons(tri).exterior.coords[:-1],0))

    def saddle(self,key,a,b,c,d,h,ridge):
        # Два ската. У щипцов вынос 14 см. Южный свес 23 см.
        center=(a+d)*.5
        end=(b+c)*.5
        run=unit(end-center)
        for i,(l,r) in enumerate([(a,b),(d,c)]):
            lip=.23 if not i else .14
            p=at(center,ridge)
            q=at(end,ridge)
            e=at(l,h)
            f=at(r,h)
            e+=lip*(e-p)/np.linalg.norm(l-center)
            f+=lip*(f-q)/np.linalg.norm(r-end)
            delta=at(run*.14,0.)
            panel=[e-delta,f+delta,q+delta,p-delta]
            self.plate(key,panel if not i else panel[::-1],.18)

    def chapel(self,p):
        # Западный торец от юга к северу. Линия P3 определяет полосу придела.
        a,b,c=p[9],p[7],p[3]
        normal=unit(p[0]-a)
        d=a+normal*((c-a)@normal)
        h,ridge=9.54,16.61
        face=self.facet
        face("Nave",d,a,h,[(4.85,.055,2.32,3.61,"portal"),(4.66,5.51,1.19,3.14,"light"),
                          (4.38,11.38,.22,.93,"slot")],ridge)
        face("Nave",a,p[8],h)
        face("Nave",p[8],b,h,[(5.92,5.83,.96,2.96,"light")])
        face("Nave",b,c,h,ridge=ridge)
        face("Nave",c,d,h)
        self.saddle("NaveRoof",a,b,c,d,h+.15,ridge+.15)
        # Более низкая полоса у ворот. Конец ската скрыт за стыком двух стен.
        low,high=6.04,9.1
        face("NorthAisle",p[0],d,low,[(2.42,2.48,.21,.92,"slot")])
        face("NorthAisle",c,p[2],low)
        for x,y in [(p[0],d),(c,p[2])]:
            self.face("NorthAisle",[at(x,low),at(y,low),
                                   at(y if y is d else x,high)])
        face("NorthAisle",p[2],p[1],low)
        face("NorthAisle",p[1],p[0],low)
        run=at(unit(c-d)*.15,0.)
        self.plate("AisleRoof",[at(d,high+.15)-run,at(c,high+.15)+run,
                              at(p[2]+normal*.02,low+.136)+run,at(p[0]+normal*.02,low+.136)-run],.18)
        # Хор по выступу плана. Западные концы упираются в щипец нефа.
        u,v,w,t=p[6],p[5],p[4],p[3]
        ch,top=6.85,11.50
        face("Chancel",u,v,ch,[(2.83,2.77,1.19,3.27,"light"),(7.06,2.86,1.19,3.27,"light")])
        face("Chancel",v,w,ch,[(4.1,2.84,1.31,3.28,"light")],top)
        face("Chancel",w,t,ch,[(5.15,3.09,.99,3.08,"light")])
        # Контур почти прямоугольный. Небольшой перекос западной грани
        # компенсирован возвратом плеча и напуском кровли.
        k=b+(c-b)*((u-b)@unit(c-b))/np.linalg.norm(c-b)
        self.facet("Chancel",k,u,ch)
        self.saddle("ChancelRoof",k,v,w,t,ch+.15,top+.15)
        # Утопленный порог. Торец лежит на плитах двора.
        center=d-normal*4.85
        step=unit(c-d)
        self.plate("Threshold",[at(center+u*normal+v*step,.06) for u,v in
            [(-1.22,-.43),(-1.22,.57),(1.22,.57),(1.22,-.43)]],.135)

    def curtain(self,p):
        # Параллельные линии низа и парапета. На обоих концах обрезка
        # точно по опорным стенам паласа и капеллы. Все три щели сквозные.
        s,t,u=p[:3]
        es,et=unit(t-s),unit(u-t)
        ns,nt=es[::-1]*[-1,1],et[::-1]*[-1,1]
        def joint(x,d,y,e):
            return x+d*np.linalg.solve(np.stack([d,-e],axis=1),y-x)[0]
        def offset(w):
            return np.array([joint(s+ns*w,es,s,p[4]-s),joint(t+ns*w,es,t+nt*w,et),
                             joint(u+nt*w,et,u,p[3]-u)])
        base=offset(1.87)
        guard=offset(.62)
        # Под бойницами остаётся место для обхода шириной 1,25 м.
        for i in range(2):
            def strip(key,lo,hi,z,Z):
                j=i+1
                self.face(key,[at(lo[i],z),at(lo[j],z),at(hi[j],Z),at(hi[i],Z)])
            strip("Curtain",p,base,4.72,4.72)
            strip("Curtain",base,base,4.72,-7.5)
            strip("Curtain",p,p,-7.5,4.72)
            strip("CurtainCap",offset(-.053),offset(.31),6.46,6.64)
            strip("CurtainCap",offset(.31),offset(.673),6.64,6.46)
            strip("CurtainCap",offset(-.053),offset(-.053),6.32,6.46)
            strip("CurtainCap",offset(.673),offset(.673),6.46,6.32)
            strip("CurtainCap",offset(.673),offset(-.053),6.32,6.32)
            n=[ns,nt][i]
            d=[es,et][i]
            start=p[i]
            slots=[5.33] if i==0 else [5.8,12.54]
            for a,b,y,width in [(p[i],p[i+1],0,.16),(guard[i+1],guard[i],.62,.49)]:
                prev=a
                for pos in slots[::1 if y==0 else -1]:
                    l,r=[start+d*(pos+sign*width/2)+n*y for sign in (-1,1)]
                    if y:
                        l,r=r,l
                    self.facet("Parapet",prev,l,6.32,base=4.72)
                    self.facet("Parapet",l,r,5.36,base=4.72)
                    self.facet("Parapet",l,r,6.32,base=6.133)
                    prev=r
                self.facet("Parapet",prev,b,6.32,base=4.72)
            for pos in slots:
                mouth=start+d*pos
                outline=[mouth-d*.08,mouth+d*.08,mouth+.62*n+d*.245,mouth+.62*n-d*.245]
                self.face("Parapet",[at(x,5.36) for x in outline])
                self.face("Parapet",[at(x,6.133) for x in outline[::-1]])
                for a,b in [(0,3),(2,1)]:
                    self.face("Parapet",[at(outline[a],5.36),at(outline[b],5.36),
                                          at(outline[b],6.133),at(outline[a],6.133)])
        import shapely as sh
        ribbon=sh.Polygon([*p[:3],*base[::-1]])
        assert (ribbon-sh.Polygon(p)).area<1e-6
        print("Curtain:",round(sh.LineString(p[:3]).length,3),"m, contacts",
              np.round(np.linalg.norm(base-p[:3],axis=1),3),"m, footprint",round(ribbon.area,2))


def draw(folder):
    import layout as site
    model=Sketch()
    p,q=[np.array(site.C[k]["outline"])*[1,-1] for k in ("schlosskapelle","southeast")]
    assert np.array_equal(q[[2,3]],p[[8,9]])
    model.chapel(p)
    model.curtain(q)
    print("Axis",np.linalg.norm((p[4]+p[5]-p[0]-p[9])*.5))
    data=dict(level=site.LEVEL,parts=model.parts,views=VIEWS)
    (folder/"chapel.json").write_text(json.dumps(data))


def build(folder):
    import bpy
    from mathutils import Vector
    from math import radians
    source=Path(bpy.data.filepath).resolve()
    assert source==folder/"art/schloss/Castle.blend"
    assert SCENE not in bpy.data.scenes and "03_Game" in bpy.data.scenes
    data=json.loads((folder/"chapel.json").read_text())
    scene=bpy.data.scenes.new(SCENE)
    scene.unit_settings.system="METRIC"
    scene.render.resolution_x=1536
    scene.render.resolution_y=864
    bpy.context.window.scene=scene
    study=bpy.data.collections.new("Study57")
    scene.collection.children.link(study)
    # Отдельные группы для разборки без изменения исходных объектов.
    for name,faces in data["parts"].items():
        mesh=bpy.data.meshes.new("Form57_"+name)
        points={}
        loops=[]
        for face in faces:
            loops.append([points.setdefault(tuple(v),len(points)) for v in face])
        # По коньку плиты имеют общую торцевую грань внутри кровли.
        from collections import Counter
        hits=Counter(frozenset(face) for face in loops)
        loops=[face for face in loops if hits[frozenset(face)]==1]
        mesh.from_pydata(list(points),[],loops)
        assert not mesh.validate(),name
        mesh.update()
        assert min(f.area for f in mesh.polygons)>1.e-9, name
        obj=bpy.data.objects.new(name,mesh)
        study.objects.link(obj)
        obj.location.z=data["level"]
        obj.select_set(True)
    # Единственная выгрузка для подмены вида в копии Godot. Без игровых материалов.
    bpy.ops.export_scene.gltf(filepath=str(folder/"chapel.glb"),export_format="GLB",
        export_materials="NONE",use_selection=True,export_yup=True)
    for name in ("SchlossCourt","SchlossNorth","SchlossNortheast","SchlossPalas",
                 "SchlossKeep","SchlossWest","Blaeserturm"):
        scene.collection.children.link(bpy.data.collections["Export_"+name])
    for obj in scene.objects:
        if obj.hide_render:
            obj.hide_set(True)
    for key,(eye,focus,fov) in data["views"].items():
        def xyz(q):
            return Vector((q[0],-q[2],q[1]))
        camera=bpy.data.cameras.new("Study57_"+key)
        camera.sensor_fit="VERTICAL"
        camera.angle_y=radians(fov)
        obj=bpy.data.objects.new(camera.name,camera)
        scene.collection.objects.link(obj)
        obj.location=xyz(eye)
        obj.rotation_euler=(xyz(focus)-xyz(eye)).to_track_quat("-Z","Y").to_euler()
        if key=="court":
            scene.camera=obj
    scene["note"]="Sheet 57: shape study, not game geometry"
    bpy.context.view_layer.update()
    bpy.context.window.scene=bpy.data.scenes["03_Game"]
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(source),compress=True)


if __name__=="__main__":
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(HERE))
    work=Path(sys.argv[-1]).resolve()
    import os
    cache=Path(os.environ.get("XDG_CACHE_HOME",Path.home()/".cache"))/"hohenlohe1380/work"
    if cache.resolve() not in work.parents or (work/"art/schloss").resolve()!=work/"art/schloss":
        raise ValueError("Нужна отдельная копия в кеше work")
    if "--" in sys.argv:
        build(work)
    else:
        draw(work)
