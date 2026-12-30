extends SceneTree

## Проверка одной модели на собственном участке без открытия game/.
const Buildings := preload("buildings.gd")
const LIB := preload("materials/library.gd")
const FLOOR := 0.7378
const SITE := Vector3(-128.0549, FLOOR, 46.8258)

var stage := SubViewport.new()
var house: Node3D
var library := LIB.new()
var sun: DirectionalLight3D
var sky: Environment
var eye := Camera3D.new()
var setting: Node3D
var sample: Node3D
var glass: ShaderMaterial
var errors := 0
var folder := ""


func _initialize() -> void:
    call_deferred("_run")


func expect(ok: bool, label: String) -> void:
    if not ok:
        push_error(label)
        errors += 1


func point(p: Vector3) -> Vector3:
    return house.to_global(Vector3(p.x, p.z, -p.y))


func level(n: int) -> void:
    for m in house.get_children():
        if m is MeshInstance3D:
            m.visible = m.name.ends_with("_LOD%d" % n)


func load_model() -> void:
    var scene := load("res://Ochsenwirt.glb") as PackedScene
    house = scene.instantiate()
    # Числа серой коробки из stadt.glb. Участок выбирает штатная обёртка по extras.plot.
    var plot := MeshInstance3D.new()
    var box := BoxMesh.new()
    box.size = Vector3(11.8592844,11.315116,7.236528)
    plot.mesh = box
    plot.name = "Plot"
    plot.position = Vector3(-126.95, .73780918, 41)
    plot.quaternion = Quaternion(0,.63783437,0,.77017355)
    var boxes: Dictionary[StringName, MeshInstance3D] = {plot.name:plot}
    var street := Node3D.new()
    stage.add_child(street)
    var host := Buildings.new()
    host.library = library
    var failure := host.install(street,house,boxes)
    plot.free()
    expect(failure.is_empty(),failure)
    expect(house.position.distance_to(SITE)<.001, "Положение дома")
    expect(house.basis.z.distance_to(Vector3(-.186335,0,.982486))<.001, "Поворот дома")
    var anchor := house.get_node("ANCHOR_place__tavern_ox") as Node3D
    expect(anchor.position.distance_to(Vector3(1.16, 0.035, 0.1)) < .001, "Anchor")
    var obstacle := house.get_node("Solid") as StaticBody3D
    var col := house.get_node("COL_Ochsenwirt") as MeshInstance3D
    expect(not col.visible and obstacle.transform == Transform3D.IDENTITY, "COL")
    # Проекции утвари не входят в габарит здания, по которому его ставят на плане.
    for rect: Rect2 in [Rect2(-3.1,-.54,2.84,.43),Rect2(2.08,-.54,1.31,.43),Rect2(-2.77,11.94,2.055,.58)]:
        var shape := BoxShape3D.new()
        shape.size = Vector3(rect.size.x, .57, rect.size.y)
        var item := CollisionShape3D.new()
        obstacle.add_child(item)
        item.position = Vector3(rect.get_center().x, .21, -rect.get_center().y)
        item.shape = shape
    var counts := [0,0,0]
    var draws := [0,0,0]
    for part in house.get_children():
        if part is MeshInstance3D and part != col:
            var mesh := part as MeshInstance3D
            var n := int(mesh.name.right(1))
            var done := mesh.mesh.get_surface_count()
            expect(done > 0 and done <= [8,5,3][n], str(part.name))
            draws[n] += done
            for i in done:
                var slot := mesh.mesh.surface_get_material(i).resource_name
                var expected := library.materials[slot] as ShaderMaterial
                if slot in ["MAT_Lime", "MAT_Clay"]:
                    expected = library.panel_material(mesh.mesh,i,expected)
                expect(mesh.get_active_material(i) == expected, "Подмена "+str(part.name))
                var flags: int = mesh.mesh.surface_get_format(i)
                for flag in [Mesh.ARRAY_FORMAT_TANGENT, Mesh.ARRAY_FORMAT_TEX_UV, Mesh.ARRAY_FORMAT_TEX_UV2, Mesh.ARRAY_FORMAT_COLOR]:
                    expect(flags & flag != 0, "Surface channels")
                counts[n] += mesh.mesh.surface_get_array_index_len(i) / 3
                if mesh.get_active_material(i) == library.materials["MAT_Glass"]:
                    glass = mesh.get_active_material(i)
    for n in 3:
        expect(counts[n] > 0 and counts[n] <= [15000,3000,450][n], "LOD budget")
    print("Godot triangles ", counts, " surfaces ", draws, " anchor ", anchor.global_position)


