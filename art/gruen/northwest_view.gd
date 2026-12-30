extends "res://vorschau/east_view.gd"

# Тот же девятый выпуск с принятыми домами на обеих сторонах листа.
var prior := Node3D.new()


func houses() -> void:
    var town = scene.get_node("Town")
    var rows: Array = JSON.parse_string(FileAccess.get_file_as_string(work+"/houses.json"))
    for row in rows:
        var doc := GLTFDocument.new()
        var state := GLTFState.new()
        var result := doc.append_from_file(row.file,state)
        assert(result==OK)
        var model := doc.generate_scene(state) as Node3D
        var old = town.get_node(row.old)
        assert(old.visible)
        old.hide()
        old.get_node("Solid").collision_layer = 0
        scene.add_child(model)
        var pieces := model.find_children("SM_*","MeshInstance3D",true,false)
        scene.city.install(model,row,pieces,model.find_child("COL_"+row.asset,true,false))
        scene.city.palette.library.house_age(model,row.house_age,1.)


func prepare() -> void:
    houses()
    var floor_node = scene.get_node("Town/SM_Boden_Stadt")
    var base = preload("res://vorschau/ninth.gd").apply(floor_node,load("res://vorschau/gardens.png"))
    for item in base:
        Summer.set_surface(item,2)
    var mask := CompressedTexture2D.new()
    var error := mask.load(work+"/previous.ctex")
    assert(error==OK)
    var old = preload("res://vorschau/prev.gd").apply(floor_node,mask)
    for item in old:
        Summer.set_surface(item,2)
    var updated := CompressedTexture2D.new()
    error = updated.load(work+"/gardens.ctex")
    assert(error==OK)
    changes = Summer.apply(floor_node,updated)
    for a in changes:
        a.append(a[2])
        for b in base:
            if a[0]==b[0] and a[1]==b[1]:
                a[4]=b[3]
        for b in old:
            if a[0]==b[0] and a[1]==b[1]:
                a[2]=b[3]
    scene.add_child(extra)
    scene.add_child(prior)
    var data: Array = JSON.parse_string(FileAccess.get_file_as_string(work+"/seated.json"))
    for row in data:
        var model: Node = load("res://assets/city/"+row.reuse+".glb").instantiate()
        var pieces := model.find_children("SM_*","MeshInstance3D",true,false)
        row.near = 0.
        row.levels = range(pieces.size())
        var parent := Node3D.new()
        parent.name = row.id
        var before: bool = row.id=="prev_plantain"
        (prior if before else extra).add_child(parent)
        scene.city.scatter(parent,row,pieces,model.find_child("COL_"+row.asset,true,false))
        if before:
            preload("res://vorschau/prev.gd").finish("east_plantain",parent)
        else:
            Summer.finish(row.id,parent)
        model.free()
    print("CITY ",scene.city.errors)


func select_variant(mode: int) -> void:
    prior.visible = mode==0
    super.select_variant(mode)


func price_order() -> Array:
    # 2 — исходный выпуск, 0 — лист 21, 1 — эта проба. Каждая версия
    # побывает на первом, втором и третьем месте в серии.
    return [2,0,1,1,2,0,0,1,2]


func views() -> Array:
    return [
        [Vector3(-111,.55,-205),Vector3(-106,-.55,-196),63],
        [Vector3(147.1,2.56,-53.3),Vector3(150.7,1.69,-65),60],
        [Vector3(-72,.3,-230),Vector3(-62,-.52,-232),60],
        [Vector3(-134,.51,-204),Vector3(-145,-.31,-197),62],
        [Vector3(-201,1.82,-108),Vector3(-206,1.,-95),62],
        [Vector3(-52,.44,-199),Vector3(-59,-.57,-210),62],
        [Vector3(-140,1.36,-129),Vector3(-138,.52,-140),62],
        [Vector3(-224,2.42,-36),Vector3(-227,1.41,-21),62],
        [Vector3(-71.6,.38,-221.4),Vector3(-66,-.81,-228.7),62],
        [Vector3(-63,.4,-207),Vector3(-60,-.81,-212),61],
        [Vector3(-113,.66,-199.7),Vector3(-106,-.49,-196.7),62],
        [Vector3(-111.4,.69,-191.4),Vector3(-107.6,-.46,-200.8),61]]


func check() -> void:
    var routes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(work+"/routes.json"))
    for label in routes:
        var spec = routes[label]
        var points: Array[Vector2] = []
        for p in spec[1]: points.append(Vector2(p[0],p[1]))
        var patrol: bool = label in ["Gate","Reed","Mill"]
        # Начинаем перед закрытыми створками. Радиус игрока 31 см.
        if not patrol: points[0] = points[0].move_toward(points[1],.35)
        check_route(label,points,1.2 if patrol else .62,spec[0])
