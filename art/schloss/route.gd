extends SceneTree
## Только во временной копии с установленными строками замка.
const World = preload("res://world/market_lane.gd")
const VIEWS := {
    "frame_side_sun":[Vector3(181.2,8.48,-26.44),Vector3(181.90,8.52,-29.95),31.0],
    "frame_sun":[Vector3(175.95,9.3,-25.13),Vector3(181.90,8.52,-29.95),22.0],
    "frame_shadow":[Vector3(175.95,9.3,-25.13),Vector3(181.90,8.52,-29.95),22.0],
    "foot_sun":[Vector3(171.30,3.8,-39.02),Vector3(177.19,3.64,-45.38),31.0],
    "blocked_sun":[Vector3(177.25,5.08,-30.07),Vector3(183.09,5.74,-26.02),33.0],
    "bond_sun":[Vector3(176.45,4.05,-41.43),Vector3(177.17,4.38,-45.39),36.0],
    "west_full_sun":[Vector3(146,0,-24),Vector3(183.185,13.8,-31.36),61.0],
    "survey_sun":[Vector3(180.507291,3.703548,28.273275),Vector3(191.508195,20.176897,-10.561821),74.0],
    "west_detail_sun":[Vector3(155.1,0,-29),Vector3(184.43,7.4,-20.47),34.0],
    "west_hall_sun":[Vector3(171,5.1,-13),Vector3(187.37,10.5,-12.1),39.0],
    "west_bank_sun":[Vector3(152.17,0,-34),Vector3(178.25,1.31,-34.9),38.0],
    "west_north_sun":[Vector3(160,2.4,-48),Vector3(178.26,6.41,-43.27),39.0],
    "joint_north_sun":[Vector3(199,36,-32),Vector3(180,13,-53),42.0],
    "joint_south_sun":[Vector3(203,36,-43),Vector3(196,13,-8),38.0],
    "burgstrasse":[Vector3(30,0,-3.3),Vector3(188.4,11,-21),61.0],
    "square":[Vector3(146,0,-24),Vector3(186,11,-25),48.0],
    "axis_original":[Vector3(153.40,0,-70.90),Vector3(170.5,5.25,-80.63),49.0],
    "photo_gate_sun":[Vector3(150.74,0,-68.07),Vector3(170.10,9.42,-80.45),52.0],
    "wing":[Vector3(168,0,-7),Vector3(187,14,-20),65.0],
    "photo_west":[Vector3(180,0,28),Vector3(191.4,13.50,-10),50.0],
    "photo_city":[Vector3(156.7,0,-72.78),Vector3(169.21,6.70,-79.9),53.0],
    "photo_yard":[Vector3(197.49,0,-95.99),Vector3(178.22,10.73,-85.02),56.0],
    "photo_side":[Vector3(155.1,0,-62.41),Vector3(175.35,10.5,-82.46),56.0],
    "supports":[Vector3(157.36,0,-65.94),Vector3(164.13,-.98,-77.65),41.0],
    "under":[Vector3(159.7,-1.47,-70.41),Vector3(164.16,-1.13,-77.35),54.0],
    "west_sun":[Vector3(146,0,-24),Vector3(186,11.38,-25),54.0],
    "entry_sun":[Vector3(153.40,0,-70.90),Vector3(170.5,8.56,-80.63),60.0],
    "bridge":[Vector3(153.40,0,-70.90),Vector3(170.5,8.56,-80.63),60.0],
    "bank":[Vector3(154.4,0,-62),Vector3(167,4.1,-79.2),46.0],
    "portal":[Vector3(161.08,0,-75.27),Vector3(169.21,3.8,-79.90),47.0],
    "leaf":[Vector3(168.75,0,-79.14),Vector3(171.4,2.52,-79.00),63.0],
    "inside":[Vector3(173.7,0,-82.46),Vector3(182.9,2.17,-87.7),65.0],
    "rushes":[Vector3(158.38,0,-68.49),Vector3(169.89,-1.62,-74.7),54.0],
    "guard":[Vector3(181.35,0,-97.18),Vector3(171.72,4.2,-90.97),58.0],
    "yard":[Vector3(179.67,0,-85.91),Vector3(201.25,4.32,-99.04),63.0],
    "shield_sun":[Vector3(165.75,6.6,-75.99),Vector3(170.077,7.46,-78.415),25.0],
    "watch_sun":[Vector3(164.66,0,-77.27),Vector3(169.48,7.44,-79.52),56.0],
    "court":[Vector3(192.0,0,-92.89),Vector3(177,9.3,-84.33),57.0],
    "aerial":[Vector3(87,110,93),Vector3(211,3,-76),48.0],
}
var world: World
var space: PhysicsDirectSpaceState3D
var cam: Camera3D
var dest: String
var failed := 0

