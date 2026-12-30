extends SceneTree

# Выровненный вертикальный кадр. Проекция щипца в метрах на плоскости улицы.
const Library = preload("res://materials/library.gd")


func _initialize() -> void:
    run.call_deferred()


func run() -> void:
    var out := OS.get_cmdline_user_args()[0]
    var rows: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://age.json"))
    root.add_child(load("res://day.tscn").instantiate())
    var ground := MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size=Vector2(120.,120.)
    var ground_mat := StandardMaterial3D.new()
    ground_mat.albedo_color=Color("#817768")
    plane.material=ground_mat
    ground.mesh=plane
    root.add_child(ground)
    var lens := Camera3D.new()
    root.add_child(lens)
    lens.keep_aspect=Camera3D.KEEP_HEIGHT
    var library := Library.new()
    for title in ["Tuchhaus","Gewuerz"]:
        var cloth: bool = title=="Tuchhaus"
        var actor: Node3D = load("res://"+title+".glb").instantiate()
        root.add_child(actor)
        var surfaces := library.dress(actor,.38 if cloth else -.12,0.)
        if not cloth:
            var oak: ShaderMaterial = library.materials["MAT_Oak_Fresh"]
            var tint: Vector3 = oak.get_shader_parameter("tint")
            oak.set_shader_parameter("tint",tint*Vector3(.88,1.01,1.12))
        library.house_age(actor,rows[title],1.)
        library.break_repeats()
        var distance := 22.4 if cloth else 15.
        var side := -3.1 if cloth else 1.05
        var span := 20.48 if cloth else 18.88
        var center := span/2.-.74
        var ratio := .1/distance
        lens.position=Vector3(side,1.65,distance)
        lens.set_frustum(span*ratio,Vector2(-side,center-1.65)*ratio,.1,100.)
        lens.make_current()
        for i in 12:
            await RenderingServer.frame_post_draw
        var img := root.get_texture().get_image()
        print(title," ",surfaces," ",img.get_size()," ",lens.unproject_position(Vector3.ZERO))
        if surfaces<=0 or img.save_png(out+"/"+title+".png")!=OK:
            quit(1)
            return
        if not cloth:
            lens.set_perspective(39.,.1,100.)
            lens.position=Vector3(5.3,1.65,5.1)
            lens.look_at(Vector3(2.4,5.6,0.))
            for i in 6:
                await RenderingServer.frame_post_draw
            root.get_texture().get_image().save_png(out+"/console.png")
        actor.free()
    quit()
