extends SceneTree

# Временный стенд для копии выпуска. Сравнение в одном процессе, без повторного импорта города.
var scene: Node
var walker: CharacterBody3D
var old: Array[Node3D] = []
var fresh := Node3D.new()
var soil: MeshInstance3D
var changes: Array
var compare := "--surface" in OS.get_cmdline_user_args()
var work := OS.get_cmdline_user_args()[0]

func _initialize() -> void:
    scene = load("res://world/market_lane.tscn").instantiate()
    root.add_child(scene)
    current_scene = scene
    run.call_deferred()

func gardens() -> void:
    scene.add_child(fresh)
    soil = scene.get_node("Town/SM_Boden_Stadt")
    var mask := Image.load_from_file(work+"/gardens.png")
    mask.generate_mipmaps()
    var previous: Array = []
    if compare:
        var first := Image.load_from_file(work+"/before.png")
        first.generate_mipmaps()
        previous = load("res://vorschau/before.gd").apply(soil,ImageTexture.create_from_image(first))
        for item in previous:
            item[0].set_surface_override_material(item[1],item[2])
    changes = preload("res://vorschau/summer.gd").apply(soil,ImageTexture.create_from_image(mask))
    if compare:
        for i in previous.size():
            assert(changes[i][0]==previous[i][0] and changes[i][1]==previous[i][1])
            changes[i][2]=previous[i][3]
    for id: String in scene.city.roots:
        if not id.begins_with("gruen_"):
            continue
        for group: Node in scene.city.roots[id].get_children():
            if group is MultiMeshInstance3D:
                var p: Vector3 = group.multimesh.get_instance_transform(0).origin
                if p.x > -145 and p.x < -90 and p.z > -5 and p.z < 24:
                    old.append(group)
    var plan := "/seated.json" if "--seated" in OS.get_cmdline_user_args() else "/west.json"
    var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work+plan))
    for row: Dictionary in data.items:
        var model: Node
        if row.source.ends_with("Gruen.blend"):
            model = load("res://assets/city/gruen_"+row.asset.to_lower()+".glb").instantiate()
        else:
            var gltf := GLTFDocument.new()
            var state := GLTFState.new()
            if gltf.append_from_file(work+"/"+row.asset+".glb",state) != OK:
                quit(1)
                return
            model = gltf.generate_scene(state)
        var pieces := model.find_children("SM_*","MeshInstance3D",true,false)
        row.near = 0.0
        row.levels = range(pieces.size())
        var parent := Node3D.new()
        parent.name = row.asset
        fresh.add_child(parent)
        scene.city.scatter(parent,row,pieces,model.find_child("COL_"+row.asset,true,false))
        preload("res://vorschau/summer.gd").finish(row.id,parent)
        model.free()
    print("GARDEN ",old.size()," replaced, ",fresh.get_child_count()," new ",scene.city.errors)

func show_gardens(mode: int) -> void:
    for group in old: group.visible = not mode and not compare
    fresh.visible = compare or mode==1
    for item in changes:
        preload("res://vorschau/summer.gd").set_surface(item,2+mode)

func approach() -> void:
    # Капсула игрока над грунтом. Проверяем свободный путь от калитки до ступени.
    var space := walker.get_world_3d().direct_space_state
    var capsule := CapsuleShape3D.new()
    capsule.radius = .31
    capsule.height = 1.78
    var test := PhysicsShapeQueryParameters3D.new()
    test.shape = capsule
    test.exclude = [walker.get_rid()]
    var blocked := 0
    for i in 101:
        var p := Vector3(-25.2,-.33,-46.8).lerp(Vector3(-25.39,-.33,-57.7),i*.01)
        var ray := PhysicsRayQueryParameters3D.create(p+Vector3.UP*.48,p-Vector3.UP)
        ray.exclude = test.exclude
        var hit := space.intersect_ray(ray)
        if hit.is_empty():
            blocked += 1
            continue
        test.transform = Transform3D(Basis.IDENTITY,hit.position+Vector3.UP*.95)
        var hits := space.intersect_shape(test,1)
        if not hits.is_empty():
            blocked += 1
            if blocked==1: print("OBSTACLE ",p," ",hits[0].collider.get_path())
    print("SOUTH PORTAL ",101-blocked,"/101 clear")

