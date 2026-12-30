extends SceneTree
## Только из run.sh. Пакет подготовлен штатным сборщиком города.
const Walking = preload("res://player/walker.gd")
const City = preload("res://world/city.gd")
const ROUTE := "ochsengasse_markt"
var world := Node3D.new()
var city := City.new()
var spec: Dictionary
var walker: Walking
var space: PhysicsDirectSpaceState3D
var street: StaticBody3D
var issues: Array[String] = []
var road_max := 0.0
var step_max := 0.0
var flight := 0
var walked := 0.0
var probes := 0


func _initialize() -> void:
    call_deferred("start")


func horizontal(p: Array) -> Vector3:
    return Vector3(p[0],0,p[1])


func expect(ok: bool, problem: String) -> void:
    if not ok and issues.size()<30:
        issues.append(problem)
        printerr(problem)


func footing(p: Vector3) -> float:
    var query := PhysicsRayQueryParameters3D.create(p + Vector3.UP*4, p - Vector3.UP*4)
    var hit := space.intersect_ray(query)
    if hit.is_empty():
        expect(false,"Опора потеряна %s" % p)
        return -10
    probes += 1
    return hit.position.y


func solid(piece: MeshInstance3D) -> void:
    var body := StaticBody3D.new()
    body.name = "Solid"
    var shape := CollisionShape3D.new()
    shape.shape = piece.mesh.create_trimesh_shape()
    body.add_child(shape)
    piece.add_child(body)


func jambs(f: Dictionary) -> void:
    # Коробки без дверных проёмов. В копии размыкаем стену между косяками.
    var c := horizontal(f.center)
    var out := horizontal(f.out)
    var tangent := horizontal(f.tangent)
    var width := float(f.span)/2 - 0.57
    for side in [-1,1]:
        var body := StaticBody3D.new()
        var shape := CollisionShape3D.new()
        var box := BoxShape3D.new()
        box.size = Vector3(width,3.8,1.0)
        shape.shape = box
        body.add_child(shape)
        body.position = c+Vector3.UP*(f.floor+1.6)+tangent*side*(.57+width/2)-out*.5
        body.rotation.y = -atan2(tangent.z,tangent.x)
        world.add_child(body)


func start() -> void:
    root.add_child(world)
    spec = JSON.parse_string(FileAccess.get_file_as_string("res://travel.json"))
    var town := (load("res://assets/stadt.glb") as PackedScene).instantiate() as Node3D
    world.add_child(town)
    print("town instantiated")
    city.prepare(town)
    city.palette.library.call("break_repeats")
    var portals: Array[String] = []
    for f: Dictionary in spec.facades:
        jambs(f)
        portals.append("SM_Haus_%03d" % f.id if f.id else "SM_berlichingen")
    var boxes: Dictionary = {}
    for piece in town.get_children():
        if piece is MeshInstance3D:
            # Как в market_lane.gd. Скрытый старый пруд не должен держать капсулу.
            if piece.has_meta("empty_cut"):
                continue
            if piece.name in ["SM_Kubus_1m","SM_Figur_175cm","TreeNear","TreeFar"]:
                piece.hide()
            elif piece.name in ["SM_Aecker","SM_Wege","SM_Wiesen","SM_Wald","SM_Weinberge",
                                "SM_stadt-wette","SM_Friedgraben","SM_Tauber_1","SM_Tauber_2"] or String(piece.name).begins_with("SM_stadtbach-"):
                piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            elif piece.name not in portals:
                solid(piece)
                var extras: Dictionary = piece.get_meta(&"extras", {})
                if extras.get("placeholder",false):
                    boxes[piece.name] = piece
    city.populate(world,town,boxes)
    if city.roots.has("ochsengasse"):
        var road := city.roots["ochsengasse"].get_node("SM_Ochsengasse_LOD0") as MeshInstance3D
        road.set_instance_shader_parameter("flow_speed",0.0)
        road.set_instance_shader_parameter("puddle",1.0)
        load("res://lehm.gd").apply(road)
    expect(city.errors.is_empty(),"Ошибка списка города")
    street = city.roots["ochsengasse" if city.roots.has("ochsengasse") else ROUTE].get_node("Solid")
    world.add_child((load("res://day.tscn") as PackedScene).instantiate())
    if city.roots.has("ochsengasse") and ("sky" in OS.get_cmdline_user_args() or "measure_sky" in OS.get_cmdline_user_args()):
        var proposal = load("res://reflection.gd").new()
        proposal.install(city.roots["ochsengasse"].get_node("SM_Ochsengasse_LOD0"),
                         world.get_node("SummerDay").environment.sky.sky_material)
    walker = (load("res://player/walker.tscn") as PackedScene).instantiate()
    walker.automated = true
    walker.collision_layer = 0
    world.add_child(walker)
    space = world.get_world_3d().direct_space_state
    await physics_frame
    await physics_frame
    if "view" in OS.get_cmdline_user_args():
        await view()
    else:
        for p: Array in spec.probes:
            expect(absf(footing(horizontal(p))-p[2]) < .001,"Коллизия контрольной точки %s" % [p])
        for path: Array in spec.paths:
            for run in [false,true]:
                for backwards in [false,true]:
                    await walk(path,run,backwards)
        print("WALK legs=",spec.paths.size()*4," distance=",walked," max_rise_walk=",step_max,
              " max_rise_run=",road_max," lost_floor=",flight)
        expect(flight==0,"Капсула покинула пол")
        for i in spec.wagon.size():
            wagon(spec.wagon[i],i)
    print("END probes=",probes," errors=",issues.size())
    quit(0 if issues.is_empty() else 1)


