extends "res://detail.gd"
## Полотно и отбойники в проходе 5. Камера 1,65 м над коллизией.
func drive() -> void:
    var start := Vector3(229.84,0,-69.38)
    var d := start.direction_to(Vector3(217.787195,0,-54.916634))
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
        for i in range(-55,429):
            var p := start + d * (.05*i) + d.cross(Vector3.UP)*float(offset)
            p.y = floor_at(p)
            if i > -55:
                worst = maxf(worst,absf(last-p.y))
            last = p.y
            q.transform = Transform3D(Basis(),p+Vector3.UP*.95)
            if not space.intersect_shape(q,1).is_empty():
                if failed < 4:
                    push_error("Пересечение "+str(p))
                failed += 1
            checks += 1
            if offset == 0. and i%6==0:
                cam.position = p + Vector3.UP*1.65
                cam.look_at(cam.position+d+Vector3.UP*.12)
                await RenderingServer.frame_post_draw
    print("Ворота 5, капсула ",checks," перепад на 5 см ",worst," пересечений ",failed)
    if worst > .026:
        failed += 1
    for i in range(428,-56,-6):
        var p := start + d * (.05*i)
        p.y = floor_at(p)
        cam.position = p + Vector3.UP*1.65
        cam.look_at(cam.position-d+Vector3.UP*.12)
        await RenderingServer.frame_post_draw

func around_keep() -> void:
    var center := Vector3(204.5,0,-48)
    var cap := CapsuleShape3D.new()
    cap.radius = .34
    cap.height = 1.8
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape = cap
    q.exclude = [world.walker.get_rid()]
    for i in 384:
        var angle := TAU*float(i)/384.
        var p := center + Vector3(cos(angle),0,sin(angle))*8.43
        p.y = floor_at(p)
        q.transform = Transform3D(Basis(),p+Vector3.UP*.95)
        if not space.intersect_shape(q,1).is_empty():
            failed += 1
        if i%3==0:
            cam.position = p + Vector3.UP*1.65
            cam.look_at(center+Vector3.UP*8.15)
            await RenderingServer.frame_post_draw
    print("Bergfried, обход 384 положения, пересечений ",failed)

func along_palace() -> void:
    var start := Vector3(226.75,0,-30.08)
    var d := start.direction_to(Vector3(206.86,0,-15.10))
    var out := d.cross(Vector3.UP)
    var cap := CapsuleShape3D.new()
    cap.radius = .34
    cap.height = 1.8
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape = cap
    q.exclude = [world.walker.get_rid()]
    for i in 407:
        var p := start + d * (2.20+i*.05) + out * 2.4
        p.y = floor_at(p)
        q.transform = Transform3D(Basis(),p+Vector3.UP*.95)
        if not space.intersect_shape(q,1).is_empty():
            failed += 1
        if i%4==0:
            cam.position = p + Vector3.UP*1.65
            cam.look_at(cam.position-out*3+d*.79+Vector3.UP*.51)
            await RenderingServer.frame_post_draw
    for door: Vector2 in [Vector2(3.4,0),Vector2(21.3,.02)]:
        var at := start + d*door.x + out*.54
        var dz := 2.4665+door.y-floor_at(at)
        print("Порог ",door.x," м, высота ",dz)
        if dz<-.01 or dz>.21:
            failed += 1
    print("Палас, вдоль стены 407 положений, ошибок ",failed)

func along_west() -> void:
    var start := Vector3(189.63,0,-47.47)
    var d := start.direction_to(Vector3(198.68,0,-17.8))
    var out := Vector3(d.z,0,-d.x)
    var cap := CapsuleShape3D.new()
    cap.radius = .34
    cap.height = 1.8
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape = cap
    q.exclude = [world.walker.get_rid()]
    for i in 577:
        var p := start + d * (1.12+i*.05) + out * 1.67
        p.y = floor_at(p)
        q.transform = Transform3D(Basis(),p+Vector3.UP*.95)
        if not space.intersect_shape(q,1).is_empty():
            push_error("Столкновение у западного крыла "+str(p))
            failed += 1
        if i%5==0:
            cam.position = p + Vector3.UP*1.65
            cam.look_at(cam.position-out*2+d*.68+Vector3.UP*.43)
            await RenderingServer.frame_post_draw
    for t: float in [-11.53,-.31,6.036]:
        var at := start + d * (18.92331+t) + out*.52
        var dz := 2.4665+.028-floor_at(at)
        if dz<-.01 or dz>.21:
            failed += 1
        at.y=3.4165
        q.transform = Transform3D(Basis(),at-out*.36)
        var ray := PhysicsRayQueryParameters3D.create(at,at-out*1.1)
        ray.exclude = q.exclude
        var hit := space.intersect_ray(ray)
        var dist := -1. if hit.is_empty() else at.distance_to(hit.position)
        print("Запад ",t," м, порог ",dz," до стены ",dist)
        if absf(dist-.52)>.003:
            failed += 1
        # За заложенным проёмом и обеими створками прохода нет.
        if space.intersect_shape(q,1).is_empty():
            failed += 1
    print("Западное крыло, 577 положений и 3 закрытых проёма, ошибок ",failed)

