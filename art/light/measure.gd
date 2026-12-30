extends RefCounted

## Same cameras, real frame time, fixed 30 Hz simulation. Fresh process per variant.
const ROUTES := ["lane", "market", "arch"]
const WARM := 90
const COUNT := 360
var route := 0
var frame := 0
var previous := 0
var view: Window
var data := PackedFloat64Array()
var probe: Node3D
var target: String
var routes := ROUTES


func prepare(scene: Node3D, mode: String, path: String) -> void:
    probe = scene
    view = probe.get_viewport()
    target = path
    var e: Environment = probe.env
    var sun: DirectionalLight3D = probe.sun
    match mode:
        "full", "cold":
            pass
        "dry", "wet", "leafless", "puddle":
            routes = ["bank"]
        "afternoon", "basic", "late":
            var other := (load("res://afternoon.tscn") as PackedScene).instantiate() as WorldEnvironment
            var light := other.get_node("Sun") as DirectionalLight3D
            probe.get_node("Day").environment = other.environment
            sun.transform = light.transform
            sun.light_color = light.light_color
            sun.light_energy = light.light_energy
            other.free()
            if mode == "basic":
                simplify(probe.site.lib)
            if mode == "late":
                preload("late.gd").apply(sun,probe.get_node("Day").environment)
        "no_sky":
            e.background_mode = Environment.BG_COLOR
            e.background_color = e.fog_light_color
            e.reflected_light_source = Environment.REFLECTION_SOURCE_DISABLED
            e.sky = null
        "no_fill":
            e.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
        "no_ao":
            e.ssao_enabled = false
        "no_shadows":
            sun.shadow_enabled = false
        "short":
            sun.directional_shadow_max_distance = 44
        "pcss":
            sun.light_angular_distance = 0.54
        "linear":
            e.tonemap_mode = Environment.TONE_MAPPER_LINEAR
            e.tonemap_exposure = 1.0
        "no_fog":
            e.fog_enabled = false
        "ssil":
            ssil(e)
        "repeat":
            probe.site.lib.break_repeats(false)
        _:
            push_error(mode)
    RenderingServer.viewport_set_measure_render_time(view.get_viewport_rid(), true)
    move(probe, 0, 0.0)


## Same maps and geometry, one colour and one normal lookup, without wear or patch blending.
static func simplify(lib: RefCounted) -> void:
    var shader := Shader.new()
    shader.code = """shader_type spatial;
        render_mode diffuse_burley;
        uniform sampler2D pigment : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
        uniform sampler2D relief : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
        uniform vec2 period;
        uniform vec3 tint;
        uniform float metal;
        void fragment() {
            vec2 st = vec2(UV.x, UV.y-1.0)/period;
            vec4 paint = texture(pigment,st);
            ALBEDO = paint.rgb*tint;
            NORMAL_MAP = texture(relief,st).rgb;
            ROUGHNESS = paint.a;
            METALLIC = metal;
        }"""
    for mat: ShaderMaterial in lib.materials.values():
        var params := {}
        for key in ["pigment","relief","period","tint","metal"]:
            params[key] = mat.get_shader_parameter(key)
        mat.shader = shader
        for key in params:
            mat.set_shader_parameter(key,params[key])


static func ssil(env: Environment) -> void:
    env.ssil_enabled = true
    env.ssil_radius = 3.5
    env.ssil_intensity = 1.35


static func move(scene: Node3D, segment: int, t: float) -> void:
    if scene.bank != null:
        scene.bank.move(scene,t)
        return
    var origin: Vector3
    var aim: Vector3
    match segment:
        0:
            var x := -102.0 - 36.0*t
            var z := 52.8 + .173*(x+120.0) - .25*sin((x+120.0)*.262) + cos(t*TAU)
            origin = scene.site.ground(x,z)
            var bearing := sin(t*TAU)*1.12
            aim = origin + Vector3(-9*cos(bearing),3.15,-9*sin(bearing))
        1:
            origin = scene.site.ground(43.0-48*t,-5.0+5*t)
            aim = Vector3(-16.0,4.35,6.0*t)
        2:
            var p: Vector3 = scene.site.gate.to_global(Vector3(0,0,10.5-20.0*t))
            origin = scene.site.ground(p.x,p.z)
            aim = scene.site.gate.to_global(Vector3(1.7*sin(t*TAU),2.6,4.5-20.0*t))
    scene.aim(origin, aim, 70.0)


func sample() -> bool:
    var now := Time.get_ticks_usec()
    if frame == 2 and route == 0:
        print("First frame ", Time.get_ticks_msec(), " ms")
        if (view.get_texture().get_size() != Vector2(1920,1080)
                or not is_equal_approx(view.scaling_3d_scale, 1)
                or DisplayServer.window_get_vsync_mode() != DisplayServer.VSYNC_DISABLED
                or Engine.max_fps != 0 or Input.mouse_mode != Input.MOUSE_MODE_VISIBLE
                or view.msaa_3d != Viewport.MSAA_2X):
            push_error("Measurement conditions")
            return true
    if frame >= WARM:
        var rid := view.get_viewport_rid()
        var p: Vector3 = probe.eye.position
        data.append_array(PackedFloat64Array([route, p.x, p.y, p.z, (now-previous)/1000.0,
            RenderingServer.viewport_get_measured_render_time_cpu(rid),
            RenderingServer.viewport_get_measured_render_time_gpu(rid),
            RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME),
            RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME),
            RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_VIDEO_MEM_USED)]))
    previous = now
    frame += 1
    if frame == WARM + COUNT:
        route += 1
        frame = 0
        if route == routes.size():
            var out := FileAccess.open(target, FileAccess.WRITE)
            out.store_line("route,x,y,z,ms,cpu_ms,gpu_ms,calls,primitives,vram_bytes")
            for j in range(0,data.size(),10):
                out.store_line("%s,%.4f,%.4f,%.4f,%.3f,%.4f,%.4f,%d,%d,%d" % [
                    routes[int(data[j])],data[j+1],data[j+2],data[j+3],data[j+4],
                    data[j+5],data[j+6],data[j+7],data[j+8],data[j+9]])
            return true
    if frame == 0 or frame >= WARM:
        move(probe,route,maxi(0,frame-WARM)/float(COUNT-1))
    return false
