extends "res://route.gd"

const Walker := preload("res://player/walker.gd")
var walked := 0.
var airborne := 0
var max_step := 0.
var advance := 0.
var wheel_checks := 0
var wheel_rise := 0.

func flat(p: Array) -> Vector3:
    return Vector3(p[0],0.,p[1])

func inspect() -> void:
    world = (load("res://world/market_lane.tscn") as PackedScene).instantiate() as World
    world.get_node("Walker").automated = true
    root.add_child(world)
    await physics_frame
    await physics_frame
    space = world.get_world_3d().direct_space_state
    var legs: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://court-paths.json"))
    for key: String in legs:
        var line: Array=legs[key]
        for backwards in 2:
            if backwards:
                line.reverse()
            for running in [false,true]:
                await visit(key,line,running)
        print("Путь ",key," м суммарно ",walked," без пола ",airborne," ошибок ",failed)
        wheels(line)
    print("Проходов ",4*legs.size(),", путь ",walked,", максимум за шаг ",max_step,", за бег ",advance)
    print("Проверок под колёсами ",wheel_checks,", максимум на 5 см ",wheel_rise)
    quit(1 if failed or airborne or legs.size() != 11 or wheel_checks == 0 or wheel_rise > .035 else 0)

func visit(key: String,line: Array,running: bool) -> void:
    var walker := world.walker
    var p := flat(line[0])
    p.y = floor_at(p)+.035
    walker.position=p
    walker.velocity=Vector3.ZERO
    for i in 12:
        walker.step(Vector3.ZERO,false,1./60)
        await physics_frame
    var speed := Walker.RUN if running else Walker.WALK
    for i in range(1,line.size()):
        var target := flat(line[i])
        var steps := 12+ceili(target.distance_to(walker.position*Vector3(1,0,1))*69./speed)
        for j in steps:
            var delta := target-walker.position*Vector3(1,0,1)
            if delta.length() < speed*.68/60.:
                break
            var old := walker.position
            walker.step(delta.normalized(),running,1./60)
            walked += walker.position.distance_to(old)
            if running:
                advance=maxf(advance,absf(walker.position.y-old.y))
            else:
                max_step=maxf(max_step,absf(walker.position.y-old.y))
            if not walker.is_on_floor():
                airborne+=1
            if j==steps-1:
                push_error("Стоп на "+key+" в "+str(walker.position)+" к "+str(target))
                failed+=1
                return
            await physics_frame

func wheels(line: Array) -> void:
    # По хорде между осями 1,56 м. Лучи к четырём опорам, без модели подвески.
    var route := Curve3D.new()
    route.bake_interval=.05
    for item: Array in line:
        route.add_point(flat(item))
    var previous := PackedFloat32Array()
    for i in range(16,floori((route.get_baked_length()-.78)/.05)):
        var a := route.sample_baked(i*.05-.78)
        var b := route.sample_baked(i*.05+.78)
        var side := a.direction_to(b).cross(Vector3.UP)*.74
        var heights := PackedFloat32Array()
        for pt: Vector3 in [a-side,a+side,b-side,b+side]:
            var h:=floor_at(pt)
            if not previous.is_empty():
                wheel_rise=maxf(wheel_rise,absf(previous[heights.size()]-h))
            heights.append(h)
            wheel_checks+=1
        previous=heights
