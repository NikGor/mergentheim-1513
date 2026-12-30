extends SceneTree

func _initialize() -> void:
    var scene := load("res://cube.glb") as PackedScene
    var cube := scene.instantiate()
    var instance := cube.find_child("SM_Probe_Cube", true, false) as MeshInstance3D
    var mesh := instance.mesh
    var name_in := mesh.surface_get_material(0).resource_name
    var a := mesh.surface_get_arrays(0)
    var vertices: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
    var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
    var piece: PackedVector2Array = a[Mesh.ARRAY_TEX_UV2]
    var normal: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
    var colors: PackedColorArray = a[Mesh.ARRAY_COLOR]
    var err := Vector4.ZERO
    var uv_error := 0.0
    var replaced := StandardMaterial3D.new()
    var lookup := {"MAT_Oak_Old": replaced}
    if name_in in lookup:
        instance.set_surface_override_material(0, lookup[name_in])
    print("CUBE ", name_in, " ", mesh.get_aabb(), " UV ", uv.size(), " RGBA ", colors.size())
    if colors.size() == vertices.size() and uv.size() == vertices.size() and piece.size() == uv.size():
        for i in vertices.size():
            var p := vertices[i]
            var x := p.x + 0.5
            var y := -p.z + 0.5
            var z := p.y + 0.5
            var target := Vector2(y if absf(normal[i].x) > 0.5 else x,
                1.0 - (y if absf(normal[i].y) > 0.5 else z))
            uv_error = maxf(uv_error, uv[i].distance_to(target))
            var tag := Vector2(.83, -3.25 if absf(normal[i].x) > .5 else -1.25)
            uv_error = maxf(uv_error, piece[i].distance_to(tag))
            var c := colors[i]
            var expected := Vector4(x*0.75, y*0.5, z*0.25, (x + 2*y + 4*z)/7)
            err = err.max((Vector4(c.r, c.g, c.b, c.a) - expected).abs())
        print("UV and Piece error ", uv_error, " RGBA max errors ", err)
    else:
        err = Vector4.ONE
    var success := (vertices.size() == 24 and mesh.get_aabb().size.is_equal_approx(Vector3.ONE)
        and instance.get_active_material(0) == replaced and uv_error < 0.0001
        and err.length_squared() < 4.0/255/255 and err[err.max_axis_index()] <= 1.0/255)
    cube.free()
    print("PASS cube" if success else "FAIL cube")
    quit(0 if success else 1)
