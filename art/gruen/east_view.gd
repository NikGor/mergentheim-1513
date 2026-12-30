extends SceneTree

# Временная копия ninth-1011 без автоматического вызова summer.apply в overlay.
const Summer := preload("res://vorschau/summer.gd")
var extra := Node3D.new()
var changes: Array
var scene: Node
var eye: Camera3D
var work := OS.get_cmdline_user_args()[0]


func _initialize() -> void:
    scene = load("res://world/market_lane.tscn").instantiate()
    root.add_child(scene)
    current_scene = scene
    run.call_deferred()


var old_parts: Array[MeshInstance3D] = []


func prepare() -> void:
    var floor_node = scene.get_node("Town/SM_Boden_Stadt")
    var mask := load("res://vorschau/gardens.png") as Texture2D
    var old = preload("res://vorschau/prev.gd").apply(floor_node,mask)
    for item in old:
        Summer.set_surface(item,2)
    var updated := CompressedTexture2D.new()
    var error := updated.load(work+"/gardens.ctex")
    assert(error==OK)
    changes = Summer.apply(floor_node,updated)
    for a in changes:
        for b in old:
            if a[0]==b[0] and a[1]==b[1]:
                a[2]=b[3]
    scene.add_child(extra)
    var data: Array = JSON.parse_string(FileAccess.get_file_as_string(work+"/seated.json"))
    var gardens: Array = JSON.parse_string(FileAccess.get_file_as_string(work+"/baeume.json"))
    for row in gardens:
        if row.id in ["orchard_fence_1","orchard_repair","orchard_wicket","orchard_windrow","orchard_meadow"]:
            data.append(row)
    var additions := {}
    for row in data:
        var model: Node
        if row.get("reuse"):
            model = load("res://assets/city/"+row.reuse+".glb").instantiate()
        else:
            var doc := GLTFDocument.new()
            var state := GLTFState.new()
            var loaded := doc.append_from_file(work+"/"+row.asset+".glb",state)
            assert(loaded==OK)
            model = doc.generate_scene(state)
        row.near = 0.
        row.levels = range(model.find_children("SM_*","MeshInstance3D",true,false).size())
        var parent := Node3D.new()
        parent.name = row.id
        extra.add_child(parent)
        additions[row.id]=parent
        var pieces := model.find_children("SM_*","MeshInstance3D",true,false)
        scene.city.scatter(parent,row,pieces,model.find_child("COL_"+row.asset,true,false))
        if row.id.begins_with("east_"):
            Summer.finish(row.id,parent)
        model.free()
    var town := scene.get_node("Town")
    old_parts.append(town.get_node("SM_Garten_1"))
    for part in old_parts: assert(part.visible)
    scene.city.palette.library.orchards(town,additions)
    for part in old_parts:
        assert(not part.visible)
        assert(not part.has_node("Solid") or part.get_node("Solid").collision_layer==0)
    print("CITY ",scene.city.errors," hidden ",old_parts.size())


func select_variant(mode: int) -> void:
    extra.visible = mode==1
    for part in old_parts: part.visible = mode==0
    for item in changes: Summer.set_surface(item,mode+2)


func place(a: Vector3,b: Vector3,fov: float) -> void:
    eye.fov = fov
    eye.global_position = a
    eye.look_at(b)


func run() -> void:
    for i in 35: await process_frame
    var ui = scene.get_node("UI")
    ui.open(ui.Screen.WALK)
    ui.hud.quiet = true
    ui.hide()
    ui.settings.values.vsync = false
    ui.settings.values.fps_cap = 0
    ui.settings.apply(scene,root)
    scene.walker.automated = true
    scene.walker.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
    # Настройки камеры игрока могут повторно выставить её угол во время съёмки.
    eye = Camera3D.new()
    eye.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
    eye.far = scene.walker.eyes.far
    scene.add_child(eye)
    eye.make_current()
    prepare()
    await physics_frame
    print("SIZE ",root.get_texture().get_size())
    check()
    var views := views()
    if "--match21" in OS.get_cmdline_user_args():
        # Масштаб UI зависит от высоты окна. Фиксируем разрешение именно кадра.
        if root.size_changed.is_connected(ui.rescale): root.size_changed.disconnect(ui.rescale)
        root.content_scale_factor = 1.
        root.content_scale_size = Vector2i(1850,1016)
        root.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT
        root.content_scale_aspect = Window.CONTENT_SCALE_ASPECT_IGNORE
        var road = views[1]
        place(road[0],road[1],road[2])
        for i in 60: await process_frame
        print("MEASURE ",root.get_texture().get_size())
        assert(root.get_texture().get_size()==Vector2(1850,1016))
        await price(1,road)
        quit()
        return
    for j in views.size():
        var v = views[j]
        place(v[0],v[1],v[2])
        for mode in [0,1]:
            select_variant(mode)
            for i in 28: await process_frame
            await RenderingServer.frame_post_draw
            root.get_texture().get_image().save_jpg(work+"/f%d_%d.jpg"%[j,mode],.94)
        if "--price" in OS.get_cmdline_user_args() and j==1:
            await price(j,v)
    quit()