func _initialize() -> void:
    inspect.call_deferred()

func floor_at(p: Vector3) -> float:
    var q := PhysicsRayQueryParameters3D.create(Vector3(p.x,3.65,p.z),Vector3(p.x,-8,p.z),1,[world.walker.get_rid()])
    var hit := space.intersect_ray(q)
    assert(not hit.is_empty(),str(p))
    return hit.position.y

func path() -> void:
    var start := Vector3(159.476046,0,-74.360132)
    var d := start.direction_to(Vector3(169.21,0,-79.90))
    var cap := CapsuleShape3D.new()
    cap.radius = .34
    cap.height = 1.8
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape = cap
    q.exclude = [world.walker.get_rid()]
    var worst := 0.0
    var checks := 0
    for offset in [-1.20,0.,1.20]:
        var last := 0.0
        for i in range(-120,550):
            var p := start + d * (.05*i) + d.cross(Vector3.UP)*float(offset)
            p.y = floor_at(p)
            if i > -120:
                worst = maxf(worst,absf(last-p.y))
            last = p.y
            q.transform = Transform3D(Basis(),p+Vector3.UP*.95)
            if not space.intersect_shape(q,1).is_empty():
                if failed < 4:
                    push_error("Пересечение "+str(p))
                failed += 1
            checks += 1
            if offset == 0. and i%3==0:
                cam.position = p + Vector3.UP*1.65
                cam.look_at(cam.position+d+Vector3.UP*.122)
                await RenderingServer.frame_post_draw
    print("Капсула ",checks," перепад на 5 см ",worst," пересечений ",failed)
    if worst > .026:
        failed += 1

func from_gate(x: float,z: float) -> Vector3:
    return Vector3(169.21,0,-79.90)+Vector3(.4946311,0,.86910303)*x+Vector3(.86910303,0,-.4946311)*z

func guard_path() -> void:
    var cap := CapsuleShape3D.new()
    cap.radius = .34
    cap.height = 1.8
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape = cap
    q.exclude = [world.walker.get_rid()]
    var checks := 0
    var worst := 0.0
    var before := failed
    # Марш, площадка, выход через перила и оба конца одного хода.
    var route := [from_gate(-5.36,11.22),from_gate(-14.29,11.22),from_gate(-14.29,6.45),
                  from_gate(-13.92,6.45),from_gate(-8.16,6.45),from_gate(-7.65,6.45),
                  from_gate(-7.65,5.27),from_gate(-14.21,5.27),from_gate(-4.84,5.27)]
    for i in range(1,route.size()):
        var n := ceili(route[i-1].distance_to(route[i])/.05)
        var last := 0.0
        for j in range(n+1):
            var p: Vector3 = route[i-1].lerp(route[i],float(j)/n)
            var ray := PhysicsRayQueryParameters3D.create(p+Vector3.UP*6.8,p-Vector3.UP*7,1,q.exclude)
            var hit := space.intersect_ray(ray)
            if hit.is_empty():
                failed += 1
                continue
            p.y = hit.position.y
            if j>0:
                worst = maxf(worst,absf(last-p.y))
            last = p.y
            # Нижняя полусфера на наклонной плоскости касается её выше точки под осью.
            var margin := .145 if i in [3,4,5] else .05
            q.transform = Transform3D(Basis(),p+Vector3.UP*(.9+margin))
            if not space.intersect_shape(q,1).is_empty():
                if failed-before < 16:
                    push_error("Стража "+str([i,j,p]))
                failed += 1
            checks += 1
            if j%5==0:
                cam.position = p + Vector3.UP*1.65
                cam.look_at(cam.position+route[i-1].direction_to(route[i])+Vector3.UP*(.55 if i==4 else -.11))
                await RenderingServer.frame_post_draw
    print("Смена ",checks," перепад на 5 см ",worst," пересечений ",failed-before)
    if worst>.06:
        failed += 1

