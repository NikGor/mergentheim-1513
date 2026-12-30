extends SceneTree

func _initialize():
    run.call_deferred()

func run():
    var world=load("res://world/market_lane.tscn").instantiate()
    world.get_node("Walker").automated=true
    root.add_child(world)
    world.get_node("UI").hide()
    world.get_node("Guide").hide()
    world.get_node("Day").environment=null
    world.sun.hide()
    var day: WorldEnvironment=load("res://day.tscn").instantiate()
    world.add_child(day)
    var env:=day.environment
    env.sky=load("res://cloudy.tres").sky
    env.background_energy_multiplier=1.24
    env.ambient_light_sky_contribution=0.
    env.ambient_light_color=Color(.921,.953,1.)
    env.ambient_light_energy=.62
    env.tonemap_exposure=.97
    env.ssao_power=1.31
    env.ssao_intensity=1.94
    day.get_node("Sun").light_energy=1.23
    await physics_frame
    await physics_frame
    var c=Camera3D.new()
    world.add_child(c)
    c.make_current()
    for x in [0]:
        var z=0.0 if x==0 else -8.0
        var space=world.get_world_3d().direct_space_state
        var hit=space.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(x,1,z),Vector3(x,-3,z),1,[world.walker.get_rid()]))
        if hit.is_empty():continue
        c.global_position=hit.position+Vector3.UP*1.65
        c.look_at(Vector3(-2,19,-64))
        c.fov=46
        for i in 12:await RenderingServer.frame_post_draw
        print(c.global_position)
        root.get_texture().get_image().save_jpg(OS.get_cmdline_user_args()[0]+"/markt"+str(x)+".jpg",.9)
    # Юго-восточное ребро у двери башни, камера идёт вокруг него.
    var tower=world.city.roots["johannes-turm"]
    var corner: Vector3=tower.to_global(Vector3(11.125,0,-3.05))
    for j in 121:
        var a: float=lerpf(.18,1.4,j/120.)
        c.position=corner+Vector3(sin(a)*2.8,1.5,cos(a)*2.8)
        c.look_at(corner+Vector3.UP*2.15)
        c.fov=65
        await RenderingServer.frame_post_draw
        if j==60:root.get_texture().get_image().save_jpg(OS.get_cmdline_user_args()[0]+"/corner.jpg",.91)
    print("PASS market + 121 frames")
    quit()
