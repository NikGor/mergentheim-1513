extends SceneTree

const Camera = preload("res://world/market_lane.gd")
const VIEWS := {
    "street": [Vector3(-139,1.995755,-33.5),Vector3(-130,6.45,-44),69.],
    "orchard": [Vector3(-115,1.765276,-73),Vector3(-118.4,5.75,-53),66.],
    "tower": [Vector3(-134,1.97,-34.2),Vector3(-133,5.2,-42),59.],
    "gate": [Vector3(-117.5,1.90,-36.8),Vector3(-117.5,2.77,-46),65.],
    "press": [Vector3(-118.68,1.815,-64.7),Vector3(-124,1.98,-62.65),56.],
    "screw": [Vector3(-122.61,1.83,-64.14),Vector3(-126.52,1.79,-63.9),58.],
    "chapel": [Vector3(-108,1.82,-34.36),Vector3(-104,5.66,-42),68.],
    "cellar": [Vector3(-111.4,1.79,-62.8),Vector3(-103.9,2.21,-57.99),52.],
    "lime": [Vector3(-110.18,1.93,-37.69), Vector3(-105.61,2.1,-41.41),54.],
    "track": [Vector3(-117.8,1.88,-37.47), Vector3(-117.5,.51,-42.7),54.],
    "relief": [Vector3(-125.13,5.63,-40.06),Vector3(-121.68,6.12,-41.77),47.],
    "tiles": [Vector3(-113.4,18.42,-36.74),Vector3(-128.42,8.94,-46.47),55.],
    "front": [Vector3(-116.3,1.919,-33.5),Vector3(-111.6,4.35,-42.4),70.],
    "plan": [Vector3(-114,41,-78),Vector3(-117,0,-53),45.],
}

func _initialize() -> void:
    run.call_deferred()

func run() -> void:
    var scene := (load("res://world/market_lane.tscn") as PackedScene).instantiate() as Camera
    scene.get_node("Walker").automated = true
    root.add_child(scene)
    scene.get_node("Guide").hide()
    scene.get_node("UI").hide()
    var cam := Camera3D.new()
    scene.add_child(cam)
    cam.make_current()
    var folder := OS.get_cmdline_user_args()[0]
    assert(scene.city.errors.is_empty())
    for key in ["schoental_gate","schoental_press","schoental_chapel","muehlwehr"]:
        assert(scene.city.roots.has(key))
    cam.far=400.
    for key in VIEWS:
        var v: Array = VIEWS[key]
        cam.position = v[0]
        cam.look_at(v[1])
        cam.fov = v[2]
        cam.reset_physics_interpolation()
        for i in 12:
            await RenderingServer.frame_post_draw
        assert(root.get_texture().get_image().save_jpg(folder.path_join(key+".jpg"),.95)==OK)
    if OS.get_cmdline_user_args().has("motion"):
        cam.fov=65.
        for i in 95:
            var t := i/94.
            cam.position = Vector3(-117.5,1.88,-37).lerp(Vector3(-117.5,1.81,-64),t)
            cam.look_at(Vector3(-117.5,2.14,-47-23*t).lerp(Vector3(-126.62,2.27,-63.9),smoothstep(.59,1.,t)))
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if i%10==0 or i==94:
                assert(root.get_texture().get_image().save_jpg(folder.path_join("walk%02d.jpg"%i),.82)==OK)
        # Дальность проверяем отдельно от соседних домов.
        for child in scene.get_children():
            if child is Node3D and child != cam and not child is Light3D and child.name not in ["schoental_gate","schoental_chapel","schoental_press","muehlwehr"]:
                child.hide()
        cam.fov=38.
        for i in 83:
            var dist:= 25.+1.89*i
            cam.position=Vector3(-129.4,6.+dist*.155,-48.+dist)
            cam.look_at(Vector3(-118.,6.25,-48.))
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if i in [0,6,9,13,16,56,60,64,68,71,82]:
                assert(root.get_texture().get_image().save_jpg(folder.path_join("lod%02d.jpg"%i),.85)==OK)
        print("Walk 95 LOD 83")
    print("K3 OK")
    quit()
