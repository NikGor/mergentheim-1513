extends "res://visit.gd"

const NAMES := ["Vintner", "Salt", "Spinner"]
var plots := {}

func ground() -> MeshInstance3D:
    var node := MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size = Vector2(180, 180)
    plane.subdivide_depth = 89
    plane.subdivide_width = 89
    var data := plane.get_mesh_arrays()
    var colors := PackedColorArray()
    var uv: PackedVector2Array = data[Mesh.ARRAY_TEX_UV]
    for i in uv.size():
        uv[i] *= 180.
        colors.append(Color(.23,0,.24,.63))
    data[Mesh.ARRAY_COLOR] = colors
    data[Mesh.ARRAY_TEX_UV] = uv
    var earth := ArrayMesh.new()
    earth.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, data)
    node.mesh = earth
    node.material_override = lib.materials["MAT_Earth"]
    node.position = Vector3(0, -.006, 35)
    stage.add_child(node)
    return node

func street() -> void:
    await shot("repeat", Vector3(4,1.65,35.8), Vector3(-19,5.5,35.8), 49)
    await shot("row", Vector3(7,1.65,35.1), Vector3(-19,5.5,35.1), 49)
    await shot("walk", Vector3(-9,1.65,53), Vector3(-19,3.8,36), 58)
    await shot("reverse", Vector3(-8,1.65,19), Vector3(-19,3.7,36), 55)
    await shot("oldroof",Vector3(-11,1.65,23),Vector3(-23,7.4,36),30)
    await shot("roof", Vector3(-10,12.5,19), Vector3(-22,6,36), 58)
    await shot("court", Vector3(-49,1.65,36), Vector3(-28,5,36), 54)
    await shot("ridge",Vector3(-23,9.98,29.3),Vector3(-23,9.93,36.4),41)
    for lod in 3:
        for key in NAMES:
            level(models[key],lod)
        for d in [25.,60.]:
            await shot("lod%d_%d"%[lod,d],Vector3(-19+d,1.65,36),Vector3(-19,5,36),42)
    stage.size=Vector2i(1280,720)
    var changes := 0
    var previous := {}
    for i in 181:
        var t := float(i)/180.
        var z := lerpf(17.,55.,t)
        eye.position=Vector3(-13.-.1*(z-17.)+65.*pow(absf(t*2.-1.),3.),1.65,z)
        eye.look_at(Vector3(-19,3.6,lerpf(z,36.,.34)))
        for key in NAMES:
            var obj:Node3D=models[key]
            var d:=eye.position.distance_to(obj.position)
            var lod:=0 if d<25 else 1 if d<60 else 2
            if previous.has(key) and previous[key]!=lod:changes+=1
            previous[key]=lod
            level(obj,lod)
        await RenderingServer.frame_post_draw
        if i%15==0:
            stage.get_texture().get_image().save_jpg(output.path_join("motion%03d.jpg"%i),.88)
    print("MOTION 181 changes ", changes)
    assert(changes==12)

