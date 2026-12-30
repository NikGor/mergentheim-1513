extends SceneTree

var stage := SubViewport.new()
var eye := Camera3D.new()
var lib := preload("materials/library.gd").new()
var output: String
var house: Node3D
var set_piece: Node3D
var sun: DirectionalLight3D
var sky: Environment

func _initialize() -> void:
    call_deferred("_run")

func model(label: String) -> Node3D:
    var scene := load("res://"+label+".glb") as PackedScene
    var inst := scene.instantiate() as Node3D
    stage.add_child(inst)
    var draws := 0
    for child in inst.get_children():
        if child.name.begins_with("COL_"):
            child.visible = false
        else:
            draws += lib.dress(child,.36,0)
    assert(draws > 0)
    return inst

func level(lod: int) -> void:
    for body in house.get_children():
        if body is MeshInstance3D:
            body.visible = body.name.ends_with("LOD%d"%lod)

func shot(label: String, pos: Vector3, target: Vector3, angle: float, size := Vector2i(1540,1024)) -> void:
    stage.size = size
    eye.position = pos
    eye.look_at(target)
    eye.fov = angle
    for i in 5:
        await RenderingServer.frame_post_draw
    var image := stage.get_texture().get_image()
    var error := image.save_jpg(output.path_join(label+".jpg"),.92)
    assert(error==OK)
    print(label," ",pos," -> ",target," ",angle)

func _run() -> void:
    var args := OS.get_cmdline_user_args()
    output = args[0]
    root.add_child(stage)
    stage.add_child(eye)
    eye.current = true
    stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    stage.msaa_3d = Viewport.MSAA_4X
    var light := preload("afternoon.tscn").instantiate() as WorldEnvironment
    stage.add_child(light)
    sun = light.get_node("Sun")
    sky = light.environment
    preload("late.gd").apply(sun,sky,true)
    eye.attributes = CameraAttributesPractical.new()
    eye.attributes.exposure_multiplier = 1.28
    sky.ssr_enabled = false
    lib.break_repeats()
    set_piece = model("Context")
    set_piece.get_node("Cooper").visible = false
    set_piece.get_node("Neighbours").visible = false
    set_piece.get_node("Water").set_instance_shader_parameter("puddle",1.0)
    var basis_sun := sun.transform
    for label in ["Turn","Ochsengasse45","Rope"]:
        house=model(label)
        level(0)
        sun.transform=basis_sun
        await shot(label,Vector3(-1.6,1.65,4.6),Vector3(0,1.77,0),51)
        await shot(label+"Street",Vector3(0,1.65,10),Vector3(0,4.95,0),59,Vector2i(1050,1390))
        if label=="Turn":
            await shot("hoist",Vector3(8,6.6,.7),Vector3(2.98,7.23,-2),38)
            await shot("water",Vector3(-4.3,5.28,3.8),Vector3(-2,5.19,0),43)
            await shot("hook",Vector3(-4.3,1.65,2.1),Vector3(-2.41,1.91,0),43)
            await shot("rear",Vector3(1,1.65,-18),Vector3(.34,1.6,-14),53)
        if label=="Rope":
            await shot("box",Vector3(7,6.85,-.2),Vector3(2.8,6.45,-2),38)
        sun.look_at(Vector3(-.45,-.18,.88))
        await shot(label+"Shade",Vector3(-1.6,1.65,4.6),Vector3(0,1.77,0),51)
        sun.transform=basis_sun
        for i in range(41):
            eye.position=Vector3(3.2-i*.09,1.65,30-i*.70)
            eye.look_at(Vector3(0,4.4-i*.072,0))
            await RenderingServer.frame_post_draw
            if i%10==0:
                await shot(label+str(i),eye.position,Vector3(0,4.4-i*.072,0),58,Vector2i(640,450))
        house.visible=false
    set_piece.visible=false
    house=model("Teile")
    sun.look_at(Vector3(-.6,-.87,.74))
    for obj in house.get_children():
        obj.visible=false
    for obj in house.get_children():
        obj.visible=true
        var bounds: AABB=obj.get_aabb()
        var centre: Vector3=obj.global_position+bounds.get_center()
        var dist: float=max(bounds.size.y,max(bounds.size.x,bounds.size.z))
        var offset := Vector3(-1.3,.56,-1.53) if "Ajar" in obj.name else Vector3(.8,.66,-1.82)
        await shot(obj.name,centre+offset*dist,centre,36,Vector2i(450,410))
        obj.visible=false
    print("PASS visit")
    quit()
