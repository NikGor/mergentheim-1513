extends SceneTree

## Крыши и железо с 2, 12, 46, 100 м и город с башни на копии черновой сборки.
## Положи в корень копии проекта и запусти через tools/gpu.sh:
##   --script distance.gd -- <каталог кадров> [house] [oak] [city]
## Свет и дальности уровней как в прогулке. GLB и настройки игрока не меняются.
const Buildings := preload("res://world/buildings.gd")
const SIZE := Vector2i(1920, 1080)
## Угол обзора игрока по умолчанию (game/ui/settings.gd).
const FOV := 70
var view := SubViewport.new()
var cam := Camera3D.new()
var sun: DirectionalLight3D
var folder := ""
var lib


func _initialize() -> void:
    call_deferred("run")


func frames(n: int) -> void:
    for i in n:
        await RenderingServer.frame_post_draw


func shot(name: String) -> void:
    await frames(16)
    view.get_texture().get_image().save_png(folder.path_join(name + ".png"))


func setup() -> void:
    root.add_child(view)
    view.own_world_3d = true
    view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    view.size = SIZE
    view.msaa_3d = Viewport.MSAA_2X


func light(env_node: WorldEnvironment, s: DirectionalLight3D) -> void:
    env_node.environment = load("res://vorschau/cloudy.tres")
    s.rotation_degrees = Vector3(-42.94, -66.0, 0)
    s.light_color = Color(1, .94, .851)
    s.light_energy = 2.9
    load("res://ui/settings.gd").apply_shadows(s, load("res://ui/settings.gd").DEFAULTS.shadows, load("res://ui/settings.gd").DEFAULTS.shadow_distance)


func slope_of(obj: MeshInstance3D, out: Dictionary) -> void:
    for i in obj.mesh.get_surface_count():
        if obj.mesh.surface_get_material(i).resource_name != "MAT_Tile": continue
        var a := obj.mesh.surface_get_arrays(i)
        var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
        var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
        for t in range(0, ix.size(), 3):
            var p := v[ix[t]]
            var q := v[ix[t+1]]
            var r := v[ix[t+2]]
            var n := (r-p).cross(q-p)
            if n.x < .45*n.length() or n.y < .2*n.length() or n.length() <= out.size: continue
            out.size = n.length()
            out.normal = n.normalized()
            out.look = (p.min(q).min(r)+p.max(q).max(r))*.5


