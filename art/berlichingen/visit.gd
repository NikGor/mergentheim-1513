extends SceneTree
## Солнечные часы из art/light/sun.py. Камера в местных координатах дома.
const Market = preload("res://world/market_lane.gd")
const VIEWS := {
    "day":[Vector3(-2.09,1.695,9.98),Vector3(-.72,5.04,0),61.],
    "evening":[Vector3(2.62,1.68,9.02),Vector3(.34,4.92,0),64.],
    "front":[Vector3(-.72,1.69,11.5),Vector3(.12,4.98,0),58.],
    "lane":[Vector3(-10.89,1.69,4.48),Vector3(-2.39,3.05,0),53.],
    "cart":[Vector3(10.3,1.68,5.75),Vector3(2.62,3.19,0),57.],
    "arch":[Vector3(2.79,1.655,4.69),Vector3(4.00,2.053,0),50.],
    "keyhole":[Vector3(4.371,1.657,.061),Vector3(4.729,1.178,-14.),8.7],
    "wicket":[Vector3(4.946,1.295,.881),Vector3(4.498,1.16,-.32),32.],
    "mended":[Vector3(-3.64,1.67,3.41),Vector3(-4.69,1.39,0),48.],
    "slit":[Vector3(-5.96,1.67,1.49),Vector3(-6.61,1.81,0),42.],
    "seam":[Vector3(3.12,1.68,4.05),Vector3(1.42,2.55,0),61.],
    "roof":[Vector3(2.32,15.2,6.7),Vector3(-1.32,10.31,-2.9),44.],
    "yard":[Vector3(3.43,1.69,-11.62),Vector3(4.5,1.16,-16.),52.]
}

func _initialize() -> void:
    run.call_deferred()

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
    var house: Node3D = scene.city.roots["berlichingen"]
    cam.far=400.
    cam.near=.023
    for key in VIEWS:
        if not (args.has(key) or args.has("all")):
            continue
        scene.sun.rotation_degrees=Vector3(-14.265671,-102.546642,0) if key in ["evening","cart"] else Vector3(-57.204611,26.863305,0)
        # В 11 тень соседнего щипца лежит на клиньях. В полдень видны все девять.
        if key == "mended":
            scene.sun.rotation_degrees = Vector3(-59.480282,0.,0.)
        var v: Array = VIEWS[key]
        cam.position=house.to_global(v[0])
        cam.look_at(house.to_global(v[1]))
        cam.fov=v[2]
        cam.reset_physics_interpolation()
        for i in 12:
            await RenderingServer.frame_post_draw
        assert(root.get_texture().get_image().save_jpg(folder.path_join(key+".jpg"),.95)==OK)
        print(key, " ",cam.position)
    if args.has("motion"):
        for reverse in [false,true]:
            cam.fov=65.
            for i in 81:
                var t:=i/80.
                var x:=lerpf(-11.,11.,1.-t if reverse else t)
                cam.position=house.to_global(Vector3(x,1.67,4.36))
                cam.look_at(house.to_global(Vector3(x+(-3. if reverse else 3.),2.46,0.)))
                cam.reset_physics_interpolation()
                await RenderingServer.frame_post_draw
                if i%20==0:
                    root.get_texture().get_image().save_jpg(folder.path_join("walk%d-%02d.jpg"%[int(reverse),i]),.8)
        for child in scene.get_children():
            if child is Node3D and child != cam and child != house and not child is Light3D:
                child.hide()
        cam.fov=33.
        for i in 106:
            var dist:=25.+1.9*i
            cam.position=house.to_global(Vector3(dist*.19,3.8+dist*.081,dist))
            cam.look_at(house.to_global(Vector3(0.,6.72,0.)))
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if i in [0,6,9,12,16,25,48,53,60,67,71,81,91,105]:
                root.get_texture().get_image().save_jpg(folder.path_join("lod%03d.jpg"%i),.84)
        print("Berlichingen walk 162 LOD 106")
    quit()
