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
    lane.get_node("Tufts").position.x=-6.7
    lane.get_node("Tufts").scale.x=1.09
    lane.position.y=-.068
    lane.get_node("Lane").scale.x=1.97
    lane.get_node("Lane").scale.z=1.05
    var neighbour := model("Ochsengasse45",.36)
    neighbour.position=Vector3(11.73,-.068,0)
    var house := model("Spitalscheune",.57)
    var spec: Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://city.json"))
    library.house_age(house,spec.house_age,1.)
    await shot("hoist",Vector3(-11.5,1.65,-4.04),Vector3(-5.3,5.55,-5.7),39)
    print("GPU ",RenderingServer.get_video_adapter_name())
    await shot("pair",Vector3(3.2,1.65,19),Vector3(3.9,5.6,-1),44,Vector2i(1900,1070))
    neighbour.visible=false
    await shot("south",Vector3(-8.1,1.65,9.25),Vector3(-.72,4.36,-1),58,Vector2i(2028,1352))
    await shot("close",Vector3(-7.47,1.65,7.27),Vector3(-1.1,3.74,-.47),57,Vector2i(2028,1352))
    await shot("yard",Vector3(-11.45,1.65,12.57),Vector3(-.58,4.9,-4.5),46,Vector2i(2028,1352))
    await shot("door",Vector3(-3.85,1.65,4.36),Vector3(-2,1.65,0),52)
    await shot("gate",Vector3(2.42,1.65,3.83),Vector3(.34,1.37,0),49)
    await shot("west",Vector3(-16.1,1.65,-4.04),Vector3(-5.3,4.56,-6.54),66)
    await shot("north",Vector3(-3.26,1.65,-24),Vector3(0,3.71,-14),62)
    await shot("east",Vector3(18,1.65,-3.3),Vector3(5,5,-7.2),56)
    stage.size=Vector2i(960,540)
    eye.fov=65
    for i in 100:
        var x := lerpf(-9.,6.,i/99.)
        eye.position=Vector3(x,1.65,3.71+1.51*cos(i*.044))
        eye.look_at(Vector3(x*.6,2.,0))
        await RenderingServer.frame_post_draw
        if i%10==4:
            stage.get_texture().get_image().save_jpg(output.path_join("walk%02d.jpg"%i),.88)
    for i in 3:
        for j in 3:
            house.get_node("SM_Spitalscheune_LOD%d"%j).visible=i==j
        await shot("lod%d"%i,Vector3(1,1.65,33),Vector3(1,5.4,0),25)
    print("PASS visit")
    quit()
