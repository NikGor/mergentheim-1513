extends SceneTree

## Run with --script roofs.gd -- before|after in a private preview copy.
## Place afternoon.tscn beside vorschau/cloudy.tres. No changes to the GLBs.
func _initialize() -> void:
    call_deferred("run")


func run() -> void:
    var view := SubViewport.new()
    root.add_child(view)
    view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    view.size = Vector2i(1920,1080)
    view.msaa_3d = Viewport.MSAA_2X
    var lib = load("res://assets/city/materials/library.gd").new()
    var env = load("res://vorschau/afternoon.tscn").instantiate()
    view.add_child(env)
    env.get_node("Sun").light_energy = 2.9
    env.get_node("Sun").rotation_degrees.y = 66
    RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
    var cam := Camera3D.new()
    view.add_child(cam)
    cam.fov = 48
    var tag := OS.get_cmdline_user_args()[0].validate_filename()
    for id in ["rush","ochsenwirt","o13_detail","gate_north","shingle","slope"]:
        if id=="shingle" and not lib.materials.has("MAT_Shingle"): continue
        var house: Node3D
        var look := Vector3.ZERO
        var direction := Vector3.RIGHT
        if id == "slope":
            house = sample_slope(lib)
            direction = Vector3(.8,.6,0.)
        else:
            var file: String = "rush" if id=="shingle" else id
            house = load("res://assets/city/"+file+".glb").instantiate()
            for obj in house.find_children("*","MeshInstance3D", true, false):
                obj.visible = obj.name.ends_with("LOD0")
                if not obj.visible: continue
                lib.dress(obj,0,0)
                for i in obj.mesh.get_surface_count():
                    if obj.mesh.surface_get_material(i).resource_name != "MAT_Tile": continue
                    if id=="shingle":
                        obj.set_surface_override_material(i, lib.materials["MAT_Shingle"])
                    var a = obj.mesh.surface_get_arrays(i)
                    var size := 0.
                    var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
                    var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
                    for t in range(0,ix.size(),3):
                        var p := v[ix[t]]
                        var q := v[ix[t+1]]
                        var r := v[ix[t+2]]
                        var n := (r-p).cross(q-p)
                        if n.x < .45*n.length() or n.y < .2*n.length() or n.length() <= size: continue
                        direction = n.normalized()
                        size = n.length()
                        look = (p.min(q).min(r)+p.max(q).max(r))*.5
        view.add_child(house)
        print(id," ",look," ",direction)
        for d in [8,25]:
            cam.position = look+direction*d
            cam.look_at(look)
            for i in 12: await RenderingServer.frame_post_draw
            var name := "res://../%s-%s-%d.jpg" % [tag,id,d]
            view.get_texture().get_image().save_jpg(ProjectSettings.globalize_path(name),.98)
        house.free()
    quit()


func sample_slope(lib: RefCounted) -> MeshInstance3D:
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    # Synthetic Wear for a wet valley, a sooty run below a flue and a repair.
    for x in 60:
        for y in 40:
            var age := .03 if x in range(12,21) and y in range(16,22) else .62
            for corner in [Vector2.ZERO, Vector2.DOWN, Vector2.ONE, Vector2.ZERO, Vector2.ONE, Vector2.RIGHT]:
                var uv: Vector2 = (Vector2(x,y)+corner)*.2
                var wet := .74*(1.-smoothstep(0.,.75,absf(uv.x-2.-uv.y*.43)))
                var soot := .62*(1.-smoothstep(.15,.64,absf(uv.x-7.5)))*smoothstep(.9,1.3,uv.y)*(1.-smoothstep(1.4,4.,uv.y))
                st.set_uv(uv)
                st.set_color(Color(0,soot,wet,age))
                st.set_normal(Vector3(.8,.6,0.))
                st.set_tangent(Plane(0,0,1,1))
                st.add_vertex(Vector3(.6*(uv.y-4),.8*(4-uv.y),uv.x-6))
    st.set_material(lib.materials["MAT_Tile"])
    var obj := MeshInstance3D.new()
    obj.mesh = st.commit()
    obj.set_instance_shader_parameter("roof_profile",Vector3(-3.2,0.,0.))
    return obj
