extends "res://tests/city.gd"

const ROUTE := [
    Vector2(-117.5, -36.8), Vector2(-117.5, -37.), Vector2(-117.5, -54.4),
    Vector2(-109., -58.5), Vector2(-104.15, -57.48), Vector2(-109., -58.5),
    Vector2(-117.5, -58.5), Vector2(-117.5, -63.9), Vector2(-124., -63.9),
    Vector2(-117.5, -63.9), Vector2(-117.5, -66.), Vector2(-111., -70.)
]


func structure(row: Dictionary, node: Node3D, body: StaticBody3D) -> void:
    super.structure(row, node, body)
    if not row.id.begins_with("schoental_"):
        return
    var anchor := node.find_child("ANCHOR_place__schoental_court", true, false) as Node3D
    var threshold := Vector3(-117.5, .23782, -41.37)
    expect(anchor != null and anchor.global_position.distance_to(threshold) < .001, row.id + " якорь")
    var gate: bool = row.asset == "Durchfahrt"
    for lod in 3:
        var part := node.get_node("SM_%s_LOD%d" % [row.asset, lod]) as MeshInstance3D
        var age: Vector4 = part.get_instance_shader_parameter("building_age")
        var wash: float = part.get_instance_shader_parameter("lime_age")
        expect(is_equal_approx(age.w, 1.), row.id + " возраст отключён")
        expect(is_equal_approx(age.x, 47./60. if gate else 1.), row.id + " каркас")
        expect(is_equal_approx(age.y, 47./55. if gate else 1.), row.id + " кровля")
        expect(is_equal_approx(wash, 10./24. if gate else 1.), row.id + " известь")
        if not gate:
            var count := 0
            for i in part.mesh.get_surface_count():
                if part.mesh.surface_get_material(i).resource_name == "MAT_Lime_Rubble":
                    var skin := part.get_surface_override_material(i) as ShaderMaterial
                    expect(skin.shader.resource_path.ends_with("/peel.gdshader"), row.id + " стеновой материал")
                    count += 1
            expect(count == 1, row.id + " утрачен материал")
        print(row.id, " LOD ", lod, " age ", age, " lime ", wash)
    if not gate:
        return
    for x in [-118.899, -117.5, -116.101]:
        for y in [.47, 1.76, 3.892]:
            var opening := ray(Vector3(x, y, -40.2), Vector3(x, y, -52))
            expect(opening.is_empty(), "Проезд закрыт %s %s" % [x, y])
    var sill := ray(threshold + Vector3.UP, threshold + Vector3.DOWN)
    expect(not sill.is_empty() and abs(sill.position.y - threshold.y) < .01, "Отметка порога")
    print("Sill ", sill.get("position"))
    courtyard()


func courtyard() -> void:
    var query := PhysicsShapeQueryParameters3D.new()
    var capsule := CapsuleShape3D.new()
    capsule.radius = .31
    capsule.height = 1.78
    query.shape = capsule
    query.exclude = [world.walker.get_rid()]
    query.margin = .0002
    var samples := 0
    var delta := 0.
    var previous := -INF
    for k in range(1, ROUTE.size()):
        var origin: Vector2 = ROUTE[k - 1]
        var point: Vector2 = ROUTE[k]
        var steps := ceili(origin.distance_to(point) / .043)
        for i in range(steps + 1):
            var p := origin.lerp(point, float(i) / steps)
            var hit := ray(Vector3(p.x, 1.4, p.y), Vector3(p.x, -2., p.y))
            if hit.is_empty():
                expect(false, "Нет земли " + str(p))
                return
            var foot: Vector3 = hit.position
            if previous != -INF:
                delta = maxf(delta, absf(previous - foot.y))
                if absf(previous - foot.y) > .08:
                    expect(false, "Ступень " + str(foot))
                    return
            previous = foot.y
            query.transform = Transform3D(Basis(), foot + Vector3.UP * .917)
            var contacts := space.intersect_shape(query, 3)
            if not contacts.is_empty():
                expect(false, "Преграда " + str(contacts[0].collider.get_path()) + " у " + str(foot))
                return
            samples += 1
    print("K3 capsule ", samples, " step ", delta)
