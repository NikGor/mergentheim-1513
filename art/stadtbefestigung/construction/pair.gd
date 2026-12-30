extends SceneTree

var world := Node3D.new()
var camera := Camera3D.new()
var library := preload("res://materials/library.gd").new()

func _initialize() -> void:
    run.call_deferred()

func run() -> void:
    root.add_child(world)
    var day := load("res://day.tscn").instantiate() as WorldEnvironment
    world.add_child(day)
    var env := day.environment
    env.sky = (load("res://cloudy.tres") as Environment).sky
    env.background_energy_multiplier = 1.24
    env.ambient_light_color = Color(.921,.953,1.)
    env.ambient_light_energy = .62
    env.ssao_power = 1.31
    env.ssao_intensity = 1.94
    (day.get_node("Sun") as DirectionalLight3D).light_energy = 1.23
    world.add_child(camera)
    library.break_repeats()
    for key: String in ["O","B"]:
        var south := key=="O"
        var center := Vector3(-10,2.371926,190.5) if south else Vector3(231,2.555926,60)
        var model := load("res://"+key+".glb").instantiate() as Node3D
        model.rotation.y = atan2(.8,-9.) if south else atan2(-6.,-6.7)
        world.add_child(model)
        print(key," surfaces ",library.dress(model,.899,0.))
        var ends: Array = JSON.parse_string(FileAccess.get_file_as_string("res://"+key+".json"))
        var a: Array = ends[0]
        var b: Array = ends[1]
        var bridge := load("res://"+key+"bridge.glb").instantiate() as Node3D
        world.add_child(bridge)
        bridge.position = Vector3(a[0],a[2],a[1])-center
        bridge.rotation.y = atan2(a[0]-b[0],a[1]-b[1])
        for m: MeshInstance3D in bridge.find_children("*","MeshInstance3D",true,false):
            m.visible = m.name.ends_with("LOD0")
            if m.visible:
                library.dress(m,0.,bridge.position.y)
            if m.name.begins_with("COL_"):
                m.create_trimesh_collision()
        await physics_frame
        await physics_frame
        # До восьмиметровой отметки путь частично идёт по мосту. Проверка на его COL.
        var query := PhysicsShapeQueryParameters3D.new()
        var box := BoxShape3D.new()
        box.size = Vector3(2.4,2.95,3.44)
        query.shape = box
        var state := world.get_world_3d().direct_space_state
        query.transform = Transform3D(bridge.global_basis,bridge.to_global(Vector3(0,.1,-1.)))
        assert(not state.intersect_shape(query).is_empty(),"Не найден COL настила")
        for n in range(81):
            var point := model.to_global(Vector3(0,0,-4.5-.1*n))
            var t := -bridge.to_local(point).z
            point.y = bridge.position.y + t*(.0503 if south else .0325) + 1.68
            query.transform = Transform3D(model.global_basis,point)
            assert(state.intersect_shape(query).is_empty(),"Деталь моста в габарите")
        print(key," bridge ",model.to_local(bridge.position)," 81 clear")
        for n in range(41):
            var dist := 17.-n*.85
            camera.position = model.to_global(Vector3(.5,1.65+dist*(.05 if south else .035),-dist))
            camera.look_at(model.to_global(Vector3(.2,1.5,26.)))
            await RenderingServer.frame_post_draw
            if n in [8,13,20,27]:
                var sample := root.get_texture().get_image()
                sample.resize(360,300)
                sample.save_jpg(OS.get_cmdline_user_args()[0]+"/"+key+"walk"+str(n)+".jpg")
        for i in range(4):
            camera.fov = [61. if south else 56.,59. if south else 58.,63.,42.][i]
            if i==0:
                camera.position = bridge.to_global(Vector3(.64,1.65+(.745 if south else .543),-14.8 if south else -16.7))
            else:
                camera.position = model.to_global(Vector3(-3.2 if south else 3.2,1.207,22.)) if i==1 else model.to_global(Vector3(.5,1.97,-8.6))
            camera.look_at(model.to_global(Vector3(0,(9.04 if south else 8.94) if i!=2 else 1.8,-3. if i==0 else 2.8)))
            if i==3:
                camera.position = model.to_global(Vector3(1.38,1.92,-7.2))
                camera.look_at(model.to_global(Vector3(2.5,1.31,-4.5)))
            for n in range(7):
                await RenderingServer.frame_post_draw
            root.get_texture().get_image().save_png(OS.get_cmdline_user_args()[0]+"/"+key+str(i)+".png")
        model.queue_free()
        bridge.queue_free()
        await process_frame
    quit()
