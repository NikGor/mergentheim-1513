extends SceneTree

## Изолированная проба. В игре постановкой и переключением занимается сборщик города.
const LIGHT = preload("res://day.tscn")
const MATERIALS = preload("res://materials/library.gd")
const SAMPLES = preload("res://green.glb")
const WARM := 90
const COUNT := 360
const STILL := {"yard":[0,1,4], "slope":[2,4], "river":[1], "outlet":[0]}
var sun: WorldEnvironment
var kit: Dictionary = {}
var lib: RefCounted
var eye: Camera3D
var catalog: Dictionary
var world: Node3D
var town: Node3D
var scale_model: Node3D
var folder: String
var lod_count: Dictionary = {}


func _initialize() -> void:
    work.call_deferred()


func location(p: Array) -> Vector3:
    return Vector3(p[0],p[2],p[1])


func pose(p: Array) -> Transform3D:
    var basis := Basis(Vector3.UP,deg_to_rad(p[3]))
    return Transform3D(basis.scaled(Vector3.ONE*p[4]),location(p))


func mesh_key(tag: String,level: int) -> String:
    return "SM_%s_Plant_LOD%d" % [tag,level]


func prototypes(node: Node) -> void:
    if node is MeshInstance3D and node.name.begins_with("COL_"):
        kit[String(node.name)] = node.mesh
    if node is MeshInstance3D and node.name.begins_with("SM_"):
        var mesh: Mesh = node.mesh
        for i in mesh.get_surface_count():
            var name := mesh.surface_get_material(i).resource_name
            assert(lib.materials.has(name),name)
            for bit in [Mesh.ARRAY_FORMAT_TEX_UV,Mesh.ARRAY_FORMAT_TANGENT,Mesh.ARRAY_FORMAT_COLOR]:
                assert(mesh.surface_get_format(i)&bit)
            mesh.surface_set_material(i,lib.materials[name])
        kit[String(node.name)] = mesh
    for child in node.get_children():
        prototypes(child)


func batches(name: String,points: Array) -> void:
    if points.is_empty():
        return
    assert(kit.has(name),name)
    var mesh := MultiMesh.new()
    mesh.transform_format = MultiMesh.TRANSFORM_3D
    mesh.mesh = kit[name]
    mesh.instance_count = points.size()
    for i in points.size():
        mesh.set_instance_transform(i,pose(points[i]))
    var inst := MultiMeshInstance3D.new()
    inst.multimesh = mesh
    world.add_child(inst)
    lod_count[name] = int(lod_count.get(name,0))+points.size()


func background(name: String,pts: Array) -> void:
    if pts.is_empty():
        return
    var surface := SurfaceTool.new()
    surface.begin(Mesh.PRIMITIVE_TRIANGLES)
    for i in range(0,pts.size(),3):
        var a := location(pts[i])
        var b := location(pts[i+1])
        var c := location(pts[i+2])
        # По часовой стрелке, как в Godot. У фона домов сохраняется исходный обход GLB.
        var normal := (c-a).cross(b-a).normalized()
        if normal.length_squared()<.2:
            continue
        if name in ["MAT_Earth","MAT_Grass"] and normal.y<0:
            var swap := b
            b = c
            c = swap
            normal = -normal
        for v: Vector3 in [a,b,c]:
            surface.set_color(Color(0,0,0,0))
            surface.set_normal(normal)
            surface.set_uv(Vector2(v.x,v.z) if absf(normal.y)>.46 else Vector2(v.x+v.z,v.y))
            surface.add_vertex(v)
    surface.generate_tangents()
    var instance := MeshInstance3D.new()
    instance.mesh = surface.commit()
    instance.material_override = lib.materials[name]
    world.add_child(instance)
    if name in ["MAT_Earth","MAT_Grass"]:
        instance.create_trimesh_collision()


