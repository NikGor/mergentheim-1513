extends Node3D

const Sheet := preload("sheets.gd")
const Measure := preload("measure.gd")
var benchmark: Measure
const Site := preload("site.gd")
const Bank := preload("bank.gd")
var bank: Bank
const HOUR := "11"
const TOWNS := {
    "market": [Vector2(-5.3,14.8), Vector3(-13,4.7,-3), 59.0],
    "lane": [Vector2(-104, 54.4), Vector3(-125, 4.32, 51), 54.0],
    "burg": [Vector2(64, -6.5), Vector3(144, 9.5, -12), 54.0],
    "gate": [Vector2(41.5, -219.5), Vector3(45, 4.0, -231.5), 67.0],
    "arch": [Vector2(44.8, -230.4), Vector3(47.55, 1.25, -234.5), 68.0],
    "country": [Vector2(72,-275), Vector3(118,6,-398), 51.0],
    "inn": [Vector2(-124.5, 50.83), Vector3(-129.4, 2.38, 46.87), 50.0],
    "turn": [Vector2(-112.46, 58.72), Vector3(-127.5, 4.66, 47.34), 56.0],
}
const PRIMARY := ["market", "lane", "burg", "gate"]
var site := Site.new()
var times: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://sun.json"))
@onready var sun: DirectionalLight3D = $Day/Sun
@onready var env: Environment = $Day.environment
@onready var eye: Camera3D = $Eyes
var output := ""


func _ready() -> void:
    var args := OS.get_cmdline_user_args()
    var v := vector(times[HOUR].direction)
    if not sun.basis.z.is_equal_approx(v):
        push_error("The asset and the calculated sun disagree")
        get_tree().quit(1)
        return
    add_child(site)
    var mode := args[2] if args.size() > 2 else ("outdoors" if "outdoors" in args else "")
    var shore := mode == "outdoors" or mode in Bank.MODES
    site.build(shore)
    if shore:
        bank = Bank.new()
        bank.build(site,mode)
    for key in TOWNS:
        town_view(key)
        print(key, " ", eye.position)
    if args.is_empty() or args[0] == "check":
        print("PASS light")
        get_tree().quit()
        return
    output = args[1]
    print(RenderingServer.get_video_adapter_name(), " ",get_viewport().size)
    if args[0] == "measure":
        benchmark = Measure.new()
        benchmark.prepare(self, args[2], output)
        return
    if shore:
        await bank.shots(self)
    else:
        await shots()
        await movement()
        await calibration()
    print("PASS light")
    get_tree().quit()


func vector(a: Array) -> Vector3:
    return Vector3(a[0], a[1], a[2])


func aim(origin: Vector3, target: Vector3, fov: float) -> void:
    eye.position = origin + Vector3.UP * 1.65
    eye.look_at(target)
    eye.fov = fov


func town_view(key: String) -> void:
    var shot: Array = TOWNS[key]
    var p: Vector2 = shot[0]
    aim(site.ground(p.x, p.y), shot[1], shot[2])


func frame() -> Image:
    for i in 9:
        await RenderingServer.frame_post_draw
    return get_viewport().get_texture().get_image()


func capture(key: String) -> Image:
    var im := await frame()
    im.resize(1520,855,Image.INTERPOLATE_LANCZOS)
    if im.save_jpg(output.path_join(key+".jpg"), .94) != OK:
        push_error(key)
    return im


