extends SceneTree

## В копии прогулки с обеими строками. У воза коллизионный габарит над колёсами.
const ROUTE = preload("res://world/route.gd")
var world
var walker: CharacterBody3D
var bridge: Node3D
var chapel: Node3D
var peak := 0.0
var walked := 0.0
var failed := false


func _initialize() -> void:
    call_deferred("run")


func check(ok: bool, label: String) -> void:
    if not ok:
        failed = true
        push_error(label)


func road(y: float, x: float = 0.) -> Vector3:
    return bridge.to_global(Vector3(x,-.077*y/18.5764,-y))


func travel(route: Array, fast: bool) -> void:
    for dest: Vector2 in route:
        var still := 0
        while true:
            var prev := walker.position
            var delta := Vector3(dest.x-prev.x,0,dest.y-prev.z)
            if delta.length()<.09:
                break
            var dir := delta.normalized()
            walker.rotation.y = atan2(-dir.x,-dir.z)
            walker.call("step",dir,fast,1./60)
            await physics_frame
            var step := prev.distance_to(walker.position)
            peak = maxf(peak,absf(prev.y-walker.position.y))
            walked += step
            still = still+1 if step<.005 else 0
            if still>20 or walker.position.y < -5.0:
                check(false,"Застряли %s к %s" % [walker.position,dest])
                return


func wagon() -> void:
    var query := PhysicsShapeQueryParameters3D.new()
    var load_box := BoxShape3D.new()
    load_box.size = Vector3(2.8,2.7,4.4)
    query.shape = load_box
    var space := walker.get_world_3d().direct_space_state
    var hits := 0
    var seam := 0.0
    for i in 281:
        var y := i*.1-4.7
        query.transform = Transform3D(bridge.global_basis,road(y)+Vector3.UP*1.53)
        var overlap := space.intersect_shape(query)
        hits += overlap.size()
        if overlap and hits<3:
            print("Встреча ",y," ",overlap[0].collider.get_parent().name)
    check(hits==0,"Воз касается борта или встречает препятствие")
    for x in [-2.145,2.145]:
        query.transform = Transform3D(bridge.global_basis,road(7.5,x)+Vector3.UP*1.53)
        check(not space.intersect_shape(query).is_empty(),"Пропущен борт")
    for y in [-2.35,0.,18.5764,20.9264]:
        for i in 41:
            var w := 2.98 if y<0 or y>19 else 1.99
            var pair := []
            for d in [-.012,.012]:
                var p := road(y+d,(i-20)*w/20)
                var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*.43,p-Vector3.UP*.8))
                check(not hit.is_empty(),"Отверстие в настиле")
                if hit: pair.append(hit.position.y)
            if pair.size()==2:
                seam = maxf(seam,absf(pair[0]-pair[1]))
    check(seam<.02,"Шов больше 20 мм")
    print("WAGON 281 × 2.8 m, hits ",hits," seam ",seam)


func run() -> void:
    change_scene_to_file("res://world/market_lane.tscn")
    await scene_changed
    world = current_scene
    walker = world.walker
    walker.set("automated",true)
    for i in 6:
        await physics_frame
    bridge = world.city.roots.herrensteg
    chapel = world.city.roots["st-wolfgang"]
    check(world.city.errors.is_empty(),"Ошибки при замене коробок")
    for id in ["SM_st-wolfgang","SM_Steg_05","SM_Rampe_Steg_05_A","SM_Rampe_Steg_05_B"]:
        var old: Node3D = world.town.get_node(id)
        check(not old.visible and not old.get_node("Solid").collision_layer,"Осталась коробка "+id)
    wagon()
    var route := ROUTE.BRIDGE.slice(15,37)
    route.append_array([Vector2(175.25,-666.8),Vector2(176.65,-666.37),Vector2(177.91,-666.02),Vector2(178.46,-667.98)])
    walker.call("place",Vector3(45,.24,-231.5),0.)
    for i in 65:
        walker.call("step",Vector3.ZERO,true,1./60)
        await physics_frame
    await travel(route,true)
    print("У западной двери ",chapel.to_local(walker.position)," путь ",walked," шаг ",peak)
    if not failed:
        var dir := -chapel.global_basis.z
        for i in 55:
            walker.call("step",dir,true,1./60)
            await physics_frame
        var local := chapel.to_local(walker.position)
        check(local.z>.27 and local.z<.58 and absf(local.x)<.31,"Вход "+str(local))
        print("Стоп ",local)
        route.reverse()
        await travel(route,true)
        check(peak<.16,"Скачок высоты")
    print("WALK ",walked," m, peak ",peak," ", "FAIL" if failed else "PASS")
    quit(1 if failed else 0)
