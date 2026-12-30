extends "res://probe.gd"

func view() -> void:
    var camera := walker.eyes
    var sun := world.get_node("SummerDay/Sun") as DirectionalLight3D
    for v: Array in [
        ["gate",[-84.39,48.25],[-83.5,42.0],2.42],
        ["wicket",[-81.89,44.86],[-81.79,42.0],1.85],
        ["back",[-83.28,35.27],[-83.55,41.27],2.30],
        ["seam",[-84.88,44.11],[-86.53,42.0],2.22],
        ["roofjoint",[-84.35,44.82],[-86.59,41.96],3.66],
        ["crown",[-83.9,45.92],[-83.4,42.0],3.72],
        ["yard",[-125.07,32.15],[-121.89,32.91],1.59],
        ["joint",[-124.31,33.2],[-121.97,31.97],1.81],
        ["approach",[-84.7,55.0],[-84.4,42.1],1.71]]:
        sun.rotation_degrees = Vector3(-48.,22.,0.)
        if v[0] in ["yard","joint"]:
            sun.rotation_degrees = Vector3(-46.,-86.,0.)
        if v[0] == "back":
            sun.rotation_degrees = Vector3(-30.,-123.,0.)
        var p := horizontal(v[1])
        p.y = footing(p)
        walker.position = p
        var goal := horizontal(v[2])
        goal.y = v[3]
        camera.fov = 42.54 if v[0] != "wicket" else 56.0
        camera.look_at(goal)
        for frame in 10:
            await RenderingServer.frame_post_draw
        var img := root.get_texture().get_image()
        var path := ProjectSettings.globalize_path("res://").path_join("..").path_join(v[0]+".jpg")
        expect(img.save_jpg(path,.94)==OK,"Снимок "+v[0])
    # Высота глаз по полу при проходе под сводом.
    sun.rotation_degrees = Vector3(-48.,22.,0.)
    camera.fov = 49.
    for i in 121:
        var p := Vector3(-84.4,0.,lerpf(48.,39.,i/120.))
        p.y = footing(p)
        walker.position = p
        camera.look_at(Vector3(-84.4,2.52,36.))
        await RenderingServer.frame_post_draw
        if i%24 == 0:
            var path := ProjectSettings.globalize_path("res://").path_join("..").path_join("pass%d.jpg"%i)
            expect(root.get_texture().get_image().save_jpg(path,.90)==OK,"Проход")