func walk(path: Array,run: bool,backwards: bool) -> void:
    var points := path.slice(1)
    if backwards:
        points.reverse()
    var start_point := horizontal(points[0])
    start_point.y = footing(start_point)+.035
    walker.position = start_point
    walker.velocity = Vector3.ZERO
    for i in 12:
        walker.step(Vector3.ZERO,false,1./60)
        await physics_frame
    for k in range(1,points.size()):
        var target := horizontal(points[k])
        var distance := (target-walker.position*Vector3(1,0,1)).length()
        var speed := Walking.RUN if run else Walking.WALK
        var tolerance := speed/60.*.66
        var ticks := 10+ceili(distance/speed*66)
        for t in ticks:
            var delta := target-walker.position*Vector3(1,0,1)
            if delta.length() <= tolerance:
                break
            var old := walker.position
            walker.step(delta.normalized(),run,1./60)
            var gain := absf(walker.position.y-old.y)
            if run:
                road_max=maxf(road_max,gain)
            else:
                step_max=maxf(step_max,gain)
            walked += walker.position.distance_to(old)
            if not walker.is_on_floor():
                flight+=1
            if t==ticks-1:
                expect(false,"Ход %s, бег %s, обратно %s. Стоп %s до цели %s" % [
                       path[0],run,backwards,walker.position,target])
                return
            await physics_frame


func wagon(poses: Array,k: int) -> void:
    var previous := PackedFloat32Array()
    var high := 0.0
    var cant := 0.0
    var contacts := 0
    var water := 0
    var query := PhysicsShapeQueryParameters3D.new()
    var envelope := BoxShape3D.new()
    query.shape = envelope
    for pose: Array in poses:
        var heights := PackedFloat32Array()
        for wheel: Array in pose[0]:
            var g := footing(horizontal(wheel))
            if g<.1:
                water+=1
            heights.append(g)
            if not previous.is_empty():
                high=maxf(high,absf(g-previous[heights.size()-1]))
        previous=heights
        cant=maxf(cant,maxf(absf(heights[0]-heights[1]),absf(heights[2]-heights[3])))
        for rect: Array in pose[1]:
            var p := horizontal(rect[0])
            var a := horizontal(rect[1])-p
            var b := horizontal(rect[3])-p
            var center := p+(a+b)*.5
            # Полотно проверено четырьмя колёсами. Низ габарита поднят на 0,14 м.
            center.y=Array(heights).min()+1.405
            envelope.size=Vector3(a.length(),2.53,b.length())
            query.transform=Transform3D(Basis(Vector3.UP,-atan2(a.z,a.x)),center)
            var collisions := space.intersect_shape(query,1)
            if not collisions.is_empty():
                if contacts in [0,5,12]: print("Intersection ", center, " ",collisions[0].collider.get_path()," ",heights)
                contacts+=1
    print("WAGON ",k," poses=",poses.size()," hits=",contacts," stream=",water,
          " high=",high," transverse=",cant)
    expect(contacts==0 and water==0 and high<.09,"Воз вышел за габарит")


