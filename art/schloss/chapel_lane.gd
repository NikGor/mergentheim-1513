extends "res://detail.gd"
## Контроль силуэта на принятой улице. Все снимки с опоры в сцене.
func inspect() -> void:
    await setup_day()
    for mesh:MeshInstance3D in world.find_children("SM_*","MeshInstance3D",true,false):
        if mesh.name in ["SM_Burgstrasse_LOD0","SM_SchlossCourt_LOD0","SM_BurgSpuren_LOD0"]:
            preload("res://finish.gd").apply(mesh)
    for x in [82,85,88,91,94,97]:
        var eye:=Vector3(x,0.,-4.45-.074*(x-80))
        eye.y=floor_at(eye)+1.65
        await photo("blick"+str(x),eye,Vector3(225.18,18.55,-45.62),25.)
    quit(1 if failed else 0)
