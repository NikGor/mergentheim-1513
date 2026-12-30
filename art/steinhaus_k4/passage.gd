extends "res://tests/city.gd"

# Дополнительная проверка в копии прогулки с единственной принятой строкой K4.
func structure(row: Dictionary, node: Node3D, body: StaticBody3D) -> void:
    super.structure(row,node,body)
    if row.id!="house_522_-187":
        return
    var foot := Vector3(48.95,.269311,-12.35)
    expect(node.position.distance_to(foot)<.001,"Порог сдвинут")
    expect(node.basis.z.dot(Vector3(.09757,0,.99523))>.99999,"Поворот фасада")
    var entry:=ray(foot+Vector3(.1,1,1),foot+Vector3(-.1,1,-1))
    expect(entry.get("collider")==body,"Нет коллизии двери")
    var floor_hit:=ray(foot+Vector3(.01,.5,.1),foot+Vector3(.01,-.5,.1))
    expect(absf(floor_hit.position.y-foot.y)<.01,"Ступень у входа")
    # Полоса шириной 80 см, вдоль от уличного угла до дворового.
    for i in 9:
        var x:=56.82+i*.1
        for y in [.65,1.35,2.1]:
            var hit:=ray(Vector3(x,y,-12.94),Vector3(x,y,-26.72))
            expect(hit.is_empty(),"Поперёк прохода %s %s" % [x,hit.get("position")])
    print("K4 ",node.position,"   East 27 rays   ",errors.size()," errors")
