extends SceneTree

const Camera = preload("res://world/market_lane.gd")
const VIEWS := {
    "castle":[Vector3(154.5,1.913397,-41.5),Vector3(143.033,6.201,-61.966),37.],
    "approach":[Vector3(154.93274,1.996445,-57.84947),Vector3(147.287,3.661,-61.721),46.],
    "corner":[Vector3(152.94713,2.016424,-53.13551),Vector3(144.962,5.821,-60.649),64.],
    "seam":[Vector3(141.38284,2.551664,-56.51598),Vector3(141.257,2.831,-58.512),58.],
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
    # От шва к точке у замка. Глаз над рельефом по профилю SM_Boden_Stadt.
    var heights: Array[float]=[2.552,2.623,2.695,2.709,2.652,2.535,2.350,2.181,2.047,1.913]
    var start:Vector3=views.seam[0]
    var end:Vector3=views.castle[0]
    var target:Vector3=views.seam[1]
    cam.fov=65
    for frame in 100:
        var t:=frame/99.
        var j:=mini(8,floori(t*9))
        cam.position=start.lerp(end,t)
        cam.position.y=lerpf(heights[j],heights[j+1],t*9-j)
        cam.look_at(target.lerp(views.castle[1],t))
        await RenderingServer.frame_post_draw
        if frame%11==0:
            var path:=folder.path_join("retreat%02d.jpg"%frame)
            if root.get_texture().get_image().save_jpg(path,.82)!=OK:
                quit(1)
                return
    print("Снято точек ",views.size())
    quit()
