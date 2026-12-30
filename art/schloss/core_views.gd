extends "res://detail.gd"
## Сравнение силуэта в двух проходах в отдельной копии. Камера стоит на COL.
func inspect() -> void:
    await setup_day()
    var models := {}
    for key in ["palas","keep","southeast","schlosskapelle","northeast","north"]:
        var trial := dest.path_join("../"+key+".glb").simplify_path()
        var doc := GLTFDocument.new()
        var state := GLTFState.new()
        assert(doc.append_from_file(trial,state)==OK)
        var model := doc.generate_scene(state) as Node3D
        world.add_child(model)
        world.city.roots["bergfried" if key=="keep" else key].hide()
        models[key] = model
    var views := {
        "gate":[Vector3(182.1,0,-86.6),Vector3(191,10,-61),49.],
        "street":[Vector3(30,0,-3.3),Vector3(188.4,11,-21),26.],
        "court":[Vector3(220.76,0,-48.11),Vector3(199.44,15.95,-35.28),82.],
        "keep":[Vector3(222,0,-42),Vector3(201.8,14,-45),68.],
        "hall":[Vector3(204.85,0,-41.45),Vector3(214.3,10.8,-17),50.],
        "outer":[Vector3(189,0,24),Vector3(204,11.8,-3),48.],
        "entry":[Vector3(214.7,0,-26.5),Vector3(205,13.8,-49),60.]}
    for key in views:
        var eye: Vector3 = views[key][0]
        eye.y = floor_at(eye)+1.65
        await photo(key,eye,views[key][1],views[key][2])
        if key in ["gate","street","court","hall","entry"]:
            var marker := StandardMaterial3D.new()
            marker.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
            marker.albedo_color = Color(1.,0.,1.)
            var parts := ["keep","palas"]
            if key=="street":
                parts.append("roof")
            for part in parts:
                var meshes: Array[Node] = models["palas" if part=="roof" else part].find_children("*","MeshInstance3D",true,false)
                assert(not meshes.is_empty())
                for mesh: MeshInstance3D in meshes:
                    if part=="roof":
                        for j in mesh.mesh.get_surface_count():
                            if mesh.mesh.surface_get_material(j).resource_name=="MAT_Tile":
                                mesh.set_surface_override_material(j,marker)
                    else:
                        mesh.material_override = marker
                for j in 3:
                    await RenderingServer.frame_post_draw
                var image := root.get_texture().get_image()
                var count := 0
                for y in image.get_height():
                    for x in image.get_width():
                        var color := image.get_pixel(x,y)
                        if color.r>.52 and color.b>.52 and color.g<.30:
                            count += 1
                print(key," ",part," видимые пиксели ",count)
                for mesh: MeshInstance3D in meshes:
                    mesh.material_override = null
                    for j in mesh.mesh.get_surface_count():
                        mesh.set_surface_override_material(j,null)
    quit(1 if failed else 0)
