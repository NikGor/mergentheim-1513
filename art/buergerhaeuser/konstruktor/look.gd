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

func mask() -> void:
    set_piece.visible = false
    sky.background_mode = Environment.BG_COLOR
    sky.background_color = Color.WHITE
    sky.fog_enabled = false
    sky.adjustment_enabled = false
    var flat := StandardMaterial3D.new()
    flat.cull_mode = BaseMaterial3D.CULL_DISABLED
    flat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    flat.albedo_color = Color.BLACK
    for body in house.get_children():
        if body is MeshInstance3D:
            body.material_override = flat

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
    house = model(args[1])
    level(0)
    print("GPU ",RenderingServer.get_video_adapter_name())
    if args[1]=="Turn":
        await pair(house,model("Rope"),model("Ochsengasse45"))
    elif args[1]=="Bay":
        await shot("bay",Vector3(-1.4,1.65,3.8),Vector3(0,1.63,0),49)
        await shot("bayback",Vector3(0,1.5,-2.8),Vector3(0,1.63,0),65)
        mask()
        await shot("baymask",Vector3(0,1.5,-2.8),Vector3(0,1.63,0),65)
    else:
        await street("street")
        await shot("close",Vector3(.34,1.65,2),Vector3(.6,1.53,0),57)
        await shot("angle",Vector3(-4.2,1.65,4.7),Vector3(-.2,2.1,0),51)
        await shot("corner",Vector3(5.2,1.65,2.8),Vector3(2.1,4,0),68)
        await shot("back",Vector3(0,1.65,-3.04),Vector3(0,2.25,0),72)
        await shot("bracket",Vector3(-3.02,.64,.53),Vector3(-2.556,.78,.13),32)
        await shot("bracketR",Vector3(-.15,.62,.56),Vector3(-.642,.79,.13),32)
        for i in [0,1]:
            level(i)
            await shot("sill%d"%i,Vector3(-1.92,1.56,.43),Vector3(-2,1.15,-.06),37)
            await shot("upper%d"%i,Vector3(-1.42,4.59,.66),Vector3(-1.63,4.09,.165),38)
        var sample := house
        house.visible = false
        house = model("Ochsengasse45")
        level(0)
        await street("reference")
        await shot("referenceangle",Vector3(-4.2,1.65,4.7),Vector3(-.2,2.1,0),51)
        var cooper := house
        for i in [1,2]:
            level(i)
            await shot("yard%d"%i,Vector3(-6,1.65,-26),Vector3(0,5,-11),47,Vector2i(850,950))
        level(1)
        await shot("canopy",Vector3(-46,1.65,.025),Vector3(-2.7,2.365,.025),3)
        await transitions("cooper")
        house.visible = false
        house = sample
        house.visible = true
        await transitions("weber")
        sun.look_at(Vector3(-.45,-.18,.88))
        level(0)
        await shot("shade",Vector3(2.5,1.65,5.9),Vector3(.3,2.2,0),53)
        mask()
        for i in 3:
            level(i)
            await shot("inside%d"%i,Vector3(0,1.65,-3.08),Vector3(0,3.8,0),93)
            await shot("peak%d"%i,Vector3(0,5.3,-2.8),Vector3(0,8.2,0),81)
            await shot("under%d"%i,Vector3(0,.66,-1.3),Vector3(.32,2.9,0),92)
            await shot("step%d"%i,Vector3(1.7,1.65,-2.62),Vector3(2.07,.15,0),31)
            await shot("eave%d"%i,Vector3(.1,4.2,-1.65),Vector3(-3.3,5.75,-.7),33)
        house.visible = false
        house = cooper
        house.visible = true
        mask()
        for i in [1,2]:
            level(i)
            if i==1:
                await shot("canopyMask",Vector3(-46,1.65,.025),Vector3(-2.7,2.365,.025),3)
            await shot("rear%d"%i,Vector3(0,2.25,-8),Vector3(0,5,-12.95),85)
            await shot("garret%d"%i,Vector3(0,5.75,-4),Vector3(0,8.5,0),78)
    print("PASS visit")
    quit()

func street(label: String) -> void:
    await shot(label,Vector3(.2,1.65,12),Vector3(0,5.35,0),56,Vector2i(1260,1580))

func transitions(label: String) -> void:
    set_piece.get_node("Neighbours").visible = false
    for i in 3:
        level(i)
        await shot(label+str(i),Vector3(.2,1.65,14),Vector3(0,5.6,0),50,Vector2i(840,1024))
        for d in [46,145]:
            if (i==0 and d==145) or (i==2 and d==46):
                continue
            await shot(label+str(d)+"_"+str(i),Vector3(0,1.65,d),Vector3(0,5.35,0),60,Vector2i(1920,1080))
    stage.size = Vector2i(800,500)
    for i in 100:
        var d := 156.-154.*i/99.
        level(2 if d>145 else (1 if d>46 else 0))
        eye.position = Vector3(sin(i*.095)*4,1.65,d)
        eye.look_at(Vector3(0,minf(d*.4+1,5),0))
        await RenderingServer.frame_post_draw
        if i%10==9:
            stage.get_texture().get_image().save_jpg(output.path_join(label+"walk"+str(i)+".jpg"),.85)

