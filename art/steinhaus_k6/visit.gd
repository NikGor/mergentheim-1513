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
    neighbour.position=Vector3(9.62,-.068,0)
    var house:=model("Tenant",.98)
    print("GPU ",RenderingServer.get_video_adapter_name())
    await shot("pair6",Vector3(-3.78,1.65,18.3),Vector3(3.84,5.11,-2),43,Vector2i(1900,1070))
    neighbour.hide()
    await shot("form6",Vector3(-21.14524,1.65,6.337491),Vector3(-.2,5.31,-4.23),37,Vector2i(2028,1352))
    await shot("shop6",Vector3(-4.83,1.65,7.48),Vector3(-.63,2.77,.01),46)
    await shot("cross6",Vector3(-9.95,1.65,-2.16),Vector3(-3.55,4.27,-4.62),35)
    await shot("rear6",Vector3(13.71,1.65,-22.3),Vector3(0,5.2,-5.7),42)
    stage.size=Vector2i(960,540)
    eye.fov=65
    for i in 100:
        var a:=lerpf(-1.94,.39,i/99.)
        eye.position=Vector3(7.71*sin(a),1.65,7.53*cos(a)-1.51)
        eye.look_at(Vector3(-1.224,3.22,-1.47))
        await RenderingServer.frame_post_draw
        if i%10==4:
            stage.get_texture().get_image().save_jpg(output.path_join("walk%02d.jpg"%i),.88)
    await shot("eight6",Vector3(-9.45326,1.65,5.2915),Vector3(-1.6,4.93,-2.36),63,Vector2i(2028,1352))
    await shot("joint6",Vector3(-5.57366,1.65,-6.11504),Vector3(-3.57404,1.94,-6.15428),58)
    for lod in 3:
        for node in house.get_children():
            node.visible=node.name.ends_with("LOD%d"%lod)
        await shot("distance%d"%lod,Vector3(-26.1,1.65,21.6),Vector3(-.2,5.31,-4.21),26)
    print("PASS visit")
    quit()
