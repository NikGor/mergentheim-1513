extends "res://detail.gd"
## Один и тот же свет и положение камеры до и после. Меняется только вид двух тел.
func inspect() -> void:
    await setup_day()
    var folder := dest.get_base_dir()
    var data : Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("chapel.json")))
    var document := GLTFDocument.new()
    var state := GLTFState.new()
    assert(document.append_from_file(folder.path_join("chapel.glb"),state)==OK)
    var form := document.generate_scene(state) as Node3D
    world.add_child(form)
    for item: MeshInstance3D in form.find_children("*","MeshInstance3D",true,false):
        var mat := StandardMaterial3D.new()
        var gray := .76
        if "Roof" in item.name:
            gray=.52
        elif "Cap" in item.name:
            gray=.65
        elif "Reveal" in item.name:
            gray=.62
        elif "Recess" in item.name:
            gray=.27
        mat.albedo_color=Color(gray,gray,gray)
        mat.roughness=1.
        item.material_override=mat
    for key: String in data.views:
        var shot: Array = data.views[key]
        var raw: Array = shot[0]
        var focus: Array = shot[1]
        var p:=Vector3(raw[0],raw[1],raw[2])
        var target:=Vector3(focus[0],focus[1],focus[2])
        assert(absf(p.y-floor_at(p)-1.65)<.001)
        for show_form in [false,true]:
            world.city.roots.schlosskapelle.visible=not show_form
            world.city.roots.southeast.visible=not show_form
            form.visible=show_form
            await photo(key+("_form" if show_form else "_before"),p,target,shot[2])
        # Боковое движение в обе стороны вокруг точки съёмки.
        for i in 45:
            var eye:=p+cam.global_basis.x*(sin(i*TAU/44.)*1.35)
            eye.y=floor_at(eye)+1.65
            cam.position=eye
            cam.look_at(target)
            await RenderingServer.frame_post_draw
            if i==11 or i==33:
                await photo(key+str(i),eye,target,shot[2])
    quit(1 if failed else 0)
