extends SceneTree

const BANK := "res://assets/city/materials/"
var folder := OS.get_cmdline_user_args()[0]
var camera := Camera3D.new()
var skin: ShaderMaterial
var lib = load(BANK+"library.gd").new(false)


func _initialize() -> void:
    run.call_deferred()


func wall(parts: Dictionary) -> MeshInstance3D:
    var node := MeshInstance3D.new()
    var mesh := ArrayMesh.new()
    node.mesh = mesh
    node.visible = false
    root.add_child(node)
    for key: String in parts:
        var data: Array = parts[key]
        var p := PackedVector3Array()
        var n := PackedVector3Array()
        var t := PackedFloat32Array()
        var uv := PackedVector2Array()
        var piece := PackedVector2Array()
        var wear := PackedColorArray()
        for v: Array in data:
            p.append(Vector3(v[0],v[1],v[2]))
            uv.append(Vector2(v[3],v[4]))
            wear.append(Color(v[5],v[6],v[7],v[8]))
            piece.append(Vector2(1.,-1.-.98*v[9]) if key=="Skin" else Vector2(v[9],-1.))
        for j in range(0,p.size(),3):
            var normal := (p[j+2]-p[j]).cross(p[j+1]-p[j]).normalized()
            var tangent := Vector3.RIGHT if absf(normal.z)>.9 else Vector3.BACK
            for k in 3:
                n.append(normal)
                t.append_array(PackedFloat32Array([tangent.x,tangent.y,tangent.z,-1.]))
        var a := []
        a.resize(Mesh.ARRAY_MAX)
        a[Mesh.ARRAY_VERTEX] = p
        a[Mesh.ARRAY_NORMAL] = n
        a[Mesh.ARRAY_TANGENT] = t
        a[Mesh.ARRAY_COLOR] = wear
        a[Mesh.ARRAY_TEX_UV] = uv
        a[Mesh.ARRAY_TEX_UV2] = piece
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
        mesh.surface_set_material(mesh.get_surface_count()-1,skin if key=="Skin" else lib.materials["MAT_"+key])
    if not parts.has("Skin"):
        var dressed: int = lib.dress(node,1.,0.)
        assert(dressed == parts.size())
    return node


func run() -> void:
    root.size = Vector2i(1920,1080)
    var day: WorldEnvironment = load("res://vorschau/day.tscn").instantiate()
    day.environment = load("res://vorschau/cloudy.tres")
    day.get_node("Sun").light_energy = 1.23
    day.environment.background_energy_multiplier = 1.24
    day.environment.ambient_light_color = Color(.921,.953,1.)
    day.environment.ambient_light_energy = .62
    day.environment.ssao_radius = .48
    day.environment.ssao_intensity = 4.5
    day.environment.ssao_power = 2.4
    root.add_child(day)
    var ground := MeshInstance3D.new()
    var floor_mesh := PlaneMesh.new()
    floor_mesh.size = Vector2(100,100)
    var earth := StandardMaterial3D.new()
    earth.albedo_color = Color(.47,.42,.36)
    floor_mesh.material = earth
    ground.mesh = floor_mesh
    root.add_child(ground)
    camera.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
    root.add_child(camera)
    camera.fov = 45
    skin = lib.materials["MAT_Lime_Rubble"]
    var data: Array = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("wall.json")))
    var rid := root.get_viewport_rid()
    var bench := OS.get_cmdline_user_args().has("bench")
    RenderingServer.viewport_set_measure_render_time(rid,true)
    for lod in 3:
        var pair := [wall(data[lod].old),wall(data[lod].single)]
        for distance in [2,15]:
            var target := Vector3(3.,1.38 if distance==2 else 2.,0.)
            for variant in ([0,1,1,0,1,0,0,1] if bench else [0,1]):
                var values := PackedFloat64Array()
                pair[variant].visible = true
                var count := 240 if bench else 41
                for j in range(-60,count):
                    var x := maxf(j,0.)/(count-1.)-.5
                    camera.position = target+Vector3(x*1.6+.58,.18,distance)
                    camera.look_at(target+Vector3(x*.6,0,0))
                    await RenderingServer.frame_post_draw
                    if j<0: continue
                    if bench:
                        values.append(RenderingServer.viewport_get_measured_render_time_gpu(rid))
                    elif j%20==0:
                        var name := "wall_%d_%d_%d_%d.jpg"%[lod,distance,variant,j]
                        var img := root.get_texture().get_image()
                        print(name," ",img.get_size())
                        img.save_jpg(folder.path_join(name),.97)
                if bench:
                    print("GPU ",lod," ",distance," ",variant," ",JSON.stringify(values))
                pair[variant].visible = false
        for node in pair:
            node.queue_free()
    quit()