func verify() -> void:
    await physics_frame
    await physics_frame
    var world := house.get_world_3d().direct_space_state
    var hits := 0
    for i in range(-4,5):
        var x := .8*i
        var ray := PhysicsRayQueryParameters3D.create(point(Vector3(x,-1,1.65)), point(Vector3(x,.3,1.65)))
        var result := world.intersect_ray(ray)
        if not result.is_empty() and result.position.distance_to(point(Vector3(x,0,1.65))) < .002:
            hits += 1
    expect(hits == 9, "COL")
    print("Facade hits ", hits, "/9")
    for x in [-1.4,1.16,2.7]:
        var ray := PhysicsRayQueryParameters3D.create(point(Vector3(x,-1,.31)),point(Vector3(x,-.1,.31)))
        expect(world.intersect_ray(ray).is_empty() == (x == 1.16), "Benches and threshold")
    expect(glass != null, "Hall glazing")


func terrain() -> void:
    var st := SurfaceTool.new()
    st.begin(Mesh.PRIMITIVE_TRIANGLES)
    for tri in [[0,2,1],[0,3,2]]:
        var corners := [Vector2(-55,-55),Vector2(55,-55),Vector2(55,55),Vector2(-55,55)]
        for idx in tri:
            var c: Vector2 = corners[idx]
            st.set_color(Color(0.13,0,.14,.51))
            st.set_uv(Vector2(c.x,1-c.y))
            st.set_normal(Vector3.UP)
            st.add_vertex(Vector3(c.x,.007-.0018*c.x-.00125*c.y,-c.y))
    st.generate_tangents()
    var road := MeshInstance3D.new()
    house.add_child(road)
    road.mesh = st.commit()
    road.name = "Ground"
    road.material_override = library.materials["MAT_Earth"]
    road.set_instance_shader_parameter("floor_y", FLOOR)


func lighting(dir: Vector3, energy: float, fill: float) -> void:
    sun.look_at(SITE-point(dir))
    sun.light_energy = energy
    sky.ambient_light_energy = fill


func studio() -> void:
    library.break_repeats()
    terrain()
    stage.msaa_3d = Viewport.MSAA_4X
    var ambience := preload("afternoon.tscn").instantiate() as WorldEnvironment
    stage.add_child(ambience)
    sun = ambience.get_node("Sun")
    sky = ambience.environment
    preload("late.gd").apply(sun,sky,true)
    sun.global_basis = house.global_basis*sun.global_basis
    eye.attributes = CameraAttributesPractical.new()
    eye.attributes.exposure_multiplier = 1.28
    sky.ssr_enabled = false
    stage.add_child(eye)
    eye.current = true


func scenery() -> void:
    # Испытательная земля, вещи и тень через улицу из съёмочного стенда дома 13.
    # Не участвуют в измерениях переходов через границы видимости.
    setting = (load("res://Context.glb") as PackedScene).instantiate()
    stage.add_child(setting)
    setting.global_transform = house.global_transform
    expect(library.dress(setting,.48,FLOOR,0.0)>0,"Улица")
    var puddle := setting.get_node("Water") as MeshInstance3D
    puddle.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    puddle.set_instance_shader_parameter("puddle",1.0)
    sample = (load("res://Ochsengasse45.glb") as PackedScene).instantiate()
    stage.add_child(sample)
    sample.global_transform = house.global_transform
    for part in sample.get_children():
        if part is MeshInstance3D:
            part.visible = part.name.ends_with("_LOD0")
            if part.name.begins_with("SM_"):
                expect(library.dress(part,.36,FLOOR)>0,"Образец")
    select_house(false,false)


func select_house(other: bool, yard: bool) -> void:
    # Искусственная примерка на одном пороге, без подмены координат в плане.
    house.visible = not other
    sample.visible = other
    setting.get_node("Cooper").visible = other
    setting.get_node("Neighbours").visible = not yard
    var patch := setting.get_node("Tufts") as MeshInstance3D
    patch.scale = Vector3.ONE if other else Vector3(.935,1,.91)
    house.get_node("Ground").hide()


func aim(at: Vector3, target: Vector3, angle: float) -> void:
    eye.position = point(at)
    eye.look_at(point(target))
    eye.fov = angle


func shot(label: String, at: Vector3, target: Vector3, fov: float, size := Vector2i(1420,1040)) -> void:
    stage.size = size
    aim(at,target,fov)
    for i in 6:
        await RenderingServer.frame_post_draw
    var im := stage.get_texture().get_image()
    expect(im.save_jpg(folder.path_join(label+".jpg"),.92)==OK, label)


