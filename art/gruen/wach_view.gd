extends "res://vorschau/northwest_view.gd"

# Оба мостка и мельница на обеих половинах сравнения. Временный
# Ziegelhof из той же ведомости остаётся в ведении мастера стены.
var swaps: Array
var original_forest: Array
var shared := Node3D.new()


func houses() -> void:
    super.houses()
    var book: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work+"/city/rows.json"))
    for row in book.items:
        for id in row.replaces:
            var old = scene.town.get_node(id)
            old.hide()
            old.get_node("Solid").collision_layer = 0
        var doc := GLTFDocument.new()
        var state := GLTFState.new()
        var result := doc.append_from_file(work+"/city/"+row.id+".glb",state)
        assert(result==OK)
        var model := doc.generate_scene(state) as Node3D
        scene.add_child(model)
        scene.city.roots[row.id] = model
        var pieces := model.find_children("SM_*","MeshInstance3D",true,false)
        scene.city.install(model,row,pieces,model.find_child("COL_"+row.asset,true,false))


func prepare() -> void:
    super.prepare()
    scene.add_child(shared)
    for group in extra.get_children():
        if group.name.begins_with("northwest_") or group.name in ["wach_bed","wach_trough","wach_straw","wach_verge","wach_sedge"]:
            group.reparent(shared)
    var rows: Array = JSON.parse_string(FileAccess.get_file_as_string(work+"/prior.json"))
    for row in rows:
        if not extra.has_node(row.id): continue
        var model: Node = load("res://assets/city/"+row.reuse+".glb").instantiate()
        var pieces := model.find_children("SM_*","MeshInstance3D",true,false)
        row.near = 0.
        row.levels = range(pieces.size())
        row.collision = false
        var group := Node3D.new()
        group.name = row.id
        prior.add_child(group)
        scene.city.scatter(group,row,pieces,null)
        preload("res://vorschau/prev.gd").finish(row.id,group)
        model.free()
    original_forest = Summer.valley(scene.forest,prior.get_node("wach_grove"))
    for swap in original_forest:
        swap[0].multimesh = swap[1]
        swap[3].hide()
    swaps = Summer.valley(scene.forest,extra.get_node("wach_grove"))


func select_variant(mode: int) -> void:
    super.select_variant(mode)
    shared.visible = mode!=2
    for swap in original_forest: swap[3].visible = mode==0
    for swap in swaps:
        swap[0].multimesh = swap[1] if mode==2 else swap[2]
        swap[3].visible = mode==1


func check() -> void:
    var routes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work+"/routes.json"))
    for label in routes:
        var spec = routes[label]
        var points: Array[Vector2] = []
        for p in spec[1]: points.append(Vector2(p[0],p[1]))
        if label not in ["Gate","Reed","Mill"]:
            points[0] = points[0].move_toward(points[1],.65)
        check_route(label,points,1.2,spec[0])
    check_route("Bridge1",[Vector2(-253,16),Vector2(-257.49,18.575),Vector2(-264.29,23.875),
        Vector2(-277.25,33.975),Vector2(-280.3,36.07),Vector2(-289,42)],2.8,2.1)
    check_route("Bridge2",[Vector2(-289,42),Vector2(-303,55),Vector2(-305.414,56.524),
        Vector2(-320.63,64.554),Vector2(-324,66.33),Vector2(-330,69.5)],2.8,3.38)
    check_route("Wheel",[Vector2(-297.3,48.2),Vector2(-297.5,41.6),Vector2(-298.1,36.9),
        Vector2(-299.05,33.2),Vector2(-300.4,30.9),Vector2(-302.3,29.3),Vector2(-304.4,28.8),
        Vector2(-307.4,28.8),Vector2(-315.34,28.8)],2.8,3.2)


func price_order() -> Array:
    return [2,0,1,1,2,0,0,1,2]


func price(j: int,v: Array) -> void:
    await super.price(j,v)
    var wall = views()[2]
    await super.price(2,wall)


func views() -> Array:
    return [
        [Vector3(-300.74,5.28,64.52),Vector3(-306.74,8.06,64.52),65.],
        [Vector3(-304.85,5.08,56.20),Vector3(-317.,4.,63.),55.],
        [Vector3(-234.04,7.44,18.55),Vector3(-317.,4.7,40.5),39.],
        [Vector3(-284.7,5.9,37.6),Vector3(-315,4.,28.8),52.],
        [Vector3(-301.19,4.96,43.52),Vector3(-307.19,8.65,43.52),71.],
        [Vector3(-289,8.35,40),Vector3(-282,1.,28),51.],
        [Vector3(-337.2,5.6,159),Vector3(-343.2,8.,159),66.],
        [Vector3(-246.46,3.01,12.30),Vector3(-316.,5.2,45.6),39.],
        [Vector3(-296.55,4.52,49.12),Vector3(-318.,6.1,25.),46.]]
