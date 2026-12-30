extends SceneTree

var stage := SubViewport.new()
var eye := Camera3D.new()
var library := preload("materials/library.gd").new()
var output: String

func _initialize() -> void:
    call_deferred("_run")

func model(label: String, tone: float) -> Node3D:
    var scene := load("res://"+label+".glb") as PackedScene
    var inst := scene.instantiate() as Node3D
    stage.add_child(inst)
    for child in inst.get_children():
        if not child is MeshInstance3D or child.name.begins_with("COL_"):
            child.visible = false
        else:
            assert(library.dress(child,tone,0) >= 0)
            child.visible=not (child.name.ends_with("LOD1") or child.name.ends_with("LOD2"))
    return inst

func shot(label: String, pos: Vector3, target: Vector3, angle: float, size := Vector2i(1540,1024)) -> void:
    stage.size = size
    eye.position = pos
    eye.look_at(target)
    eye.fov = angle
    for i in 5:
        await RenderingServer.frame_post_draw
    var image := stage.get_texture().get_image()
    var error := image.save_jpg(output.path_join(label+".jpg"),.94)
    assert(error==OK)
    print(label," ",pos," -> ",target," ",angle)

func _run() -> void:
    output = OS.get_cmdline_user_args()[0]
    root.add_child(stage)
    stage.add_child(eye)
    eye.current = true
    stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    stage.msaa_3d = Viewport.MSAA_4X
    var light := preload("day.tscn").instantiate() as WorldEnvironment
    stage.add_child(light)
    var sun := light.get_node("Sun") as DirectionalLight3D
    var env:=light.environment
    env.sky=preload("cloudy.tres").sky
    env.background_energy_multiplier=1.24
    env.ambient_light_sky_contribution=0
    env.ambient_light_color=Color(.921,.953,1)
    env.ambient_light_energy=.62
    sun.light_energy=1.23
    env.ssao_power=1.31
    env.ssao_intensity=1.94
    env.tonemap_exposure=.97
    light.environment.ssr_enabled = false
    library.break_repeats()
    var lane := model("Context",.36)
    lane.get_node("Cooper").visible = false
    lane.get_node("Neighbours").visible = false
    lane.get_node("Water").set_instance_shader_parameter("puddle",1.0)
    lane.get_node("Tufts").position.x=-3.6
    lane.get_node("Tufts").scale.x=1.09
    lane.position.y=-.068
    lane.get_node("Lane").scale.x=1.97
    lane.get_node("Lane").scale.z=1.05
    var neighbour := model("Ochsengasse45",.36)
    neighbour.position=Vector3(12.96,-.068,0)
    var west := model("Turn",-.33)
    west.position=Vector3(-11.98,-.068,-.42)
    var house := model("Tuchlager",1.0)
    var spec: Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://city.json"))
    library.house_age(house,spec.house_age,1.)
    print("GPU ",RenderingServer.get_video_adapter_name())
    await shot("street",Vector3(2.415868,1.65,6.617294),Vector3(1.41,3.54,0),81,Vector2i(2220,1440))
    await shot("pair",Vector3(4.4,1.65,20),Vector3(4.4,6.89,0),46,Vector2i(2120,1150))
    await shot("arch",Vector3(-1.32,1.65,3.83),Vector3(-3.31,1.55,0),54)
    await shot("hatch",Vector3(4.63,1.65,5.08),Vector3(2.31,4.35,0),51)
    west.visible=false
    await shot("corner",Vector3(-14.35,1.65,11.38),Vector3(-3.2,6.46,-3),61)
    await shot("rear",Vector3(-1.5,1.65,-30),Vector3(0,5,-12),49)
    await shot("frame",Vector3(-24,17,20),Vector3(0,8,-6),42)
    west.visible=true
    stage.size=Vector2i(920,540)
    eye.fov=61
    for i in 100:
        var x := lerpf(-9.,9.,i/99.)
        eye.position=Vector3(x,1.65,2.4+3.1*pow(sin(i*.032),2))
        eye.look_at(Vector3(x*.65,2.14,0))
        await RenderingServer.frame_post_draw
        if i%10==4:
            stage.get_texture().get_image().save_jpg(output.path_join("walk%02d.jpg"%i),.88)
    for i in 100:
        var x := lerpf(9.,-9.,i/99.)
        eye.position=Vector3(x,1.65,2.4+3.1*pow(sin(i*.032),2))
        eye.look_at(Vector3(x*.65,2.14,0))
        await RenderingServer.frame_post_draw
        if i%20==4:
            stage.get_texture().get_image().save_jpg(output.path_join("return%02d.jpg"%i),.88)
    for i in 3:
        for j in 3:
            house.get_node("SM_Tuchlager_LOD%d"%j).visible=i==j
        await shot("lod%d"%i,Vector3(1,1.65,33),Vector3(1,6.3,0),31)
    print("PASS visit")
    quit()
