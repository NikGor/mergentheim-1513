extends "res://probe.gd"
## Те же Walker, скорость и габарит воза, что у Ochsengasse.
func model(path: String) -> Node3D:
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    assert(doc.append_from_file(ProjectSettings.globalize_path(path),state)==OK)
    var obj := doc.generate_scene(state) as Node3D
    world.add_child(obj)
    return obj


func start() -> void:
    root.add_child(world)
    spec = JSON.parse_string(FileAccess.get_file_as_string("res://travel.json"))
    var town := model("res://assets/stadt.glb")
    city.prepare(town)
    expect(city.errors.is_empty(),"Ошибка списка города")
    for piece: MeshInstance3D in town.find_children("*","MeshInstance3D",true,false):
        var label := String(piece.name)
        if label in ["SM_Kubus_1m","SM_Figur_175cm","TreeNear","TreeFar","SM_markt-4","SM_markt-8","SM_altes-rathaus"]:
            continue
        if label.begins_with("SM_stadtbach-") or label in ["SM_Wege","SM_Wiesen","SM_Wald","SM_Weinberge","SM_Aecker"]:
            continue
        var rect := piece.global_transform * piece.get_aabb()
        if rect.intersects(AABB(Vector3(-25,-3,-35),Vector3(54,10,112))):
            solid(piece)
    for row: Dictionary in city.rows:
        var scene := model("res://assets/city/"+row.id+".glb")
        if row.kind != "terrain":
            scene.position = City.point(row.origin)
            scene.rotation.y = atan2(row.front[0],row.front[1])
        solid(scene.get_node("COL_"+row.asset))
    walker = (load("res://player/walker.tscn") as PackedScene).instantiate()
    walker.automated = true
    walker.collision_layer = 0
    world.add_child(walker)
    space = world.get_world_3d().direct_space_state
    await physics_frame
    await physics_frame
    for path: Array in spec.paths:
        for run in [false,true]:
            for backwards in [false,true]:
                await walk(path,run,backwards)
    print("WALK legs=",spec.paths.size()*4," distance=",walked," max_rise_walk=",step_max,
          " max_rise_run=",road_max," lost_floor=",flight)
    expect(flight==0,"Капсула покинула пол")
    for i in spec.wagon.size():
        wagon(spec.wagon[i],i)
    print("END probes=",probes," errors=",issues.size())
    quit(0 if issues.is_empty() else 1)

func wagon(poses: Array,k: int) -> void:
    var previous := PackedFloat32Array()
    var high := 0.0
    var cant := 0.0
    var contacts := 0
    var query := PhysicsShapeQueryParameters3D.new()
    var envelope := BoxShape3D.new()
    query.shape = envelope
    for pose: Array in poses:
        var heights := PackedFloat32Array()
        for wheel: Array in pose[0]:
            var g := footing(horizontal(wheel))
            heights.append(g)
            if not previous.is_empty():
                high=maxf(high,absf(g-previous[heights.size()-1]))
        previous=heights
        cant=maxf(cant,maxf(absf(heights[0]-heights[1]),absf(heights[2]-heights[3])))
        for rect: Array in pose[1]:
            var p := horizontal(rect[0])
            var a := horizontal(rect[1])-p
            var b := horizontal(rect[3])-p
            var center := p+(a+b)*.5
            # Полотно проверено четырьмя колёсами. Низ габарита поднят на 0,14 м.
            center.y=Array(heights).min()+1.405
            envelope.size=Vector3(a.length(),2.53,b.length())
            query.transform=Transform3D(Basis(Vector3.UP,-atan2(a.z,a.x)),center)
            var collisions := space.intersect_shape(query,1)
            if not collisions.is_empty():
                if contacts in [0,5,12]: print("Intersection ", center, " ",collisions[0].collider.get_path()," ",heights)
                contacts+=1
    print("WAGON ",k," poses=",poses.size()," hits=",contacts,
          " high=",high," transverse=",cant)
    expect(contacts==0 and high<.09,"Воз вышел за габарит")