func view() -> void:
    var views := [
        ["lane",[-49,65.8],[-18,70.2],.54],
        ["joint",[-18.7,70.65],[-15.72,69.70],.13],
        ["market",[-13.6,69.2],[-8.3,64.4],.13],
        ["edge",[-17.11,65.25],[-15.8,67.1],.045],
        ["sill",[-63.5,61.25],[-63.9,59.15],.49],
        ["wette",[-27.3,147.4],[-23.2,148.7],.78],
        ["east",[9.98,60.9],[7.7,61.7],.18],
        ["focus",[-21.28,73.16],[-16.,70.25],.36],
        ["course",[-17.42,68.18],[-16.1,69.16],.24],
    ]
    if city.roots.has("oberes_tor_steg"):
        views.append(["upper",[-10.39,193.95],[-10.60,197.0],2.7])
    var ochsen := city.roots.has("ochsengasse")
    if ochsen:
        views = [
            ["cooper",[-111.5,54.2],[-106.9,57.4],.48],
            ["drive",[-103.55,63.7],[-106.25,79.8],1.19],
            ["yard",[-105.55,77.7],[-103.73,81.63],1.51],
            ["market",[-36.5,68.55],[-47.,66.5],.47],
            ["low",[-114.8,55.25],[-105.,57.7],.89],
            ["sidelight",[-107.3,55.55],[-111.4,59.24],1.50],
            ["threshold",[-112.8,56.82],[-109.4,59.31],1.13],
            ["passage",[-101.65,57.48],[-103.7,64.9],1.05],
        ]
    var camera := walker.eyes
    if "measure" in OS.get_cmdline_user_args() or "measure_sky" in OS.get_cmdline_user_args():
        expect(root.size == Vector2i(1920,1080),"Размер окна")
        camera.fov = rad_to_deg(2.0*atan(18.0/26.0*9.0/16.0))
        world.get_node("SummerDay/Sun").rotation_degrees = Vector3(-19.,-101.,0.)
        await measure(camera)
        return
    for v: Array in views:
        print("Shot ",v[0])
        if v[0] == "low":
            world.get_node("SummerDay/Sun").rotation_degrees = Vector3(-19.,-101.,0.)
        var p := horizontal(v[1])
        p.y = footing(p)
        walker.position=p
        var goal := horizontal(v[2])
        goal.y=v[3]
        # Горизонтальный угол камеры Step дома 13 при объективе 26 мм
        # и кадре шириной 36 мм. Пересчёт в вертикальный FOV под 16:9.
        camera.fov = rad_to_deg(2.0*atan(18.0/26.0*9.0/16.0)) if ochsen or v[0] == "focus" else 70.0
        camera.look_at(goal)
        for frame in 6:
            await RenderingServer.frame_post_draw
        var image := root.get_texture().get_image()
        expect(image.save_jpg(ProjectSettings.globalize_path("res://").path_join("..").path_join(v[0]+".jpg"),.93)==OK,"Снимок "+v[0])

    # Проход с высоты глаз. Контрольные положения вокруг обоих переездов.
    for i in 120:
        var x := lerpf(-24.,10.,i/119.)
        var p := Vector3(x,0,70.25)
        if ochsen:
            x = lerpf(-115.,-101.,i/119.)
            p = Vector3(x,0,56.8+.16*(x+110))
        p.y=footing(p)
        walker.position=p
        camera.look_at(p+Vector3(3,.16,-.58))
        if ochsen:
            camera.look_at(p+Vector3(4,.3,1.75))
        await RenderingServer.frame_post_draw
        if i%10==0:
            var image := root.get_texture().get_image()
            var path := ProjectSettings.globalize_path("res://").path_join("..").path_join("move%03d.jpg"%i)
            expect(image.save_jpg(path,.82)==OK,"Снимок прохода")


func measure(camera: Camera3D) -> void:
    # Не записывать файлы в измеряемом интервале. Первый проход греет шейдеры.
    var times: Array[float] = []
    var calls: Array[int] = []
    var worst := 0.0
    var where := 0.
    var last := Time.get_ticks_usec()
    for i in 720:
        var x := lerpf(-115.,-101.,(i % 240)/239.)
        var p := Vector3(x,0,56.8+.16*(x+110))
        p.y = footing(p)
        walker.position = p
        camera.look_at(p+Vector3(4,.3,1.75))
        await RenderingServer.frame_post_draw
        var now := Time.get_ticks_usec()
        if i >= 240:
            times.append((now-last)*.001)
            if times[-1] > worst:
                worst = times[-1]
                where = x
            calls.append(int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)))
        last = now
    times.sort()
    calls.sort()
    print("OCHSEN ",root.size," n=480 median_ms=",times[239]," p95_ms=",times[455]," draws=",calls[239]," peak=",worst," x=",where)
