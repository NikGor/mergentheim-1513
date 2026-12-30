extends SceneTree

var stage := SubViewport.new()
var eye := Camera3D.new()
var lib := preload("materials/library.gd").new()
var output: String
var models := {}
var sky: Environment

func _initialize() -> void:
    call_deferred("_run")

func vec(v: Array) -> Vector3:
    return Vector3(v[0],v[1],v[2])

func model(row: Dictionary) -> Node3D:
    var scene := load("res://"+str(row.asset)+".glb") as PackedScene
    var inst := scene.instantiate() as Node3D
    stage.add_child(inst)
    var pos := vec(row.get("origin",[0,0,0]))
    inst.position=Vector3(pos.x,pos.z,pos.y)
    if row.has("front"):
        inst.rotation.y=atan2(row.front[0],row.front[1])
    var draws := 0
    for child in inst.get_children():
        if child.name.begins_with("COL_"):
            child.visible = false
        else:
            draws += lib.dress(child,.31,pos.z,.25,row.get("oak_finish","natural"))
    assert(draws>0)
    models[row.asset]=inst
    return inst

func level(house: Node3D,lod: int) -> void:
    for body in house.get_children():
        if body is MeshInstance3D and "_LOD" in body.name:
            body.visible=body.name.ends_with("LOD%d"%lod)

func shot(label: String,pos: Vector3,target: Vector3,angle: float,size:=Vector2i(1776,1000),mask:=false) -> void:
    stage.size=size
    eye.position=pos
    eye.look_at(target)
    eye.fov=angle
    for i in (2 if mask else 5):
        await RenderingServer.frame_post_draw
    var img:=stage.get_texture().get_image()
    var path:=output.path_join(label)
    if not mask and img.get_pixel(10,10)==Color.BLACK:
        push_error("Black picture "+label)
        quit(1)
        return
    var error := img.save_png(path+".png") if mask else img.save_jpg(path+".jpg",.91)
    assert(error==OK)
    print(label)

