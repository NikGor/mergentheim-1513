extends SceneTree

const Camera = preload("res://world/market_lane.gd")
const VIEWS := {
    "cemetery":[Vector3(-27.5,1.007686,-103.5),Vector3(-44.39,3.43,-93.35),36.],
    "approach":[Vector3(-34,1.071144,-92.7),Vector3(-40.44,1.45,-92.9),48.],
    "north":[Vector3(-34.8,1.031947,-100.5),Vector3(-44.,1.35,-95.),43.],
}
func _initialize() -> void:
    inspect.call_deferred()


func inspect() -> void:
    var scene := (load("res://world/market_lane.tscn") as PackedScene).instantiate() as Camera
    scene.get_node("Walker").automated = true
    root.add_child(scene)
    scene.get_node("Guide").hide()
    # Проектное солнце на 11 ч. Переносим настройки только в кадре пробы.
    var light := preload("res://world/day.tscn").instantiate() as WorldEnvironment
    (scene.get_node("Day") as WorldEnvironment).environment=light.environment
    scene.sun.hide()
    var sun := light.get_node("Sun") as DirectionalLight3D
    sun.owner=null
    sun.name="SummerSun"
    light.remove_child(sun)
    scene.add_child(sun)
    light.free()
    var direction:=sun.global_basis.z
    assert(direction.distance_to(Vector3(.24475,.84061,.48319))<.0001)
    print("Solar 11 ",direction)
    var cam := Camera3D.new()
    cam.fov = scene.walker.eyes.fov
    cam.far = scene.walker.eyes.far
    scene.add_child(cam)
    cam.make_current()
    var folder := OS.get_cmdline_user_args()[0]
    var views := VIEWS
    for key: String in views:
        cam.position = views[key][0]
        cam.fov=views[key][2]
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
