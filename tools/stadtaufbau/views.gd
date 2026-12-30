extends SceneTree
## Только пробная сборка. Проверяем несколько точек, которых нет в прогулке по дороге к мосту.
const Camera = preload("res://world/market_lane.gd")
const VIEWS := {
    "corn":[Vector3(-139,2.4,52),Vector3(-136.5,4,43)],
    "paving":[Vector3(-3.3,1.65,-3.6),Vector3(-4.3,0,-7.2)],
    "hospital":[Vector3(32,23,-134),Vector3(1,2,-111)],
    "wall":[Vector3(26,3,-216),Vector3(26,5,-237)],
    "gate":[Vector3(34,1.2,-209),Vector3(44,5,-229)],
    "bridge":[Vector3(60,1,-252),Vector3(49,2.5,-236)],
    "seam":[Vector3(50,1,-238),Vector3(54,0,-245)],
}
const WATER := {
    "wachbach":[Vector3(-316.5,5.11,122.91),Vector3(-310.6,2.0,117.7)],
    "runoff":[Vector3(40,1.3,-253),Vector3(43,-4,-248)],
}


func _initialize() -> void:
    inspect.call_deferred()


func inspect() -> void:
    var scene := (load("res://world/market_lane.tscn") as PackedScene).instantiate() as Camera
    scene.get_node("Walker").automated = true
    root.add_child(scene)
    scene.get_node("Guide").hide()
    var cam := Camera3D.new()
    cam.fov = scene.walker.eyes.fov
    cam.far = scene.walker.eyes.far
    scene.add_child(cam)
    cam.make_current()
    var folder := OS.get_cmdline_user_args()[0]
    var views := WATER if scene.city.roots.has("gruen_stream") else VIEWS
    for key: String in views:
        cam.position = views[key][0]
        cam.look_at(views[key][1])
        cam.reset_physics_interpolation()
        for i in 12:
            await RenderingServer.frame_post_draw
        var image := root.get_texture().get_image()
        if image.save_jpg(folder.path_join(key+".jpg"),.90) != OK:
            quit(1)
            return
    print("Снято точек ",views.size())
    quit()
