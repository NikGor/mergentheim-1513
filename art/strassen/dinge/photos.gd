extends "res://probe.gd"

func view() -> void:
    var cameras: Array = JSON.parse_string(FileAccess.get_file_as_string("res://cameras.json"))
    var camera := walker.eyes
    for v: Array in cameras:
        var sun := world.get_node("SummerDay/Sun") as DirectionalLight3D
        sun.rotation_degrees = Vector3(-57.204611,26.863305,0)
        if v[0] in ["Barrel1","Dung1","FireRack1","tools"]:
            sun.rotation_degrees = Vector3(-46.,-126.,0.)
        if v[0] in ["GuardN1","GuardS1","gate"]:
            sun.rotation_degrees = Vector3(-67.,85.,0.)
        if v[0].begins_with("Bench") or v[0] in ["WoodGarden1","east"]:
            sun.rotation_degrees = Vector3(-32.,-112.,0.)
        var p := horizontal(v[1])
        p.y = footing(p)
        walker.position = p
        var goal := horizontal(v[2])
        goal.y = v[3]
        camera.fov = 70.0 if v[0] == "FireRack1" else 42.54
        camera.look_at(goal)
        for frame in 10:
            await RenderingServer.frame_post_draw
        var img := root.get_texture().get_image()
        var path := ProjectSettings.globalize_path("res://").path_join("..").path_join(v[0]+".jpg")
        expect(img.save_jpg(path,.94)==OK,"Снимок "+v[0])
