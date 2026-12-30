extends SceneTree

## Проверка с настоящим Walker. Загрузка в отдельную сцену, без импорта города в game/.
const Walker = preload("res://player/walker.gd")
const Library = preload("res://materials/library.gd")
var actors: Dictionary = {}
var camera := Camera3D.new()
var walker: Walker
var lib: Library
var dest := ""
var failures := 0
var city: Node3D
var screens := 0
var approaches: Array[MeshInstance3D] = []


func _initialize() -> void:
    run.call_deferred()


func expect(condition: bool, label: String) -> void:
    if not condition:
        push_error(label)
        failures += 1


func levels(index: int) -> void:
    for body: Node3D in actors.values():
        for node in body.get_children():
            if node.name.begins_with("SM_"):
                node.visible = node.name.ends_with("LOD%d" % index)


func install(name: String, plot: String, pos: Vector3, yaw: float, tone: float) -> void:
    var scene := load("res://%s.glb" % name) as PackedScene
    var inst := scene.instantiate() as Node3D
    actors[name] = inst
    root.add_child(inst)
    inst.position = pos
    inst.rotation.y = yaw
    var old := city.find_child("SM_"+plot,true,false) as Node3D
    expect(old != null,"Отсутствует коробка "+plot)
    if old != null:
        old.hide()
    var n := 0
    var total := 0
    for piece in inst.get_children():
        if piece is MeshInstance3D:
            if piece.name.begins_with("COL_"):
                piece.hide()
                var body := StaticBody3D.new()
                inst.add_child(body)
                var shape := CollisionShape3D.new()
                body.add_child(shape)
                shape.shape = piece.mesh.create_trimesh_shape()
                shape.transform = piece.transform
                expect(shape.shape != null,"Пустая коллизия "+name)
            else:
                var count := lib.dress(piece,tone,pos.y)
                expect(count>0 and count==piece.mesh.get_surface_count(),"Материалы "+piece.name)
                total += count
                n += 1
    expect(n==3,"Число уровней "+name)
    print("GODOT ",name," levels ",n," surfaces ",total, " at ",pos)


func at(x: float, y: float, z:=0.0) -> Vector3:
    return actors.Rathaus.to_global(Vector3(x,z,-y))


func reset_at(x: float,y: float) -> void:
    walker.position = at(x,y,.024)
    walker.velocity = Vector3.ZERO
    for i in range(10):
        walker.step(Vector3.ZERO,false,1./60)
    expect(walker.is_on_floor(),"Нет пола в начале пути")


func line_to(x: float, y: float, z: float, count: int, label: String, stop:=false) -> void:
    var target := at(x,y,z)
    var air := 0
    var ceiling := 0
    var dy := 0.
    var distance := 0.
    for j in range(count):
        var old := walker.position
        var d := target-old
        d.y = 0
        if d.length()<.026:
            break
        walker.step(d.normalized(),false,1./60)
        if not walker.is_on_floor():
            air += 1
        if walker.is_on_ceiling():
            ceiling += 1
        dy = maxf(dy,absf(walker.position.y-old.y))
        distance += walker.position.distance_to(old)
    var error := walker.position.distance_to(target)
    var local: Vector3 = actors.Rathaus.to_local(walker.position)
    print("ROUTE ",label," xyz ",local," distance ",snappedf(distance,.001),
          " air ",air," ceiling ",ceiling," step ",snappedf(dy,.001))
    expect(air==0 and ceiling==0 and dy<.08,label+" разрыв пола или удар")
    if stop:
        expect(error>.29 and error<.34,label+" дверь должна остановить капсулу")
    else:
        expect(error<.032,label+" не достигнута цель")


func test_move() -> void:
    reset_at(0.,-2.00)
    line_to(0.,11.62,0.,535,"от рынка")
    line_to(9.18,11.62,-.0168,377,"к Burggasse")
    line_to(0.,11.62,0.,377,"от Burggasse")
    line_to(0.,-2.,-.05,550,"к рынку")
    line_to(0.,1.10,0.,145,"к лестнице")
    line_to(-4.78,1.10,0.,205,"поворот")
    line_to(-4.78,9.057222,4.,440,"до запертой двери",true)
    line_to(-4.78,.53,0.,450,"спуск")
    reset_at(4.78,.42)
    line_to(4.78,1.12,0.,80,"к прилавку",true)


