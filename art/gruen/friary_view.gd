extends SceneTree

# Временная копия probe-0342 без автоматического вызова summer.apply в overlay.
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


func mask(path: String) -> Texture2D:
    var im := Image.load_from_file(work+"/"+path)
    im.generate_mipmaps()
    return ImageTexture.create_from_image(im)


func prepare() -> void:
    var floor_node = scene.get_node("Town/SM_Boden_Stadt")
    var old = preload("res://vorschau/prev.gd").apply(floor_node,mask("17c.png"))
    for item in old:
        Summer.set_surface(item,2)
    changes = Summer.apply(floor_node,mask("gardens.png"))
    for i in old.size():
        assert(changes[i][0]==old[i][0] and changes[i][1]==old[i][1])
        changes[i][2]=old[i][3]
    scene.add_child(extra)
    var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work+"/seated.json"))
    for row in data.items:
        if row.id not in ["west_hay","west_nettle","west_burdock"]: continue
        var installed: Dictionary = scene.city.rows.filter(func(r): return r.id==row.id)[0]
        row.points = row.points.slice(installed.points.size())
        print(row.id," +",row.points.size())
        row.near = installed.near
        row.levels = installed.levels
        var model: Node = load("res://assets/city/"+row.id+".glb").instantiate()
        var parent := Node3D.new()
        extra.add_child(parent)
        scene.city.scatter(parent,row,model.find_children("SM_*","MeshInstance3D",true,false),null)
        Summer.finish(row.id,parent)
        model.free()
    print("CITY ",scene.city.errors)


func select_variant(mode: int) -> void:
    extra.visible = mode==1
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
    check()
    var views := [
        [Vector3(-4,20,184),Vector3(48,7,130),46],
        [Vector3(16,26,169),Vector3(25,2,146),60],
        [Vector3(10,4,159),Vector3(31,3,144),63],
        [Vector3(19,5,178),Vector3(59,4,166),58],
        [Vector3(65,5.6,167),Vector3(92,4,158),62],
        [Vector3(31,20,-260),Vector3(42,0,-231),60],
        [Vector3(198,24,44.5),Vector3(209,2,35),51],
        [Vector3(12,4,135),Vector3(22,4,132),60],
        [Vector3(56,30,187),Vector3(68,2,166),66],
        [Vector3(27,4.6,143),Vector3(32,3,138),63],
        [Vector3(197,12,32),Vector3(211,4,34),60]]
    for j in views.size():
        var v = views[j]
        place(v[0],v[1],v[2])
        for mode in [0,1]:
            select_variant(mode)
            for i in 28: await process_frame
            await RenderingServer.frame_post_draw
            root.get_texture().get_image().save_jpg(work+"/f%d_%d.jpg"%[j,mode],.94)
        if "--price" in OS.get_cmdline_user_args() and j in [0,2,4]:
            await price(j,v)
    quit()


func price(j: int, v: Array) -> void:
    var viewport := root.get_viewport_rid()
    RenderingServer.viewport_set_measure_render_time(viewport,true)
    for mode in [0,1,1,0,0,1]:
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


func check_route(label: String, line: Array, width: float) -> void:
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
            var p := Vector3(q.x,1.58+(q.y-132.)*.023+(q.x-22.)*.015,q.y)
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
                if blocked==1: print(label," obstacle ",q," ",hits[0].collider.get_path())
    print(label," clear ",total-blocked,"/",total)


func check() -> void:
    check_route("Gate",[Vector2(5.8,159.3),Vector2(8,159.3),Vector2(14.35,157.91),
            Vector2(32.24,150.66),Vector2(34.15,150.27)],1.74)
    check_route("Patrol",[Vector2(7,178.4),Vector2(18,179.1),Vector2(26,177.64),
            Vector2(34,174.8),Vector2(42,170.8),Vector2(48,169.7),Vector2(58,167.75),
            Vector2(72,164.5),Vector2(84,160.8),Vector2(97,156.3),Vector2(109.6,152.1)],1.74)
    check_route("Church",[Vector2(19.05,156.01),Vector2(23.35,152.10),Vector2(28.47,147.26),
            Vector2(31.52,142.33),Vector2(32.60,139.55),Vector2(32.30,138.50)],.70)
