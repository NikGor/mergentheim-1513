extends Node3D

## All edits are on preview instances. The placeholders and collision in game stay intact.
const Library := preload("library.gd")
const Forest := preload("forest.gd")
const GROUND := {"M_Boden": "Grass", "M_Weg": "Earth", "M_Hof": "Earth",
    "M_Mauer": "Rubble", "M_Wege0": "Earth", "M_Wiesen0": "Grass"}
const OVERLAYS := ["SM_Aecker", "SM_Wege", "SM_Wiesen", "SM_Wald", "SM_Weinberge",
    "SM_Friedgraben", "SM_Tauber_1", "SM_Tauber_2"]
var lib: Library
var city := Node3D.new()
var yard := Node3D.new()
var samples := Node3D.new()
var terrain: TriangleMesh
var stand: Node3D
var gate: Node3D
var paving: TriangleMesh


func build(include_outdoors := false) -> void:
    lib = Library.new(include_outdoors)
    lib.break_repeats()
    add_child(city)
    var town := (load("res://assets/stadt.glb") as PackedScene).instantiate() as Node3D
    city.add_child(town)
    for piece in town.get_children():
        if piece.name in ["SM_Kubus_1m", "SM_Figur_175cm", "TreeNear", "TreeFar"]:
            piece.hide()
        if piece.name in OVERLAYS:
            piece.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    var forest := Forest.new()
    city.add_child(forest)
    forest.populate(town.get_node("TreeNear").mesh, town.get_node("TreeFar").mesh)
    terrain = town.get_node("SM_Boden_Stadt").mesh.generate_triangle_mesh()
    for key in ["SM_Boden_Stadt", "SM_Wege", "SM_Stadtmauer", "SM_Wiesen"]:
        map_surface(town.get_node(key))

    var choices: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://houses.json"))
    var street := instance("street", city)
    var count := 0
    for house: Node3D in street.get_children():
        var info: Array = choices[house.name]
        town.get_node(info[0]).hide()
        count += lib.dress(house, info[1], house.position.y)
    assert(street.get_child_count() == choices.size() and count > 0)

    var box := town.get_node("SM_hadertor") as MeshInstance3D
    box.hide()
    gate = instance("gate", city)
    gate.transform = box.transform.translated_local(Vector3.BACK * box.get_aabb().end.z)
    paving = gate.get_node("SM_Hadertor_Body_LOD0").mesh.generate_triangle_mesh()
    var slots := lib.dress(gate, 0.0, gate.position.y)
    print("Street ", count, ", gate ", slots, ", trees ", forest.tree_count)
    assert(slots > 0)
    # A portable sample wall on the edge of the square. No second ground over the town.
    var display := instance("wall", city)
    display.get_node("SM_Wall_Used_Street_LOD0").hide()
    display.position = ground(-12.0, 8.0) + Vector3.UP * .126
    display.rotation.y = 1.34
    slots = lib.dress(display, 0.0, display.position.y)
    assert(slots > 0)

    add_child(yard)
    stand = instance("wall", yard)
    slots = lib.dress(stand, 0.0, 0.0)
    assert(slots > 0)
    add_child(samples)
    # Vertical sample boards; the joint lines are parallel to the ground.
    board("Clay", Vector3(-2,1.3,0), Vector2(2,2.6))
    board("Glass", Vector3(0,1.3,0), Vector2(1.96,2.6))
    board("Straw", Vector3(2,1.3,0), Vector2(2,2.6))
    board("Grass", Vector3(5,0,4), Vector2(10,9), true)
    board("Cobble", Vector3(-5,0,4), Vector2(10,9), true)
    # A second, long test strip. Ground and masonry use their real metre scales.
    board("Earth", Vector3(0,0,-169), Vector2(130,98), true)
    board("Rubble", Vector3(0,3,-216), Vector2(130,6))
    show_only(city)


func show_only(section: Node3D) -> void:
    for child: Node3D in get_children():
        child.visible = child == section


func ground(x: float, z: float) -> Vector3:
    var hit := terrain.intersect_segment(Vector3(x, 100, z), Vector3(x, -50, z))
    assert(not hit.is_empty(), "Outside the town terrain")
    var at: Vector3 = hit.position
    # The crown of the stone pavement may be a few cm above the terrain.
    var p := gate.to_local(at)
    if absf(p.x) < 1.25 and p.z > -11 and p.z < 2:
        var stone := paving.intersect_segment(p + Vector3.UP, p + Vector3.DOWN)
        if not stone.is_empty():
            at.y = maxf(at.y, gate.to_global(stone.position).y)
    return at


func instance(key: String, container: Node3D) -> Node3D:
    var model := (load("res://%s.glb" % key) as PackedScene).instantiate() as Node3D
    container.add_child(model)
    return model


func board(key: String, pos: Vector3, size: Vector2, floor_panel := false) -> void:
    var model := MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size = size
    plane.orientation = PlaneMesh.FACE_Y if floor_panel else PlaneMesh.FACE_Z
    var mat := StandardMaterial3D.new()
    mat.resource_name = "MAT_" + key
    plane.material = mat
    model.mesh = plane
    model.position = pos
    samples.add_child(model)
    map_surface(model)


func map_surface(model: MeshInstance3D) -> void:
    # Planar mapping on the temporary grey surfaces only. Never touch exported Wear.
    var original := model.mesh
    var mesh := ArrayMesh.new()
    for i in original.get_surface_count():
        var a := original.surface_get_arrays(i)
        var mat := original.surface_get_material(i)
        var name_in: String = mat.resource_name
        if GROUND.has(name_in) or name_in.begins_with("MAT_"):
            var key: String = "MAT_" + GROUND[name_in] if GROUND.has(name_in) else name_in
            mat = lib.materials[key]
            var normals: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
            var xyz: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
            var uv := PackedVector2Array()
            var tangent := PackedFloat32Array()
            var wear := PackedColorArray()
            for j in xyz.size():
                var n := normals[j]
                var flat := absf(n.y) > 0.7
                var u := Vector3.RIGHT if flat else Vector3.UP.cross(n).normalized()
                uv.append(Vector2(u.dot(xyz[j]), 1.0 + (xyz[j].z if flat else -xyz[j].y)))
                tangent.append_array([u.x,u.y,u.z,-1.0])
                wear.append(Color(0,0,0,0))
            a[Mesh.ARRAY_TEX_UV] = uv
            a[Mesh.ARRAY_TANGENT] = tangent
            a[Mesh.ARRAY_COLOR] = wear
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
        mesh.surface_set_material(i, mat)
    model.mesh = mesh