func inspect() -> void:
    await setup_day()
    var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/city/manifest.json"))
    var checked := 0
    for row: Dictionary in data.items:
        if not row.has("house_age") or not row.id in ["schlosstor","schloss_return_1","schloss",
                "blaeserturm","palas","southeast","schlosskapelle","northeast","north","bergfried",
                "schloss_barn_1","schloss_barn_2","schloss_barn_3"]:
            continue
        var group: Node3D = world.city.roots[row.id]
        var years := 1513-int(row.house_age.years.roof)
        for mesh: MeshInstance3D in group.find_children("SM_*LOD*","MeshInstance3D",true,false):
            var age: Vector4 = mesh.get_instance_shader_parameter("building_age")
            var alteration := mini(24,1513-int(row.house_age.years.alteration))
            if age.w!=1. or roundi(age.y*55.)!=years or roundi(age.z*24.)!=alteration:
                push_error("Неверный возраст " + mesh.name)
                failed += 1
            checked += 1
    print("Возраст 13 кровель, проверено сеток ",checked)
    if checked!=39:
        failed += 1
    await drive()
    await around_keep()
    await along_palace()
    await along_west()
    var barn_model: Node3D = world.city.roots.schloss_barn_2
    var views := {
        "moat_july":VIEWS.west_bank_sun,
        "barn_july":[barn_model.to_global(Vector3(-18.4,1.65,-5.7)),
                     barn_model.to_global(Vector3(-13.2,.18,-10.26)),47.],
        "palas_joint":[Vector3(219.91,0,-30.12),Vector3(222.73,3.8,-30.22),59.],
        "gate_joint":[Vector3(215.3,0,-48.9),Vector3(220.2,4.85,-54.23),67.],
        "west_annex":[Vector3(199.32,0,-36.14),Vector3(193.67,4.97,-34.06),61.],
        "west_detail":[Vector3(195.19,0,-33.95),Vector3(193.58,4.48,-34.96),65.],
        "west_yard":[Vector3(215.23,0,-34.45),Vector3(194.36,8.48,-31.94),58.],
        "west_axis":[Vector3(201.82,0,-25.13),Vector3(196.9,4.83,-23.63),61.],
        "west_supply":[Vector3(197.11,0,-38.33),Vector3(191.94,4.13,-39.89),53.],
        "west_south":[Vector3(202.12,0,-20.56),Vector3(192.47,6.45,-38.12),66.],
        "west_north":[Vector3(194.59,0,-45.93),Vector3(195.45,7.19,-28.41),63.],
        "west_join":[Vector3(200.77,0,-24.12),Vector3(198.02,4.62,-22.3),48.],
        "court":[Vector3(220.76,0,-48.11),Vector3(199.44,15.95,-35.28),82.],
        "hall":[Vector3(204.85,0,-41.45),Vector3(214.3,10.8,-17),50.],
        "palas_turn":[Vector3(214.7,0,-26.5),Vector3(216.32,7.53,-22.12),83.],
        "palas_gate":[Vector3(217.787,0,-54.917),Vector3(215.8,10.83,-20.56),36.],
        "palas_end":[Vector3(215.62,0,-51.67),Vector3(215.04,10.2,-19.34),38.],
        "palas_low":[Vector3(216.27,0,-28.61),Vector3(218.79,4.76,-24.11),56.],
        "palas_door":[Vector3(219.91,0,-30.12),Vector3(224.03,3.98,-28.03),45.],
        "palas_lights":[Vector3(206.14,0,-26.38),Vector3(212.52,10.38,-19.36),28.],
        "palas_outer":[Vector3(189,0,24),Vector3(204,11.8,-3),48.],
        "entry":[Vector3(214.7,0,-26.5),Vector3(205,13.8,-49),60.],
        "keep":[Vector3(222,0,-42),Vector3(201.8,14,-45),68.],
        "portal":[Vector3(214.4,0,-41.0),Vector3(208.6,9.23,-46.42),38.],
        "repair":[Vector3(205.58,0,-39.50),Vector3(206.46,4.46,-43.8),55.],
        "ladder":[Vector3(213.44,0,-42.01),Vector3(210.14,3.54,-45.14),47.],
        "foot":[Vector3(209,0,-42),Vector3(207.82,3.25,-44.93),41.],
        "gate":[Vector3(182.1,0,-86.6),Vector3(191,10,-61),49.],
        "grass":[Vector3(187.2,0,-70.21),Vector3(184.92,3.54,-64.75),41.],
        "trace":[Vector3(182.63,0,-69.38),Vector3(182.82,6.58,-63.80),45.],
        "console":[Vector3(184.68,0,-67.31),Vector3(181.26,6.23,-63.42),46.],
        "stain":[Vector3(178.25,0,-64.71),Vector3(180.22,4.24,-62.82),55.],
        "arch":[Vector3(237.96,0,-77.18),Vector3(229.84,5.25,-69.38),52.],
        "arch_back":[Vector3(213.44,0,-49.10),Vector3(217.787,5.02,-54.92),52.],
        "leaf":[Vector3(230.46,0,-70.52),Vector3(228.21,3.98,-68.93),63.],
        "vault":[Vector3(224,0,-61.44),Vector3(229.84,5.05,-69.38),48.],
        "bumper":[Vector3(229.76,0,-71.22),Vector3(228.44,3.08,-70.55),44.]}
    for key in views:
        var eye: Vector3 = views[key][0]
        eye.y = floor_at(eye)+1.65
        await photo(key,eye,views[key][1],views[key][2])
    # На той же дистанции временно показываем только среднюю и дальнюю сетку.
    # Геометрия и свет остаются теми же. Изменяем только копию сцены в памяти.
    var keep: Node3D = world.city.roots["bergfried"]
    var levels := keep.find_children("SM_SchlossKeep_LOD*","MeshInstance3D",true,false)
    assert(levels.size()==3)
    for i in [1,2]:
        for part: MeshInstance3D in levels:
            part.visibility_parent = NodePath()
            part.visibility_range_begin = 0
            part.visibility_range_end = 0
            part.visible = str(part.name).ends_with(str(i))
        var p: Vector3 = views.entry[0]
        p.y = floor_at(p)+1.65
        await photo("entry"+str(i),p,views.entry[1],views.entry[2])
    quit(1 if failed else 0)
