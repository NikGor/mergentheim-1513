extends SceneTree

## Визуальный стенд в системе координат исходника. Никакого сдвига или поворота дома.
const LIB := preload("materials/library.gd")
const LEVEL_FLAGS := Mesh.ARRAY_FORMAT_TANGENT | Mesh.ARRAY_FORMAT_TEX_UV | Mesh.ARRAY_FORMAT_TEX_UV2 | Mesh.ARRAY_FORMAT_COLOR
var library := LIB.new()
var stage := SubViewport.new()
var eye := Camera3D.new()
var houses: Array[Node3D] = []
var setting: Node3D
var folder := ""
var errors := 0


func _initialize() -> void:
    call_deferred("_run")


func expect(ok: bool, what: String) -> void:
    if not ok:
        push_error(what)
        errors += 1


func model(path: String) -> Node3D:
    var scene := load("res://"+path+".glb") as PackedScene
    var inst := scene.instantiate() as Node3D
    stage.add_child(inst)
    return inst


func check(house: Node3D, size: int) -> void:
    var counts := [0,0,0]
    var draws := [0,0,0]
    for node in house.get_children():
        if node.name.begins_with("COL_"):
            node.visible = false
        elif node is MeshInstance3D:
            var obj := node as MeshInstance3D
            var level := int(node.name.right(1))
            var mesh := obj.mesh
            var surfaces := library.dress(obj,.36,0)
            expect(surfaces>0,"Материал "+node.name)
            draws[level] += surfaces
            for i in surfaces:
                var flags: int = mesh.surface_get_format(i)
                expect(flags & LEVEL_FLAGS == LEVEL_FLAGS, "Каналы "+node.name)
                counts[level] += mesh.surface_get_array_index_len(i)/3
            obj.visible = level == 0
    for level in 3:
        expect(counts[level] > 0 and counts[level] <= [size*1000,3000,300][level],"Бюджет")
        expect(draws[level] <= [8,5,3][level],"Поверхности")
    for key in ["cooper","hero_home"]:
        expect(house.has_node("ANCHOR_place__"+key),"Привязка "+key)
    print("O13 ",size,"k ",counts," ",draws)


func studio() -> void:
    library.break_repeats()
    stage.msaa_3d = Viewport.MSAA_4X
    var daylight := preload("afternoon.tscn").instantiate() as WorldEnvironment
    stage.add_child(daylight)
    var sun := daylight.get_node("Sun") as DirectionalLight3D
    preload("late.gd").apply(sun,daylight.environment,true)
    eye.attributes = CameraAttributesPractical.new()
    eye.attributes.exposure_multiplier = 1.28
    daylight.environment.ssr_enabled = false
    # В Cycles есть два источника отражённого света за ставнями. Их приближение
    # входит только в съёмочный стенд, в передаваемых городу сценах источников нет.
    bounce(Vector3(-1.89,1.811,-.16),Vector3(.22,-.43,-1),.72,2.95)
    bounce(Vector3(-1.651,4.995,-.215),Vector3(.15,-.737,-1),1.25,1.47)
    eye.current = true
    setting = model("Context")
    expect(library.dress(setting,.48,0,0)>0,"Улица")
    var water := setting.get_node("Water") as MeshInstance3D
    water.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    water.set_instance_shader_parameter("puddle",1.0)


func bounce(pos: Vector3, dir: Vector3, energy: float, reach: float) -> void:
    var fill := SpotLight3D.new()
    stage.add_child(fill)
    fill.position = pos
    fill.look_at(pos+dir)
    fill.light_color = Color(1,.87,.72)
    fill.light_energy = energy
    fill.light_specular = .07
    fill.spot_range = reach
    fill.spot_angle = 72
    fill.spot_attenuation = .39
    fill.spot_angle_attenuation = .51


func axis(m: Array, col: int) -> Vector3:
    return Vector3(m[0][col],m[2][col],-m[1][col])


func image(label: String, size: Vector2i) -> void:
    var picture := stage.get_texture().get_image().get_region(Rect2i(Vector2i.ZERO,size))
    expect(picture.save_jpg(folder.path_join(label+".jpg"),.95)==OK,label)


func take(label: String, cam: Dictionary, suffix: String) -> void:
    var m: Array = cam.matrix
    eye.transform = Transform3D(Basis(axis(m,0),axis(m,1),axis(m,2)),axis(m,3))
    var size := Vector2i(cam.width,cam.height)
    var side := maxi(size.x,size.y)
    # Сдвиг камеры Blender вверх. Снимаем с запасом снизу, сохраняя эффективный фокус.
    var extra := roundi(side*float(cam.shift))
    stage.size = size+Vector2i(0,2*extra)
    eye.fov = rad_to_deg(2*atan(.5*float(cam.sensor)/float(cam.lens)*stage.size.y/side))
    setting.get_node("Neighbours").visible = label!="Yard"
    for i in 6:
        await RenderingServer.frame_post_draw
    image(label.to_lower()+suffix,size)


func sweep(house: Node3D, suffix: String) -> void:
    stage.size = Vector2i(840,600)
    setting.get_node("Neighbours").visible = false
    eye.fov = 58
    for i in 109:
        var a := TAU*i/108.0
        eye.position = Vector3(12*sin(a),1.65+6*pow(sin(a),2),-6.42+14.2*cos(a))
        eye.look_at(Vector3(0,4.14,-6.42))
        await RenderingServer.frame_post_draw
        if i%9==0:
            image("walk%s_%03d"%[suffix,i],stage.size)
    for level in [1,2,0]:
        for part in house.get_children():
            if part is MeshInstance3D:
                part.visible = part.name.ends_with("LOD%d"%level)
        eye.position = Vector3(3.21,2.38,15.2+level*14)
        eye.look_at(Vector3(0,5.4,0))
        eye.fov = 39 if level==1 else 28
        for i in 3:
            await RenderingServer.frame_post_draw
        image("lod%s_%d"%[suffix,level],stage.size)


func _run() -> void:
    root.add_child(stage)
    stage.add_child(eye)
    stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    for size in [15,45]:
        var house := model("Ochsengasse"+str(size))
        houses.append(house)
        check(house,size)
        house.visible = false
    var args := OS.get_cmdline_user_args()
    if args.size():
        folder = args[0]
        print("GPU ",RenderingServer.get_video_adapter_name())
        var cameras: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://cameras.json"))
        studio()
        for i in 2:
            var suffix := str([15,45][i])
            houses[i].visible = true
            for label in ["Street","Step","Joint","Yard"]:
                await take(label,cameras[label],suffix)
            await sweep(houses[i],suffix)
            houses[i].visible = false
    if errors==0:
        print("PASS O13")
    quit(errors)
