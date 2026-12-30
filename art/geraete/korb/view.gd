extends SceneTree

var stage := SubViewport.new()
var eye := Camera3D.new()
var lib := preload("materials/library.gd").new()
var output: String
var prop: Node3D
var phase := 0.0

func _initialize() -> void:
    call_deferred("_run")

func model(label: String) -> Node3D:
    var scene := load("res://"+label+".glb") as PackedScene
    var inst := scene.instantiate() as Node3D
    stage.add_child(inst)
    for child in inst.get_children():
        if child.name.begins_with("COL_"):
            child.visible = false
        else:
            assert(lib.dress(child,.31,0,.018)>0)
            if child.name.begins_with("SM_WettePool"):
                child.set_instance_shader_parameter("puddle",1.0)
    return inst

func level(lod:int) -> void:
    for o in prop.get_children():
        o.visible=o.name.ends_with("LOD%d"%lod)

func shot(label: String, pos: Vector3, target: Vector3, angle: float, size := Vector2i(1540,1024)) -> void:
    stage.size=size
    eye.position=pos
    eye.look_at(target)
    eye.fov=angle
    for i in 5: await RenderingServer.frame_post_draw
    assert(stage.get_texture().get_image().save_jpg(output.path_join(label+".jpg"),.94)==OK)
    print(label," ",pos)

func _run() -> void:
    output=OS.get_cmdline_user_args()[0]
    root.add_child(stage)
    stage.add_child(eye)
    eye.current=true
    stage.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    stage.msaa_3d=Viewport.MSAA_4X
    var light := preload("afternoon.tscn").instantiate() as WorldEnvironment
    stage.add_child(light)
    var sun := light.get_node("Sun") as DirectionalLight3D
    var sky := light.environment
    preload("late.gd").apply(sun,sky,true)
    sun.light_energy=1.55
    sun.look_at(Vector3(.65,-.84,.77))
    sky.ambient_light_energy=.58
    sky.ssr_enabled=true
    eye.attributes=CameraAttributesPractical.new()
    eye.attributes.exposure_multiplier=1.23
    lib.break_repeats()
    model("Scene")
    prop=model("Schandkorb")
    prop.set_script(preload("sway.gd"))
    prop.set_process(false)
    var survey:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://site.json"))
    prop.rotation.y=PI
    prop.position=Vector3(-17.05,survey.h,149.15)
    var body:=StaticBody3D.new()
    var shape:=CollisionShape3D.new()
    shape.shape=prop.get_node("COL_Schandkorb").mesh.create_convex_shape()
    body.add_child(shape)
    prop.add_child(body)
    await physics_frame
    await physics_frame
    var ray:=PhysicsRayQueryParameters3D.create(Vector3(-19,2,149.15),Vector3(-16,2,149.15))
    assert(not prop.get_world_3d().direct_space_state.intersect_ray(ray).is_empty())
    level(0)
    var aim:=Vector3(-19.1,3.0,149.11)
    var bank:=Vector3(-21.6,survey.bank+1.65,141.05)
    var lane:=Vector3(-22.4,survey.lane+1.65,129.86)
    await shot("bank",bank,aim,36)
    await shot("lane",lane,aim,47)
    await shot("bath",Vector3(-22.87,survey.bath+1.65,154.65),aim,49)
    await shot("weave",Vector3(-23.7,survey.close+1.65,143.22),Vector3(-20.632,2.84,148.949),18)
    await shot("axle",Vector3(-21.8,4.92,146.8),Vector3(-20.47,4.68,149),27)
    await shot("foot",Vector3(-19.42,2.75,146.23),Vector3(-17.05,1.96,149.15),48)
    for i in 3:
        level(i)
        await shot("level"+str(i),bank,aim,38,Vector2i(800,600))
    level(0)
    for i in range(81):
        var t:=i/80.0
        prop.call("pose",t*5.2)
        eye.position=lane.lerp(bank,t)
        eye.look_at(aim)
        await RenderingServer.frame_post_draw
        if i%20==0:await shot("walk"+str(i),eye.position,aim,44,Vector2i(750,500))
    print("PASS Korb")
    quit()
