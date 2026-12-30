extends Node3D
## Локальные U,V. Подземную часть храма закрывает подложка DGM1.
const Surface := preload("res://materials/library.gd")
const PATH := [[5.56,-24.3],[5.60,-20.3],[6.5,-13.6],[15.95,-12.5],[21.4,-12.5],
    [21.5,-15.6],[32.5,-15.6],[33.6,-12.45],[39.55,-12.45],[39.7,-8.25],
    [40.3,-7.55],[44.,-7.55],[47.6,-7.55],[49.35,-5.7],[51.40,-3.3],[51.6,-2.86],
    [51.83,2.9],[49.3,5.75],[47,7.55],[42.6,7.55],[42.55,11.4],[32.8,12.55],[5.3,12.6],
    [2,14.2],[0.2,15],[-2.8,12],[-3.4,0],[-2.5,-12.8],[-1.95,-18.7],
    [.65,-22.3],[5.56,-24.3]]
const VIEWS := {
    "window":[17.53,-16.46,20.42,-10.3,5.1,45.],
    "portals":[11.22,-40.3,11.22,-10.3,3.8,21.],
    "foto01":[18.65,-17.2,21.64,-13.23,3.12,97.],
    "foto08":[43.,-12.65,42.9,-5.35,6.0,79.],
    "foto11":[58.7,-3.95,49.65,-.10,6.32,88.],
    "foto13":[33.87,14.4,32.96,8.36,4.8,80.],
    "foto15":[45.,16.,40.5,9.95,4.2,86.],
    "foto18":[27.85,17.7,27.85,10.3,4.2,72.],
    "elle":[-4.45,-4.58,-1.22,-4.65,1.23,63.],
    "bench":[16.91,-14.10,18.86,-10.65,1.32,46.6],
    "step":[19.16,-15.66,16.25,-10.38,1.86,42.23], "post":[15.61,-13.285,16.005,-10.3,2.22,43.60],
    "street":[8.66,-23.22,6.5,-10.3,5.30,58.72], "market":[7,-38,22,-7,13.3,65.0], "approach":[5.58,-21.6,11.3,-10.3,5.0,66.],
    "portal":[13.9,-17.2,16.9,-10.3,3.10,59.0], "door":[5.35,-14.5,6.6,-10.3,2.16,62.],
    "anna":[20,-19.8,27,-12.8,4.7,66.], "tower":[45,-21,34,-8,13.4,78.],
    "east":[66.,0,44.,0,9.,68.0], "north":[13.5,22.,15.,9.,6.1,62.0],
    "west":[-16,3,0,0,9.3,72.0], "lane":[51.58,-2.9,51.58,2.,2.8,65.]}
var heights: Array = JSON.parse_string(FileAccess.get_file_as_string("res://height.json"))
var blocks: Array[MeshInstance3D] = []
@onready var cam: Camera3D = $Eyes
var dest: String
var surface := Surface.new()


func point(u: float, v: float) -> Vector3:
    var i := floori(u)+26
    var j := floori(v)+48
    var lo := lerpf(heights[j][i],heights[j][i+1],u-floor(u))
    var hi := lerpf(heights[j+1][i],heights[j+1][i+1],u-floor(u))
    return Vector3(u-6.50,lerpf(lo,hi,v-floor(v)),-10.30-v)


func ground() -> void:
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    for v in range(-48,41):
        for u in range(-26,75):
            for d in [Vector2(0,0),Vector2(0,1),Vector2(1,1),Vector2(0,0),Vector2(1,1),Vector2(1,0)]:
                var p := point(u+d.x,v+d.y)
                st.set_uv(Vector2(p.x,-p.z))
                st.set_color(Color(0,0,.13,.62))
                st.add_vertex(p)
    st.generate_normals()
    st.generate_tangents()
    var plane := MeshInstance3D.new()
    plane.mesh=st.commit()
    plane.material_override=surface.materials.MAT_Earth
    add_child(plane)


