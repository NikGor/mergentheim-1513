extends SceneTree
## Изолированная сборка. Начало и ориентацию проверяет fit.py на фактическом макете.
const Palette = preload("res://materials/library.gd")
const Buildings = preload("res://buildings.gd")
const Drive = preload("res://wheel.gd")
var palette: Palette
var world := Node3D.new()
var camera := Camera3D.new()
var drive := Drive.new()
var models: Dictionary[String, Node3D] = {}
var levels: Array[MeshInstance3D] = []
var failures := 0

func _initialize() -> void:
    call_deferred("start")

func verify(ok: bool, test: String) -> void:
    if not ok:
        push_error(test)
        failures += 1

func terrain() -> void:
    var pts := FileAccess.get_file_as_bytes("res://land.dat").to_vector3_array()
    verify(pts.size() > 0, "Empty crop")
    var tool := SurfaceTool.new()
    tool.begin(Mesh.PRIMITIVE_TRIANGLES)
    for i in range(0, pts.size(), 3):
        var a := pts[i]
        var b := pts[i+1]
        var c := pts[i+2]
        var normal := (b-a).cross(c-a)
        if normal.y > 0:
            var swap := b
            b = c
            c = swap
            normal = -normal
        for p: Vector3 in [a,b,c]:
            tool.set_normal(-normal.normalized())
            tool.set_uv(Vector2(p.x,p.z))
            tool.set_color(Color(0.1,0,0.07,0.4))
            tool.add_vertex(p)
    tool.generate_tangents()
    tool.set_material(palette.materials["MAT_Grass"])
    var mesh := MeshInstance3D.new()
    mesh.mesh = tool.commit()
    world.add_child(mesh)

func point(p: Array) -> Vector3:
    return Vector3(p[0],p[2],p[1])

func install(row: Dictionary) -> void:
    var part := (load("res://" + str(row.id) + ".glb") as PackedScene).instantiate() as Node3D
    world.add_child(part)
    models[row.asset] = part
    if row.kind in ["complex", "house","mill"]:
        part.position = point(row.origin)
        var face := Vector3(row.front[0],0.0,row.front[1])
        part.basis = Basis(Vector3.UP.cross(face), Vector3.UP, face)
    elif row.kind == "prop":
        var entry: Variant = row.points[0]
        if entry is Dictionary:
            part.position = point(entry.at)
            part.rotation.y = deg_to_rad(entry.angle)
        else:
            part.position = point(entry)
    var groups := [[],[],[]]
    for child: MeshInstance3D in part.find_children("SM_*","MeshInstance3D",true,false):
        verify(palette.dress(child,0.0,part.position.y)>0, "Failed to dress "+str(child.name))
        if row.kind in ["complex","house","mill"]:
            var index := str(child.name).right(1).to_int()
            groups[index].append(child)
            Buildings.ranges(child,index)
        elif row.kind == "prop" and row.asset!="HadertorRun":
            var lod := str(child.name).right(1).to_int()
            Buildings.ranges(child,lod)
        if row.asset in ["StadtFeed","HadertorRun"]:
            child.set_instance_shader_parameter("flow_speed", 0.62 if row.asset=="StadtFeed" else 3.2)
            if row.asset == "HadertorRun":
                child.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    if row.kind in ["complex","house","mill"]:
        var total: AABB = groups[0][0].get_aabb()
        for level in groups:
            total = total.merge(level[0].get_aabb())
        for level in groups:
            level[0].custom_aabb = total
        Buildings.blend(groups)
    if row.get("collision",true)==false:
        return
    var col := part.find_child("COL_"+str(row.asset),true,false) as MeshInstance3D
    verify(col != null,"Missing collision "+str(row.asset))
    col.hide()
    var body := StaticBody3D.new()
    body.name = row.asset
    var shape := CollisionShape3D.new()
    shape.shape = col.mesh.create_trimesh_shape()
    body.add_child(shape)
    part.add_child(body)
    body.global_transform = col.global_transform

func check_path(asset: String, a: Vector3,b: Vector3,blocked: bool) -> void:
    var obj := models[asset]
    var ray := PhysicsRayQueryParameters3D.create(obj.to_global(a),obj.to_global(b))
    var hit := obj.get_world_3d().direct_space_state.intersect_ray(ray)
    verify((not hit.is_empty())==blocked, "Path through "+asset+" "+str(a)+" "+str(hit))

