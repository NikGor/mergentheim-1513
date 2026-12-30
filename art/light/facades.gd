extends SceneTree

## Private project only. Keep the 1920 × 1080 render independent of desktop scaling.
## The preview uses its own sunlight intensity and the balanced shadow filter.

func _initialize() -> void:
    call_deferred("run")


func run() -> void:
    var view = SubViewport.new()
    root.add_child(view)
    view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    view.size = Vector2i(1920,1080)
    view.msaa_3d = Viewport.MSAA_2X
    var lib = load("res://materials/library.gd").new()
    var env = load("res://afternoon.tscn").instantiate()
    view.add_child(env)
    var sun = env.get_node("Sun")
    sun.light_energy = 2.9
    RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
    var cam = Camera3D.new()
    view.add_child(cam)
    cam.fov = 48
    var tag := "final" if OS.get_cmdline_user_args().is_empty() else OS.get_cmdline_user_args()[0].validate_filename()
    print(RenderingServer.get_video_adapter_name(),view.size)
    for id in ["rush","ochsenwirt","o13_detail","wall8"]:
        var house = wall() if id=="wall8" else load("res://"+id+".glb").instantiate()
        view.add_child(house)
        for obj in house.find_children("*","MeshInstance3D", true, false):
            obj.visible = obj.name.ends_with("LOD0")
            if obj.visible:
                print(obj.name," ",lib.dress(obj,0,0))
        var y = 3.2 if id in ["rush","wall8"] else (5.8 if id=="o13_detail" else 4.65)
        for shot in ["front","shadow","near"]:
            sun.rotation_degrees.y = 116 if shot=="shadow" else -66
            cam.position = Vector3(0,1.65,12) if shot!="near" else Vector3(.7,1.65,4)
            cam.look_at(Vector3(0, y if shot!="near" else 3.3,0))
            for i in 45: await RenderingServer.frame_post_draw
            view.get_texture().get_image().save_jpg(ProjectSettings.globalize_path("res://../"+tag+"-"+id+"-"+shot+".jpg"),.97)
        if id == "rush":
            await shadow_edges(view, cam, tag)
        var times = []
        var prev = Time.get_ticks_usec()
        for i in 420:
            var x = 1.8*sin(i*TAU/210)
            cam.position = Vector3(x,1.65,8+4*cos(i*TAU/210))
            cam.look_at(Vector3(0,y,0))
            await RenderingServer.frame_post_draw
            var now = Time.get_ticks_usec()
            if i>=60: times.append((now-prev)*.001)
            prev = now
        if tag=="final":
            for i in 201:
                var t := i/200.0
                cam.position = Vector3(.7*t,1.65,12-10*t)
                cam.look_at(Vector3(.25*t,lerpf(y,3.15,t),0))
                await RenderingServer.frame_post_draw
                if i%20 == 0:
                    var path := ProjectSettings.globalize_path("res://../walk-"+id+str(i)+".jpg")
                    view.get_texture().get_image().save_jpg(path,.85)
        times.sort()
        print(tag," ",id," ",times[180]," ",times[342]," ",times[-1])
        house.free()
    quit()


func shadow_edges(view: SubViewport, cam: Camera3D, tag: String) -> void:
    cam.position = Vector3(.7,1.65,2)
    cam.look_at(Vector3(.25,3.15,0))
    for i in 30:
        await RenderingServer.frame_post_draw
    var prefix := ProjectSettings.globalize_path("res://../"+tag+"-rush-")
    view.get_texture().get_image().save_jpg(prefix+"beam.jpg", .99)
    var ground := MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size = Vector2(70,70)
    ground.mesh = plane
    view.add_child(ground)
    cam.position = Vector3(9,1.65,1)
    cam.look_at(Vector3(7,0,-4))
    for i in 30:
        await RenderingServer.frame_post_draw
    view.get_texture().get_image().save_jpg(prefix+"soil.jpg", .99)
    ground.free()


func wall(wide := false) -> Node3D:
    var node := Node3D.new()
    for row in 2:
        var st := SurfaceTool.new()
        st.begin(Mesh.PRIMITIVE_TRIANGLES)
        var mat := StandardMaterial3D.new()
        mat.resource_name = ["MAT_Clay","MAT_Lime"][row]
        st.set_material(mat)
        var count := 1 if wide else 6
        for i in count:
            for corner in [Vector2(0,0),Vector2(0,1),Vector2(1,1),Vector2(1,1),Vector2(1,0),Vector2(0,0)]:
                var p := Vector2(-4+i*8./count+corner.x*(8./count-.023), row*2.7+corner.y*2.67)
                st.set_uv(Vector2(p.x,1-p.y))
                st.set_color(Color(.30 if corner.y==0 else .03,0,.12 if corner.y==0 else 0.,.65))
                st.set_normal(Vector3.BACK)
                st.add_vertex(Vector3(p.x,p.y,0))
        st.generate_tangents()
        var obj := MeshInstance3D.new()
        obj.name = "Wall%d_LOD0"%row
        obj.mesh = st.commit()
        node.add_child(obj)
    return node
