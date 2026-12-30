extends SceneTree
## Кадры в осях плотника. У начала гостевая дверь, слева под воротами X = −2,035.
const Market = preload("res://world/market_lane.gd")
const VIEWS := {
    "row": [Vector3(5.3,-20.4,1.56),Vector3(-1.5,0,6.45),44.],
    "row_north": [Vector3(-7.4,-21.6,1.59),Vector3(-1.95,0,6.54),42.],
    "sunset": [Vector3(.32,-15.86,1.6),Vector3(-.2,.1,6.43),51.],
    "stube": [Vector3(5.13,-6.812,1.62),Vector3(.9,0,3.54),59.],
    "form": [Vector3(4.95,-17.8,1.56),Vector3(0,0,6.53),50.],
    "seen": [Vector3(-1.75,-17.4,1.6),Vector3(0,0,6.38),51.],
    "face": [Vector3(2.8,-16.2,1.56),Vector3(-.12,0,6.53),50.],
    "door": [Vector3(-1.45,-4.24,1.54), Vector3(-1.17,.23,1.97),51.],
    "rack": [Vector3(-2.87,2.4,1.7), Vector3(-1.065,5.49,1.08),61.],
    "crown": [Vector3(4.21,-2.14,1.65), Vector3(1.05,-.8,2.605),48.],
    "court": [Vector3(-2.34,9.82,1.67), Vector3(-1.79,14.,1.32),50.],
    "neighbour": [Vector3(4.95,-17.8,1.56),Vector3(0,0,6.53),50.],
    "arch": [Vector3(.4,-6.1,1.58), Vector3(-1.27,0,2.44),54.],
    "entry": [Vector3(4.69,-3.69,1.63),Vector3(1.,-.24,2.03),44.],
    "drive": [Vector3(-2.39,1.08,1.64),Vector3(-1.82,8.94,1.27),65.],
    "hay": [Vector3(-.32,-5.24,2.6),Vector3(-1.92,.1,5.55),43.],
    "repair": [Vector3(1.37,-2.61,1.55),Vector3(3.12,.1,1.62),45.],
    "truss": [Vector3(5.15,-3.74,5.37),Vector3(1.73,.11,5.41),47.],
    "roof": [Vector3(12,-13,17.1), Vector3(.3,4.,8.12),50.],
    "day": [Vector3(7.5,-13.8,1.62),Vector3(.4,0,5.13),64.]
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
    var house: Node3D = scene.city.roots["house_196_436"]
    cam.far=400.
    if not args.has("morning"):
        for sun: DirectionalLight3D in scene.find_children("*","DirectionalLight3D",true,false):
            sun.rotation_degrees = Vector3(-34,-122,0)
    for key in VIEWS:
        if not (args.has(key) or args.has("all")):
            continue
        var model: Node3D = scene.city.roots["o13_detail"] if key == "neighbour" else house
        var v: Array = VIEWS[key]
        cam.position=model.to_global(local_point(v[0]))
        cam.look_at(model.to_global(local_point(v[1])))
        cam.fov=v[2]
        cam.reset_physics_interpolation()
        for i in 12:
            await RenderingServer.frame_post_draw
        assert(root.get_texture().get_image().save_jpg(folder.path_join(key+".jpg"),.96)==OK)
        print(key, " ",cam.position)
    if args.has("motion"):
        cam.fov=65.
        for i in range(117):
            var t:=i/116.
            var along:=lerpf(-9.,12.8,t)
            var across:=-2.035+.01755*along+2.55*(1.-smoothstep(.0,.384,t))
            var eye:=1.65+.0066*maxf(0.,along)
            cam.position=house.to_global(local_point(Vector3(across,along,eye)))
            cam.look_at(house.to_global(local_point(Vector3(-2.+.8*exp(-pow((t-.613)/.10,2)),along+3.,1.46+1.84*(1.-smoothstep(.0,.42,t))))))
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if i%10==0 or i==116:
                assert(root.get_texture().get_image().save_jpg(folder.path_join("walk%03d.jpg"%i),.82)==OK)
        for child in scene.get_children():
            if child is Node3D and child != cam and child != house and not child is Light3D:
                child.hide()
        cam.fov=36.
        for i in 106:
            var dist:=25.+1.9*i
            cam.position=house.to_global(local_point(Vector3(dist*.19,-dist,3.8+dist*.081)))
            cam.look_at(house.to_global(local_point(Vector3(0.,0.,6.72))))
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if i in [0,6,9,12,16,25,48,53,60,67,71,81,91,105]:
                assert(root.get_texture().get_image().save_jpg(folder.path_join("lod%03d.jpg"%i),.84)==OK)
        print("Krone156 drive 117 LOD 106")
    quit()