func inspect() -> void:
    world = (load("res://world/market_lane.tscn") as PackedScene).instantiate() as World
    world.get_node("Walker").automated = true
    root.add_child(world)
    world.get_node("Guide").hide()
    world.get_node("UI").hide()
    world.city.palette.library.break_repeats()
    var day := (load("res://day.tscn") as PackedScene).instantiate()
    world.get_node("Day").environment = day.environment
    world.sun.hide()
    var sun := day.get_node("Sun")
    day.remove_child(sun)
    day.free()
    world.add_child(sun)
    cam = Camera3D.new()
    cam.far = 1500
    world.add_child(cam)
    cam.make_current()
    dest = OS.get_cmdline_user_args()[0]
    await physics_frame
    await physics_frame
    space = world.get_world_3d().direct_space_state
    for piece: MeshInstance3D in world.city.roots.burggraben.find_children("SM_*","MeshInstance3D",true,false):
        piece.set_instance_shader_parameter("flow_speed",0.0)
    await path()
    await guard_path()
    # Проход вдоль рва с поворотом от северного угла к залу.
    cam.fov = 56
    for i in 91:
        var t := i / 90.0
        var eye := Vector3(149.5,0,-41).lerp(Vector3(156,0,-8), t)
        eye.y = floor_at(eye)+1.65
        cam.position = eye
        cam.look_at(Vector3(178,8.6,-44).lerp(Vector3(189,10,-10), t))
        await RenderingServer.frame_post_draw
        if i%15==0:
            var view := root.get_texture().get_image()
            if view.save_jpg(dest.path_join("walk_%02d.jpg"%i),.90)!=OK:
                failed += 1
    print("Крыло, 91 положение камеры")
    for key in VIEWS:
        sun.rotation_degrees = Vector3(-33.63,-79.7,0) if key.ends_with("_sun") else Vector3(-57.204611,26.863305,0)
        var p: Vector3 = VIEWS[key][0]
        if p.y==0:
            p.y = floor_at(p) + 1.65
        cam.position = p
        cam.look_at(VIEWS[key][1])
        cam.fov = VIEWS[key][2]
        cam.reset_physics_interpolation()
        if key=="burgstrasse":
            var hits := 0
            for i in 21:
                var target := Vector3(185.72,22.0,-20.18)+Vector3(.292,0,.956)*(.35*(i-10))
                var q := PhysicsRayQueryParameters3D.create(p,target,1,[world.walker.get_rid()])
                var hit := space.intersect_ray(q)
                if hit.get("collider")==world.city.roots.blaeserturm.get_node("Solid"):
                    hits += 1
            print("Лучи с улицы в башню ",hits," / 21")
            if hits<17:
                failed += 1
        for i in 10:
            await RenderingServer.frame_post_draw
        var image := root.get_texture().get_image()
        if key.begins_with("photo_"):
            var w := int(image.get_height()*.663)
            image = image.get_region(Rect2i(int((image.get_width()-w)*.5),0,w,image.get_height()))
        if image.save_jpg(dest.path_join(key+".jpg"),.91)!=OK:
            failed += 1
        print(key," ",p)
    # Снимки пробных объёмов только после измерений игровой сцены.
    for study in ["wing","yard","grain0","grain1","grain2"]:
        var trial_path := dest.path_join("../"+study+".glb").simplify_path()
        if not FileAccess.file_exists(trial_path):
            continue
        var doc := GLTFDocument.new()
        var state := GLTFState.new()
        assert(doc.append_from_file(trial_path,state)==OK)
        var model := doc.generate_scene(state) as Node3D
        world.add_child(model)
        var replace := ["schloss"] if study=="wing" else ["schloss_barn_1","schloss_barn_2","schloss_barn_3"]
        if study.begins_with("grain"):
            replace = ["schloss_barn_2"]
        for key in replace:
            world.city.roots[key].hide()
        if study=="wing":
            model.transform = world.city.roots.schloss.transform
        var views := {
            "form_square":[Vector3(146,0,-24),Vector3(183.185,13.8,-31.36),61.0],
            "form_south":VIEWS.photo_west,
            "form_bank":[Vector3(152.17,0,-34),Vector3(178.25,1.31,-34.9),38.0],
            "form_detail":[Vector3(155.1,0,-29),Vector3(184.43,7.4,-20.47),34.0]}
        if study=="yard":
            views = {
                "court_gate":[Vector3(179.67,0,-85.91),Vector3(228,3.8,-122),53.0],
                "court_inner":[Vector3(230.68,0,-70.39),Vector3(263,4.92,-137),48.0]}
        if study.begins_with("grain"):
            views = {study:[Vector3(296,0,-94),Vector3(326,4.0,-121),35.0]}
            if study=="grain0":
                views.grain_door = [Vector3(322.2,0,-99.3),Vector3(327.15,.85,-107.54),42.0]
                views.grain_yard = [Vector3(291,0,-110),Vector3(326,4.0,-135),42.0]
        for key in views:
            var point: Vector3 = views[key][0]
            point.y = floor_at(point)+1.65
            sun.rotation_degrees = Vector3(-33.63,-79.7,0)
            cam.position = point
            cam.look_at(views[key][1])
            cam.fov = views[key][2]
            cam.reset_physics_interpolation()
            for i in 12:
                await RenderingServer.frame_post_draw
            if root.get_texture().get_image().save_jpg(dest.path_join(key+".jpg"),.94)!=OK:
                failed += 1
            print(key," ",point," fov ",cam.fov)
        model.hide()
        model.queue_free()
        for key in replace:
            world.city.roots[key].show()
    # Оптическая проба после всех измерений. Сравнение на месте ворот без замены в макете.
    if ResourceLoader.exists("res://o13_detail.glb"):
        var house := (load("res://o13_detail.glb") as PackedScene).instantiate() as Node3D
        world.add_child(house)
        var tower: Node3D = world.city.roots.schlosstor
        house.transform = tower.transform
        for key in ["schlosstor","schloss_return_0","schloss_return_1","schlosswehrgang"]:
            world.city.roots[key].hide()
        for part: MeshInstance3D in house.find_children("*","MeshInstance3D",true,false):
            part.visible = part.name.ends_with("_LOD0")
            if part.visible and not world.city.palette.dress(part,sin(house.position.x*17+house.position.z),house.position.y):
                failed += 1
        var position: Vector3 = VIEWS.entry_sun[0]
        position.y = floor_at(position)+1.65
        sun.rotation_degrees = Vector3(-33.63,-79.7,0)
        cam.position = position
        cam.look_at(VIEWS.entry_sun[1])
        cam.fov = VIEWS.entry_sun[2]
        cam.reset_physics_interpolation()
        for i in 12:
            await RenderingServer.frame_post_draw
        if root.get_texture().get_image().save_jpg(dest.path_join("cooper.jpg"),.91)!=OK:
            failed += 1
        print("Ochsengasse 13 ",cam.position," fov ",cam.fov)
    quit(1 if failed else 0)