func select_lod(level: int) -> void:
    camera.global_position = models.Pfaffenmuehle.to_global(Vector3(-7.5,1.65,[12,70,165][level]))
    camera.look_at(models.Pfaffenmuehle.to_global(Drive.AXIS))
    for m in drive.wheels:
        var shell := m.get_parent() as MeshInstance3D
        verify(m.visibility_range_begin==shell.visibility_range_begin,"Independent LOD")
        verify((m.transform*m.custom_aabb.get_center()).distance_to(shell.custom_aabb.get_center())<0.0001,"Pivot shifted")

func cycle() -> void:
    drive.attach(models.Pfaffenmuehle,models.MillReach)
    drive.set_process(false)
    var worst := 0.0
    var last := drive.phase
    for i in 576:
        drive.advance(1.0/48)
        worst = maxf(worst,absf(fposmod(drive.phase-last,TAU)-TAU/288))
        last = drive.phase
    verify(worst < 1e-8,"Seam error")
    for rotor in drive.wheels:
        verify((rotor.transform*Drive.AXIS).distance_to(Drive.AXIS)<0.00001,"Moving hub")
    drive.set_flow(0)
    drive.advance(25)
    verify(drive.ratio<1e-6 and absf(drive.gates[0].position.y+0.32)<1e-5,"Stop")
    verify(drive.current.size()==4,"Four flow speeds")
    if drive.current.size()==4 and DisplayServer.get_name()!="headless":
        var jet: float = drive.current[0].get_instance_shader_parameter("flow_speed")
        var spill: float = drive.current[1].get_instance_shader_parameter("flow_speed")
        verify(jet<.0001 and spill>2.0,"Bypass on stop")
    drive.set_flow(Drive.NOMINAL*0.5)
    drive.advance(25)
    verify(absf(drive.ratio-0.5)<1e-6,"Half speed")
    drive.set_flow(3)
    drive.advance(25)
    verify(absf(drive.gates[0].position.y-0.17)<1e-5,"Overtravel")
    drive.set_flow(Drive.NOMINAL)
    drive.advance(25)
    drive.phase = 0.0
    print("CYCLE 576 steps max error ",worst," rad. Q 0, 0.5, max, 1")
    for level in [2,1,0]:
        select_lod(level)
        await process_frame

func shot(key: String, a: Vector3,b: Vector3,field: float, asset: String = "") -> void:
    if asset == "Pfaffenmuehle":
        a.x -= 7.5
        b.x -= 7.5
    camera.global_position = a if asset.is_empty() else models[asset].to_global(a)
    camera.look_at(b if asset.is_empty() else models[asset].to_global(b))
    camera.fov = field
    for i in 8:
        drive.advance(1.0/48)
        await RenderingServer.frame_post_draw
    var image := root.get_texture().get_image()
    var dest := ProjectSettings.globalize_path("res://").path_join("../"+key+".jpg")
    verify(image.save_jpg(dest,0.91)==OK,"Save "+key)
    print("VIEW ",key," ",image.get_size())

func reference(asset: String,key: String,offset: float) -> void:
    # CAM_Street дома 13. Вертикальный кадр 1683×2220, вырез из центра окна.
    var obj := models[asset]
    camera.global_position = obj.to_global(Vector3(2.16-offset,1.65,12.92))
    camera.look_at(obj.to_global(Vector3(-offset,3.13,0)))
    var size := 0.05*36.0/32.0
    camera.set_frustum(size,Vector2(0,size*0.207),0.05,210)
    for i in 5:
        await RenderingServer.frame_post_draw
    var image := root.get_texture().get_image().get_region(Rect2i(379,0,682,900))
    var dest := ProjectSettings.globalize_path("res://").path_join("../"+key+".jpg")
    verify(image.save_jpg(dest,0.93)==OK,"Save "+key)
    camera.set_perspective(39,0.05,210)

func benchmark() -> void:
    var samples := PackedFloat64Array()
    for i in 330:
        var start_us := Time.get_ticks_usec()
        var x := 6.0*cos(TAU*i/150.0)
        camera.global_position = models.Pfaffenmuehle.to_global(Vector3(x-7.5,1.65,12.747+0.174*x))
        camera.look_at(models.Pfaffenmuehle.to_global(Vector3(-9.10,-1.7,-2.5)))
        drive.advance(1.0/48)
        await RenderingServer.frame_post_draw
        if i>=90:
            samples.append((Time.get_ticks_usec()-start_us)*0.001)
    samples.sort()
    print("BENCH 90 + ",samples.size()," frames. Median ",samples[120]," ms. p95 ",samples[227],
        " ms. Last draw calls ",RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))

