extends Node

## Надстройка черновой прогулки: июльский день, раскраска земли, серые коробки, проверка запуска
## и пункт «Обновить город». Копируется только в черновую копию игры, в основную не идёт.
const Settings := preload("res://ui/settings.gd")
const DAY := preload("res://vorschau/day.tscn")
var info: Dictionary = {}
var scene: Node


func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS
    # Общие поверхности назначаются и одиночным сеткам, и экземплярам до упаковки MultiMesh.
    preload("res://world/buildings.gd").finish = preload("res://vorschau/finish.gd").apply
    info = JSON.parse_string(FileAccess.get_file_as_string("res://vorschau/build.json"))
    # Один кадр: сцена и город должны встать, прежде чем красить и проверять.
    await get_tree().process_frame
    scene = get_tree().current_scene
    if not scene or not scene.has_node("Town"):
        return  # запущена не прогулка: тест или другая сцена
    light()
    paint()
    batch_houses()
    var city: Variant = scene.get("city")
    if city.palette.library:
        city.palette.library.break_repeats()
        city.palette.library.fields(scene.get_node("Town/SM_Boden_Stadt"))
        preload("res://vorschau/summer.gd").apply(scene.get_node("Town/SM_Boden_Stadt"), load("res://vorschau/gardens.png"))
        city.palette.library.orchards(scene.get_node("Town"), city.roots)
    if city.roots.has("ochsengasse"):
        var road := city.roots["ochsengasse"].get_node("SM_Ochsengasse_LOD0") as MeshInstance3D
        preload("res://vorschau/lehm.gd").apply(road)
        if city.roots.has("o13_detail"):
            scene.get_node("Walker").place(Vector3(-109, 0.8, 55.5), 1.26, 0.12)
    if city.roots.has("altes-rathaus"):
        var paper := load("res://vorschau/bread.png") as Texture2D
        var signs := preload("res://vorschau/notice.gd").apply(city.roots["altes-rathaus"], paper)
        if signs != 1:
            push_error("Ратуша: лист о хлебе, поверхностей %d вместо одной" % signs)
    if city.roots.has("gear_schandkorb"):
        var basket: Node3D = city.roots["gear_schandkorb"]
        basket.set_script(load("res://vorschau/sway.gd"))
        basket.set_process(true)
    var ui := scene.get_node_or_null("UI")
    if ui:
        ui.call("set_footer", "Черновая сборка %s: частей %d из %d" % [info.stamp, info.rows, info.total])
        ui.call("add_menu_action", "Обновить город", update_city)
        ui.call("refresh_scene")
    street_budget()
    if not "--smoke" in OS.get_cmdline_user_args():
        report_first_frame()
    if "--smoke" in OS.get_cmdline_user_args():
        smoke()
    elif "--shots" in OS.get_cmdline_user_args() or "--bench" in OS.get_cmdline_user_args():
        add_child(load("res://vorschau/shots.gd").new())


func street_budget() -> void:
    # Внешний рельеф заполнял все каскады теней солнца. Земля в городе остаётся.
    for id in ["SM_Boden_Fern", "SM_Boden_Mitte", "SM_Boden_Nah"]:
        var ground := scene.get_node_or_null("Town/" + id) as MeshInstance3D
        if ground:
            ground.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## Строка в game.log: по ней меряют, сколько проходит от щелчка до картинки.
func report_first_frame() -> void:
    await RenderingServer.frame_post_draw
    print("Первый кадр: %d мс от запуска движка" % Time.get_ticks_msec())


func light() -> void:
    var day := DAY.instantiate() as WorldEnvironment
    (scene.get_node("Day") as WorldEnvironment).environment = day.environment
    var source := day.get_node("Sun") as DirectionalLight3D
    var sun := scene.get_node("Sun") as DirectionalLight3D
    sun.transform = source.transform
    sun.light_color = source.light_color
    # Лист 15: заполнение тени в июльский день, экспозиция остаётся у day.tscn.
    var sky := day.environment
    sky.sky = (load("res://vorschau/cloudy.tres") as Environment).sky
    sky.background_energy_multiplier = 1.24
    sky.ambient_light_color = Color(.952, .950, .951)
    sky.ambient_light_energy = .62
    # Лист 41. Контактная тень под обвязкой и навесами.
    sky.ssao_radius = .48
    sky.ssao_intensity = 4.5
    sky.ssao_power = 2.4
    sky.ssao_detail = .9
    sun.light_energy = 1.23
    sun.light_angular_distance = source.light_angular_distance
    day.free()
    # При наличии интерфейса refresh_scene() ниже применит выбор игрока.
    if not scene.has_node("UI") or not scene.get_node("UI").started:
        Settings.apply_shadows(sun, Settings.DEFAULTS.shadows, Settings.DEFAULTS.shadow_distance)


