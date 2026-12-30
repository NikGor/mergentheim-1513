extends SceneTree

const Market = preload("res://world/market_lane.gd")
const VIEWS := {
    "street": [Vector3(-3.3,-12.1,1.66),Vector3(-.25,0,4.87),49.],
    "smith": [Vector3(2.34,-12.44,1.645),Vector3(-.18,0,4.76),49.],
    "both": [Vector3(-3.7,-12.58,1.64),Vector3(-2.01,0,4.76),50.],
    "gear": [Vector3(-1.11,-5.189,1.63),Vector3(.022,0,1.515),46.],
    "display": [Vector3(-1.83,-2.62,1.63),Vector3(-2.089,.168,1.628),40.],
    "stone": [Vector3(1.028,-3.24,1.64),Vector3(1.957,-.81,.85),45.],
    "rest": [Vector3(3.984,-3.616,1.54),Vector3(2.156,-.61,1.067),47.],
    "hip": [Vector3(-5.327,-6.451,11.94),Vector3(-.77,3.8,7.44),47.],
    "room": [Vector3(-2.7,-4.68,1.65),Vector3(.27,.1,3.865),47.],
    "streetlight": [Vector3(-4.46,-11.78,1.686),Vector3(-.37,.11,4.792),49.],
    "tools": [Vector3(-.44,-5.395,1.67),Vector3(-.138,-.51,1.511),48.],
    "bladebench": [Vector3(-1.658,-5.843,1.66),Vector3(-.2,-.77,1.559),45.],
    "smithy": [Vector3(-5.21,-11.82,1.65),Vector3(-.25,.19,4.76),50.],
    "face": [Vector3(-3.48,-12.47,1.651),Vector3(-.12,0,4.582),48.],
    "bench": [Vector3(1.37,-3.501,1.65),Vector3(2.136,-.84,.884),42.],
    "work": [Vector3(-1.97,-6.016,1.666),Vector3(.013,-.367,1.578),42.],
    "door": [Vector3(.17,-2.747,1.58),Vector3(-.019,-.047,1.11),56.],
    "back": [Vector3(-3.,29.251,1.67),Vector3(-1.22,17.1,4.778),51.],
    "counter": [Vector3(-3.86,-3.22,1.636),Vector3(-1.96,.14,1.49),46.]
}

func _initialize() -> void:
    run.call_deferred()

func local_point(v: Vector3) -> Vector3:
    return Vector3(v.x,v.z,-v.y)

func run() -> void:
    var scene := (load("res://world/market_lane.tscn") as PackedScene).instantiate() as Market
    scene.get_node("Walker").automated = true
    root.add_child(scene)
    scene.get_node("Guide").hide()
    scene.get_node("UI").hide()
    var cam := Camera3D.new()
    scene.add_child(cam)
    cam.make_current()
    var args := OS.get_cmdline_user_args()
    var folder := args[0]
    assert(scene.city.errors.is_empty())
    var house: Node3D = scene.city.roots["house_1214_-226"]
    cam.far=400.
    if not args.has("morning"):
        for sun: DirectionalLight3D in scene.find_children("*","DirectionalLight3D",true,false):
            sun.rotation_degrees = Vector3(-38,-40,0)
    for key in VIEWS:
        if not (args.has(key) or args.has("all")):
            continue
        # Для отдельного крупного плана замер экспозиции по тёмной нише.
        if key == "display" and not args.has("morning"):
            cam.attributes=CameraAttributesPractical.new()
            cam.attributes.exposure_multiplier=2.7
            for sun: DirectionalLight3D in scene.find_children("*","DirectionalLight3D",true,false):
                sun.rotation_degrees=Vector3(-21,-58,0)
        var v: Array = VIEWS[key]
        cam.position=house.to_global(local_point(v[0]))
        cam.look_at(house.to_global(local_point(v[1])))
        cam.fov=v[2]
        cam.reset_physics_interpolation()
        for i in 12:
            await RenderingServer.frame_post_draw
        assert(root.get_texture().get_image().save_jpg(folder.path_join(key+".jpg"),.96)==OK)
        print(key, " ",cam.position)
        if key == "display" and not args.has("morning"):
            cam.attributes=null
            for sun: DirectionalLight3D in scene.find_children("*","DirectionalLight3D",true,false):
                sun.rotation_degrees=Vector3(-38,-40,0)
    if args.has("motion"):
        cam.fov=61.
        for i in range(117):
            var t:=i/116.
            var x:=lerpf(-6.12,5.31,t)
            var across:=-5.4+2.55*sin(t*PI)
            cam.position=house.to_global(local_point(Vector3(x,across,1.65+.011*x)))
            cam.look_at(house.to_global(local_point(Vector3(lerpf(-3.64,3.13,t),0,1.7+.66*cos(t*TAU)))))
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if i%10==0 or i==116:
                assert(root.get_texture().get_image().save_jpg(folder.path_join("walk%03d.jpg"%i),.82)==OK)
        for child in scene.get_children():
            if child is Node3D and child != cam and child != house and not child is Light3D:
                child.hide()
        cam.fov=28.
        for i in 106:
            var dist:=22.+1.91*i
            cam.position=house.to_global(local_point(Vector3(dist*.19,-dist,3.8+dist*.081)))
            cam.look_at(house.to_global(local_point(Vector3(0.,0.,5.01))))
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if i in [0,6,9,12,16,25,48,53,60,67,71,81,91,105]:
                assert(root.get_texture().get_image().save_jpg(folder.path_join("lod%03d.jpg"%i),.84)==OK)
        print("Schwertfeger walk 117 LOD 106")
    quit()