func start() -> void:
    root.add_child(world)
    world.add_child(camera)
    camera.current = true
    camera.far = 210.0
    var sun := load("res://day.tscn").instantiate() as WorldEnvironment
    world.add_child(sun)
    palette = Palette.new()
    palette.break_repeats()
    terrain()
    var scene: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://city.json"))
    for row in scene.items:
        install(row)
    verify(models.Pfaffenmuehle.global_position.distance_to(Vector3(109.75709,-3.520672,-564.58248))<.002,"Mill on land")
    verify(models.Engineer.global_position.distance_to(Vector3(-216.12,.85,3.72))<.5,"House on plot")
    verify(Drive.channel(models.StadtFeed,0.62).size()==1,"Feeder")
    verify(Drive.channel(models.HadertorRun,3.2).size()==1,"Outfall")
    await cycle()
    await physics_frame
    check_path("Engineer",Vector3(0,1.3,1),Vector3(0,1.3,-12),false)
    check_path("Engineer",Vector3(3,1.3,1),Vector3(3,1.3,-12),true)
    check_path("Pfaffenmuehle",Vector3(0,1.3,1),Vector3(0,1.3,-1),true)
    check_path("PipeBench",Vector3(0,2,0),Vector3(0,0,0),true)
    check_path("BlockWinch",Vector3(0,4,0),Vector3(0,0,0),true)
    if DisplayServer.get_name()=="headless":
        if failures==0:
            print("PASS headless geometry, drive and five collision rays")
        quit(int(failures>0))
        return
    await shot("road",Vector3(0,1.65,12.74737),Vector3(-1.4,-2.55,-0.2),34,"Pfaffenmuehle")
    await shot("mill",Vector3(13,1.65,25),Vector3(0,3,-4),42,"Pfaffenmuehle")
    await shot("race",Vector3(-6,1.65,11.642),Vector3(-1.6,-2.1,-.4),30,"Pfaffenmuehle")
    # Второй общий свет лучше выявляет глубокий северо-западный проезд.
    world.remove_child(sun)
    var late := load("res://afternoon.tscn").instantiate() as WorldEnvironment
    world.add_child(late)
    await shot("engineer",Vector3(-3.2,1.65,13),Vector3(0,5,-2.4),54,"Engineer")
    await shot("yard",Vector3(-197.75,2.52,8),Vector3(-191.65,1.66,9),48)
    await shot("yard-eye",Vector3(-197.75,scene.eyes.yard,8),Vector3(-191.65,1.66,9),48)
    await shot("gatehouse",Vector3(2.35,1.65,5.25),Vector3(-.25,1.62,0),49,"Engineer")
    await reference("Engineer","ref-house",0.0)
    world.remove_child(late)
    late.queue_free()
    world.add_child(sun)
    await shot("trestle",Vector3(-16.1,3.43,207),Vector3(-11,1.91,205),51)
    await shot("outlet",Vector3(49.8,-1.25,-242.9),Vector3(47,-3.,-244),49)
    await shot("trestle-eye",Vector3(-16.1,scene.eyes.trestle,207),Vector3(-11,1.91,205),51)
    await shot("outlet-eye",Vector3(49.8,scene.eyes.outlet,-242.9),Vector3(47,-3.,-244),49)
    await shot("hoist",Vector3(-193.3,2.52,10.06),Vector3(-190.26,2.12,6.42),41)
    await shot("threshold",Vector3(9.9,1.65,5.05),Vector3(7.27,1.49,-.07),49,"Pfaffenmuehle")
    await reference("Pfaffenmuehle","ref-mill",7.5)
    for k in 130:
        var d := 2.0+28.0*absf(sin(k*PI/130))
        camera.global_position = models.Engineer.to_global(Vector3(-2.2,1.65,d))
        camera.look_at(models.Engineer.to_global(Vector3(0,1.65+d*.19,0)))
        await RenderingServer.frame_post_draw
    await benchmark()
    if failures==0:
        print("PASS ",RenderingServer.get_video_adapter_name())
    quit(int(failures>0))
