extends "res://tests/city.gd"

func structure(row: Dictionary, node: Node3D, body: StaticBody3D) -> void:
    super.structure(row,node,body)
    if row.id!="barn_-652_-1387":
        return
    var foot := Vector3(-57.2,-.634919,-133.34)
    expect(node.position.distance_to(foot)<.001,"Порог сдвинут")
    expect(node.basis.z.dot(Vector3.BACK)>.99999,"Поворот фасада")
    for x in [-3.26,-1.,0.,1.]:
        var entry:=ray(foot+Vector3(x,1,1),foot+Vector3(x,1,-1))
        expect(entry.get("collider")==body,"Нет коллизии южной стены")
    var north:=ray(foot+Vector3(0,1,-16),foot+Vector3(0,1,-12))
    expect(north.get("collider")==body,"Нет коллизии северной стены")
    var floor_hit:=ray(foot+Vector3(.01,.5,.1),foot+Vector3(.01,-.5,.1))
    expect(not floor_hit.is_empty() and absf(floor_hit.position.y-foot.y)<.012,"Ступень у входа")
    var path:=[Vector3(-61.2,0,-116.2),Vector3(-61.2,0,-126.6),Vector3(-57.2,0,-131.74),Vector3(-57.2,0,-132.84)]
    for i in 3:
        for x in [-.45,0.,.45]:
            for height in [.12,.78,1.22]:
                var delta:=Vector3(x,height,0)
                var hit:=ray(path[i]+delta,path[i+1]+delta)
                expect(hit.is_empty(),"На подходе %s"%hit.get("position"))
    print("K1 ",node.position,"   yards 27 rays   ",errors.size()," errors")
