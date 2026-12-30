extends "res://tests/city.gd"

func structure(row: Dictionary, node: Node3D, body: StaticBody3D) -> void:
    super.structure(row,node,body)
    if row.id != "johanniter":
        return
    expect(node.position.distance_to(Vector3(30.228700,-.460262,-84.594244)) < .001,"Порог")
    expect(node.basis.z.dot(Vector3(-.9934644,0,-.1141427)) > .99999,"Поворот к погосту")
    for x in ["SM_johanniter_1","SM_johanniter_2"]:
        expect(world.city.claims.get(x)=="johanniter", "Замена "+x)
    var lid := ray(Vector3(35.16,1.08,-98.0),Vector3(35.16,-1,-98.0))
    expect(lid.get("collider")==body,"В люке нет крышек")
    expect(ray(Vector3(28.,.5,-84.594),Vector3(31.,.5,-84.594)).get("collider")==body,"Порог")
    var test := PhysicsShapeQueryParameters3D.new()
    var capsule := CapsuleShape3D.new()
    capsule.radius = .31
    capsule.height = 1.78
    test.shape = capsule
    test.exclude = [world.walker.get_rid()]
    test.margin = .0002
    var samples := 0
    var route := PackedVector2Array([
        Vector2(40.,-109.478),Vector2(37.34032,-105.243),Vector2(36.40966,-103.761),
        Vector2(35.31,-100.04),Vector2(35.25,-99.57),Vector2(35.31,-100.04),
        Vector2(34.56,-100.94),Vector2(32.54,-101.1655),Vector2(30.32,-101.45),
        Vector2(28.82,-98.42),Vector2(28.42,-85.01),Vector2(29.65,-84.594),Vector2(25.79,-84.594)])
    var last := -INF
    for i in range(1,route.size()):
        var steps := ceili(route[i-1].distance_to(route[i])/.049)
        for j in range(steps+1):
            var p := route[i-1].lerp(route[i],float(j)/steps)
            var hit := ray(Vector3(p.x,1.3,p.y),Vector3(p.x,-2,p.y),body)
            if hit.is_empty():
                expect(false,"Нет земли "+str(p))
                return
            var foot:Vector3 = hit.position
            expect(last == -INF or abs(foot.y-last)<.08,"Перепад "+str(foot))
            last = foot.y
            test.transform = Transform3D(Basis(),foot+Vector3.UP*.914)
            var hits := space.intersect_shape(test,3)
            if not hits.is_empty():
                expect(false,"Капсула перекрыта у "+str(p)+" "+str(hits[0].collider.get_path()))
                return
            samples+=1
    print("K2 PASS capsule ",samples," diameter 0.62")
