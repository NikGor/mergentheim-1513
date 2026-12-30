extends "res://tests/city.gd"

func structure(row: Dictionary, node: Node3D, body: StaticBody3D) -> void:
    super.structure(row,node,body)
    if row.id!="house_-438_-956":
        return
    var foot := Vector3(-40.44,-.579753,-92.90)
    expect(node.position.distance_to(foot)<.001,"Порог сдвинут")
    expect(node.basis.z.dot(Vector3(.999557,0,.02975))>.99999,"Поворот фасада")
    var tr:=node.transform
    var bench:=ray(tr*Vector3(1.48,1.,.36),tr*Vector3(1.48,.06,.36))
    expect(bench.get("collider")==body and absf(bench.position.y-foot.y-.49)<.001,"Скамья")
    var arch:=ray(tr*Vector3(4.,1.,-3.27),tr*Vector3(2.,1.,-3.27))
    expect(arch.get("collider")==body,"Закладка арки")
    var entry:=ray(tr*Vector3(0,1,1),tr*Vector3(0,1,-1))
    expect(entry.get("collider")==body,"Вход")
    var vent:=node.find_child("HearthSmoke",true,false) as CPUParticles3D
    expect(vent!=null and vent.emitting and vent.global_position.distance_to(tr*Vector3(.24,6.42,.05))<.001,"Дымник")
    for x in [-.45,0.,.45]:
        for height in [.12,.78,1.22]:
            var hit:=ray(tr*Vector3(x,height,10.05),tr*Vector3(x,height,.35))
            expect(hit.is_empty(),"На подходе %s"%hit.get("position"))
    print("K5 ",node.position,"   path 9 rays   ",errors.size()," errors")