func walk() -> void:
    stage.size = Vector2i(792,660)
    for i in 121:
        var t := i/120.0
        var distance := 2+28*pow(absf(t*2-1),2)
        aim(Vector3(3.2-5.8*t,-distance,1.657),Vector3(.51,0,1.82+minf(2.6,.18*(distance-2))),57)
        await RenderingServer.frame_post_draw
        if i%6==0:
            var im := stage.get_texture().get_image()
            expect(im.save_jpg(folder.path_join("walk_%03d.jpg"%i),.82)==OK,"walk")
    for i in 81:
        var t := i/80.0
        var a := TAU*t
        aim(Vector3(10*sin(a),5.93-15*cos(a),1.65+5.4*pow(sin(a),2)),
            Vector3(0,5.93,4.25),63)
        await RenderingServer.frame_post_draw
        if i%5==0:
            var im := stage.get_texture().get_image()
            expect(im.save_jpg(folder.path_join("orbit_%03d.jpg"%i),.82)==OK,"orbit")
    print("Walk 121 frames, orbit 81 frames")


func transitions() -> void:
    # Тот же алгоритм, что у городской обёртки. Уровни имеют общий центр даже с вывеской.
    var stack := [[],[],[]]
    for i in 3:
        var mesh := house.get_node("SM_Ochsenwirt_LOD%d"%i) as MeshInstance3D
        stack[i].append(mesh)
    var bounds: AABB = stack[0][0].custom_aabb
    var center := house.to_global(bounds.get_center())
    var above := center.y - FLOOR - 1.65
    stage.size = Vector2i(1056,832)
    var samples := 0
    for target: float in [Buildings.NEAR, Buildings.FAR]:
        for sense: int in [-1,1]:
            var previous := -1
            var changes := 0
            for k in range(-40,41):
                var distance := target+k*.2*sense
                var offset := sqrt(distance*distance-above*above)
                eye.position = center+house.basis*Vector3(.20*offset,-above,sqrt(.96)*offset)
                eye.fov = 52
                eye.look_at(center)
                if k == -40:
                    for delay in 10:
                        await RenderingServer.frame_post_draw
                await RenderingServer.frame_post_draw
                var count := stage.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME)
                expect(count>=160,"Пустой кадр при %.1f м" % distance)
                if previous!=-1 and count!=previous:
                    print("LOD %.1f m: %d → %d" % [distance,previous,count])
                    changes += 1
                previous = count
                samples += 1
                if k in [-35,0,35]:
                    var im := stage.get_texture().get_image().get_region(Rect2i(378,246,300,340))
                    var key := "range_%03d_%d_%03d.jpg"%[target,sense,40+k]
                    expect(im.save_jpg(folder.path_join(key),.94)==OK,key)
            expect(changes==2, "Ожидаются вход в полосу смены и выход из неё")
    print("Distance samples ",samples)
    for group in stack:
        for node: MeshInstance3D in group:
            node.visibility_parent = NodePath()
            node.visibility_range_begin = 0
            node.visibility_range_end = 0
    level(0)
    house.get_node("Ground").show()


func kitchen() -> void:
    # Несколько прозрачных объёмов только в пробе. Цвет и вынос дыма в уличной сцене выберет задача света.
    var haze := Shader.new()
    haze.code = """
shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never, shadows_disabled;
void fragment() {
    vec2 p = UV - 0.5;
    float v = 1.0 - smoothstep(0.0, 0.49, length(p));
    ALBEDO = vec3(.49, .48, .46);
    ALPHA = .071 * v * v;
}"""
    var smoke := ShaderMaterial.new()
    smoke.shader = haze
    for i in 23:
        var t := i / 22.0
        var piece := MeshInstance3D.new()
        var quad := QuadMesh.new()
        var span := .32+t*1.15
        quad.size = Vector2(span,span*1.33)
        piece.mesh = quad
        piece.material_override = smoke
        piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        stage.add_child(piece)
        piece.position = point(Vector3(-1.65+.65*t+.073*sin(t*11),12.30+.68*sqrt(t),2.18+1.57*t*t))
        piece.look_at(point(Vector3(-3.93,17.92,1.635)))


func dusk() -> void:
    lighting(Vector3(-1,-.18,.23),.042,.18)
    sky.background_energy_multiplier = .19
    sky.glow_enabled = true
    sky.glow_intensity = .37
    # Общие карты остаются теми же. Засвечены только окна зала.
    var light := StandardMaterial3D.new()
    light.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    light.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
    light.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
    light.albedo_texture = glass.get_shader_parameter("pigment")
    light.uv1_scale = Vector3(2,2,1)
    light.albedo_color = Color(1,.59,.22,1)
    light.emission_enabled = true
    light.emission_texture = light.albedo_texture
    light.emission = Color(1,.55,.13)
    light.emission_energy_multiplier = 16
    glass.next_pass = light
    for x in [-1.64,-.26]:
        var spill := OmniLight3D.new()
        stage.add_child(spill)
        spill.position = point(Vector3(x,-.27,1.42))
        spill.light_color = Color(1,.61,.27)
        spill.light_energy = .84
        spill.light_specular = .02
        spill.omni_range = 2.61
        spill.omni_attenuation = 1.4