func horizon(file: String) -> void:
    # GLB и MM01 читаются без импорта в game/. Кроны серого макета служат ориентиром.
    var document := GLTFDocument.new()
    var state := GLTFState.new()
    assert(document.append_from_file(file,state)==OK)
    town = document.generate_scene(state)
    scale_model = Node3D.new()
    root.add_child(scale_model)
    scale_model.add_child(town)
    scale_model.hide()
    var forest: Node3D = load("res://forest.gd").new()
    scale_model.add_child(forest)
    forest.populate(town.get_node("TreeNear").mesh,town.get_node("TreeFar").mesh)
    for part in town.get_children():
        if part.name in ["TreeNear","TreeFar","SM_Kubus_1m","SM_Figur_175cm","SM_Weinberge","SM_Boden_Stadt"]:
            part.hide()
        if part.name in ["SM_Wege","SM_Aecker","SM_Wiesen","SM_Wald","SM_Weinberge","SM_Friedgraben"]:
            part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    var land: MeshInstance3D = town.get_node("SM_Boden_Stadt")
    var mapped := ArrayMesh.new()
    for i in land.mesh.get_surface_count():
        var arr := land.mesh.surface_get_arrays(i)
        var uv := PackedVector2Array()
        var tangents := PackedFloat32Array()
        var wear := PackedColorArray()
        for v: Vector3 in arr[Mesh.ARRAY_VERTEX]:
            uv.append(Vector2(v.x,v.z))
            tangents.append_array([1.,0.,0.,-1.])
            wear.append(Color(0,0,0,0))
        arr[Mesh.ARRAY_TEX_UV] = uv
        arr[Mesh.ARRAY_TANGENT] = tangents
        arr[Mesh.ARRAY_COLOR] = wear
        mapped.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
        mapped.surface_set_material(i,lib.materials.MAT_Earth)
    land.mesh = mapped
    print("Forest ",forest.tree_count)


func clean() -> void:
    if world:
        world.free()
    world = Node3D.new()
    root.add_child(world)
    lod_count.clear()


func setup(zone: String,mode: String) -> void:
    clean()
    var area: Dictionary = catalog[zone]
    if scale_model:
        scale_model.show()
        for part in town.get_children():
            if part.name.begins_with("SM_Haus_"):
                part.visible = zone!="yard" or Vector2(part.position.x+126.,part.position.z-8.).length()>=48.
            if part.name=="SM_Boden_Stadt":
                part.visible = zone=="slope"
    for name in area.get("surfaces",{}):
        background(name,area.surfaces[name])
        if scale_model and zone=="slope":
            world.get_child(-1).hide()
    if mode=="ground":
        return
    for tag: String in area.get("points",{}):
        var level := 0
        if mode=="blades" and tag.begins_with("Apple"):
            batches(mesh_key("AppleBlades",0),area.points[tag])
        elif mode=="matched" and tag.begins_with("Apple"):
            batches(mesh_key("AppleA",0),area.points[tag])
        else:
            batches(mesh_key(tag,level),area.points[tag])
    if zone=="slope":
        var a := location(area.walk.front())
        var b := location(area.walk.back())
        var ranges := [[],[],[]]
        for group: Dictionary in area.groups:
            var pos := location(group.plants[4])
            var d := pos.distance_to(Geometry3D.get_closest_point_to_segment(pos,a,b))
            var k := 0 if d<10 else (1 if d<24 else 2)
            ranges[k].append_array(group.rows if k==2 and mode!="single" else group.plants)
        for k in 3:
            if k!=2 or mode=="single":
                batches(mesh_key("Vine",k),ranges[k])
            else:
                var parts := {}
                for row: Array in ranges[k]:
                    var key := "VineRow"+(str(int(row[5])) if row[5] else "")
                    if not parts.has(key):
                        parts[key] = []
                    parts[key].append(row)
                for key in parts:
                    batches(mesh_key(key,k),parts[key])
    if zone in ["river","outlet"]:
        var kind := "Stream" if zone=="river" else "Runoff"
        for part in ["Bank","Water"]:
            var item := MeshInstance3D.new()
            item.mesh = kit["SM_%s_%s_LOD0" % [kind,part]]
            world.add_child(item)
            if part=="Bank":
                var floor_shape := CollisionShape3D.new()
                floor_shape.shape = kit["COL_"+kind].create_trimesh_shape()
                var bank := StaticBody3D.new()
                bank.add_child(floor_shape)
                world.add_child(bank)
            else:
                item.set_instance_shader_parameter("flow_speed",.28)
    print("Scene ",zone," ",mode," ",lod_count)


