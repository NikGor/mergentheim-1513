extends SceneTree
## Только форма. Во временной сцене общие серые значения для сравнения глубин.
const VIEWS := {
    "photo":[Vector3(-10.645633,1.598582,5.329284), Vector3(-9.867756,1.598582,4.700867),100.70152],
    "both":[Vector3(-1.6,8.35,47.51),Vector3(-.2,6.11,0),20.1],
    "door":[Vector3(1.11,1.72,6.7),Vector3(3.38,2.38,0),47.],
    "view":[Vector3(-4.4,1.72,10.57),Vector3(-.76,3.32,0),47.],
    "row":[Vector3(-2.3,8.75,41),Vector3(.1,6.11,0),24.8],
    "street":[Vector3(-9.57,1.706,13.81),Vector3(-2.3,4.51,0),43.],
    "across":[Vector3(1.38,1.71,14.4),Vector3(-.2,4.32,0),43.],
    "roof":[Vector3(10,21,29),Vector3(.4,6.1,-3.),34.],
    "arch":[Vector3(1.63,1.677,5.91),Vector3(3.92,2.7,0),56.],
    "lane":[Vector3(-10.89,1.69,3.98),Vector3(-2.39,3.05,0),53.],
    "market":[Vector3(11.5,1.653,3.66),Vector3(2.23,3.75,0),56.],
    "seam":[Vector3(-.8,1.71,5.3),Vector3(1.39,2.52,0),59.],
    "mended":[Vector3(-2.1,1.71,3.85),Vector3(-3.74,1.64,0),47.],
    "frame":[Vector3(2.89,1.71,4.19),Vector3(4.47,5.58,0),46.],
    "wicket":[Vector3(4.29,1.68,1.62),Vector3(4.854,1.236,0),59.],
    "court":[Vector3(1.3,4.22,-24.39),Vector3(-.16,4.45,-11.),49.],
    "keyhole":[Vector3(4.382,1.687,.231),Vector3(4.382,1.61,-14.),14.]
}

func _initialize() -> void:
    run.call_deferred()

func run() -> void:
    var scene := Node3D.new()
    var target: Viewport = root
    if "photo" in OS.get_cmdline_user_args():
        # Вертикально выправленный снимок. Виртуальная плоскость выше окна X11.
        var film := SubViewport.new()
        film.size=Vector2i(960,2360)
        film.msaa_3d=Viewport.MSAA_2X
        film.render_target_update_mode=SubViewport.UPDATE_ALWAYS
        root.add_child(film)
        target=film
    target.add_child(scene)
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var args := OS.get_cmdline_user_args()
    var dir := args[0]
    assert(doc.append_from_file(dir.path_join("Preview.glb"),state) == OK)
    var model := doc.generate_scene(state)
    scene.add_child(model)
    for node: MeshInstance3D in model.find_children("*","MeshInstance3D",true,false):
        var mat := StandardMaterial3D.new()
        var name := str(node.name)
        var shade := .756
        if name in ["Lane","Soil","Sight"]:shade=.53
        elif name in ["Axle","Reiff"]:shade=.628
        elif "Board" in name:shade=.555
        elif "Oak" in name:shade=.51
        elif "Iron" in name:shade=.305
        elif "Dark" in name:shade=.186
        elif "Tile" in name:shade=.598
        elif "Rubble" in name and not "Lime" in name:shade=.692
        elif "Limestone" in name:shade=.725
        if args.has("uniform") and "SM_Berlichingen" in name:shade=.72
        mat.albedo_color=Color(shade,shade,shade)
        mat.roughness=1.
        node.material_override=mat
    var light := DirectionalLight3D.new()
    scene.add_child(light)
    light.rotation_degrees=Vector3(-39,-53,0)
    light.light_energy=1.21
    light.shadow_enabled=true
    light.shadow_bias=.047
    light.shadow_normal_bias=1.03
    light.directional_shadow_max_distance=70.
    light.light_angular_distance=.42
    var env:=Environment.new()
    env.background_mode=Environment.BG_COLOR
    env.background_color=Color(.524,.59,.65)
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color(.835,.857,.87)
    env.ambient_light_energy= .43
    env.ssao_enabled=true
    env.ssao_radius=.96
    env.ssao_intensity=3.
    env.ssao_power=1.6
    env.ssao_detail=.85
    env.ssao_sharpness=.9
    env.tonemap_mode=Environment.TONE_MAPPER_FILMIC
    env.tonemap_exposure= .66
    var cam := Camera3D.new()
    scene.add_child(cam)
    cam.environment=env
    cam.make_current()
    for k in VIEWS:
        if not args.has(k):continue
        model.get_node("Sight").visible=k!="court"
        light.rotation_degrees=Vector3(-39,144,0) if k=="court" else Vector3(-39,-53,0)
        var v:Array=VIEWS[k]
        cam.position=v[0]
        cam.look_at(v[1])
        cam.fov=v[2]
        for j in 9:await RenderingServer.frame_post_draw
        if k=="photo":
            print(cam.unproject_position(Vector3(-7.77374,7.03,0)),cam.unproject_position(Vector3(7.77374,7.03,0)))
        var path:=str(k)+("_uniform" if args.has("uniform") else "")+".jpg"
        assert(target.get_texture().get_image().save_jpg(dir.path_join(path),.96)==OK)
        print(k," ",cam.position)
    if args.has("move"):
        light.rotation_degrees=Vector3(-39,-53,0)
        cam.fov=65.
        for i in range(145):
            var x:=lerpf(-12.,12.,i/144.)
            cam.position=Vector3(x,1.7,3.25+.83*sin(i*PI/144.))
            cam.look_at(Vector3(x*.61,2.78,0))
            await RenderingServer.frame_post_draw
            if i%18==0:
                assert(target.get_texture().get_image().save_jpg(dir.path_join("move%03d.jpg"%i),.82)==OK)
    quit()
