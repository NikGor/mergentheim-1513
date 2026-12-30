extends SceneTree

const Camera = preload("res://world/market_lane.gd")
const VIEWS := {
    "toerkel":[Vector3(-76.5,.873158,-167.5),Vector3(-57.7,4.2,-140),34.],
    "court":[Vector3(-61.2,1.078796,-126.6),Vector3(-58.45,1.94,-133.34),52.],
    "approach":[Vector3(-61.2,1.105544,-116.2),Vector3(-57.6,3.9,-133.34),48.],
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