func stand(zone: String,t: float) -> void:
    var route: Array = catalog[zone].walk
    var s := t*(route.size()-1)
    var k := mini(int(s),route.size()-2)
    var p := location(route[k]).lerp(location(route[k+1]),s-k)
    var ray := PhysicsRayQueryParameters3D.create(p+Vector3.UP*2,p-Vector3.UP*2)
    var hit := root.world_3d.direct_space_state.intersect_ray(ray)
    if not hit.is_empty():
        p.y = hit.position.y
    else:
        push_error("No ground under camera at "+str(p))
        quit(3)
    var target: Vector3
    match zone:
        "yard":
            target = Vector3(-126.,2.15,7.8).lerp(Vector3(-109.,2.4,17.),smoothstep(.59,.89,t))
        "slope":
            var bearing := 2.45-2.57*t
            target = p+Vector3(7*cos(bearing),1.01,7*sin(bearing))
        "river":
            target = Vector3(-317.,4.8,117.7)
        "outlet":
            target = Vector3(40.,-4.08,-246.6)
    eye.fov = 67.
    eye.look_at_from_position(p+Vector3.UP*1.65,target,Vector3.UP)


func photo(name: String) -> void:
    for i in 5:
        await RenderingServer.frame_post_draw
    var pic := root.get_texture().get_image()
    var file := folder.path_join(name+".jpg")
    assert(pic.save_jpg(file,.86)==OK)
    print("Frame ",name," ",eye.position)


func compare() -> void:
    var env := sun.environment
    var old := env.background_mode
    env.background_mode = Environment.BG_COLOR
    env.background_color = Color(.76,.85,.98)
    var sheet := Image.create_empty(4000,2160,false,Image.FORMAT_RGB8)
    var cells := ["AppleBlades","AppleA","AppleB","AppleC","WillowBlades","WillowA","WillowB","WillowB"]
    for i in cells.size():
        var name: String = cells[i]
        clean()
        batches(mesh_key(name,0),[[0.,0.,0.,112. if i==7 else 0.,1.]])
        eye.fov = 59.
        var center := 3.14 if i<4 else 3.62
        eye.look_at_from_position(Vector3(0,1.65,5.3),Vector3(0,center,0))
        for frame in 7:
            await RenderingServer.frame_post_draw
        var pic := root.get_texture().get_image()
        pic.convert(Image.FORMAT_RGB8)
        sheet.blit_rect(pic,Rect2i(460,0,1000,1080),Vector2i(i%4*1000,0 if i<4 else 1080))
        var sky := pic.get_pixel(10,10)
        var clear := 0
        var count := 0
        for y in range(-189,190,2):
            for x in range(-242,243,2):
                if Vector2(x/242.,y/189.).length_squared()>1:
                    continue
                count += 1
                var c := pic.get_pixel(960+x,540+y)
                if absf(c.b-sky.b)<.08 and absf(c.r-sky.r)<.08 and absf(c.g-sky.g)<.08:
                    clear += 1
        print("Sky ",name," ",clear,"/",count," = ",snappedf(100.*clear/count,.01))
    assert(sheet.save_jpg(folder.path_join("crowns.jpg"),.945)==OK)
    env.background_mode = old


func view() -> void:
    await compare()
    for zone: String in ["yard","slope","river","outlet"]:
        if not catalog.has(zone):
            continue
        setup(zone,"sample")
        await physics_frame
        await physics_frame
        for i in range(121):
            stand(zone,.03+.916*i/120.)
            if i%30==0 and STILL[zone].has(i/30):
                await photo(zone+str(i/30))
            else:
                await RenderingServer.frame_post_draw


