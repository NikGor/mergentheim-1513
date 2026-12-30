extends Node

## Контрольные кадры интерфейса и время кадра наборов графики. Запускает tools/vorschau/shots.py:
##   -- --shots <каталог>    снимки всех экранов
##   -- --bench <файл.csv>   три набора графики в трёх точках
const WARM := 90
const MEASURE := 600
var scene: Node
var walker: CharacterBody3D
var ui: CanvasLayer
var folder := ""


func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS
    scene = get_tree().current_scene
    walker = scene.get_node("Walker")
    ui = scene.get_node("UI")
    var args := OS.get_cmdline_user_args()
    var size := Vector2i(1920, 1080)
    for arg: String in args:
        if arg.begins_with("--size="):
            var pair := arg.trim_prefix("--size=").split("x")
            size = Vector2i(int(pair[0]), int(pair[1]))
    get_window().size = size
    await frames(20)
    ui.hud.quiet = true
    if "--bench" in args:
        await bench(args[args.find("--bench") + 1])
    else:
        folder = args[args.find("--shots") + 1]
        await shots(args)
    get_tree().quit()


func frames(count: int) -> void:
    for i in count:
        await get_tree().process_frame


func save(name: String) -> void:
    await frames(8)
    await RenderingServer.frame_post_draw
    var image := get_tree().root.get_texture().get_image()
    image.save_jpg(folder.path_join(name + ".jpg"), 0.9)
    print("Кадр ", name, " ", image.get_size(), " ", walker.position)


func stand(point: Vector2, look: Vector2 = Vector2.INF, pitch: float = 0.06) -> void:
    var spot: Variant = walker.landing.nearest(point)
    var yaw: float = walker.rotation.y
    if look != Vector2.INF:
        yaw = atan2(spot.x - look.x, spot.z - look.y)
    walker.place(spot, yaw, pitch)
    await frames(50)


func fly(at: Vector3, yaw: float, pitch: float) -> void:
    walker.return_to_market()
    walker.toggle_flight()
    await get_tree().create_timer(2.0).timeout
    walker.position = at
    walker.rotation.y = yaw
    walker.eyes.rotation.x = pitch
    walker.velocity = Vector3.ZERO
    walker.reset_physics_interpolation()
    await frames(80)


func shots(args: PackedStringArray) -> void:
    var wide := "--wide" in args
    ui.hud.remind()
    await stand(Vector2(-100.5, 53.2), Vector2(-112, 59.5), 0.16)
    if not wide:
        await save("01_street")
        ui.hud.hints_left = 0.0
        await stand(Vector2(2, -4), Vector2(28, -20), 0.08)
        await save("02_market_quiet")
        var guide := scene.get_node("Guide")
        guide.show_path = true
        ui.settings.values.fps_counter = true
        await frames(40)
        await save("03_guide_fps")
        guide.show_path = false
        guide.queue_redraw()
        ui.settings.values.fps_counter = false
        ui.hud.remind()
        await fly(Vector3(-70, 62, 75), -0.62, -0.62)
        await save("04_flight")
        walker.return_to_market()
        await stand(Vector2(-30, -28), Vector2(-8, -68), 0.28)
        ui.hud.quiet = false
        await save("05_start_prompt")
        ui.hud.quiet = true
    await stand(Vector2(2, -4), Vector2(28, -20), 0.08)
    ui.open(ui.Screen.MAP)
    await frames(6)
    await save("10_map")
    ui.map_view.toggle.button_pressed = true
    await save("11_map_built")
    if not wide:
        ui.map_view.zoom_at(ui.map_view.to_screen() * Vector2(-10, -20), 2.6)
        await frames(4)
        await save("12_map_zoom")
        ui.map_view.zoom_at(ui.map_view.free_area().get_center(), 0.05)
        await save("13_map_far")
    ui.map_view.toggle.button_pressed = false
    ui.open(ui.Screen.WALK)
    ui.open(ui.Screen.MENU)
    await save("20_menu")
    ui.menu.show_page("graphics")
    await save("21_graphics")
    if not wide:
        ui.menu.show_page("places")
        await save("22_places")
        ui.menu.show_page("controls")
        await save("23_controls")
        ui.menu.scroll.scroll_vertical = 2000
        await save("24_keys")


# ---------- замер ----------

func bench(path: String) -> void:
    var file := FileAccess.open(path, FileAccess.WRITE)
    file.store_line("preset,place,frames,median_ms,p95_ms,max_ms,calls,primitives")
    var viewport := get_viewport().get_viewport_rid()
    RenderingServer.viewport_set_measure_render_time(viewport, true)
    var places := ["house13", "market", "flight"]
    for preset in 3:
        ui.change_preset(preset)
        for place: String in places:
            ui.settings.values.vsync = false
            ui.settings.values.fps_cap = 0
            ui.settings.apply(scene, get_window())
            var base := 0.0
            if place == "house13":
                await stand(Vector2(-100, 54), Vector2(-112, 60), 0.08)
                base = walker.rotation.y
            elif place == "market":
                await stand(Vector2(0, 0), Vector2(28, -20), 0.06)
                base = walker.rotation.y
            else:
                await fly(Vector3(0, 70, 90), 0.0, -0.6)
                base = 0.0
            await frames(WARM)
            var times := PackedFloat64Array()
            var calls := 0
            var primitives := 0
            var previous := Time.get_ticks_usec()
            for i in MEASURE:
                # Полный оборот за замер: в кадр попадают все направления.
                walker.rotation.y = base + TAU * i / MEASURE
                if place == "flight":
                    walker.velocity = Vector3.ZERO
                await get_tree().process_frame
                var now := Time.get_ticks_usec()
                times.append((now - previous) / 1000.0)
                previous = now
                calls = maxi(calls, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME))
                primitives = maxi(primitives, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
            times.sort()
            var row := "%s,%s,%d,%.2f,%.2f,%.2f,%d,%d" % [ui.Settings.PRESET_NAMES[preset], place, times.size(),
                times[times.size() / 2], times[int(times.size() * 0.95)], times[-1], calls, primitives]
            file.store_line(row)
            print("Замер ", row)
    file.close()