func price_order() -> Array:
    return [0,1,1,0,0,1]


func price(j: int, v: Array) -> void:
    var viewport := root.get_viewport_rid()
    RenderingServer.viewport_set_measure_render_time(viewport,true)
    for mode in price_order():
        select_variant(mode)
        for i in 75: await process_frame
        var cpu := PackedFloat64Array()
        var gpu := PackedFloat64Array()
        var prev := Time.get_ticks_usec()
        for i in 300:
            var offset := Vector3.RIGHT*sin(TAU*i/300.)*.78
            place(v[0]+offset,v[1],v[2])
            await process_frame
            var now := Time.get_ticks_usec()
            cpu.append((now-prev)/1000.)
            gpu.append(RenderingServer.viewport_get_measured_render_time_gpu(viewport))
            prev = now
        cpu.sort()
        gpu.sort()
        print("TIME ",j," ",mode," ",cpu[149]," ",cpu[284]," ",gpu[149]," ",gpu[284])


func check_route(label: String, line: Array, width: float, y: float) -> void:
    var space := eye.get_world_3d().direct_space_state
    var cart := BoxShape3D.new()
    cart.size = Vector3(width,1.76,.14)
    var query := PhysicsShapeQueryParameters3D.new()
    query.shape = cart
    query.exclude = [scene.walker.get_rid()]
    var total := 0
    var blocked := 0
    for i in range(1,line.size()):
        var a: Vector2 = line[i-1]
        var b: Vector2 = line[i]
        var n := ceili(a.distance_to(b)/.1)
        for k in n+1:
            var q := a.lerp(b,float(k)/n)
            var p := Vector3(q.x,y,q.y)
            var ray := PhysicsRayQueryParameters3D.create(p+Vector3.UP*1.25,p-Vector3.UP*1.5)
            ray.exclude = query.exclude
            var hit := space.intersect_ray(ray)
            total += 1
            if hit.is_empty():
                blocked += 1
                if blocked==1: print(label," missing ground ",p)
                continue
            var angle := atan2(b.x-a.x,b.y-a.y)
            query.transform = Transform3D(Basis(Vector3.UP,angle),hit.position+Vector3.UP*1.02)
            var hits := space.intersect_shape(query,1)
            if not hits.is_empty():
                blocked += 1
                if blocked%13==1: print(label," obstacle ",q," ",hits[0].collider.get_path())
    print(label," clear ",total-blocked,"/",total)


func check() -> void:
    var routes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work+"/routes.json"))
    check_route("Wicket",[Vector2(298,107),Vector2(298,104),Vector2(298,96)],1.2,4.)
    for label in routes:
        var spec = routes[label]
        var points := []
        for p in spec[1]: points.append(Vector2(p[0],p[1]))
        check_route(label,points,1.2,spec[0])


func views() -> Array:
    return [
        [Vector3(300,5.6,108),Vector3(298.5,4.6,99),57],
        [Vector3(147.1,2.56,-53.3),Vector3(150.7,1.69,-65),60],
        [Vector3(133,5.12,140.5),Vector3(138,3.55,133.5),60],
        [Vector3(156.7,4.8,120.4),Vector3(161.2,3.53,114.3),60],
        [Vector3(200.5,4.35,80.8),Vector3(205,3.27,72.1),60],
        [Vector3(144,1.39,-157),Vector3(146,.55,-177),61],
        [Vector3(150.9,2.43,-65.1),Vector3(162,1.35,-76),61],
        [Vector3(133.9,2.68,-21),Vector3(133,1.7,-47),61],
        [Vector3(218,4.0,45),Vector3(201,3,28),61],
        [Vector3(143,19,-54),Vector3(149,0,-59),77],
        [Vector3(189,24,90),Vector3(176,2,100),76],
        [Vector3(149,18,127),Vector3(145,2,129),76]]
