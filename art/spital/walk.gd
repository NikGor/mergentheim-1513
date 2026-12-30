extends SceneTree

## Проверка установленной строки spital в копии игры, --headless --fixed-fps 60.
var model: Node3D
var walker: CharacterBody3D


func _initialize() -> void:
    run.call_deferred()


func uv(u: float, v: float, h: float = 0.) -> Vector3:
    return model.to_global(Vector3(u - 24.66, h, -v - 7.94))


func walk(route: Array) -> bool:
    var count := 0
    var prev := walker.position
    for target: Array in route:
        for i in 1900:
            var delta := uv(target[0], target[1]) - walker.position
            delta.y = 0
            if delta.length() < .08:
                break
            walker.call("step", delta.normalized(), true, 1./60)
            count += 1
            if i % 50 == 49:
                if prev.distance_to(walker.position) < .2 or i == 1899:
                    push_error("Застряли у %s по пути к %s" % [model.to_local(walker.position), target])
                    return false
                prev = walker.position
            await physics_frame
    print("Walk ", count, " ", model.to_local(walker.position))
    return true


func run() -> void:
    var world = load("res://world/market_lane.tscn").instantiate()
    walker = world.get_node("Walker")
    walker.set("automated", true)
    root.add_child(world)
    for i in 4:
        await physics_frame
    model = world.city.roots.get("spital")
    if not model or not world.city.errors.is_empty():
        push_error("Госпиталь не установлен или ошибки сборки %s" % [world.city.errors])
        quit(1)
        return
    var disabled := 0
    for row: Dictionary in world.city.rows:
        if row.id != "spital":
            continue
        for key: String in row.replaces:
            var old: MeshInstance3D = world.town.get_node(key)
            if not old.visible and old.get_node("Solid").collision_layer == 0:
                disabled += 1
    if disabled != 4:
        push_error("Отключено %d из 4 объектов" % disabled)
        quit(1)
        return
    var start := [46.0,-11.2]
    var entry := [[42,-11.2],[32.5,-11.15],[28.1,-10.52],[24.66,-9.6],[24.66,-8.49]]
    var chapel := [[24.66,-9.6],[16.48,-9.17],[16.48,-9.92],[16.48,-9.17],[12,-9.19],[1.25,-13]]
    var south := [[12,-16.1],[16.77,-15.58],[22.75,-15.11],[27,-13.1],[32.5,-13.82],[32.5,-11.15],[42,-11.2],start]
    walker.call("place", uv(start[0], start[1], 1.1), 0.)
    for i in 60:
        walker.call("step", Vector3.ZERO, false, 1./60)
        await physics_frame
    var around := [start] + entry + chapel + south
    var back := around.duplicate()
    back.reverse()
    for route: Array in [around, back]:
        if not await walk(route):
            quit(1)
            return
    print("PASS 4 replacements / both directions around chapel")
    quit()
