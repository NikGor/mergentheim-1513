extends SceneTree

const Library := preload("library.gd")
const STATES := ["Kept", "Used", "Worn"]
var lib := Library.new()
var spec: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://lighting.json"))
var stage := SubViewport.new()
var eye := Camera3D.new()
var errors := 0


func _initialize() -> void:
    call_deferred("_run")


func require(ok: bool, message: String) -> void:
    if not ok:
        errors += 1
        push_error(message)


func v(p: Array) -> Vector3:
    return Vector3(p[0], p[2], -p[1])


func srgb(c: Array) -> Color:
    return Color(c[0], c[1], c[2]).linear_to_srgb()


func setup() -> void:
    root.add_child(stage)
    stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    stage.msaa_3d = Viewport.MSAA_4X
    var ambient := WorldEnvironment.new()
    var env := Environment.new()
    env.background_mode = Environment.BG_COLOR
    env.background_color = srgb(spec.sky)
    env.background_energy_multiplier = spec.fill
    env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color = srgb(spec.sky)
    env.ambient_light_energy = spec.fill
    env.ssao_enabled = true
    env.ssao_radius = 0.48
    env.ssao_intensity = 1.65
    ambient.environment = env
    stage.add_child(ambient)
    var sun := DirectionalLight3D.new()
    stage.add_child(sun)
    sun.light_energy = spec.sun_energy / PI
    sun.light_color = srgb(spec.sun_color)
    sun.look_at(-v(spec.sun))
    sun.light_angular_distance = 0.65
    sun.shadow_enabled = true
    sun.directional_shadow_max_distance = 44
    sun.shadow_normal_bias = 0.35
    sun.shadow_bias = 0.026
    stage.add_child(eye)
    eye.current = true


func texture_budget() -> void:
    var limits: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://palette.json")).limits
    var seen := {}
    var size := 0
    for mat in lib.materials.values():
        for key in ["pigment", "relief", "weather", "foliage", "motif", "alternate", "alternate_normal", "stone_height"]:
            var map := mat.get_shader_parameter(key) as Texture2D
            if map == null or seen.has(map):
                continue
            seen[map] = true
            var im := map.get_image()
            require(im != null and (key == "foliage" or im.is_compressed()) and im.has_mipmaps(), str(map))
            if im != null:
                size += im.get_data_size()
    print("Materials ", lib.materials.size(), " maps ", seen.size(), " bytes ", size)
    var catalog: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://palette.json"))
    # Цвет и нормали, общая маска износа и высота бута. Карта полей подключается в прогулке.
    var expected_maps: int = 2 * catalog.maps.size() + 2
    for extra in ["MAT_Sign", "MAT_Foliage"]:
        if catalog.materials.has(extra):
            expected_maps += 1
    require(lib.materials.size() == catalog.materials.size() and seen.size() == expected_maps, "Incomplete library")
    require(size > 0 and size <= int(limits.texture_bytes), "Texture budget")


func shoot(label: String, view: String, folder: String) -> void:
    var shot: Array = spec.views[view]
    stage.size = Vector2i(shot[3], shot[4])
    eye.position = v(shot[0])
    eye.look_at(v(shot[1]))
    eye.fov = shot[2]
    for i in 6:
        await RenderingServer.frame_post_draw
    var im := stage.get_texture().get_image()
    var file := folder.path_join("godot_%s_%s.jpg" % [label.to_lower(), view])
    require(im.save_jpg(file, 0.94) == OK, file)


func movement(folder: String) -> void:
    stage.size = Vector2i(800, 600)
    eye.fov = 59.0
    for i in range(121):
        var t := i / 120.0
        eye.position = Vector3(2.4 - 4.8*t, 1.524, 2.0 + 28.0*pow(absf(2.0*t - 1.0), 2))
        eye.look_at(Vector3(0, 1.5 + 0.85*absf(2.0*t - 1.0), 0))
        await RenderingServer.frame_post_draw
        if i % 6 == 0:
            var im := stage.get_texture().get_image()
            require(im.save_jpg(folder.path_join("walk_%03d.jpg" % i), 0.9) == OK, "walk")


func check_slots() -> void:
    # Test every entry, including the materials outside the facade.
    var scene := load("res://cube.glb") as PackedScene
    var cube := scene.instantiate()
    var inst := cube.find_child("SM_Probe_Cube", true, false) as MeshInstance3D
    inst.mesh = inst.mesh.duplicate()
    for key in lib.materials:
        var placeholder := StandardMaterial3D.new()
        placeholder.resource_name = key
        inst.mesh.surface_set_material(0, placeholder)
        require(lib.dress(inst, -0.5, 1.0) == 1, key)
        var active := inst.get_active_material(0) as ShaderMaterial
        if key in ["MAT_Lime", "MAT_Clay"]:
            require(active.resource_name == key and active.get_shader_parameter("has_islands"), key)
        elif key in ["MAT_Oak_Old","MAT_Oak_Fresh","MAT_Board"]:
            require(active.resource_name == key and active.get_shader_parameter("has_planks"), key)
            var cuts := active.get_shader_parameter("planks") as Texture2D
            require(cuts != null and cuts.get_width() == 256, key)
            var pixels := cuts.get_image()
            var boards := 0
            for i in inst.mesh.surface_get_array_len(0):
                if absf(pixels.get_pixel(i%256,i/256).g-1.) < .002:
                    boards += 1
            print("Plank corners ",key," ",boards)
            require(boards >= 4, key)
        else:
            require(active == lib.materials[key], key)
        require(lib.dress(inst, 0.5, 2.0, 0.62) == 1, key)
        require(inst.get_active_material(0) == active, key)
        if key == "MAT_Water":
            require(is_equal_approx(inst.get_instance_shader_parameter("flow_speed"),0.62), key)
            require(lib.dress(inst,0.,0.,0.) == 1, key)
            inst.set_instance_shader_parameter("puddle",1.)
            require(is_zero_approx(inst.get_instance_shader_parameter("flow_speed")), key)
            require(is_equal_approx(inst.get_instance_shader_parameter("puddle"),1.), key)
    print("Cube overrides ", lib.materials.size(), " names, two passes")
    cube.free()


func _run() -> void:
    var args := OS.get_cmdline_user_args()
    var visual := args.size() > 0
    if visual:
        print("GPU ", RenderingServer.get_video_adapter_name())
        setup()
    texture_budget()
    if not visual:
        check_slots()
    for label: String in STATES:
        var packed := load("res://%s.glb" % label) as PackedScene
        var model := packed.instantiate()
        var count := lib.dress(model, 0.0, 0.0)
        require(count > 0, label)
        print(label, " replaced ", count)
        if visual:
            stage.add_child(model)
            for view: String in spec.views:
                if label + "_" + view in args:
                    await shoot(label, view, args[0])
            if label == "Used" and "walk" in args:
                await movement(args[0])
            if label == "Used" and "tone" in args:
                for value in [-1, 1]:
                    require(lib.dress(model, value, 0.0) == count, "tone override")
                    await shoot("Tone%d" % value, "front", args[0])
        model.free()
    if not visual:
        stage.free()
        eye.free()
    print("PASS wall" if errors == 0 else "FAIL wall")
    quit(0 if errors == 0 else 1)