func garden_step() -> void:
    # Step дома 13. Сдвиг камеры и увеличение поля снизу по той же схеме, что у visit.gd.
    setup("yard","sample")
    await physics_frame
    await physics_frame
    var upper := Vector3(-120.030087,4.,8.840619)
    var ray := PhysicsRayQueryParameters3D.create(upper,upper-Vector3.UP*7)
    var hit := root.world_3d.direct_space_state.intersect_ray(ray)
    assert(not hit.is_empty())
    var screen := SubViewport.new()
    screen.size = Vector2i(1920,1280+2*roundi(.04*1920))
    screen.msaa_3d = Viewport.MSAA_4X
    screen.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    screen.world_3d = root.world_3d
    root.add_child(screen)
    var lens := Camera3D.new()
    screen.add_child(lens)
    lens.current = true
    lens.fov = rad_to_deg(2*atan(18./26.*screen.size.y/1920.))
    var target := Vector3(-126.,hit.position.y+1.626,8.)
    lens.look_at_from_position(hit.position+Vector3.UP*1.65,target)
    var expected := Vector3(3.21,1.65,5.36).distance_to(Vector3(.30,1.626,.08))
    assert(absf(lens.position.distance_to(target)-expected)<1.e-4)
    for i in 12:
        await RenderingServer.frame_post_draw
    var pic := screen.get_texture().get_image().get_region(Rect2i(0,0,1920,1280))
    assert(pic.save_jpg(folder.path_join("step.jpg"),.84)==OK)
    print("Garden Step ",lens.position," distance ",expected)
    screen.render_target_update_mode = SubViewport.UPDATE_DISABLED
    lens.current = false
    screen.queue_free()
    eye.current = true
    await process_frame


func outlook() -> void:
    await garden_step()
    var plots: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://city.json"))
    var bridges: Array = JSON.parse_string(FileAccess.get_file_as_string("res://bridges.json"))
    var land := town.get_node("SM_Boden_Stadt") as MeshInstance3D
    land.show()
    land.material_override = lib.materials.MAT_Grass
    for part in town.get_children():
        if part.name.begins_with("SM_Haus_"):
            part.show()
    var sheet := Image.create_empty(2720,1160,false,Image.FORMAT_RGB8)
    var index := 0
    for gate in ["HadertorSteg","Burggassensteg"]:
        var line: Dictionary = {}
        for bridge: Dictionary in bridges:
            if bridge.asset==gate:
                line = bridge
        var center := Vector2(44.,-271.) if gate=="HadertorSteg" else Vector2(273.,108.)
        for k in ["origin","end"]:
            clean()
            var start := location(line[k])+Vector3.UP*1.65
            var count := 0
            var ground := 0.
            for row: Dictionary in plots.items:
                if row.kind=="terrain" or not (row.kind=="tree" or row.asset in ["Bed","Onion","Bean","Hurdle"]):
                    continue
                var groups := [[],[],[]]
                for point: Array in row.points:
                    if Vector2(point[0],point[1]).distance_to(center)>11.:
                        continue
                    var distance := start.distance_to(location(point))
                    if row.kind=="tree":
                        ground += point[2]
                        count += 1
                    if distance<row.distance:
                        groups[0 if distance<16. else (1 if distance<42. else 2)].append(point)
                for i in 3:
                    batches(mesh_key(row.asset,i),groups[i])
            assert(count==2)
            eye.fov = 52.
            eye.look_at_from_position(start,Vector3(center.x,ground/count+1.45,center.y))
            print("Garden ",gate," ",k," ",lod_count)
            for frame in 7:
                await RenderingServer.frame_post_draw
            var pic := root.get_texture().get_image()
            pic.convert(Image.FORMAT_RGB8)
            sheet.blit_rect(pic,Rect2i(280,250,1360,580),Vector2i((index%2)*1360,(index/2)*580))
            index += 1
    assert(sheet.save_jpg(folder.path_join("gates.jpg"),.91)==OK)


