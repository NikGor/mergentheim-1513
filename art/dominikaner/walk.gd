extends SceneTree

## Проверка установленной строки dominikaner в копии игры, --headless --fixed-fps 60.
var model: Node3D
var walker: CharacterBody3D


func _initialize() -> void:
    run.call_deferred()


func uv(u: float, v: float, h: float = 0.) -> Vector3:
    return model.to_global(Vector3(-v, h, -u))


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
    model = world.city.roots.get("dominikaner")
    if not model or not world.city.errors.is_empty():
        push_error("Монастырь не установлен или ошибки сборки %s" % [world.city.errors])
        quit(1)
        return
    var disabled := 0
    for row: Dictionary in world.city.rows:
        if row.id != "dominikaner":
            continue
        for key: String in row.replaces:
            var old: MeshInstance3D = world.town.get_node(key)
            if not old.visible and old.get_node("Solid").collision_layer == 0:
                disabled += 1
    if disabled != 7:
        push_error("Отключено %d из 7 объектов" % disabled)
        quit(1)
        return
    var entry := [[-19.5,-23.84],[-13,-23.84],[6,-20.4],[17.95,-20.4]]
    var garden := [[35.1,-20.4],[50,-20.4],[51,-11.05],[85,-11.05],[98,-11.9],[101,-11.9]]
    var court := [[17.95,-19.58],[35.1,-19.58],[35.1,-20.4],[51,-20.4]]
    var start := [-21.75,-23.84]
    walker.call("place", uv(start[0], start[1], 1.1), 0.)
    for i in 60:
        walker.call("step", Vector3.ZERO, false, 1./60)
        await physics_frame
    var south := entry + [[17.95,-25.5],[35.1,-25.5]] + garden
    var across := entry + court
    garden.reverse()
    entry.reverse()
    court.reverse()
    var north := garden + [[35.1,-10],[17.95,-10]] + entry + [start]
    for route: Array in [south, north, across, court + entry + [start]]:
        if not await walk(route):
            quit(1)
            return
    print("PASS 7 replacements / four walks")
    quit()
