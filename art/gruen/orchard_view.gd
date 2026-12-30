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
    var old := Summer.apply(floor_node,mask)
    for item in old:
        Summer.set_surface(item,2)
    changes = Summer.apply(floor_node,mask)
    var field_map := CompressedTexture2D.new()
    var error := field_map.load(work+"/fields.ctex")
    assert(error==OK)
    changes[-1][3].set_shader_parameter("plots",field_map)
    for i in old.size():
        assert(changes[i][0]==old[i][0] and changes[i][1]==old[i][1])
        changes[i][2]=old[i][3]
    scene.add_child(extra)
    var data: Array = JSON.parse_string(FileAccess.get_file_as_string(work+"/baeume.json"))
    var additions := {}
    for row in data:
        var model: Node
        if row.kind=="tree":
            row.points = [row.points[-1]]
            model = load("res://assets/city/"+row.id+".glb").instantiate()
        else:
            var doc := GLTFDocument.new()
            var state := GLTFState.new()
            var loaded := doc.append_from_file(work+"/"+row.asset+".glb",state)
            assert(loaded==OK)
            model = doc.generate_scene(state)
        row.near = 0.
        row.levels = [0,1,2]
        var parent := Node3D.new()
        parent.name = row.id
        extra.add_child(parent)
        additions[row.id]=parent
        var pieces := model.find_children("SM_*","MeshInstance3D",true,false)
        assert(pieces.size()==3)
        scene.city.scatter(parent,row,pieces,model.find_child("COL_"+row.asset,true,false))
        model.free()
    var town := scene.get_node("Town")
    for j in 3:
        for stem in ["Krone","Stamm"]:
            old_parts.append(town.get_node("SM_%s_2_%d"%[stem,j]))
    for j in 4:
        old_parts.append(town.get_node("SM_Garten_%d"%j))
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
    var views := [
        [Vector3(65.6,.67,-281.4),Vector3(18,.46,-302),36],
        [Vector3(22.5,.66,-290.5),Vector3(17,.44,-300),61],
        [Vector3(28,11,-286),Vector3(18,-1,-301),60],
        [Vector3(35,.65,-282.9),Vector3(17,.56,-301),49],
        [Vector3(-287,5,-18),Vector3(-292,3,-30),59],
        [Vector3(300,6.1,108),Vector3(295,5,96),57],
        [Vector3(-60,5.3,260),Vector3(-64,4,248),58]]
    for j in views.size():
        var v = views[j]
        place(v[0],v[1],v[2])
        for mode in [0,1]:
            select_variant(mode)
            for i in 28: await process_frame
            await RenderingServer.frame_post_draw
            root.get_texture().get_image().save_jpg(work+"/f%d_%d.jpg"%[j,mode],.94)
        if "--price" in OS.get_cmdline_user_args() and j==0:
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
                if blocked==1: print(label," obstacle ",q," ",hits[0].collider.get_path())
    print(label," clear ",total-blocked,"/",total)


func check() -> void:
    for site in [Vector3(-291,2,-29),Vector3(295,4,96),Vector3(17,-1,-302),Vector3(-64,3.3,248)]:
        var a := Vector2(site.x,site.z)
        check_route("Wicket "+str(site),[a+Vector2(3,10),a+Vector2(3,8),a+Vector2(3,-3)],1.2,site.y)
    var path := []
    for i in 49:
        path.append(Vector2(20+i,-281.-13.*exp(-.144*i)+.51*sin(i*.22)))
    check_route("Road",path,.76,-1.)
