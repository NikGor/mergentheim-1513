extends SceneTree

const Camera = preload("res://world/market_lane.gd")
const VIEWS := {
    "west": [Vector3(15,1.197182,-85),Vector3(30,4.63,-85),54.],
    "approach": [Vector3(23.5,.91449,-113.5),Vector3(31,4.75,-95),54.],
    "doors": [Vector3(21.55,1.195,-87.99),Vector3(30.87,1.62,-89.10),61.],
    "mullion": [Vector3(27.57,5.82,-93.99),Vector3(31.07,5.88,-92.94),44.],
    "yard": [Vector3(32.76,8.52,-110.9),Vector3(37.18,.88,-100.72),51.],
    "entry": [Vector3(40.13,.913,-110.10),Vector3(35.22,1.24,-101.48),49.],
    "cellar": [Vector3(35.9,.981,-103.7),Vector3(35.1,.68,-97),51.],
    "guard": [Vector3(38.16,.83,-106.50),Vector3(38.57,-.15,-104.44),48.],
    "verge": [Vector3(26.65,7.50,-102.27),Vector3(32.76,8.52,-97.19),32.],
    "doorstep": [Vector3(25.89,1.19,-85.51),Vector3(30.23,1.08,-84.60),58.],
    "work": [Vector3(42.81,1.018,-99.45),Vector3(37.4,.74,-98.07),49.],
    "rear": [Vector3(48,17.4,-73),Vector3(37,5.51,-85),61.],
}

func _initialize() -> void:
    inspect.call_deferred()

func inspect() -> void:
    var scene := (load("res://world/market_lane.tscn") as PackedScene).instantiate() as Camera
    scene.get_node("Walker").automated = true
    root.add_child(scene)
    scene.get_node("Guide").hide()
    scene.get_node("UI").hide()
    var folder := OS.get_cmdline_user_args()[0]
    var house := scene.city.roots["johanniter"] as Node3D
    assert(house != null and scene.city.errors.is_empty())
    var cam := Camera3D.new()
    cam.far = scene.walker.eyes.far
    scene.add_child(cam)
    cam.make_current()
    if OS.get_cmdline_user_args().has("distances"):
        for i in 3:
            var piece := house.get_node("SM_Johanniter_LOD%d"%i) as MeshInstance3D
            var age: Vector4 = piece.get_instance_shader_parameter("building_age")
            print("Age ",age," LOD ",i," start ",piece.visibility_range_begin)
            assert(age.y==1. and age.w==1.)
            var lime_age: float = piece.get_instance_shader_parameter("lime_age")
            print("Lime ",lime_age)
            assert(is_equal_approx(lime_age,.25))
            var coats := 0
            for slot in piece.mesh.get_surface_count():
                if piece.mesh.surface_get_material(slot).resource_name == "MAT_Lime_Rubble":
                    var coat := piece.get_surface_override_material(slot) as ShaderMaterial
                    assert(coat != null and coat.shader.resource_path.ends_with("/peel.gdshader"))
                    assert(coat.get_shader_parameter("stone_height") != null)
                    coats += 1
            assert(coats == 1)
            print("Common coat verified on LOD ",i)
        for child in scene.get_children():
            if child is Node3D and child != scene.town and child != house and child != cam and not child is Light3D:
                child.hide()
        for part in scene.town.get_children():
            if part is MeshInstance3D and part.name != "SM_Boden_Stadt":
                part.hide()
        for v in [["trim",Vector3(28.6,9.43,-70.77),Vector3(30.60,9.45,-73.72),28.],
                  ["eaves",Vector3(27.6,9.9,-72.2),Vector3(30.5,9.44,-73.72),29.],
                  ["angle",Vector3(29.35,8.35,-70.82),Vector3(29.47,8.15,-73.82),26.]]:
            cam.position=v[1]
            cam.fov=v[3]
            cam.look_at(v[2])
            for i in 6:
                await RenderingServer.frame_post_draw
            assert(root.get_texture().get_image().save_jpg(folder.path_join(v[0]+".jpg"),.96)==OK)
        cam.far=400.
        cam.fov=38.
        for frame in 81:
            var d:=28.+frame*1.86
            cam.position=Vector3(32.-d,7.+d*.126,-87.)
            cam.look_at(Vector3(34.,5.,-88.))
            await RenderingServer.frame_post_draw
            if frame in [0,6,12,30,57,65,73,80]:
                assert(root.get_texture().get_image().save_jpg(folder.path_join("lod%02d.jpg"%frame),.9)==OK)
        print("LOD pass")
        quit()
        return
    if OS.get_cmdline_user_args().has("match"):
        # Сохранить только дом и исходный рельеф. Соседи перекрывают точку сегодняшнего снимка.
        for child in scene.get_children():
            if child is Node3D and child != scene.town and child != house and child != cam and not child is Light3D:
                child.hide()
        for part in scene.town.get_children():
            if part is MeshInstance3D and part.name != "SM_Boden_Stadt":
                part.hide()
        cam.position=Vector3(19.982024,1.012366,-68.694659)
        cam.fov=87.710835
        cam.look_at(cam.position+Vector3(.751790,.136305,-.645161))
        cam.rotate_object_local(Vector3.BACK,-.00157626)
        cam.reset_physics_interpolation()
        for i in 12:
            await RenderingServer.frame_post_draw
        assert(root.get_texture().get_image().save_jpg(folder.path_join("match.jpg"),.97)==OK)
        print("Match OK")
        quit()
        return
    for key: String in VIEWS:
        cam.position = VIEWS[key][0]
        cam.fov = VIEWS[key][2]
        cam.look_at(VIEWS[key][1])
        cam.reset_physics_interpolation()
        for i in 12:
            await RenderingServer.frame_post_draw
        var image := root.get_texture().get_image()
        if image.save_jpg(folder.path_join(key+".jpg"),.95) != OK:
            quit(1)
            return
    for frame in 76:
        var t := frame/75.
        cam.fov = 61
        cam.position = Vector3(24.64,1.09,-97.58).lerp(Vector3(23.48,1.17,-79.2),t)
        cam.look_at(Vector3(31,2.48,-94).lerp(Vector3(30,3.54,-82),t))
        await RenderingServer.frame_post_draw
        if frame%15 == 0:
            var path := folder.path_join("walk%02d.jpg"%frame)
            if root.get_texture().get_image().save_jpg(path,.82) != OK:
                quit(1)
                return
    # Отдельный проход сквозь раскрытые створки с уровнем глаз над двором.
    for frame in 64:
        var t := frame/63.
        if t < .58:
            cam.position=Vector3(40.0,.925,-109.478).lerp(Vector3(36.40966,.994,-103.761),t/.58)
        else:
            cam.position=Vector3(36.40966,.994,-103.761).lerp(Vector3(35.3,1.04,-99.64),(t-.58)/.42)
        cam.look_at(Vector3(35.05,1.65-1.42*t,-97.))
        await RenderingServer.frame_post_draw
        if frame%9 == 0:
            var path := folder.path_join("drive%02d.jpg"%frame)
            assert(root.get_texture().get_image().save_jpg(path,.82)==OK)
    print("Views ",VIEWS.size(),". Motion 140 frames")
    quit()