func run() -> void:
    for i in 30: await process_frame
    walker = scene.walker
    var ui = scene.get_node("UI")
    ui.open(ui.Screen.WALK)
    ui.hud.quiet = true
    ui.hide()
    ui.settings.values.vsync = false
    ui.settings.values.fps_cap = 0
    ui.settings.apply(scene,root)
    walker.automated = true
    walker.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
    gardens()
    await physics_frame
    approach()
    var views := [
        [Vector3(-83,.56,60),Vector3(-84,3,43),63],
        [Vector3(-224.8,5.64,22),Vector3(-196,1,16),61],
        [Vector3(-112,110,66),Vector3(-112,0,9),54],
        [Vector3(-100,.5,54),Vector3(-112,2,60),60],
        [Vector3(-207,1,24),Vector3(-190,2,12),59],
        [Vector3(-85,.52,59),Vector3(-86,2,31),52],
        [Vector3(-221.2,5.64,28.5),Vector3(-197,2,15),63],
        [Vector3(-213,13.2,43),Vector3(-167,1,2),55],
        [Vector3(-218.5,.95,21),Vector3(-222,2,17),57],
        [Vector3(-123,1,13),Vector3(-121,2,3),64],
        [Vector3(76,99,47),Vector3(76,0,-13),60],
        [Vector3(7,.25,47),Vector3(36,4,50),59],
        [Vector3(69,.3,-6),Vector3(69,3,-40),62],
        [Vector3(82,34,11),Vector3(76,1,-57),63],
        [Vector3(48,21,59),Vector3(59,2,30),61],
        [Vector3(77,.4,-49),Vector3(64,2,-44),65],
        [Vector3(63,.5,34),Vector3(49,2,43),62],
        [Vector3(29,3.8,44),Vector3(30,3,56),58],
        [Vector3(48,.2,-6),Vector3(90,4,-10),62],
        [Vector3(4,39,50),Vector3(56,2,36),60],
        [Vector3(-25.2,-.22,-47.9),Vector3(-25.39,1.55,-58.72),64],
        [Vector3(-13,-.32,-54.4),Vector3(3.2,2.25,-55.15),62],
        [Vector3(-5,47,-28),Vector3(-5,-.4,-74),62],
        [Vector3(53.94,1.5,102.94),Vector3(53,2.1,100.95),62],
        [Vector3(-51.5,.95,145.33),Vector3(-52.75,1.51,143.5),61],
        [Vector3(-32,-1.05,-206.5),Vector3(-32.8,-.52,-208.7),57],
        [Vector3(83.78,.5,-43.1),Vector3(82.54,1.08,-44.95),66],
        [Vector3(66.63,.56,39.27),Vector3(65.54,1.22,37.34),61],
        [Vector3(11,63,175),Vector3(28,1,100),64],
        [Vector3(-9,33,-239),Vector3(-31,0,-191),60],
        [Vector3(36,20,61),Vector3(59,1,101),64],
        [Vector3(-78,290,111),Vector3(-22,0,-17),72],
        [Vector3(-21,-.31,-49.7),Vector3(3,2,-54),58],
        [Vector3(-31.9,-1,-209.6),Vector3(-32.72,-.44,-208.34),59],
        [Vector3(-113.4,.51,2.18),Vector3(-113.95,1.08,.67),62],
        [Vector3(-117.67,.17,-72.23),Vector3(-118.55,1.12,-69.15),64],
        [Vector3(-114,11.44,-75),Vector3(-118,1,-57),63],
        [Vector3(-3.2,-.33,-53.6),Vector3(3.2,2.52,-55.15),69],
        [Vector3(-31,8.35,179),Vector3(-53,2,152),62],
        [Vector3(58.95,1.65,101.26),Vector3(56.5,2.12,103.3),58],
        [Vector3(53,16,77),Vector3(53,1,102),68],
        [Vector3(-39,6,-220),Vector3(-30,0,-203),65],
        [Vector3(-53,28,183),Vector3(-44,2,139),62],
        [Vector3(-207.91,14.6,43.97),Vector3(-170,1,1),61],
        [Vector3(-19,7.85,185),Vector3(-45,1.4,153),65],
        [Vector3(-207.91,12.9,43.97),Vector3(-197,.6,12),60],
        [Vector3(-33,7.8,182),Vector3(-55,1.1,155),57],
        [Vector3(-5,59,25),Vector3(0,0,10),58],
        [Vector3(1,.41,62),Vector3(-1,1.4,30),61],
        [Vector3(24,.18,-7.2),Vector3(-4,1,-5),63],
        [Vector3(11,.0,-3),Vector3(12,.6,-6.8),60],
        [Vector3(0,35,3),Vector3(0,0,-6),60],
        [Vector3(-3,.26,33),Vector3(8,1,5),62],
        [Vector3(5,.36,52),Vector3(8,.3,48),58],
        [Vector3(-7,1.34,157),Vector3(-2,1,100),64],
        [Vector3(-23,.47,70),Vector3(3,1,69.4),65]]
    for j in views.size():
        if not compare and j>=43: continue
        if compare and j not in [1,3,22,29,42] and j<43: continue
        if "--meadow" in OS.get_cmdline_user_args() and j>=47: continue
        if "--market" in OS.get_cmdline_user_args() and j<47: continue
        if "--sheet" in OS.get_cmdline_user_args() and j not in [1,3] and j<20:
            continue
        if "--town" in OS.get_cmdline_user_args() and j<20:
            continue
        if "--price" in OS.get_cmdline_user_args() and j not in [1,3]:
            continue
        if "--east" in OS.get_cmdline_user_args() and j<10:
            continue
        if "--street-only" in OS.get_cmdline_user_args() and j != 3:
            continue
        if "--wall-only" in OS.get_cmdline_user_args() and j != 1:
            continue
        var a: Vector3 = views[j][0]
        var b: Vector3 = views[j][1]
        var yaw := atan2(a.x-b.x,a.z-b.z)
        var pitch := (b-a-Vector3.UP*1.65).normalized().y
        walker.eyes.fov = views[j][2]
        for mode in [0,1]:
            show_gardens(mode)
            walker.place(a,yaw,asin(pitch))
            for i in 45: await process_frame
            await RenderingServer.frame_post_draw
            root.get_texture().get_image().save_jpg(work+"/view%d_%d.jpg"%[j,mode],.94)
        if (j in [1,3,11,12] and "--gardens" in OS.get_cmdline_user_args()) or (j in [47,48,49] and "--road-price" in OS.get_cmdline_user_args()):
            # До измерения дать движку показать все направления и загрузить шейдеры.
            for i in 360:
                walker.rotation.y = yaw+TAU*i/360.
                await process_frame
            for mode in [0,1,1,0,0,1]:
                show_gardens(mode)
                for i in 90: await process_frame
                var times := PackedFloat64Array()
                var previous := Time.get_ticks_usec()
                for i in 360:
                    walker.rotation.y = yaw+TAU*i/360.
                    await process_frame
                    var now := Time.get_ticks_usec()
                    times.append((now-previous)/1000.)
                    previous = now
                times.sort()
                print("TIME ",j," ",mode," ",times[179]," ",times[341])
    quit()