func houses() -> void:
    var stage := Node3D.new()
    view.add_child(stage)
    var env := WorldEnvironment.new()
    stage.add_child(env)
    sun = DirectionalLight3D.new()
    stage.add_child(sun)
    light(env, sun)
    var ground := MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size = Vector2(400, 400)
    ground.mesh = plane
    var earth := StandardMaterial3D.new()
    earth.albedo_color = Color(.23, .2, .16)
    earth.roughness = 1
    ground.material_override = earth
    stage.add_child(ground)
    stage.add_child(cam)
    var to_sun: Vector3 = sun.global_basis.z
    var sun_yaw := atan2(to_sun.x, to_sun.z)
    for id in ["ochsenwirt", "o13_detail"]:
        var house: Node3D = load("res://assets/city/%s.glb" % id).instantiate()
        var levels := [[], [], []]
        var bounds := AABB()
        var first := true
        var slope := {"size": 0.0, "normal": Vector3.RIGHT, "look": Vector3.ZERO}
        var parts := house.find_children("SM_*", "MeshInstance3D", true, false)
        for part: MeshInstance3D in parts:
            bounds = part.get_aabb() if first else bounds.merge(part.get_aabb())
            first = false
        for part: MeshInstance3D in parts:
            if part.name.ends_with("LOD0") or part.name.contains("LOD0"):
                slope_of(part, slope)
            lib.dress(part, 0.0, 0.0)
            var level := int(String(part.name).split("LOD")[1].substr(0, 1))
            part.custom_aabb = bounds
            levels[level].append(part)
            Buildings.ranges(part, level)
        Buildings.blend(levels)
        for col in house.find_children("COL_*", "MeshInstance3D", true, false):
            col.hide()
        stage.add_child(house)
        var normal: Vector3 = slope.normal
        var yaw := atan2(normal.x, normal.z)
        for side in ["sun", "shade"]:
            # Скат повернут к солнцу или от него, солнце и камера прогулки не меняются.
            house.rotation.y = sun_yaw - yaw + (deg_to_rad(18) if side == "sun" else deg_to_rad(180))
            var look: Vector3 = house.transform * (slope.look as Vector3)
            var out: Vector3 = house.basis * normal
            var az := atan2(out.x, out.z) + deg_to_rad(12)
            cam.fov = FOV
            for d in [2, 12, 46, 100]:
                var up := deg_to_rad(32)
                var dir := Vector3(sin(az)*cos(up), sin(up), cos(az)*cos(up))
                if d == 2:
                    dir = (out + Vector3(0, .25, 0)).normalized()
                cam.position = look + dir*d
                cam.look_at(look)
                await shot("%s-roof-%s-%03d" % [id, side, d])
        # Скользящий взгляд с уровня глаз от переднего угла, при крайних тонах дома.
        for side in ["sun", "shade"]:
            house.rotation.y = sun_yaw - yaw + (deg_to_rad(40) if side == "sun" else deg_to_rad(150))
            var at: Vector3 = house.transform * (slope.look as Vector3)
            for d in [12, 46, 100]:
                cam.fov = FOV
                var p := house.transform * Vector3(sin(deg_to_rad(28))*d, 0, cos(deg_to_rad(28))*d)
                p.y = 1.65
                cam.position = p
                cam.look_at(Vector3(at.x, at.y*0.75, at.z))
                for tone in [-1, 0, 1]:
                    if tone != 0 and d == 100: continue
                    for part: MeshInstance3D in parts:
                        part.set_instance_shader_parameter("house_tone", float(tone))
                    await shot("%s-low-%s-%03d-t%d" % [id, side, d, tone+1])
        for part: MeshInstance3D in parts:
            part.set_instance_shader_parameter("house_tone", 0.0)
        # Железо: дверь и ставни спереди (+Z модели).
        for side in ["sun", "shade"]:
            house.rotation.y = sun_yaw + (deg_to_rad(-22) if side == "sun" else deg_to_rad(180))
            var front := bounds.end.z
            var door := Vector3(1.16, 1.25, 0.0)
            for d in [2, 12, 46, 100]:
                cam.fov = FOV
                var target := door if d == 2 else Vector3(0, 3.0, 0.0)
                cam.position = house.transform * (target + Vector3(0, 0.25 if d == 2 else 1.0, d))
                cam.look_at(house.transform * target)
                await shot("%s-iron-%s-%03d" % [id, side, d])
                if "oak" in OS.get_cmdline_user_args():
                    for finish in ["ochre", "red_brown", "black", "silver_grey", "natural"]:
                        for part: MeshInstance3D in parts:
                            var count: int = lib.dress(part, 0., 0., .25, finish)
                            assert(count == part.mesh.get_surface_count())
                        if finish != "natural":
                            await shot("%s-%s-%s-%03d" % [id, finish, side, d])
        house.free()
    stage.remove_child(cam)
    stage.free()


func city() -> void:
    var scene: Node = load("res://world/market_lane.tscn").instantiate()
    scene.get_node("UI").free()
    view.add_child(scene)
    var over := root.get_node_or_null("Vorschau")
    if over:
        over.scene = scene
        over.paint()
    light(scene.get_node("Day"), scene.get_node("Sun"))
    scene.add_child(cam)
    cam.make_current()
    cam.fov = 55
    cam.far = 4000
    for row: Dictionary in scene.city.rows:
        if row.id in ["st-johannes", "ochsenwirt", "o13_detail"]:
            print("row ", row.id, " ", row.origin, " ", row.front)
    var views := {
        "tower": [Vector3(-40, 42, 20), Vector3(-125, 6, 52)],
        "flight40": [Vector3(-91, 40, 53), Vector3(-118, 8, 53)],
        "flight40b": [Vector3(-145, 40, 80), Vector3(-118, 8, 50)],
        "far100": [Vector3(-30, 55, 90), Vector3(-118, 6, 45)],
    }
    await frames(60)
    for name: String in views:
        cam.position = views[name][0]
        cam.look_at(views[name][1])
        await shot("city-" + name)
    scene.free()


func run() -> void:
    var args := OS.get_cmdline_user_args()
    folder = args[0]
    DirAccess.make_dir_recursive_absolute(folder)
    lib = load("res://assets/city/materials/library.gd").new()
    setup()
    if "house" in args or args.size() == 1:
        await houses()
    if "city" in args or args.size() == 1:
        await city()
    if is_instance_valid(cam):
        cam.free()
    quit()