func shot(name: String, asset: String, loc: Vector3, focus: Vector3, fov:=67.) -> void:
    camera.global_position = actors[asset].to_global(loc)
    camera.look_at(actors[asset].to_global(focus))
    camera.fov = fov
    for i in range(12):
        await RenderingServer.frame_post_draw
    var img := root.get_texture().get_image()
    if img.get_width()>1480:
        img.resize(1480,roundi(img.get_height()*1480./img.get_width()),Image.INTERPOLATE_LANCZOS)
    expect(img.save_jpg(dest+"/"+name+".jpg",.915)==OK,"Запись кадра "+name)
    screens += 1


func reference(asset: String, street: bool) -> void:
    # Эталон Ochsengasse 13, build.py, камеры Street и Step с матрицей 36 мм.
    var lens := 32. if street else 26.
    var shift := .207 if street else .04
    var eye := Vector3(2.16,1.65,12.92) if street else Vector3(3.21,1.65,5.36)
    var aim := Vector3(0.,3.13,0.) if street else Vector3(.3,1.626,.08)
    var size := Vector2i(816,1076) if street else Vector2i(1296,864)
    var label := "Street" if street else "Step"
    var viewport := SubViewport.new()
    viewport.size=size
    viewport.own_world_3d=false
    viewport.msaa_3d=Viewport.MSAA_2X
    viewport.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    root.add_child(viewport)
    var lens_camera := Camera3D.new()
    viewport.add_child(lens_camera)
    lens_camera.keep_aspect=Camera3D.KEEP_HEIGHT if street else Camera3D.KEEP_WIDTH
    var span := .1*36./lens
    lens_camera.set_frustum(span,Vector2(0.,span*shift),.1,2400.)
    lens_camera.global_position=actors[asset].to_global(eye)
    lens_camera.look_at(actors[asset].to_global(aim))
    lens_camera.make_current()
    for i in range(5):
        await RenderingServer.frame_post_draw
    var img := viewport.get_texture().get_image()
    expect(img.get_size()==size,"Эталонная камера")
    expect(img.save_jpg(dest+"/"+asset+label+".jpg",.915)==OK,"Эталонный вид")
    screens+=1
    viewport.queue_free()


