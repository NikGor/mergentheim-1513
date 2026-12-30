extends Node3D
## Испытание экспортированных GLB в отдельном проекте. Оси в задании X, Y, высота.
var library := preload("res://materials/library.gd").new()
@onready var eye: Camera3D = $Eyes
var assets: Array[Node3D] = []
var data: Dictionary
var dest: String
var failed := 0
var count := 0
var stand := CapsuleShape3D.new()

func at(a: Array) -> Vector3:
    return Vector3(a[0], a[2], -a[1])

func fail(what: String) -> void:
    failed += 1
    if failed < 12:
        push_error(what)

func put(row: Dictionary, directory: String) -> void:
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    var path: String = directory.path_join(row.asset + ".glb")
    if doc.append_from_file(path, state) != OK:
        fail(path)
        return
    var root := doc.generate_scene(state) as Node3D
    add_child(root)
    var a: Array = row.axes[0]
    var b: Array = row.axes[1]
    root.transform = Transform3D(Basis(Vector3(a[0], 0, -a[1]), Vector3.UP, Vector3(-b[0], 0, b[1])), at(row.origin))
    assets.append(root)
    for obj: MeshInstance3D in root.find_children("*", "MeshInstance3D", true, false):
        var key := str(obj.name)
        if key.begins_with("COL_"):
            var fixed := StaticBody3D.new()
            fixed.collision_layer = 1 if row.kind in ["terrain","bridge"] else 2
            var shape := CollisionShape3D.new()
            var triangles := obj.mesh.create_trimesh_shape()
            triangles.backface_collision = true
            shape.shape = triangles
            obj.add_child(fixed)
            fixed.add_child(shape)
            obj.visible = false
        else:
            obj.visible = key.ends_with("LOD0")
            var n: int = library.dress(obj, 0.06, 0.0 if row.kind == "terrain" else float(row.floor), 0.0)
            if n < 1:
                fail("Материалы " + key)
            if row.asset == "SchlossCourt":
                obj.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

func land(p: Vector3) -> float:
    var q := PhysicsRayQueryParameters3D.create(Vector3(p.x, 1.53, p.z), Vector3(p.x, -10.0, p.z))
    q.collision_mask = 1
    var hit := get_world_3d().direct_space_state.intersect_ray(q)
    if hit.is_empty():
        fail("Разрыв поверхности " + str(p))
        return 0
    return hit.position.y

func passage(points: Array, moving: bool, side: float = 0.0) -> void:
    var space := get_world_3d().direct_space_state
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape = stand
    var worst := 0.0
    var peak := Vector3.ZERO
    var previous := Vector3.ZERO
    var steps := 0
    for i in range(points.size()-1):
        var a := Vector3(points[i][0], 0, -points[i][1])
        var b := Vector3(points[i+1][0], 0, -points[i+1][1])
        var n := maxi(1, ceili(a.distance_to(b)/0.16))
        var d := a.direction_to(b)
        for j in n:
            var p := a.lerp(b, float(j)/n)+d.cross(Vector3.UP)*side
            p.y = land(p)
            q.transform = Transform3D(Basis(), p+Vector3.UP*0.946)
            if not space.intersect_shape(q, 1).is_empty():
                fail("Непроходимо " + str(p))
            if steps and absf(previous.y-p.y)>worst:
                worst = absf(previous.y-p.y)
                peak = p
            if moving and steps%4 == 0:
                eye.position = p+Vector3.UP*1.65
                eye.look_at(eye.position+d+Vector3.UP*.097)
                await get_tree().process_frame
                count += 1
            previous = p
            steps += 1
    print("COURSE offset=",side, " n=",steps," max_delta=",worst," at=",peak)
    if worst > .075:
        fail("Порог на траектории " + str(worst))

func shot(key: String, p: Array, target: Array, fov: float, floor_height: bool=true) -> void:
    eye.position = at(p)
    if floor_height:
        eye.position.y = land(eye.position) + 1.65
    eye.look_at(at(target))
    eye.fov = fov
    for i in 4:
        await RenderingServer.frame_post_draw
    var frame := get_viewport().get_texture().get_image()
    var path := dest.path_join(key+".jpg")
    if frame.save_jpg(path, .93) != OK:
        fail(path)
    print(key," ",eye.position)

