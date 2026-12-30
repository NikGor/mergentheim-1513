extends "res://route.gd"
## Перед осмотром скопировать day.tscn, summer.tres, cloudy.tres и clouds.jpg.
func photo(label: String, p: Vector3, target: Vector3, angle: float) -> void:
    cam.position = p
    cam.look_at(target)
    cam.fov = angle
    cam.reset_physics_interpolation()
    for i in 8:
        await RenderingServer.frame_post_draw
    if root.get_texture().get_image().save_jpg(dest.path_join(label+".jpg"),.94)!=OK:
        failed += 1
    print(label," ",p," -> ",target)

func setup_day() -> DirectionalLight3D:
    world = (load("res://world/market_lane.tscn") as PackedScene).instantiate() as World
    world.get_node("Walker").automated = true
    root.add_child(world)
    world.get_node("Guide").hide()
    world.get_node("UI").hide()
    world.city.palette.library.break_repeats()
    var day := preload("day.tscn").instantiate() as WorldEnvironment
    var env := day.environment
    env.sky = preload("cloudy.tres").sky
    env.background_energy_multiplier = 1.24
    env.ambient_light_sky_contribution = 0
    env.ambient_light_color = Color(.921,.953,1)
    env.ambient_light_energy = .62
    env.ssao_power = 1.31
    env.ssao_intensity = 1.94
    env.tonemap_exposure = .97
    world.get_node("Day").environment = env
    world.sun.hide()
    var sun := day.get_node("Sun") as DirectionalLight3D
    day.remove_child(sun)
    day.free()
    world.add_child(sun)
    sun.light_energy = 1.23
    cam = Camera3D.new()
    cam.far = 1500
    world.add_child(cam)
    cam.make_current()
    dest = OS.get_cmdline_user_args()[0]
    await physics_frame
    await physics_frame
    space = world.get_world_3d().direct_space_state
    return sun

func inspect() -> void:
    var sun := await setup_day()
    if dest.ends_with("barn"):
        await barn(sun)
        quit(1 if failed else 0)
        return
    var wing: Node3D = world.city.roots.schloss
    var bank: Vector3 = VIEWS.west_bank_sun[0]
    bank.y = floor_at(bank)+1.65
    await photo("bank",bank,VIEWS.west_bank_sun[1],38)
    # Дополнительный скользящий свет. Наклон к поверхности задаётся
    # в местной системе крыла. До каждой цели по лучу ровно три метра.
    sun.rotation_degrees = Vector3(-33.63,-79.7,0)
    await photo("shore",bank,VIEWS.west_bank_sun[1],38)
    for spot in [["seam",-20.56,1.54,54],["foot",-15.7,.44,29],["window",-4.42,5.91,36]]:
        var target := Vector3(spot[1],spot[2],0)
        var offset := Vector3(2,.46,1.84).normalized()*3
        await photo(spot[0],wing.to_global(target+offset),wing.to_global(target),spot[3])
    if not dest.ends_with("before"):
        for i in 81:
            var x := lerpf(-23,-2,i/80.)
            cam.position = wing.to_global(Vector3(x+1.6,2.1,3))
            cam.look_at(wing.to_global(Vector3(x,1.84,0)))
            cam.fov = 58
            await RenderingServer.frame_post_draw
            if i%20==0:
                root.get_texture().get_image().save_jpg(dest.path_join("walk%d.jpg"%i),.88)
    quit(1 if failed else 0)

func barn(sun: DirectionalLight3D) -> void:
    var model: Node3D = world.city.roots.schloss_barn_2
    approaches(model)
    sun.rotation_degrees = Vector3(-57.204611,26.863305,0)
    await photo("gable",model.to_global(Vector3(-5.537,1.64,12.039)),model.to_global(Vector3(-2.312,5.489,0)),58.327)
    await photo("corner",model.to_global(Vector3(-24,1.65,13)),model.to_global(Vector3(-3,6.1,-13)),45)
    await photo("gate_day",model.to_global(Vector3(-16.24,1.58,-11.99)),model.to_global(Vector3(-9,2.38,-10.65)),46)
    await photo("north",model.to_global(Vector3(-25,6.8,-51)),model.to_global(Vector3(-7,6,-29)),49)
    await photo("east",model.to_global(Vector3(15,1.65,-30)),model.to_global(Vector3(9,2,-23)),57)
    sun.rotation_degrees = Vector3(-33.63,-79.7,0)
    await photo("court",model.to_global(Vector3(-21,1.65,-4.8)),model.to_global(Vector3(-10,4.52,-21)),50)
    await photo("gate",model.to_global(Vector3(-16.24,1.58,-11.99)),model.to_global(Vector3(-9,2.38,-10.65)),46)
    await photo("trace",model.to_global(Vector3(-8.1,1.65,6)),model.to_global(Vector3(-6,2.51,0)),55)
    await photo("planks",model.to_global(Vector3(-11.25,1.65,-10.07)),model.to_global(Vector3(-8.67,1.35,-10.65)),54)
    await photo("shutters",model.to_global(Vector3(-1.32,5.62,4.27)),model.to_global(Vector3(-1.54,6.37,0)),37)
    await photo("edge",model.to_global(Vector3(-18.4,1.65,-5.7)),model.to_global(Vector3(-13.2,.18,-10.26)),47)
    for i in 81:
        var t := i/80.
        cam.position = model.to_global(Vector3(-15,1.65,4-37*t))
        cam.look_at(model.to_global(Vector3(-9,2.12,-4-27*t)))
        await RenderingServer.frame_post_draw
        if i%20==0:
            root.get_texture().get_image().save_jpg(dest.path_join("side%d.jpg"%i),.88)
    for i in 121:
        var d := lerpf(165.,24.,i/120.)
        var aim := model.to_global(Vector3(0,6.4,-20))
        cam.position = aim+Vector3(-.84,.25,.49).normalized()*d
        cam.look_at(aim)
        cam.fov = clampf(1950./d,12.,58.)
        await RenderingServer.frame_post_draw
        if i in [0,28,92,115]:
            await photo("range%d"%i,cam.position,aim,cam.fov)


func approaches(model: Node3D) -> void:
    var body := model.get_node("Solid") as StaticBody3D
    var cap := CapsuleShape3D.new()
    cap.radius = .34
    cap.height = 1.8
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape = cap
    q.exclude = [world.walker.get_rid()]
    var worst := 0.0
    var checks := 0
    for gate: float in [10.65,29.]:
        for offset: float in [-1.12,0.,1.12]:
            var previous := 0.
            for i in 121:
                var pos := model.to_global(Vector3(-15.06+.05*i,1.,-gate-offset))
                var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(pos,pos-Vector3.UP*2.))
                if hit.is_empty():
                    failed += 1
                    continue
                pos.y = hit.position.y
                if i:
                    worst = maxf(worst,absf(pos.y-previous))
                previous = pos.y
                q.transform = Transform3D(Basis(),pos+Vector3.UP*.95)
                if not space.intersect_shape(q,1).is_empty():
                    failed += 1
                checks += 1
            for height: float in [1.45,3.54]:
                var start := model.to_global(Vector3(-11,height,-gate-offset))
                var end := model.to_global(Vector3(-8,height,-gate-offset))
                var door := space.intersect_ray(PhysicsRayQueryParameters3D.create(start,end))
                if door.get("collider")!=body or absf(model.to_local(door.position).x+8.67)>.002:
                    failed += 1
    if worst>.033:
        failed += 1
    print("Подходы к амбару ",checks," перепад на 5 см ",worst," ошибок ",failed)
