extends SceneTree

## Проверка только внешней оболочки, без соседей, COL и теней.
var camera := Camera3D.new()
var total := 0
var failed := 0
var output := ""
var label := ""


func _initialize() -> void:
    run.call_deferred()


func check(tag: String, eye: Vector3, aim: Vector3, angle: float) -> void:
    camera.global_position = eye
    camera.look_at(aim)
    camera.fov = angle
    for i in 3:
        await RenderingServer.frame_post_draw
    var image := root.get_texture().get_image()
    image.convert(Image.FORMAT_L8)
    var pixels := image.get_data()
    var lit := pixels.size() - pixels.count(0)
    if lit:
        failed += 1
        print("LEAK ", label, tag, " pixels ", lit)
        image.save_png(output + "/" + label + tag + ".png")
    total += 1


func run() -> void:
    var args := OS.get_cmdline_user_args()
    output = args[1]
    root.add_child(camera)
    camera.environment = Environment.new()
    camera.environment.background_mode = Environment.BG_COLOR
    camera.environment.background_color = Color.WHITE
    var black := StandardMaterial3D.new()
    black.cull_mode = BaseMaterial3D.CULL_DISABLED
    black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    black.albedo_color = Color.BLACK
    for asset in ["Rathaus","Tuchhaus","Gewuerz"]:
        var scene := load("res://%s.glb" % asset) as PackedScene
        var house := scene.instantiate()
        root.add_child(house)
        for lod in 3:
            label = "%s-%d-" % [asset,lod]
            var active := 0
            for node in house.find_children("*","MeshInstance3D",true,false):
                node.visible = node.name.ends_with("LOD%d" % lod)
                node.material_override = black
                active += int(node.visible)
            if active!=1:
                quit(2)
                return
            var length := 18.75 if asset=="Rathaus" else (16.56 if asset=="Tuchhaus" else 18.64)
            for end in [0.,-length]:
                for height in [9.5,12.25]:
                    var eye := Vector3(0,height,end+(-3 if end==0 else 3))
                    await check("loft_%s_%s" % [end,height],eye,Vector3(0,height,end),22.)
            if asset=="Rathaus":
                await check("rear",Vector3(-4.82,1.58,-16.10),Vector3(-4.60,3.02,-18.07),12.)
                await check("belt",Vector3(0,5.9,-4),Vector3(0,8.05,0),15.)
                for x in [-7.04,7.04]:
                    for end in [0.,-18.75]:
                        var target := Vector3(x,8.58,end)
                        await check("gable_%s_%s" % [x,end],target+Vector3(0,0,-2 if end==0 else 2),target,6.)
            else:
                var depth := 16.56 if asset=="Tuchhaus" else 18.64
                for end in [0.,-depth]:
                    var eye := Vector3(0,5,end+(-4 if end==0 else 4))
                    for x in [-3.515,0.,3.515] if asset=="Tuchhaus" else [-2.721,0.,2.01]:
                        await check("window_%s_%s" % [x,end],eye,Vector3(x,4.7,end),23.)
                    await check("upper_%s" % end,eye,Vector3(0,7.6,end),25.)
        house.free()
    print("MASKS ",total," failed ",failed)
    quit(1 if failed else 0)
