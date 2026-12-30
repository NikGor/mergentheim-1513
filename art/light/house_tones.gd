extends Node

## In a private build copy only, replace vorschau/shots.gd with this file.
## tools/vorschau/shots.py shots <output> --build <copy> reads the two passports
## from <output>/stadt.json and <output>/plots.json.
const VERSIONS := {"now": 0., "A": .52, "B": 1.}
const CAMERAS := {
    "street": [Vector3(-134, 2.4, 55), -1.460139, .15],
    "roof": [Vector3(-140, 33.65, 89), -0.78539816, -.57],
}


func _ready() -> void:
    process_mode = Node.PROCESS_MODE_ALWAYS
    var args := OS.get_cmdline_user_args()
    var folder := args[args.find("--shots") + 1]
    var scene := get_tree().current_scene
    var walker := scene.get_node("Walker") as CharacterBody3D
    var cam := walker.get_node("Eyes") as Camera3D
    var city: Variant = scene.get("city")
    var town: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("stadt.json")))
    var plots: Dictionary = {}
    for row in town.buildings:
        if row.id in ["house_-1264_634", "house_-1414_614", "house_-1270_410"]:
            plots["ochsenwirt" if row.trade == "tavern" else row.id] = row
    plots.ochsenwirt["mixed_joinery"] = true
    for row in town.fixed_dates:
        if row.id == "ochsengasse-13":
            plots.o13_detail = {"years": row.years, "trade": "cooper", "means": 1}
    for row in JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("plots.json"))):
        plots[row.id] = row
    assert(plots.size() == 17)
    get_window().size = Vector2i(1920,1080)
    scene.get_node("UI").hide()
    walker.set_physics_process(false)
    if FileAccess.file_exists(folder.path_join("measure.txt")):
        await measure(folder, scene, walker, cam, plots)
        get_tree().quit()
        return
    for view in CAMERAS:
        var pose: Array = CAMERAS[view]
        walker.position = pose[0] - Vector3.UP*1.65
        walker.rotation.y = pose[1]
        cam.rotation.x = pose[2]
        walker.reset_physics_interpolation()
        for version in VERSIONS:
            var strength: float = VERSIONS[version]
            for id in plots:
                city.palette.library.house_age(city.roots[id], plots[id], strength)
            for i in 30:
                await RenderingServer.frame_post_draw
            var image := get_tree().root.get_texture().get_image()
            var label: String = version + "-" + view
            print(label, " ", image.get_size())
            image.save_jpg(folder.path_join(label+".jpg"), .9)
    # Small elevations under the comparison, in variant B.
    cam.set_orthogonal(16., .08, 14000.)
    for id in plots:
        var house: Node3D = city.roots[id]
        walker.global_transform = house.global_transform
        walker.position += house.basis.z*4. + Vector3.UP*5.65
        cam.rotation.x = 0.
        walker.reset_physics_interpolation()
        for i in 6:
            await RenderingServer.frame_post_draw
        var face := get_tree().root.get_texture().get_image().get_region(Rect2i(528,0,864,1080))
        face.resize(256,320,Image.INTERPOLATE_LANCZOS)
        face.save_jpg(folder.path_join(id+".jpg"), .94)
    get_tree().quit()


## measure.txt contains one label per pass, e.g. A B B A. Use 'published'
## only in the unmodified copy with its original material library.
func measure(folder: String, scene: Node, walker: CharacterBody3D, cam: Camera3D, plots: Dictionary) -> void:
    for i in 20:
        await get_tree().process_frame
    var ui: Variant = scene.get_node("UI")
    ui.change_preset(1)
    ui.settings.values.vsync = false
    ui.settings.values.fps_cap = 0
    ui.settings.apply(scene, get_window())
    var view := get_viewport()
    var rid := view.get_viewport_rid()
    RenderingServer.viewport_set_measure_render_time(rid, true)
    var sequence := FileAccess.get_file_as_string(folder.path_join("measure.txt")).strip_edges()
    var file := FileAccess.open(folder.path_join("times.csv"), FileAccess.WRITE)
    file.store_line("version,frame,ms,gpu,calls")
    walker.rotation.y = -1.32
    cam.rotation.x = .18
    for version in sequence.split(" "):
        if version != "published":
            for id in plots:
                scene.get("city").palette.library.house_age(scene.get("city").roots[id], plots[id], VERSIONS[version])
        var previous := Time.get_ticks_usec()
        var samples := PackedStringArray()
        for i in range(-100, 400):
            var t := maxf(i,0.)/399.
            walker.position = Vector3(-134.+26.4*t,.75,54.+4.92*t)
            walker.reset_physics_interpolation()
            await get_tree().process_frame
            var now := Time.get_ticks_usec()
            if i >= 0:
                samples.append("%s,%d,%.3f,%.3f,%d" % [version,i,(now-previous)/1000.,
                    RenderingServer.viewport_get_measured_render_time_gpu(rid),
                    RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME)])
            previous = now
        print("PASS ", version, " ", view.get_texture().get_size(), " ", view.scaling_3d_scale,
            " ", view.msaa_3d, " ", DisplayServer.window_get_vsync_mode(), " ", Engine.max_fps)
        file.store_line("\n".join(samples))
    file.close()
