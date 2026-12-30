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
    lane.get_node("Lane").scale.z=5.8
    lane.get_node("Water").hide()
    lane.get_node("Tufts").hide()
    var neighbour := model("Ochsengasse45",.36)
    neighbour.position=Vector3(-9.43,-.068,0)
    var house:=model("Kemnate",.79)
    var spec: Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://ages.json"))
    library.house_age(house,spec,1.)
    var plume:=preload("smoke.gd").attach(house)
    assert(plume!=null and plume.emitting)
    await shot("smoke5",Vector3(1.7,1.65,7.3),Vector3(-.15,6.52,0),26)
    await shot("door5",Vector3(2.94,1.65,3.83),Vector3(.32,1.18,.1),47)
    print("GPU ",RenderingServer.get_video_adapter_name())
    await shot("pair5",Vector3(1.37,1.65,14.73),Vector3(-3.6,4.92,-1),46,Vector2i(1900,1070))
    neighbour.visible=false
    await shot("form5",Vector3(10.980257,1.65,12.618936),Vector3(.32,4.01,-3.96),36,Vector2i(2028,1352))
    await shot("east5",Vector3(1.65,1.65,7.83),Vector3(0,2.38,0),43)
    await shot("arc5",Vector3(7.46,1.65,-1),Vector3(3.12,1.56,-3.76),41)
    await shot("coat5",Vector3(9.84,1.65,-4),Vector3(2.94,2.56,-6.11),34)
    await shot("rear5",Vector3(-12.15,1.65,-19.62),Vector3(-.2,4.03,-8.4),47)
    stage.size=Vector2i(960,540)
    eye.fov=65
    for i in 100:
        var a:=lerpf(-.25,1.98,i/99.)
        eye.position=Vector3(7.71*sin(a),1.65,6.53*cos(a)-1.12)
        eye.look_at(Vector3(1.13,2.25,-1.34))
        await RenderingServer.frame_post_draw
        if i%10==4:
            stage.get_texture().get_image().save_jpg(output.path_join("step%02d.jpg"%i),.88)
    for i in 3:
        for j in 3:
            house.get_node("SM_Kemnate_LOD%d"%j).visible=i==j
        await shot("lod%d"%i,Vector3(21,1.65,20),Vector3(0,4,-3.96),21)
    print("PASS visit")
    quit()