func pair(turn: Node3D, rope: Node3D, cooper: Node3D) -> void:
    for obj in [turn,rope,cooper]:
        obj.visible = false
    var names := ["Turn","Rope","O13"]
    for i in 3:
        house = [turn,rope,cooper][i]
        house.visible = true
        level(0)
        var prefix: String = names[i]
        await street(prefix+"Street")
        await shot(prefix+"Angle",Vector3(4.2,1.65,5.1),Vector3(.1,2.4,0),54)
        if i<2:
            var right := 1.64 if i==0 else -1.52
            var depth := 13.86 if i==0 else 16.86
            await shot(prefix+"Bench",Vector3(right-.8,1.65,1.95),Vector3(right,1.4,0),50)
            await shot(prefix+"Joint",Vector3(1.38,1.65,2.15),Vector3(.65,3.98,.08),54)
            await shot(prefix+"Yard",Vector3(-6,1.65,-depth-9),Vector3(0,4.52,-depth),58)
            await shot(prefix+"Side",Vector3(11,1.65,-depth*.55),Vector3(0,4.3,-depth*.38),62)
            await shot(prefix+"Roof",Vector3(-9,12,4),Vector3(.2,5.8,-depth*.48),58)
            await shot(prefix+"Plan",Vector3(.4,25,-depth*.50+.01),Vector3(.4,1,-depth*.5),53,Vector2i(850,1200))
            if i==0:
                await shot("TurnSmoke",Vector3(-3.1,12.25,-1.45),Vector3(-.5,10.2,-4.15),27)
            else:
                await shot("RopeSmoke",Vector3(1.6,8.35,3.8),Vector3(.1,9.34,.1),38)
                await shot("RopeCoils",Vector3(.9,1.65,2.4),Vector3(1.54,1.6,.1),39)
            for lod in 2:
                level(lod)
                var key := prefix+"Profile"+str(lod)
                if i==0:
                    await shot(key+"Tie",Vector3(-4.2,2.45,-1.8),Vector3(-2.844,2.665,-3.464),24)
                    await shot(key+"Corner",Vector3(-4.48,2.1,1.05),Vector3(-3.025,2.38,-.38),29)
                else:
                    await shot(key+"Tie",Vector3(4.4,2.22,-1.6),Vector3(2.72,2.665,-3.367),27)
                    await shot(key+"Corner",Vector3(5.45,1.75,1.73),Vector3(2.9,1.53,-.2),47,Vector2i(850,1080))
                    await shot(key+"Rear",Vector3(5.4,2.25,-18.95),Vector3(1.80,3.1,-16.82),74,Vector2i(850,1260))
            await transitions(prefix)
            level(0)
            for n in 96:
                var a := TAU*n/96.0
                eye.position = Vector3(sin(a)*8,1.65,cos(a)*(depth*.5+7)-depth*.5)
                eye.look_at(Vector3(0,3.6,-depth*.5),Vector3.UP)
                await RenderingServer.frame_post_draw
        house.visible = false
    # Сопоставление моделей в одном свете. Линия мастерской без соседних участков.
    for i in 3:
        house = [turn,rope,cooper][i]
        house.position.x = [-6.65,0.,7.14][i]
        house.visible = true
        level(0)
    await shot("Together",Vector3(1.1,1.65,19.5),Vector3(.4,5.25,0),39,Vector2i(2180,1190))
    cooper.visible = false
    for obj in [turn,rope]:
        obj.visible=false
        obj.position.x=0.
    sun.look_at(Vector3(-.45,-.18,.88))
    for i in 2:
        house = [turn,rope][i]
        house.visible=true
        await shot(names[i]+"Shade",Vector3(-4.3,1.65,5.6),Vector3(-.15,2.7,0),56)
        house.visible=false
    for i in 2:
        house = [turn,rope][i]
        house.visible=true
        mask()
        var depth := 13.86 if i==0 else 16.86
        var mid := .2 if i==0 else -1.0
        for lod in 3:
            level(lod)
            var key: String = names[i]+"Mask"+str(lod)
            if i==0:
                await shot(key+"smoke",Vector3(-.5,7.88,-4.17),Vector3(-.51,10.12,-4.15),39)
            else:
                await shot(key+"smoke",Vector3(.28,9.29,-1.08),Vector3(.28,9.29,.1),29)
            await shot(key+"front",Vector3(0,1.65,-3.12),Vector3(0,3.9,0),92)
            await shot(key+"head",Vector3(.1,5.35,-3.7),Vector3(0,8.35,0),78)
            await shot(key+"jet",Vector3(-.2,.68,-1.59),Vector3(.45,2.99,0),87)
            await shot(key+"step",Vector3(0,1.65,-2.62),Vector3(0,.15,0),31)
            await shot(key+"left",Vector3(mid*.5,2.1,-depth*.48),Vector3(-3.3,3.6,-depth*.52),94)
            await shot(key+"right",Vector3(mid*.5,2.1,-depth*.52),Vector3(3.1,3.6,-depth*.48),94)
            await shot(key+"back",Vector3(mid,1.65,-depth+4),Vector3(mid,3.9,-depth),83)
            await shot(key+"rear",Vector3(mid,5.18,-depth+3.1),Vector3(mid,8.32,-depth),82)
            await shot(key+"ridge",Vector3(.45,5.6,-depth*.52),Vector3(-.4,10,-depth*.51),105)
        house.visible=false