static func tone(color: Color) -> StandardMaterial3D:
    var material := StandardMaterial3D.new()
    material.albedo_color = color
    material.roughness = 1
    return material


func paint() -> void:
    var earth := tone(Color(.62, .60, .57))
    var map := "res://assets/city/materials/maps/earth_color.png"
    if ResourceLoader.exists(map):
        earth.albedo_texture = load(map)
        earth.uv1_triplanar = true
        earth.uv1_world_triplanar = true
        earth.uv1_scale = Vector3(.45, .45, .45)
    var meadow := tone(Color(.17, .22, .09))
    var tree := tone(Color(.10, .16, .06))
    var water := tone(Color(.07, .11, .10))
    water.roughness = .42          # гладкая вода на скользящем угле белела, как разметка
    water.metallic_specular = .2
    var box := tone(Color(.40, .385, .36))
    var ground := {"SM_Boden_Stadt": earth, "SM_Wiesen": meadow, "SM_Wald": tone(Color(.08, .13, .05)),
        "SM_Weinberge": tone(Color(.20, .24, .10)), "SM_Aecker": tone(Color(.42, .34, .16)),
        "SM_Wege": tone(Color(.33, .27, .20)), "TreeNear": tree, "TreeFar": tree}
    for node in scene.get_node("Town").get_children():
        var piece := node as MeshInstance3D
        if not piece:
            continue
        var id := String(piece.name)
        if ground.has(id):
            piece.material_override = ground[id]
        elif id.begins_with("SM_Boden"):
            piece.material_override = meadow
        elif id.begins_with("SM_stadtbach"):
            # L72 — условные ленты плана в 6 см над землёй, в том числе в проездах.
            piece.hide()
        elif id.begins_with("SM_Tauber_") or id.contains("wette"):
            piece.material_override = water
        else:
            piece.material_override = box
    for node in scene.get_node("Forest").get_children():
        if node is GeometryInstance3D:
            (node as GeometryInstance3D).material_override = tree


## Пересборка идёт отдельным процессом: окно можно не закрывать, новая копия встаёт рядом.
func update_city() -> String:
    var launcher: String = info.get("launcher", "")
    if not FileAccess.file_exists(launcher):
        return "Не найден " + launcher.get_file() + ": открой проект и обнови из него"
    if OS.create_process(launcher, ["update", "--window"]) < 0:
        return "Не удалось запустить обновление"
    return "Город обновляется в фоне. Окно с итогом появится само."


func smoke() -> void:
    for i in 6:
        await get_tree().physics_frame
    var faults: PackedStringArray = []
    faults.append_array(scene.get("buildings").errors)
    faults.append_array(scene.get("city").errors)
    if not scene.has_node("UI"):
        faults.append("нет интерфейса")
    var basket: Node3D = scene.city.roots.get("gear_schandkorb")
    if basket and (not basket.is_processing() or basket.get("elapsed") <= 0):
        faults.append("не движется подвес корзины")
    if not faults.is_empty():
        push_error("\n".join(faults))
        get_tree().quit(1)
        return
    var landing: RefCounted = scene.get_node("Walker").get("landing")
    if landing == null or landing.call("check", Vector2(0, 0)) == null:
        push_error("рыночная точка не годится для старта")
        get_tree().quit(1)
        return
    print("ПРОВЕРКА ПРОЙДЕНА")
    get_tree().quit()


## Одинаковая краска макетов позволяет отрисовать квартал одной сеткой.
## Отдельные узлы оставляем карте и физике, включая признак visible.
func batch_houses() -> void:
    var town := scene.get_node("Town") as Node3D
    var cells: Dictionary[Vector2i, SurfaceTool] = {}
    var box: Material
    for part: MeshInstance3D in scene.placeholders.values():
        if not part.visible or not (part.name.begins_with("SM_Haus_") or part.name.begins_with("SM_Scheune_")):
            continue
        box = part.material_override
        var key := Vector2i(floori(part.position.x / 32), floori(part.position.z / 32))
        if not cells.has(key):
            cells[key] = SurfaceTool.new()
        for i in part.mesh.get_surface_count():
            cells[key].append_from(part.mesh, i, part.transform)
        part.layers = 0
        part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    for cell: SurfaceTool in cells.values():
        var group := MeshInstance3D.new()
        group.mesh = cell.commit()
        group.material_override = box
        town.add_child(group)