func views() -> void:
    camera.make_current()
    camera.far=2400.
    # Движение вдоль проёмов и переходы всех трёх уровней.
    for i in range(130):
        var t := i/129.
        var range_m := lerpf(32.,2.,t)
        levels(2 if i<9 else 1 if i<43 else 0)
        camera.global_position = at(12.-16.*t,-range_m,1.65)
        camera.look_at(at(-2.,3.,5.2-2.8*t))
        await RenderingServer.frame_post_draw
    await shot("unlit-market","Rathaus",Vector3(14.25,1.65,15.8),Vector3(-.2,6.94,-4.75),58.)
    await shot("front","Rathaus",Vector3(1.,1.65,20.0),Vector3(0.,6.30,-1.7),57.)
    await shot("without","Rathaus",Vector3(-.58,1.65,3.8),Vector3(2.35,1.64,-5.75),76.)
    await shot("market","Rathaus",Vector3(14.25,1.65,15.8),Vector3(-.2,6.94,-4.75),58.)
    await shot("gallery","Rathaus",Vector3(-.58,1.65,3.8),Vector3(2.35,1.64,-5.75),76.)
    await shot("stairs","Rathaus",Vector3(-4.1,1.65,1.84),Vector3(-4.81,2.88,-4.3),67.)
    await shot("council","Rathaus",Vector3(-4.74,4.27,-5.31),Vector3(-4.78,5.08,-8.99),73.)
    await shot("inside","Rathaus",Vector3(.32,1.65,-13.1),Vector3(1.48,1.75,-1.12),72.)
    await shot("corner","Rathaus",Vector3(10.,1.65,3.3),Vector3(.5,2.83,-5.33),70.)
    await shot("board","Rathaus",Vector3(-2.01,1.65,1.44),Vector3(-2.52,1.5,-.05),56.)
    for house in ["Tuchhaus","Gewuerz"]:
        if actors.has(house):
            for i in range(60):
                levels(2 if i<5 else 1 if i<16 else 0)
                var t := i/59.
                camera.global_position = actors[house].to_global(Vector3(4.-8.*t,1.65,22.-20.*t))
                camera.look_at(actors[house].to_global(Vector3(.5,6.1-4.2*t,0.)))
                await RenderingServer.frame_post_draw
            await shot(house,""+house,Vector3(-5.,1.65,17.5),Vector3(0.,8.15,-1.),58.)
            await shot(house+"Shop",house,Vector3(2.,1.65,5.),Vector3(.2,1.89,0.),63.)
            await shot(house+"Roof",house,Vector3(4.,1.65,10.8),Vector3(.2,10.,0.),48.)

            var d := 16.56 if house=="Tuchhaus" else 18.64
            await shot(house+"Yard",house,Vector3(.32,1.65,-d-2.21),Vector3(1.42,1.46,-d),76.)
            await shot(house+"Inner",house,Vector3(.1,4.76,-4.3),Vector3(.6,4.82,0.),78.)
            await shot(house+"Attic",house,Vector3(.1,9.5,-4.3),Vector3(.1,11.5,0.),78.)
    # Снимаем с ближней стороны серого дерева в макете.
    await shot("nearTree","Tuchhaus",Vector3(-11.6,1.65,14.),Vector3(-11.6,7.6,0.),81.)
    await shot("ages","Tuchhaus",Vector3(-11.5,1.65,12.),Vector3(-11.5,7.,0.),90.)
    await shot("traders","Tuchhaus",Vector3(-1.,1.65,16.),Vector3(-9.,6.5,0.),68.)
    await shot("hallInner","Rathaus",Vector3(.2,5.63,-6.),Vector3(2.,6.,0.),73.)
    await shot("rake","Rathaus",Vector3(9.2,4.8,2.),Vector3(7.25,5.6,-5.7),54.)
    await shot("joint","Rathaus",Vector3(3.2,5.9,2.85),Vector3(2.56,6.35,-.18),48.)
    await shot("cornerSign","Rathaus",Vector3(-6.40,1.65,2.1),Vector3(-7.,1.4,0.),73.)
    await shot("arched","Gewuerz",Vector3(.4,11.67,6.),Vector3(0.,12.32,0.),54.)
    await shot("newEntry","Gewuerz",Vector3(-1.6,1.65,2.2),Vector3(-2.9,1.1,0.),62.)
    for house in ["Tuchhaus","Gewuerz"]:
        for distance in [8,15]:
            var tilt := .41 if distance==8 else .29
            var target: float = 1.65+distance*tan(tilt)
            await shot(house+str(distance),house,Vector3(0.,1.65,distance),Vector3(0.,target,0.),84. if distance==8 else 67.)
    await shot("stube","Tuchhaus",Vector3(-2.2,5.05,4.1),Vector3(-3.1,5.40,0.),46.)
    for name in ["Tuchhaus","Gewuerz"]:
        var width := 5.107 if name=="Tuchhaus" else 4.17
        await shot(name+"Side",name,Vector3(0.,5.8,-3.6),Vector3(width,5.8,-3.6),78.)
    for index in 3:
        levels(index)
        for name in actors:
            await shot(name+"L"+str(index),name,Vector3(0.,7.5,24.),Vector3(0.,9.,0.),48.)
    levels(0)
    # Убираем соседей на время осмотра межевых стен снаружи.
    city.hide()
    # Обход обоих боковых поясов у сквозного подкоса первой ячейки.
    for side in [-1,1]:
        for step in 41:
            var eye := Vector3(side*7.30,7.44,-1.2-.04*step)
            camera.global_position=actors.Tuchhaus.to_global(eye)
            camera.look_at(actors.Tuchhaus.to_global(Vector3(side*5.107,7.44,eye.z)))
            await RenderingServer.frame_post_draw
            if step in [10,20,30]:
                await shot("belt_%d_%d" % [side,step],"Tuchhaus",eye,Vector3(side*5.107,7.44,eye.z),65.)
    for house: String in actors:
        var w := 7.5 if house=="Rathaus" else (5.107 if house=="Tuchhaus" else 4.17)
        var depth := 18.75 if house=="Rathaus" else (16.56 if house=="Tuchhaus" else 18.64)
        for side in [-1,1]:
            for end in [-1,1]:
                var corner := Vector3(w*side,1.65,0. if end==1 else -depth)
                var label := "edge_%s_%d_%d" % [house,side,end]
                await shot(label+"_a",house,corner+Vector3(-1.45*side,0.,3.55*end),corner,68.)
                await shot(label+"_b",house,corner+Vector3(3.55*side,0.,-1.45*end),corner,68.)
    city.show()
    for street in [true,false]:
        for building: String in actors:
            await reference(building,street)


func strip(a: Vector3,b: Vector3,c: Vector3,d: Vector3) -> void:
    # Только в пробе. До общего благоустройства нужны два сопряжения для физики.
    var surface := SurfaceTool.new()
    surface.begin(Mesh.PRIMITIVE_TRIANGLES)
    for pt in [a,b,c,a,c,d]:
        surface.set_color(Color(0.44,0,0.12,0.58))
        surface.set_uv(Vector2(pt.x,pt.z))
        surface.add_vertex(pt)
    surface.generate_normals()
    surface.generate_tangents()
    var paving := MeshInstance3D.new()
    actors.Rathaus.add_child(paving)
    approaches.append(paving)
    paving.mesh = surface.commit()
    paving.material_override = lib.materials["MAT_Cobble"]
    paving.set_instance_shader_parameter("floor_y",actors.Rathaus.position.y)
    var body := StaticBody3D.new()
    paving.add_child(body)
    var shape := CollisionShape3D.new()
    body.add_child(shape)
    shape.shape=paving.mesh.create_trimesh_shape()