func comparisons(review: bool) -> void:
    # Один и тот же свет, земля и положение камеры для двух домов.
    setting.hide()
    var ground := house.get_node("Ground") as MeshInstance3D
    ground.reparent(stage)
    ground.show()
    for other in [true,false]:
        var label := "sample_" if other else "ox_"
        house.visible = not other
        sample.visible = other
        await shot(label+"street",Vector3(.1,-11,1.65),Vector3(0,0,5),58)
        await shot(label+"close",Vector3(-2.51,-2,1.65),Vector3(-2.67,0,1.72),59)
        if review:
            continue
        await shot(label+"angle",Vector3(-7,-5,1.65),Vector3(-1,0,3.8),58)
        await shot(label+"west",Vector3(-9,2,1.65),Vector3(-3.62,4,3.15),62)
        await shot(label+"shade",Vector3(9,2,1.65),Vector3(3.62,4,3.15),62)
        await shot(label+"yard",Vector3(-2.4,21,1.65),Vector3(0,12,4),60)
    ground.reparent(house)
    for distance in [46,145]:
        var first := 0 if distance==46 else 1
        for n in [first,first+1]:
            level(n)
            house.get_node("Ground").hide()
            for other in [true,false]:
                sample.visible = other
                house.visible = not other
                for part in sample.get_children():
                    if part is MeshInstance3D:
                        part.visible = part.name.ends_with("_LOD%d" % n)
                var label := "reference" if other else "switch"
                await shot(label+"%d_%d"%[distance,n],Vector3(.3*distance,-sqrt(.91)*distance,1.65),
                    Vector3(0,0,4.6),56,Vector2i(1920,1080))
    for part in sample.get_children():
        if part is MeshInstance3D:
            part.visible = part.name.ends_with("_LOD0")
    level(0)
    setting.show()
    select_house(false,false)


func _run() -> void:
    var args := OS.get_cmdline_user_args()
    root.add_child(stage)
    stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    load_model()
    await verify()
    if args.size():
        print("GPU ", RenderingServer.get_video_adapter_name())
        folder = args[0]
        studio()
        var review := args.has("review")
        if not review:
            await walk()
        await transitions()
        scenery()
        await comparisons(review)
        if review:
            await shot("street",Vector3(4.44,-9.1,1.663),Vector3(.32,0,4.66),61,Vector2i(1240,1480))
            print("PASS Ochsenwirt" if not errors else "FAIL Ochsenwirt")
            quit(1 if errors else 0)
            return
        select_house(true,false)
        await shot("sample_context",Vector3(4.44,-9.1,1.663),Vector3(.32,0,5.08),65,Vector2i(1240,1480))
        await shot("sample_door",Vector3(4.07,-3.98,1.657),Vector3(.65,-.18,1.98),49)
        select_house(false,false)
        await shot("street",Vector3(4.44,-9.1,1.663),Vector3(.32,0,4.66),61,Vector2i(1240,1480))
        await shot("door",Vector3(4.07,-3.98,1.657),Vector3(.65,-.18,1.98),49)
        var daylight := sun.transform
        var energy := sun.light_energy
        var fill := sky.ambient_light_energy
        lighting(Vector3(-.69,-.85,.94),0.0,1.06)
        await shot("overcast",Vector3(4.07,-3.98,1.657),Vector3(.65,-.18,1.98),49)
        sun.transform = daylight
        sun.light_energy = energy
        sky.ambient_light_energy = fill
        setting.get_node("Neighbours").hide()
        await shot("approach",Vector3(16,-9.5,4.64),Vector3(1.9,-1,2.69),31)
        for n in 3:
            level(n)
            house.get_node("Ground").hide()
            await shot("detail%d"%n,Vector3(4,-16,1.65),Vector3(0,0,4.94),38)
        level(0)
        lighting(Vector3(-.7,.95,.93),1.45,.52)
        select_house(true,true)
        await shot("sample_court",Vector3(-3.03,18.67,1.638),Vector3(-.18,12.89,2.72),55)
        select_house(false,true)
        kitchen()
        await shot("court",Vector3(-3.03,17.58,1.638),Vector3(-.18,11.8,2.72),55)
        await shot("roof",Vector3(-12.2,17.90,15.2),Vector3(0,5.93,5.08),51)
        select_house(false,false)
        lighting(Vector3(.95,-.22,.31),1.87,.37)
        await shot("rake",Vector3(4.07,-3.98,1.657),Vector3(.65,-.18,1.98),49)
        dusk()
        await shot("evening",Vector3(-2.77,-5.73,1.668),Vector3(-.01,-.18,2.00),47)
    else:
        eye.free()
    print("PASS Ochsenwirt" if not errors else "FAIL Ochsenwirt")
    quit(1 if errors else 0)
