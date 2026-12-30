extends SceneTree
## Точки в осях Godot от центра креста. Северу соответствует −Z.
const Market = preload("res://world/market_lane.gd")
const VIEWS := {
    "stand":[Vector3(-2.837,1.65,-4.388),Vector3(.013,1.37,0),45.4],
    "pin":[Vector3(-.311,1.718,-.883),Vector3(.016,1.686,-.16),31.],
    "broken":[Vector3(-1.087,2.38,-1.152),Vector3(-.283,2.55,-.075),32.],
    "seat":[Vector3(-1.676,1.675,-2.323),Vector3(.03,.389,0.),37.],
    "lane":[Vector3(6.826,1.663,6.976),Vector3(-1.,1.614,-.17),31.],
}

func _initialize() -> void:
    run.call_deferred()

func run() -> void:
    var scene := (load("res://world/market_lane.tscn") as PackedScene).instantiate() as Market
    scene.get_node("Walker").automated=true
    root.add_child(scene)
    scene.get_node("Guide").hide()
    scene.get_node("UI").hide()
    var cam:=Camera3D.new()
    scene.add_child(cam)
    cam.make_current()
    cam.far=540.
    var args:=OS.get_cmdline_user_args()
    var folder:=args[0]
    var cross: Node3D=scene.city.roots["marktkreuz"]
    assert(scene.city.errors.is_empty())
    if not args.has("morning"):
        for sun:DirectionalLight3D in scene.find_children("*","DirectionalLight3D",true,false):
            sun.rotation_degrees=Vector3(-34,-132,0)
    for key in VIEWS:
        if not args.has(key):continue
        var v: Array=VIEWS[key]
        cam.position=cross.to_global(v[0])
        cam.look_at(cross.to_global(v[1]))
        cam.fov=v[2]
        cam.reset_physics_interpolation()
        for i in 12:await RenderingServer.frame_post_draw
        assert(root.get_texture().get_image().save_jpg(folder.path_join(key+".jpg"),.96)==OK)
        print(key," ",cam.position)
    if args.has("motion"):
        cam.fov=52.
        for i in range(145):
            var t:=i/144.
            var r:=4.85-3.51*pow(sin(PI*t),4.)
            cam.position=cross.to_global(Vector3(r*sin(t*TAU),1.667,r*cos(t*TAU)))
            cam.look_at(cross.to_global(Vector3(.017,1.625,0)))
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if i%12==0:assert(root.get_texture().get_image().save_jpg(folder.path_join("walk%03d.jpg"%i),.82)==OK)
        for part in scene.get_children():
            if part is Node3D and part!=cross and part!=cam and not part is Light3D:part.hide()
        for i in range(144):
            var dist:=31.25+i
            cam.fov=rad_to_deg(2.*atan(2.69/dist))
            cam.position=cross.to_global(Vector3(-.29*dist,1.65,-.957*dist))
            cam.look_at(cross.to_global(Vector3(0,1.55,0)))
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if i in [3,12,16,19,32,104,111,113,116,124,141]:
                assert(root.get_texture().get_image().save_jpg(folder.path_join("lod%03d.jpg"%i),.81)==OK)
        print("Marktkreuz orbit 145 distance 144")
    quit()
