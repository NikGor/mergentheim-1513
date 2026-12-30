extends SceneTree

const Market = preload("res://world/market_lane.gd")
const VIEWS := {
    "north": [Vector3(-5.177,-3.228,2.284),Vector3(-2.575,.166,2.342),49.],
    "ties": [Vector3(-.893,-4.276,5.138),Vector3(-.078,.087,7.953),42.],
    "rear": [Vector3(1.151,9.638,5.294),Vector3(-.211,4.981,7.967),44.],
    "slope": [Vector3(-4.178,8.314,1.63),Vector3(-1.272,3.825,2.236),51.],
    "drying": [Vector3(3.558,-3.016,1.531),Vector3(1.645,-.518,.793),44.],
    "place": [Vector3(-1.154,-12.88,1.52),Vector3(-1.08,.1,4.994),49.],
    "approach": [Vector3(-5.09,-13.37,1.567),Vector3(-.84,.12,4.946),46.],
    "stand": [Vector3(-3.23,-3.14,1.504),Vector3(-1.338,.12,1.441),34.],
    "jugs": [Vector3(-2.346,-2.324,1.604),Vector3(-1.553,.014,1.466),35.],
    "ledge": [Vector3(-1.715,-2.271,1.662),Vector3(-1.579,.052,1.47),35.],
    "work": [Vector3(.894,-3.748,1.537),Vector3(1.777,-.732,1.113),45.],
    "turn": [Vector3(4.1,-3.641,1.596),Vector3(1.627,-.513,1.133),45.],
    "drain": [Vector3(-2.416,-6.544,1.319),Vector3(.214,-2.705,.188),63.],
    "square": [Vector3(-3.64,-13.75,1.56),Vector3(-.31,.1,5.08),47.],
    "side": [Vector3(4.63,-13.36,1.53),Vector3(.17,.18,4.984),47.],
    "salt": [Vector3(1.43,-14.38,1.53),Vector3(-1.616,.1,4.736),48.],
    "pottery": [Vector3(-2.526,-3.179,1.529),Vector3(-1.487,.046,1.427),38.],
    "counter": [Vector3(-1.006,-2.496,1.544),Vector3(-1.629,.061,1.456),41.],
    "yard": [Vector3(2.917,-3.447,1.594),Vector3(1.765,-.567,1.039),49.],
    "corner": [Vector3(-3.884,-2.244,1.52),Vector3(-2.104,.094,1.046),49.],
    "bench": [Vector3(.637,-3.445,1.57),Vector3(1.848,-.69,.99),45.],
    "door": [Vector3(.167,-2.968,1.543),Vector3(0.,-.061,1.313),53.],
    "allgoods":[Vector3(-.533,-5.892,1.54),Vector3(.03,0.,1.596),42.],
    "joists": [Vector3(-2.11,-4.51,1.54),Vector3(-.26,-.14,4.648),48.],
    "ridge": [Vector3(-7.31,-8.65,11.132),Vector3(-.53,1.103,8.678),45.],
    "back": [Vector3(5.83,16.477,1.63),Vector3(.616,4.795,5.055),51.]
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
    var house: Node3D = scene.city.roots["house_40_1500"]
    if args.has("solo"):
        isolate(scene,house,cam)
    cam.far=400.
    if not args.has("morning"):
        for sun: DirectionalLight3D in scene.find_children("*","DirectionalLight3D",true,false):
            sun.rotation_degrees = Vector3(-24,-113,0)
    for key in VIEWS:
        if not (args.has(key) or args.has("all")):
            continue
        var v: Array = VIEWS[key]
        cam.position=house.to_global(local_point(v[0]))
        cam.look_at(house.to_global(local_point(v[1])))
        cam.fov=v[2]
        cam.reset_physics_interpolation()
        for i in 12:
            await RenderingServer.frame_post_draw
        assert(root.get_texture().get_image().save_jpg(folder.path_join(key+".jpg"),.96)==OK)
        print(key, " ",cam.position)
    if args.has("motion"):
        cam.fov=61.
        for i in range(117):
            var t:=i/116.
            var x:=lerpf(-5.31,5.17,t)
            var across:=-5.4+2.55*sin(t*PI)
            cam.position=house.to_global(local_point(Vector3(x,across,1.55+.021*x)))
            cam.look_at(house.to_global(local_point(Vector3(lerpf(-2.79,2.781,t),0,1.7+.66*cos(t*TAU)))))
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if i%10==0 or i==116:
                assert(root.get_texture().get_image().save_jpg(folder.path_join("walk%03d.jpg"%i),.82)==OK)
        isolate(scene,house,cam)
        cam.fov=28.
        for i in 106:
            var dist:=22.+1.91*i
            cam.position=house.to_global(local_point(Vector3(dist*.19,-dist,3.8+dist*.081)))
            cam.look_at(house.to_global(local_point(Vector3(0.,0.,5.01))))
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if i in [0,6,9,12,16,25,48,53,60,67,71,81,91,105]:
                assert(root.get_texture().get_image().save_jpg(folder.path_join("lod%03d.jpg"%i),.84)==OK)
        print("HafnerHaus walk 117 LOD 106")
    quit()


func isolate(scene: Node3D,house: Node3D,cam: Camera3D) -> void:
    for child in scene.get_children():
        if child is Node3D and child != cam and child != house and not child is Light3D:
            child.hide()
