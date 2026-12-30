extends SceneTree
## Три вида серой формы и отдельный монтажный вид. Локальная копия с настоящим Walker.
const Walker=preload("res://player/walker.tscn")
const VIEWS={
    "arch":[Vector3(29.04,1.77,44.08),Vector3(35.9,1.66,33.2),66.],
    "court":[Vector3(41.02,1.775,41.37),Vector3(29.42,5.65,45.68),66.],
    "stable":[Vector3(38.33,1.775,45.22),Vector3(37.87,1.741,32.86),54.],
    "stair":[Vector3(37.07,1.775,46.21),Vector3(30.22,2.833,47.73),55.],
    "walkway":[Vector3(29.174,5.33,48.617),Vector3(30.08,5.155,42.279),64.],
    "overview":[Vector3(49.71,22.17,55.69),Vector3(34.17,1.4,40.34),51.],
    "explode":[Vector3(48.6,13.8,34.34),Vector3(31.8,5.216,45.11),34.],
    "frame":[Vector3(45.46,8.35,38.67),Vector3(31.7,3.54,45.61),34.]
}
var base:Node3D
var nodes: Array=[]
var work:String
var contacts:=PackedVector3Array()
func _initialize()->void:
    run.call_deferred()

func run()->void:
    var args:=OS.get_cmdline_user_args()
    work=args[0]
    base=Node3D.new()
    root.add_child(base)
    var data=FileAccess.open(work+"/form.bin",FileAccess.READ)
    for row in JSON.parse_string(FileAccess.get_file_as_string(work+"/form.json")):
        var arr:=PackedVector3Array()
        arr.resize(int(row[4]))
        var values:=data.get_buffer(int(row[4])*12).to_float32_array()
        for j in arr.size():
            arr[j]=Vector3(values[3*j],values[3*j+1],values[3*j+2])
        if row[3]:contacts.append_array(arr)
        if row[2]==0 or args.has("test"): continue
        var mat:=StandardMaterial3D.new()
        var tone:float=row[2]
        mat.albedo_color=Color(tone,tone,tone)
        mat.cull_mode=BaseMaterial3D.CULL_DISABLED
        mat.roughness=1.
        var normal:=PackedVector3Array()
        normal.resize(arr.size())
        for j in range(0,arr.size(),3):
            var n:Vector3=(arr[j+2]-arr[j]).cross(arr[j+1]-arr[j]).normalized()
            for k in 3:normal[j+k]=n
        var mesh:=ArrayMesh.new()
        var raw:=[]
        raw.resize(Mesh.ARRAY_MAX)
        raw[Mesh.ARRAY_VERTEX]=arr
        raw[Mesh.ARRAY_NORMAL]=normal
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,raw)
        var ob:=MeshInstance3D.new()
        ob.mesh=mesh
        ob.material_override=mat
        ob.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
        base.add_child(ob)
        nodes.append([ob,int(row[0]),row[1]])
    if args.has("test"):
        await travel()
        return
    var light:=DirectionalLight3D.new()
    base.add_child(light)
    light.light_energy=1.27
    light.shadow_enabled=true
    light.shadow_bias=.046
    light.shadow_normal_bias=.93
    light.directional_shadow_max_distance=58.
    light.light_angular_distance=.42
    var env:=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color(.73,.743,.761)
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color(.89,.895,.91)
    env.ambient_light_energy=.55
    env.ssao_enabled=true
    env.ssao_radius=.94
    env.ssao_intensity=3.
    env.ssao_power=1.65
    env.ssao_detail=.87
    env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
    env.tonemap_exposure=.72
    var cam:=Camera3D.new()
    cam.environment=env
    base.add_child(cam)
    cam.make_current()
    root.msaa_3d=Viewport.MSAA_2X
    for key in VIEWS:
        if not (args.has(key) or args.has("all")):continue
        var explode:bool=key=="explode"
        for pair in nodes:
            var obj:MeshInstance3D=pair[0]
            var stage:int=pair[1]
            obj.visible=not (explode or key=="frame") or stage>0 and (explode or stage<5 or stage==6 and pair[2]=="Rafter")
            obj.position=Vector3.ZERO
            if explode and stage>0:
                obj.position=Vector3(0,[0.,0.,.61,1.24,1.97,1.97,3.16][stage],0)
                if stage==5:obj.position.x+=1.55
        light.rotation_degrees=Vector3(-53,42,0) if key!="stable" else Vector3(-56,-27,0)
        var v:Array=VIEWS[key]
        cam.position=v[0]
        cam.look_at(v[1])
        cam.fov=v[2]
        for j in 10:await RenderingServer.frame_post_draw
        assert(root.get_texture().get_image().save_jpg(work+"/"+key+".jpg",.94)==OK)
        print(key)
        if key in ["court","arch"]:
            var stamp:=Time.get_ticks_usec()
            for k in 120:await RenderingServer.frame_post_draw
            print("120 frames: ",(Time.get_ticks_usec()-stamp)/120000.," ms")
    quit()

func travel()->void:
    var body:=StaticBody3D.new()
    var shape:=ConcavePolygonShape3D.new()
    shape.backface_collision=true
    shape.set_faces(contacts)
    var hit:=CollisionShape3D.new()
    hit.shape=shape
    body.add_child(hit)
    base.add_child(body)
    var walker=Walker.instantiate()
    walker.automated=true
    base.add_child(walker)
    var path: Array[Vector3]=[]
    for v in JSON.parse_string(FileAccess.get_file_as_string(work+"/walk.json")):
        path.append(Vector3(v[0],v[2],v[1]))
    var fail:=0
    var dt:=1./Engine.physics_ticks_per_second
    for fast in [false,true]:
        for route in [[5,6],[6,5],[0,2,3,4],[3,2,0]]:
            walker.place(path[route[0]]+Vector3.UP*.052,0)
            for k in 12:
                await physics_frame
                walker.step(Vector3.ZERO,false,dt)
            for target in route.slice(1):
                var before:Vector3=walker.position
                var air:=0
                for j in 560:
                    var aim:Vector3=path[target]-walker.position
                    aim.y=0
                    if aim.length()<.084:break
                    var old:Vector3=walker.position
                    await physics_frame
                    walker.step(aim.normalized(),fast,dt)
                    if not walker.is_on_floor():air+=1
                    if old.distance_to(walker.position)<.00001:break
                var ok:bool=walker.position.distance_to(path[target])<.135 and air==0
                if target==4:ok=walker.position.y>3.64 and walker.position.distance_to(before)<.62 and air==0
                if not ok:fail+=1
                print("route ",route," target ",target," run ",fast," air ",air," ",walker.position," ",ok)
    quit(fail)
