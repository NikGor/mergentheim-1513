extends "res://tests/city.gd"

func structure(row: Dictionary, node: Node3D, body: StaticBody3D) -> void:
    super.structure(row,node,body)
    if row.id!="house_1438_-612":
        return
    var foot := Vector3(147.25,.890789,-62.35)
    expect(node.position.distance_to(foot)<.001,"Порог сдвинут")
    expect(node.basis.z.dot(Vector3(.999056,0,-.043437))>.99999,"Поворот фасада")
    var tr:=node.transform
    var counter:=ray(tr*Vector3(-1.765,1.52,.36),tr*Vector3(-1.765,.06,.36))
    expect(counter.get("collider")==body and absf(counter.position.y-foot.y-1.005)<.001,"Прилавок")
    var corner:=ray(tr*Vector3(-4.3,1.,-6.15),tr*Vector3(-3.,1.,-6.15))
    expect(corner.get("collider")==body,"Старый угол")
    var entry:=ray(tr*Vector3(0,1,1),tr*Vector3(0,1,-1))
    expect(entry.get("collider")==body,"Вход")
    var vent:=node.find_child("HearthSmoke",true,false) as CPUParticles3D
    expect(vent!=null and vent.emitting and vent.global_position.distance_to(tr*Vector3(-.104,7.99,.034))<.001,"Дымник")
    for x in [-.45,0.,.45]:
        for height in [.12,.78,1.22]:
            var hit:=ray(tr*Vector3(x,height,4.76),tr*Vector3(x,height,.35))
            expect(hit.is_empty(),"На подходе %s"%hit.get("position"))
    print("K6 ",node.position,"   path 9 rays   ",errors.size()," errors")