func repair() -> void:
    var mat := StandardMaterial3D.new()
    mat.albedo_texture = load("res://repair.png")
    mat.albedo_color = Color(.856,.887,.869)
    mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
    mat.alpha_scissor_threshold = .45
    mat.roughness = .96
    var patch := MeshInstance3D.new()
    var quad := QuadMesh.new()
    quad.size = Vector2(1.09,.436)
    patch.mesh = quad
    patch.material_override = mat
    patch.position = Vector3(-1.826,1.379,-42.9975)
    patch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    add_child(patch)

func _ready() -> void:
    var args := OS.get_cmdline_user_args()
    var base := args[0]
    dest = args[1]
    stand.radius = .34
    stand.height = 1.8
    data = JSON.parse_string(FileAccess.get_file_as_string(base.path_join("probe.json")))
    library.break_repeats()
    for row in data.parts:
        put(row, base.path_join("out"))
    repair()
    await get_tree().physics_frame
    await get_tree().physics_frame
    print("ASSETS ",assets.size(), " ", RenderingServer.get_video_adapter_name())
    var quiet := DisplayServer.get_name() == "headless"
    var course: Array = data.route.duplicate()
    course.append_array([[6,25],[8,37],[5,46],[4,53],[3,40],[1,27],[-3,20],[-11,16.9]])
    eye.fov = 64
    await passage(course, not quiet)
    course.reverse()
    await passage(course, false)
    await passage([[0,-32],[0,17]], false, -.85)
    await passage([[0,-32],[0,17]], false, .85)
    # Обе стороны башни, дверная площадка и рабочее место. У кузницы
    # можно обойти навес и попасть к восточному выходу со стороны амбара.
    var temple := [[0,16],[-13,15.2],[-16,22.7],[-16.4,29.3],[-13.6,35.9],[-10,40.5],
                   [-5.1,41.76],[-4.5,42.17],[-2.8,41.13],[.45,40.96],[2,35],[0,16]]
    var outer := [[-49.8,-11.2],[-54,1.1],[-64,25],[-84,42],[-97,53],[-100,73],
                  [-107,88],[-101,107],[-77.8,106],[-68,132],[-51,151],[-37,142],
                  [-12,144],data.east[0]]
    await passage(temple, not quiet)
    await passage(outer, not quiet)
    await passage(data.east, not quiet)
    if not quiet:
        await shot("approach",[-49.7,-30,0],[-49.8,-12,4.2],58)
        await shot("west",[.54,-14.5,0],[1,.2,6.14],61)
        await shot("hinge",[.2,-4.4,0],[1.10,-.3,1.14],60)
        await shot("entry",[1.08,-7.2,0],[.65,5,3.8],55)
        await shot("bank",[10.4,-20.3,0],[7,2,6.69],54)
        await shot("yard",[.14,13.3,0],[-5,36,6.6],57)
        await shot("porch",[-1.29,37.64,0],[-4.20,42.92,1.415],49.55)
        await shot("stone",[-3.13,39.46,0],[-1.81,42.24,.74],47)
        await shot("court",[12.4,27.3,0],[.1,52,5.75],54)
        await shot("palas",[4.65,22.72,0],[18,10,5.35],58)
        await shot("work",[-91,92,0],[-115,71,.5],56)
        await shot("apel",[-12.56,36.3,0],[-8.23,47.0,3.54],55)
        await shot("service",[-87,110,0],[-70,128,.5],57)
        await shot("east",data.east[0]+[0],data.east[1]+[.20],57)
        await shot("isle",[55,-81,48],[0,18,3],48,false)
        await shot("all",[133,-155,180],[-25,56,1],57,false)
    print("CASTLE finished failures=", failed," frames=",count)
    get_tree().quit(1 if failed else 0)
