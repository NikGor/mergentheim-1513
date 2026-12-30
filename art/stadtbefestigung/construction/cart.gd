extends SceneTree

## Копия прогулки после установки шести строк и HadertorSteg.
func _initialize() -> void:
    test.call_deferred()


func test() -> void:
    var world := (load("res://world/market_lane.tscn") as PackedScene).instantiate()
    world.get_node("Walker").automated = true
    root.add_child(world)
    await physics_frame
    await physics_frame
    var gate: Node3D = world.city.roots["gate_north"]
    var deck: Node3D = world.city.roots["hadertor_steg"]
    var space: PhysicsDirectSpaceState3D = world.get_world_3d().direct_space_state
    quit(0 if verify(gate,deck,space,[world.walker.get_rid()],1) else 1)


static func verify(gate: Node3D, deck: Node3D, space: PhysicsDirectSpaceState3D,
                   exclude: Array[RID], floor_mask: int, is_west := false) -> bool:
    var box := BoxShape3D.new()
    box.size = Vector3(2.40,2.35,.12)
    var query := PhysicsShapeQueryParameters3D.new()
    query.shape = box
    query.collision_mask = 1
    query.exclude = exclude
    var previous := Vector3.ZERO
    var step := 0.
    var errors := 0
    var count := 0
    var start := 138 if is_west else 132
    for i in 321:
        # Из города по оси портала, поворот на ось моста у начала настила.
        var p := gate.to_global(Vector3(0,0,3.-i*.1))
        var basis := gate.global_basis
        if i>=start:
            basis = deck.global_basis
            p = deck.to_global(Vector3(0,0,-.045-(i-start)*.1))
        var floor_y := -INF
        # У ступени рампы передняя кромка поднимается раньше середины сечения.
        # Берём высоту по всей опорной полосе, сохраняем измеренную высоту уступа.
        for along in [-.06,0.,.06]:
            for offset in [-1.2,0.,1.2]:
                var q: Vector3 = p+basis.x*offset+basis.z*along
                var ray := PhysicsRayQueryParameters3D.create(q+Vector3.UP,q-Vector3.UP,floor_mask,query.exclude)
                var hit: Dictionary = space.intersect_ray(ray)
                count += 1
                if hit.is_empty():
                    errors += 1
                else:
                    floor_y = maxf(floor_y,hit.position.y)
        if not is_finite(floor_y):
            continue
        p.y = floor_y+1.175+.04
        query.transform = Transform3D(basis,p)
        if not space.intersect_shape(query,1).is_empty():
            errors += 1
            print("Преграда ",i,p, space.intersect_shape(query,1)[0].collider.get_path(),space.collide_shape(query,3))
        if i:
            step = maxf(step,absf(previous.y-p.y))
        previous = p
    print("Воз 2,40 × 2,35. Сечений 321, лучей ",count,", перепад до ",step,", ошибок ",errors)
    return errors==0 and step<=.16