func shots() -> void:
    var hours := Sheet.new()
    add_child(hours)
    var cell := Vector2i(416,234)
    var captions := []
    for hour: String in times:
        captions.append("%02d:00" % int(hour))
    hours.prepare(captions, ["Markt","Ochsengasse","Burggasse","Hadertor"], cell)
    for j in times.size():
        var hour: String = times.keys()[j]
        sun.look_at(-vector(times[hour].direction))
        for i in PRIMARY.size():
            town_view(PRIMARY[i])
            hours.put(await frame(), i, j, cell)
    await hours.save(output.path_join("hours.jpg"))
    sun.look_at(-vector(times[HOUR].direction))
    for key in TOWNS:
        town_view(key)
        await capture(key)
    Measure.ssil(env)
    for key in ["inn", "turn", "arch", "lane"]:
        town_view(key)
        await capture(key+"_ssil")
    env.ssil_enabled = false
    site.show_only(site.samples)
    aim(Vector3(-.2,0,3.8), Vector3(0,1.05,0), 54.0)
    await capture("panels")
    var comparison := Sheet.new()
    add_child(comparison)
    cell = Vector2i(704,396)
    var distances := [5,20,60]
    comparison.prepare(["Повтор", "Со сдвигами"], ["5 м","20 м","60 м"], cell)
    for row in distances.size():
        var d: int = distances[row]
        aim(Vector3(0,0,-216+d), Vector3(0,1.65,-216), 54.0)
        site.lib.break_repeats(false)
        comparison.put(await capture("base_%s" % d), row, 0, cell)
        site.lib.break_repeats()
        comparison.put(await capture("pattern_%s" % d), row, 1, cell)
    await comparison.save(output.path_join("patterns.jpg"))


func movement() -> void:
    site.show_only(site.city)
    for r in Measure.ROUTES.size():
        for i in Measure.COUNT:
            Measure.move(self,r,i/float(Measure.COUNT-1))
            await RenderingServer.frame_post_draw
            if (i%24 == 0 or i == Measure.COUNT-1):
                var im := get_viewport().get_texture().get_image()
                im.resize(768,432,Image.INTERPOLATE_LANCZOS)
                var path := output.path_join("walk_%s_%03d.jpg" % [Measure.ROUTES[r],i])
                if im.save_jpg(path,.91) != OK:
                    push_error(path)


func calibration() -> void:
    # Same camera and illumination as the existing pair shot in Blender and Godot.
    site.show_only(site.yard)
    site.lib.break_repeats(false)
    var source: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://lighting.json"))
    var front: Array = source.views.front
    aim(blender(front[0]) - Vector3.UP*1.65, blender(front[1]), front[2])
    var standard := Environment.new()
    $Day.environment = standard
    standard.background_mode = Environment.BG_COLOR
    var c: Array = source.sky
    standard.background_color = Color(c[0],c[1],c[2]).linear_to_srgb()
    standard.background_energy_multiplier = source.fill
    standard.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    standard.ambient_light_color = standard.background_color
    standard.ambient_light_energy = source.fill
    standard.ssao_enabled = true
    standard.ssao_radius = .48
    standard.ssao_intensity = 1.65
    sun.look_at(-blender(source.sun))
    sun.light_energy = source.sun_energy / PI
    c = source.sun_color
    sun.light_color = Color(c[0],c[1],c[2]).linear_to_srgb()
    sun.light_angular_distance = .65
    sun.directional_shadow_max_distance = 44
    sun.directional_shadow_split_1 = .1
    sun.directional_shadow_split_2 = .2
    sun.directional_shadow_split_3 = .5
    sun.directional_shadow_blend_splits = false
    sun.shadow_bias = .026
    sun.shadow_normal_bias = .35
    for key in ["baseline", "tint", "fill", "contacts", "summer"]:
        match key:
            "tint":
                standard.ambient_light_color = env.ambient_light_color
            "fill":
                standard.ambient_light_energy = env.ambient_light_energy
            "contacts":
                standard.ssao_radius = env.ssao_radius
                standard.ssao_intensity = env.ssao_intensity
                standard.ssao_power = env.ssao_power
                standard.ssao_detail = env.ssao_detail
                standard.ssao_light_affect = env.ssao_light_affect
            "summer":
                $Day.environment = env
        for i in 12:
            await RenderingServer.frame_post_draw
        var im := get_viewport().get_texture().get_image().get_region(Rect2i(528,0,864,1080))
        im.resize(960,1200,Image.INTERPOLATE_LANCZOS)
        if im.save_jpg(output.path_join(key+".jpg"),.94) != OK:
            push_error(key)


func blender(a: Array) -> Vector3:
    return Vector3(a[0],a[2],-a[1])


func _process(_delta: float) -> void:
    if benchmark != null and benchmark.sample():
        benchmark = null
        print("PASS light")
        get_tree().quit()