func pond() -> void:
    clean()
    var shell: Node3D = load("res://pond.glb").instantiate()
    prototypes(shell)
    shell.free()
    var ground := MeshInstance3D.new()
    ground.mesh = kit["SM_wette_LOD0"]
    world.add_child(ground)
    var poses: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://pond.json"))
    for tag in poses:
        batches(mesh_key(tag,0),poses[tag])
        if tag=="WettePool":
            world.get_child(-1).set_instance_shader_parameter("flow_speed",.018)
    var body := StaticBody3D.new()
    var floor_shape := CollisionShape3D.new()
    floor_shape.shape = kit["COL_wette"].create_trimesh_shape()
    body.add_child(floor_shape)
    world.add_child(body)
    await physics_frame
    await physics_frame
    var a := Vector3(-26.9,3.,148.2)
    var b := Vector3(-20.,3.,141.55)
    for i in range(2):
        var pos := a if i==0 else b
        var ray := PhysicsRayQueryParameters3D.create(pos,pos-Vector3.UP*5.)
        var hit := root.world_3d.direct_space_state.intersect_ray(ray)
        assert(not hit.is_empty())
        eye.fov = 67.
        eye.look_at_from_position(hit.position+Vector3.UP*1.65,Vector3(-21.75,.88,150.5))
        await photo("pond"+str(i))


func measure() -> void:
    var csv := FileAccess.open(folder.path_join("frames.csv"),FileAccess.WRITE)
    csv.store_line("zone,mode,run,frame,ms,cpu,gpu,calls,triangles,bytes")
    var rid := root.get_viewport_rid()
    RenderingServer.viewport_set_measure_render_time(rid,true)
    var modes := {"yard":["ground","blades","matched","sample"],"slope":["ground","single","sample"]}
    for zone in modes:
        for i in 3:
            for j in modes[zone].size():
                var mode: String = modes[zone][(i+j)%modes[zone].size()]
                setup(zone,mode)
                await physics_frame
                await physics_frame
                var previous := Time.get_ticks_usec()
                for frame in WARM+COUNT:
                    stand(zone,clampf((frame-WARM)/float(COUNT-1),0.,1.))
                    await RenderingServer.frame_post_draw
                    var now := Time.get_ticks_usec()
                    if frame==1 and i+j==0:
                        print("First frame ",Time.get_ticks_msec())
                    if frame>=WARM:
                        csv.store_line("%s,%s,%d,%d,%.3f,%.4f,%.4f,%d,%d,%d"%[
                            zone,mode,i,frame-WARM,(now-previous)/1000.,
                            RenderingServer.viewport_get_measured_render_time_cpu(rid),
                            RenderingServer.viewport_get_measured_render_time_gpu(rid),
                            RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
                            RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
                            RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED)])
                    previous = now
    csv.close()


func work() -> void:
    var args := OS.get_cmdline_user_args()
    var mode := args[0]
    folder = args[1]
    lib = MATERIALS.new()
    lib.break_repeats()
    var scene := SAMPLES.instantiate()
    prototypes(scene)
    scene.free()
    catalog = JSON.parse_string(FileAccess.get_file_as_string("res://planting.json"))
    sun = LIGHT.instantiate()
    root.add_child(sun)
    eye = Camera3D.new()
    eye.far = 5600.
    root.add_child(eye)
    if args.size()>2 and mode!="pond":
        horizon(args[2])
    print(RenderingServer.get_video_adapter_name()," ",root.size," samples ",kit.size())
    if mode=="check":
        for zone in ["yard","slope","river","outlet"]:
            setup(zone,"sample")
            await physics_frame
            await physics_frame
            for i in range(31):
                stand(zone,i/30.)
    else:
        assert(root.get_texture().get_size()==Vector2(1920,1080))
        assert(DisplayServer.window_get_vsync_mode()==DisplayServer.VSYNC_DISABLED)
        assert(root.msaa_3d==Viewport.MSAA_2X and Engine.max_fps==0)
        if mode=="views":
            await view()
        elif mode=="pond":
            await pond()
        elif mode=="outlook":
            await outlook()
        else:
            await measure()
    if mode=="outlook":
        clean()
        await RenderingServer.frame_post_draw
    print("PASS green")
    quit()