func approach() -> void:
    for marker in ["SM_Kubus_1m","SM_Figur_175cm","SM_marktkreuz_1","SM_marktkreuz_2"]:
        var node := city.find_child(marker,true,false) as Node3D
        if node:
            node.hide()
    # Серый рельеф макета возвышается над полом. Маска находится только в просмотрщике.
    var ground := city.find_child("SM_Boden_Stadt",true,false) as MeshInstance3D
    # Слой грунта берётся из установленной библиотеки. Вырез ограничен интерьером прохода.
    var earth := lib.materials["MAT_Earth"] as ShaderMaterial
    var mask := earth.duplicate() as ShaderMaterial
    var shader := Shader.new()
    var code := earth.shader.code
    code=code.replace("void vertex() {","""varying vec3 local;
        uniform mat4 hall_inverse;
        void vertex() {
            vec4 source=(MODEL_MATRIX*vec4(VERTEX,1.));
            UV=source.xz;
            local=(hall_inverse*source).xyz;
            TANGENT=vec3(1.,0.,0.);
            BINORMAL=vec3(0.,0.,1.);
            COLOR=vec4(.18,0.,.10,.44);""")
    code=code.replace("void fragment() {","""void fragment() {
            if((abs(local.x)<7.4999 && local.z<2.9999 && local.z> -18.7499)
               ||(local.x>7.49 && local.x<9.4999 && local.z<0. && local.z> -18.7499)) discard;""")
    shader.code=code
    mask.shader=shader
    for option in ["period","pigment","weather","tint","relief"]:
        mask.set_shader_parameter(option,earth.get_shader_parameter(option))
    mask.set_shader_parameter("patches",1)
    mask.set_shader_parameter("hall_inverse",actors.Rathaus.global_transform.affine_inverse())
    ground.material_override = mask
    strip(Vector3(-7.5,0,0),Vector3(7.5,0,0),Vector3(7.5,-.052,3.),Vector3(-7.5,-.098,3.))
    strip(Vector3(7.5,0,-18.75),Vector3(9.5,-.02,-18.75),Vector3(9.5,-.02,0),Vector3(7.5,0,0))


func run() -> void:
    var args := OS.get_cmdline_user_args()
    var data := GLTFDocument.new()
    var state := GLTFState.new()
    if data.append_from_file(args[0],state)!=OK:
        push_error("Нужен макет города")
        quit(1)
        return
    city = data.generate_scene(state) as Node3D
    root.add_child(city)
    var day := load("res://day.tscn").instantiate() as WorldEnvironment
    root.add_child(day)
    # Проба заполнения, лист 15. Солнце июля в 11 часов.
    day.environment.sky=(load("res://cloudy.tres") as Environment).sky
    day.environment.background_energy_multiplier=1.24
    day.environment.ambient_light_color=Color(.921,.953,1.)
    day.environment.ambient_light_energy=.62
    day.environment.ssao_power=1.31
    day.environment.ssao_intensity=1.94
    day.get_node("Sun").light_energy=1.23
    root.add_child(camera)
    lib=Library.new()
    var ages: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://age.json"))
    install("Rathaus","altes-rathaus",Vector3(21.638716,.079368,-19.762679),-PI/2-.015956,ages.Rathaus.tone)
    for row in JSON.parse_string(FileAccess.get_file_as_string("res://haeuser.json")):
        install(row.asset,row.id,Vector3(row.x,row.h,row.z),row.angle,ages[row.asset].tone)
    expect(preload("res://notice.gd").apply(actors.Rathaus,preload("res://bread.png"))==1,"Лист на доске")
    for name in actors:
        lib.house_age(actors[name],ages[name],1.)
        print("AGE ", name, " ", ages[name].years)
    approach()
    lib.break_repeats()
    levels(0)
    walker = load("res://player/walker.tscn").instantiate()
    walker.automated = true
    root.add_child(walker)
    await physics_frame
    await physics_frame
    test_move()
    if args.size()>1:
        dest = args[1]
        await views()
    print("PASS market" if failures==0 else "FAIL market"," errors ",failures," screens ",screens)
    quit(1 if failures else 0)
