extends SceneTree

## Проверка строки friedhofskapelle в копии игры, --headless --fixed-fps 60.
var chapel: Node3D
var walker: CharacterBody3D


func _initialize() -> void:
    run.call_deferred()


func at(u: float, v: float, h: float = 0.) -> Vector3:
    return chapel.to_global(Vector3(-v, h, -u))


func step(direction: Vector3) -> void:
    walker.call("step", direction, true, 1./60)
    await physics_frame


func walk(route: Array) -> bool:
    for p: Array in route:
        for i in 420:
            var delta := at(p[0],p[1]) - walker.position
            delta.y = 0
            if delta.length() < .08:
                break
            if i == 419:
                push_error("Застряли у %s по пути к %s" % [chapel.to_local(walker.position),p])
                return false
            await step(delta.normalized())
    return true


func run() -> void:
    var scene = load("res://world/market_lane.tscn").instantiate()
    walker = scene.get_node("Walker")
    walker.set("automated", true)
    root.add_child(scene)
    for i in 4:
        await physics_frame
    chapel = scene.city.roots.get("friedhofskapelle")
    var old: MeshInstance3D = scene.town.get_node("SM_friedhofskapelle")
    if not chapel or old.visible or old.get_node("Solid").collision_layer != 0 or not scene.city.errors.is_empty():
        push_error("Проверь замену коробки и список ошибок %s" % [scene.city.errors])
        quit(1)
        return
    walker.call("place", at(-.78,0,.5),0.)
    for i in 60:
        await step(Vector3.ZERO)
    var route := [[-.78,0],[-.78,3.04],[7.68,3.04],[11.52,1.74],[11.52,-2.05],
                  [8.52,-4.88],[6.02,-5.43],[1.72,-5.43],[1.72,-5.02],[1.72,-5.43],
                  [-.78,-5.38],[-.78,0]]
    for i in 2:
        if not await walk(route):
            quit(1)
            return
        route.reverse()
    for i in 68:
        await step((at(1,0) - at(0,0)).normalized())
    var end := chapel.to_local(walker.position)
    print("West threshold ",end)
    if end.z < .15 or end.z > .91:
        push_error("Капсула не остановилась у западного входа")
        quit(1)
        return
    print("PASS chapel / old shape disabled / two directions / sexton / west door")
    quit()
