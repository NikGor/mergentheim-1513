extends "res://vorschau/east_view.gd"


func houses() -> void:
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


var swaps: Array


func prepare() -> void:
    houses()
    scene.add_child(extra)
    var rows: Array = JSON.parse_string(FileAccess.get_file_as_string(work+"/seated.json"))
    for row in rows:
        var model: Node = load("res://assets/city/"+row.reuse+".glb").instantiate()
        var pieces := model.find_children("SM_*","MeshInstance3D",true,false)
        row.near = 0.
        row.levels = range(pieces.size())
        var group := Node3D.new()
        group.name = row.id
        extra.add_child(group)
        scene.city.roots[row.id] = group
        scene.city.scatter(group,row,pieces,model.find_child("COL_"+row.asset,true,false))
        model.free()
    var mask := CompressedTexture2D.new()
    var error := mask.load(work+"/gardens.ctex")
    assert(error==OK)
    var trial := Summer.north(scene.get_node("Town/SM_Boden_Stadt"),mask,scene.city.roots)
    changes=trial[0]
    swaps=trial[1]
    print("CITY ",scene.city.errors)


func select_variant(mode: int) -> void:
    super.select_variant(mode)
    for swap in swaps:
        swap[0].multimesh = swap[1+mode]
        swap[3].visible = mode==1


func price_order() -> Array:
    return [0,1,1,0,0,1]


func price(j: int,v: Array) -> void:
    await super.price(j,v)
    await super.price(2,views()[2])


func check() -> void:
    check_route("Canal",[Vector2(112.6,-538.75),Vector2(114.781,-543.251),
        Vector2(122.919,-559.949),Vector2(125.1,-564.44)],2.8,-3.35)
    check_route("Bridge",[Vector2(151.615,-608.866),Vector2(174.235,-665.717)],2.8,-1.5)
    check_route("Door",[Vector2(175.25,-666.8),Vector2(176.65,-666.37),
        Vector2(177.91,-666.02),Vector2(178.46,-667.98)],.62,-1.7)


func views() -> Array:
    return [
        [Vector3(112,-1.7,-540),Vector3(122,-2.14,-559),57.],
        [Vector3(166.85,.126,-647.16),Vector3(182.,3.92,-667.),39.],
        [Vector3(103,-1.51,-520),Vector3(137,-1.25,-582),43.],
        [Vector3(158.,.15,-625),Vector3(170.,4.,-684),53.],
        [Vector3(175.2,.09,-666),Vector3(179.,.07,-667.8),62.],
        [Vector3(160,1.,-676),Vector3(198,4.,-685),53.],
        [Vector3(195,2.38,-685),Vector3(213,9.,-711),58.],
        [Vector3(165,2.,-695),Vector3(174,6.,-721),58.],
        [Vector3(53,.33,-251),Vector3(91.,.05,-321),50.],
        [Vector3(92,-1.95,-402),Vector3(77,-1.25,-468),53.],
        [Vector3(148.8,.72,-599),Vector3(162,2.,-645),58.],
        [Vector3(135.,33.,-550.),Vector3(150.,-2.,-609),71.],
        [Vector3(178,55.,-615),Vector3(182.,1.,-673.),68.],
        [Vector3(172.,.22,-679),Vector3(185.,.96,-668),52.],
        [Vector3(182.,.08,-677),Vector3(180.,.32,-667.),62.],
        [Vector3(194.,1.24,-681),Vector3(182.4,.34,-670.),56.],
        [Vector3(136.4,-1.7,-579),Vector3(127.,-4.1,-553.),58.],
        [Vector3(142.,-.85,-609),Vector3(138.,-4.,-629.),54.],
        [Vector3(174.,2.65,-695.),Vector3(189.,5.3,-703.),62.],
        [Vector3(185.,4.46,-698.),Vector3(198.,6.,-708.),59.],
        [Vector3(128.,-1.11,-565.),Vector3(115.,-3.1,-544.),57.],
        [Vector3(119.,4.75,-534.),Vector3(123.,-4.1,-553.),58.],
        [Vector3(137.,4.,-583.),Vector3(153.,-4.1,-616.),54.]]