func _ready() -> void:
    var day: WorldEnvironment=$Day
    var env:=day.environment
    env.sky=load("res://cloudy.tres").sky
    env.background_energy_multiplier=1.24
    env.ambient_light_sky_contribution=0.
    env.ambient_light_color=Color(.921,.953,1.)
    env.ambient_light_energy=.62
    env.tonemap_exposure=.97
    env.ssao_power=1.31
    env.ssao_intensity=1.94
    day.get_node("Sun").light_energy=1.23
    surface.break_repeats()
    for asset in ["Johannes","Chor","TurmAnna","Kirchhof"]:
        var shell: Node3D = load("res://%s.glb"%asset).instantiate()
        add_child(shell)
        if asset=="Chor":shell.position=Vector3(35.,0.,-4.95)
        if asset=="TurmAnna":shell.position=Vector3(20.375,0.,3.7)
        var col := shell.find_child("COL_"+asset) as MeshInstance3D
        if asset!="Kirchhof":
            assert(col!=null)
            col.hide()
            var wall := StaticBody3D.new()
            var shape := CollisionShape3D.new()
            shape.shape=col.mesh.create_trimesh_shape()
            wall.add_child(shape)
            add_child(wall)
            wall.global_transform=col.global_transform
        for lod in 3:
            var mesh := shell.find_child("SM_%s_LOD%d"%[asset,lod]) as MeshInstance3D
            assert(mesh!=null)
            blocks.append(mesh)
            var count := surface.dress(mesh,.03,0.)
            print("LOD ",lod," surfaces ",count)
            assert(count==mesh.mesh.get_surface_count())
            mesh.visible=lod==0
        if asset=="Kirchhof":continue
        var anchor := shell.find_child("ANCHOR_place__tower_watch")
        assert(anchor and anchor.global_position.distance_to(Vector3(31.5,0,-2.05))<.001)
    await get_tree().physics_frame
    await get_tree().physics_frame
    if not verify():
        get_tree().quit(1)
        return
    var args := OS.get_cmdline_user_args()
    if args[0]=="check":
        get_tree().quit()
        return
    dest=args[1]
    ground()
    print(RenderingServer.get_video_adapter_name()," ",get_viewport().size)
    # Обход при работающем свете и тенях. Вдоль восточной стены взгляд вперёд.
    for i in PATH.size()-1:
        var a := Vector2(PATH[i][0],PATH[i][1])
        var b := Vector2(PATH[i+1][0],PATH[i+1][1])
        var n := ceili(a.distance_to(b)/.63)
        for j in n:
            var at := a.lerp(b,float(j)/n)
            cam.position=point(at.x,at.y)+Vector3.UP*1.65
            cam.look_at(Vector3(clampf(at.x-6.5,1.,38.),4.,-10.30))
            await RenderingServer.frame_post_draw
    for key in VIEWS:
        await shot(key,VIEWS[key])
    for lod in [1,2]:
        for i in blocks.size():blocks[i].visible=i%3==lod
        await shot("lod%d"%lod,VIEWS.market)
        if lod==1:
            await shot("window-lod1",VIEWS.window)
            await shot("portals-lod1",VIEWS.portals)
            await shot("tower-lod1",VIEWS.tower)
    print("PASS light / walk")
    get_tree().quit()


func verify() -> bool:
    var body := CapsuleShape3D.new()
    body.radius=.31
    body.height=1.78
    var query := PhysicsShapeQueryParameters3D.new()
    query.shape=body
    var state := get_world_3d().direct_space_state
    var length := 0.
    var steps := 0
    var lift := Vector3.UP*.89
    for i in PATH.size()-1:
        var a := Vector2(PATH[i][0],PATH[i][1])
        var b := Vector2(PATH[i+1][0],PATH[i+1][1])
        length+=a.distance_to(b)
        var count := ceili(a.distance_to(b)/.1)
        for j in count:
            var at := a.lerp(b,float(j)/count)
            var to := a.lerp(b,float(j+1)/count)
            var p := point(at.x,at.y)
            query.transform=Transform3D(Basis.IDENTITY,p+lift)
            query.motion=point(to.x,to.y)-p
            if not state.intersect_shape(query,1).is_empty() or state.cast_motion(query)[0]<.999:
                push_error("Blocked U,V %s"%at)
                return false
            steps+=1
    # Контрольный ход в створку, чтобы отключённая коллизия не дала ложный успех.
    query.transform=Transform3D(Basis.IDENTITY,point(6.50,-11.3)+lift)
    query.motion=Vector3(0,0,-2.0)
    if state.cast_motion(query)[0]>.95:
        push_error("Closed door did not stop capsule")
        return false
    print("PASS walk %.2f m, %d sweeps, door blocks"%[length,steps])
    return true


func shot(key: String, data: Array) -> void:
    # В паре с современной улицей открыть цоколь. В обходе ограда остаётся.
    if key=="foto11":blocks[9].hide()
    cam.position=point(data[0],data[1])+Vector3.UP*1.65
    cam.look_at(Vector3(data[2]-6.5,data[4],-10.3-data[3]))
    cam.fov=data[5]
    for i in 6:await RenderingServer.frame_post_draw
    var image := get_viewport().get_texture().get_image()
    var err := image.save_jpg(dest+"/"+key+".jpg",.91)
    assert(err==OK)
    if key=="foto11":blocks[9].show()
