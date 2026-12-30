extends SceneTree

## Короткое приближение и отход с уровня глаз на обеих границах.
const Buildings = preload("res://world/buildings.gd")
const Geometry = preload("geometry.gd")
var camera := Camera3D.new()
var center: Vector3
var output: String
var failed := false


func _initialize() -> void:
    run.call_deferred()


func run() -> void:
    output = OS.get_cmdline_user_args()[0]
    DirAccess.make_dir_recursive_absolute(output)
    var template := (load("res://probe.glb") as PackedScene).instantiate() as Node3D
    var ambient := WorldEnvironment.new()
    ambient.environment = Environment.new()
    ambient.environment.background_mode = Environment.BG_COLOR
    ambient.environment.background_color = Color(.18,.22,.28)
    ambient.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    ambient.environment.ambient_light_color = Color(.4,.42,.49)
    root.add_child(ambient)
    var sun := DirectionalLight3D.new()
    sun.rotation_degrees = Vector3(-37,28,0)
    root.add_child(sun)
    root.add_child(camera)
    camera.fov = 70
    var levels := Geometry.levels(template)
    center = levels[0].get_aabb().get_center()
    var stack := [[],[],[]]
    for i in 3:
        var part := MeshInstance3D.new()
        part.mesh = levels[i]
        for j in part.mesh.get_surface_count():
            part.set_surface_override_material(j,Buildings.flat(part.mesh.surface_get_material(j)))
        part.custom_aabb = levels[0].get_aabb()
        Buildings.ranges(part,i)
        root.add_child(part)
        stack[i].append(part)
    Buildings.blend(stack)
    template.free()
    var file := FileAccess.open(output.path_join("distances.csv"), FileAccess.WRITE)
    file.store_line("distance,primitives")
    for d in [Buildings.NEAR, Buildings.FAR]:
        await turn(file,d,1)
        await turn(file,d,-1)
    file.close()
    print("Смена уровней ", "ошибка" if failed else "проверена")
    quit(1 if failed else 0)


func turn(file: FileAccess, target: float, sense: int) -> void:
    var previous := -1
    var changes := 0
    var last: Image
    var start := -1.0
    var width := 0.0
    # Шаг по расстоянию 5 см. Угол и положение окна фиксированы.
    for step in range(-168,169):
        var distance := target+step*.05*sense
        var radius := sqrt(distance*distance-pow(1.65-center.y,2))
        camera.position = Vector3(center.x+radius*.17,1.65,center.z+radius*sqrt(1-.17*.17))
        camera.look_at(center)
        if step == -168:
            for i in 12:
                await RenderingServer.frame_post_draw
        await RenderingServer.frame_post_draw
        var count := RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)
        file.store_line("%.2f,%d" % [distance,count])
        var crop := root.get_texture().get_image().get_region(Rect2i(802,360,316,360))
        if step in [-120,-60,0,60,120]:
            crop.save_png(output.path_join("%d_%d_%03d.png" % [target,sense,step+120]))
        if count < 300:
            failed = true
        if previous != -1 and count != previous:
            changes += 1
            var stem := output.path_join("%d_%d" % [target,sense])
            if changes == 1:
                start = distance
                last.save_png(stem+"_a.png")
            width = absf(start-distance)
            crop.save_png(stem+"_b.png")
            print("Смена на ",distance," м, ",previous," → ",count)
        previous = count
        last = crop
    if changes != 2 or width < 1.0:
        push_error("Неверное число переключений: %d" % changes)
        failed = true
