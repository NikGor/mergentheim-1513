extends "res://tests/city.gd"
## От проезжей части до калитки не должно быть невидимого барьера.
func structure(row: Dictionary, node: Node3D, body: StaticBody3D) -> void:
    super.structure(row,node,body)
    if row.id!="berlichingen":
        return
    var tr:=node.transform
    for x in [2.91,3.54,4.382,4.78,5.48]:
        for height in [.14,.58,1.22,1.66]:
            var free:=ray(tr*Vector3(x,height,4.3),tr*Vector3(x,height,-.248))
            expect(free.is_empty(),"На подходе преграда %s"%free.get("position"))
            var hit:=ray(tr*Vector3(x,height,-.248),tr*Vector3(x,height,-.54))
            expect(hit.get("collider")==body and absf(node.to_local(hit.position).z+.264)<.001,"Калитка пропускает")
    var well:=ray(tr*Vector3(4.785,1.3,-14.42526),tr*Vector3(4.785,.52,-14.42526))
    expect(well.get("collider")==body,"Горловина well_10")
    for x in [2.33,5.983]:
        expect(ray(tr*Vector3(x,1.,.24),tr*Vector3(x,.3,.24)).get("collider")==body,"Отбойник")
    print("Berlichingen, контроль подхода и створок, ошибок ",errors.size())