func _run() -> void:
    output=OS.get_cmdline_user_args()[0]
    root.add_child(stage)
    stage.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    stage.add_child(eye)
    eye.current=true
    stage.msaa_3d=Viewport.MSAA_4X
    var light:=preload("day.tscn").instantiate() as WorldEnvironment
    stage.add_child(light)
    sky=light.environment
    eye.attributes=CameraAttributesPractical.new()
    eye.attributes.exposure_multiplier=1.28
    sky.ssr_enabled=false
    lib.break_repeats()
    var earth:=ground()
    for key in NAMES:
        var plot: Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://"+key+".pose"))
        plots[key]=plot
        var inst:=model(plot)
        lib.house_age(inst,plot.house_age,1.)
        level(inst,0)
    print("Vulkan ",RenderingServer.get_video_adapter_name())
    await street()
    if ResourceLoader.exists("res://markt-8.glb"):
        var spice:=model({"asset":"markt-8","origin":[-15.40456,12.21077,.13136],"front":[.99862,-.05256]})
        level(spice,0)
        for key in NAMES:level(models[key],0)
        await shot("context",Vector3(13,1.65,30),Vector3(-18,5.7,30),50)
    for obj in models.values():obj.visible=false
    if ResourceLoader.exists("res://o13_detail.glb"):
        var ref:=model({"asset":"o13_detail"})
        level(ref,0)
        await shot("cooper", Vector3(0,1.65,15), Vector3(0,5.,0),51,Vector2i(860,940))
        ref.visible=false
    for key in NAMES:
        var obj:Node3D=models[key]
        obj.visible=true
        obj.transform=Transform3D.IDENTITY
        level(obj,0)
        await shot(key,Vector3(0,1.65,15),Vector3(0,5.,0),51,Vector2i(860,940))
        if key=="Salt":earth.position.y=-.088
        await shot(key+"near",Vector3(plots[key].offset+1.6,1.65,2.4),Vector3(plots[key].offset,1.62,0),58,Vector2i(1040,760))
        earth.position.y=-.006
        if key=="Salt":
            await shot("lap",Vector3(-3.9,1.65,2.1),Vector3(-3.11,2.55,0),47,Vector2i(940,810))
            await shot("repair",Vector3(-1.04,3.8,1.22),Vector3(-.84,4.01,0),45,Vector2i(940,810))
        if key=="Spinner":
            await shot("gate",Vector3(2.47,1.65,4.1),Vector3(2.47,1.45,0),44,Vector2i(1250,830))
            for lod in [1,2]:
                level(obj,lod)
                await shot("stone%d"%lod,Vector3(0,1.65,60),Vector3(0,1.65,0),7,Vector2i(1280,720))
        obj.visible=false
    var probes: Array = JSON.parse_string(FileAccess.get_file_as_string("res://accept.json"))
    var index := 0
    var normals := {"+X":Vector3.RIGHT,"-X":Vector3.LEFT,"+Z":Vector3.BACK,"-Z":Vector3.FORWARD}
    for report in probes:
        var obj: Node3D = models[report.file.get_basename()]
        obj.visible=true
        level(obj,int(report.lod))
        for point in report.points:
            var at:=vec(point.xyz)
            var normal:Vector3=normals[point.side]
            var offset:=normal*1.35-Vector3.UP*.31+normal.cross(Vector3.UP)*.16
            await shot("probe%02d"%index,at+offset,at,34,Vector2i(424,344))
            index+=1
        obj.visible=false
    earth.position.y=-1.52
    sky.background_mode=Environment.BG_COLOR
    sky.background_color=Color.WHITE
    sky.fog_enabled=false
    sky.adjustment_enabled=false
    var flat:=StandardMaterial3D.new()
    flat.cull_mode=BaseMaterial3D.CULL_DISABLED
    flat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    flat.albedo_color=Color.BLACK
    earth.material_override=flat
    for key in NAMES:
        var obj:Node3D=models[key]
        obj.visible=true
        for body in obj.get_children():
            if body is MeshInstance3D:body.material_override=flat
        var h:float=plots[key].eave
        var depth:float=plots[key].depth
        for lod in 3:
            level(obj,lod)
            var tag:String=key+"Mask"+str(lod)
            var size:=Vector2i(960,640)
            await shot(tag+"front",Vector3(0,1.65,-3.),Vector3(0,h*.53,0),65,size,true)
            await shot(tag+"top",Vector3(0,h-.51,-3.),Vector3(.1,plots[key].height-.32,0),77,size,true)
            await shot(tag+"rear",Vector3(0,1.65,-depth+3),Vector3(0,h*.74,-depth),76,size,true)
            await shot(tag+"peak",Vector3(0,h-.5,-depth+3),Vector3(.2,plots[key].height-.4,-depth),76,size,true)
            for s in [-1,1]:
                await shot(tag+"side"+str(s),Vector3(0,1.65,-depth*.47),Vector3(plots[key].width*.5*s,h*.61,-depth*.49),78,size,true)
            await shot(tag+"jet",Vector3(.2,1.65,-1.5),Vector3(.36,2.57 if plots[key].years.frame<1400 else 3.04,0),57,size,true)
            await shot(tag+"ridge",Vector3(0,h-.67,-depth*.5),Vector3(.25,plots[key].height,-depth*.52),97,size,true)
        obj.visible=false
    print("PASS market")
    quit()