func _run() -> void:
    output=OS.get_cmdline_user_args()[0]
    var job:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://scene.json"))
    root.add_child(stage)
    stage.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    stage.add_child(eye)
    eye.current=true
    stage.msaa_3d=Viewport.MSAA_4X
    var light:=preload("afternoon.tscn").instantiate() as WorldEnvironment
    stage.add_child(light)
    sky=light.environment
    preload("late.gd").apply(light.get_node("Sun"),sky,true)
    eye.attributes=CameraAttributesPractical.new()
    eye.attributes.exposure_multiplier=1.28
    sky.ssr_enabled=false
    lib.break_repeats()
    for row in job.objects:
        var inst:=model(row)
        level(inst,0)
    print("Vulkan ",RenderingServer.get_video_adapter_name())
    for c in job.cameras:
        await shot(c[0],vec(c[1]),vec(c[2]),c[3])
    if job.batch=="full":
        stage.size=Vector2i(1920,1080)
        var elapsed: Array[float]=[]
        var draws:=0
        var start:=Time.get_ticks_usec()
        for pt in job.track:
            eye.position=vec(pt)
            eye.look_at(eye.position+Vector3(10,1.35,1.62))
            for obj in models.values():
                if obj.name in ["Ochsengasse","Spuren"]:continue
                level(obj,1 if eye.position.distance_to(obj.position)>46 else 0)
            await RenderingServer.frame_post_draw
            elapsed.append((Time.get_ticks_usec()-start)*.001)
            draws=maxi(draws,stage.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME))
            start=Time.get_ticks_usec()
        elapsed=elapsed.slice(20)
        elapsed.sort()
        print("TRACK 1920x1080 p50/p95/peak draws ",elapsed[80]," ",elapsed[152]," ",draws)
    for obj in models.values():obj.visible=false
    for row in job.objects:
        if not row.asset in job.active:continue
        var obj:Node3D=models[row.asset]
        obj.visible=true
        obj.transform=Transform3D.IDENTITY
        level(obj,0)
        if job.batch=="details":
            var x:float=-1.52 if row.asset=="Vine" else 0
            var d:float=4.2 if row.asset=="Vine" else 9.1
            await shot(row.asset+"Detail",Vector3(x-1.6,1.65,-row.depth-d),Vector3(x,1.95,-row.depth),56,Vector2i(1350,850))
            obj.visible=false
            continue
        if row.asset in job.get("masks_only",[]):
            obj.visible=false
            continue
        var dist:=maxf(12.,row.width*1.45)
        await shot(row.asset,Vector3(.1,1.65,dist),Vector3(0,row.height*.49,0),rad_to_deg(2*atan(row.height*.59/dist)),Vector2i(int(1050*maxf(.75,row.width/row.height)),1050))
        if job.batch=="threshold":
            obj.visible=false
            continue
        await shot(row.asset+"Near",Vector3(row.door+2.35,1.65,3.4),Vector3(row.door,1.9,0),55,Vector2i(950,680))
        if row.asset in ["Corn","Chest","Stable","Linen","Store","Vine"]:
            await shot(row.asset+"Peak",Vector3(row.width*.72,row.height+2,4.7),Vector3(-.25,row.height*.8,-row.depth*.34),52,Vector2i(1050,760))
        await shot(row.asset+"Yard",Vector3(-row.width*.84,2.4,-row.depth-10),Vector3(0,row.eave*.76,-row.depth),59,Vector2i(930,660))
        obj.visible=false
    sky.background_mode=Environment.BG_COLOR
    sky.background_color=Color.WHITE
    sky.fog_enabled=false
    sky.adjustment_enabled=false
    var flat:=StandardMaterial3D.new()
    flat.cull_mode=BaseMaterial3D.CULL_DISABLED
    flat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    flat.albedo_color=Color.BLACK
    # Подземный срез ниже линии цоколя. Никаких заглушек на фасадах.
    var floor_mask:=MeshInstance3D.new()
    var plane:=PlaneMesh.new()
    plane.size=Vector2(70,70)
    floor_mask.mesh=plane
    floor_mask.material_override=flat
    floor_mask.position.y=-1.52
    stage.add_child(floor_mask)
    for row in job.objects:
        if not row.asset in job.active:continue
        var obj:Node3D=models[row.asset]
        obj.visible=true
        for body in obj.get_children():
            if body is MeshInstance3D:body.material_override=flat
        var h:float=row.eave
        var depth:float=row.depth
        var z:=minf(3.12,depth*.34)
        var y:=minf(h-.6,1.65)
        if row.asset=="Pass":y=4.
        for lod in 3:
            if job.has("limits") and job.limits.has(row.asset) and not float(lod) in job.limits[row.asset]:continue
            level(obj,lod)
            var key:String=row.asset+"Mask"+str(lod)
            var size:=Vector2i(960,640)
            await shot(key+"front",Vector3(0,y,-z),Vector3(0,h*.53,0),65,size,true)
            await shot(key+"top",Vector3(0,h-.51,-z),Vector3(.1,row.height-.32,0),77,size,true)
            await shot(key+"rear",Vector3(0,y,-depth+z),Vector3(0,h*.74,-depth),76,size,true)
            await shot(key+"peak",Vector3(0,h-.5,-depth+z),Vector3(.2,row.height-.4,-depth),76,size,true)
            for s in [-1,1]:
                await shot(key+"side"+str(s),Vector3(0,y,-depth*.47),Vector3(row.width*.5*s,h*.61,-depth*.49),78,size,true)
            await shot(key+"jet",Vector3(.2,y,-1.5),Vector3(.36,maxf(y+.1,2.99),0),57,size,true)
            await shot(key+"ridge",Vector3(0,h-.67,-depth*.5),Vector3(.25,row.height,-depth*.52),97,size,true)
        obj.visible=false
    print("PASS street")
    quit()
