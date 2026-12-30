extends Node3D
## Временный проект. Копия макета даёт фасады, контрольная поверхность даёт отметки рынка.
const Library := preload("res://materials/library.gd")
const CROSSINGS := [[-16.0,52.3],[-16.0,70.25],[7.6,52.6],[7.6,62.3],[7.6,70.25]]
var lib := Library.new()
var camera := Camera3D.new()
var terrain: TriangleMesh
var town: Node3D
var models: Dictionary[String, Node3D] = {}
var samples: Array[Node3D] = []
var seen: Dictionary = {}
var dest: String
var taps := 0


func grade(x: float, z: float) -> Dictionary:
    var hit := terrain.intersect_segment(Vector3(x,3,z),Vector3(x,-2,z))
    assert(not hit.is_empty(), "Missing surface at %s" % Vector2(x,z))
    return hit


func make(key: String, x: float, z: float, yaw := 0.0, rise := 0.0, on_ground := true) -> Node3D:
    if not models.has(key):
        var scene := load("res://%s.glb" % key) as PackedScene
        models[key] = scene.instantiate() as Node3D
    var item := Node3D.new()
    var hit := grade(x,z)
    item.position = Vector3(x,hit.position.y+rise if on_ground else rise,z)
    var normal: Vector3 = hit.normal if on_ground else Vector3.UP
    item.basis = Basis(Quaternion(Vector3.UP,normal))*Basis(Vector3.UP,deg_to_rad(yaw))
    add_child(item)
    item.set_meta("part",key)
    for level in 3:
        var mesh := models[key].get_node("SM_%s_LOD%d" % [key,level]) as MeshInstance3D
        var piece := mesh.duplicate() as MeshInstance3D
        item.add_child(piece)
        var dressed := lib.dress(piece,0.12*sin(2.4*x),item.position.y,0.0)
        assert(dressed > 0)
    var body := StaticBody3D.new()
    body.set_meta("part",key)
    item.add_child(body)
    var collision := CollisionShape3D.new()
    var source := models[key].get_node("COL_"+key) as MeshInstance3D
    collision.shape = source.mesh.create_trimesh_shape()
    body.add_child(collision)
    samples.append(item)
    return item


func stage() -> void:
    lib.break_repeats()
    add_child((load("res://day.tscn") as PackedScene).instantiate())
    town = (load("res://stadt.glb") as PackedScene).instantiate() as Node3D
    for part in town.get_children():
        if part.name in ["SM_Boden_Stadt","SM_Wege","SM_Kubus_1m","SM_Figur_175cm","TreeNear","TreeFar"]:
            part.hide()
    add_child(town)
    var market := (load("res://market.glb") as PackedScene).instantiate() as Node3D
    add_child(market)
    var count := lib.dress(market,0.0,0.22,0.24)
    assert(count==4)
    terrain = market.get_node("SM_Market_LOD0").mesh.generate_triangle_mesh()
    for c in CROSSINGS:
        make("Cart" if c[1]==70.25 else "Walk",c[0],c[1],0,.247+.00575*(c[1]-70.25),false)
    make("Wagon",-10.3,68.65)
    make("Leiter",-7.35,64.9,16)
    make("Barrel",-12.95,68.95)
    make("FireBarrel",-13.58,68.29)
    make("Wood",-9.5,60.9,-4)
    make("Well",-6.6,61.35)
    make("Bench",-4.6,61.50,3)
    make("Trough",-4.5,62.49,2)
    make("SpareWheel",-11.2,61.27,5)
    make("Rim",-10.60,61.91)
    make("Stall",2.0,66.7)
    make("Ladder",11.22,69.0,-90)
    camera.fov = 52
    camera.near = .045
    add_child(camera)
    camera.current = true


func workshop() -> void:
    # Испытательный стенд за пределами рынка. К фасадам макета его не привязываем.
    town.hide()
    var wall := MeshInstance3D.new()
    var stone := BoxMesh.new()
    stone.size = Vector3(46,4.4,.3)
    var white := StandardMaterial3D.new()
    white.albedo_color = Color(.75,.68,.576)
    stone.material = white
    wall.mesh = stone
    wall.position = Vector3(77,2.2,60.85)
    add_child(wall)
    for i in 4:
        var x := 60.0+i*2.15
        make("Stall",x,61.01)
        make(["Bread","Ironwork","Pots","Spice"][i],x,61.76,0,.977)
    for i in 5:
        make(["Crown","Ox","Bough","Hoop","Basin"][i],69.0+i*2.22,61.09,0,2.08)
    for i in 9:
        make(["Staves","Table","Trestle","Spokes","Press","Manger","Hay","Rail","Chest"][i],
             79.0+i*1.72,62.12)
    var goods := ["Hook","Lamp","Cloth","Pulley","Herbs","Sack","Collar","Basket","Horn",
        "Notice","Keys","Shield","Spade","Lock","Blades","Bell","Blocks","SackLean"]
    for i in goods.size():
        var x := 79.0+1.147*i
        var item: String = goods[i]
        if item in ["Hook","Pulley","Herbs","Collar","Horn","Notice","Keys","Shield","Lock","Bell"]:
            make(item,x,61.09,0,2.526)
        else:
            make(item,x,63.85)
    make("Sherds",66.83,62.74)
    assert(models.size()==51)


func ray_hit(a: Vector3, b: Vector3, key: String) -> Vector3:
    var query := PhysicsRayQueryParameters3D.create(a,b)
    var hit := get_world_3d().direct_space_state.intersect_ray(query)
    assert(not hit.is_empty(), "Ray missed "+key)
    assert(hit.collider.get_meta("part")==key, "Wrong collision at "+str(a))
    taps+=1
    return hit.position


func measure() -> void:
    for c in CROSSINGS:
        var drive: bool = c[1]==70.25
        for i in 11:
            var x: float = c[0]-.475+i*.095
            for fraction in [-.49,0.0,.49]:
                var z: float = c[1]+fraction*(4.0 if drive else 1.2)
                var hit := ray_hit(Vector3(x,1,z),Vector3(x,-1,z),"Cart" if drive else "Walk")
                assert(absf(hit.y-(.347+.00575*(z-70.25))) < .001)
    measure_parts(0)


func measure_parts(first: int) -> void:
    for i in range(first,samples.size()):
        var sample := samples[i]
        var key: String = sample.get_meta("part")
        if key in ["Cart","Walk"]:
            continue
        var shape := sample.get_child(3).get_child(0) as CollisionShape3D
        # Луч по одной из настоящих граней, включая составные габариты.
        var f := (shape.shape as ConcavePolygonShape3D).get_faces()
        var center := (f[0]+f[1]+f[2])/3
        var n := (f[2]-f[0]).cross(f[1]-f[0]).normalized()
        ray_hit(sample.to_global(center+n*.025),sample.to_global(center-n*.025),key)


func walk(start: Vector2, end: Vector2, target: Vector3, label: String, steps := 24) -> void:
    for i in steps+1:
        var at := start.lerp(end,float(i)/steps)
        var height: float = grade(at.x,at.y).position.y
        if absf(at.x+16.0)<.48 and absf(at.y-70.25)<2.0:
            height = .347+.00575*(at.y-70.25)
        camera.position = Vector3(at.x,height+1.65,at.y)
        camera.look_at(target)
        for obj in samples:
            var d := obj.position.distance_to(camera.position)
            var level := 0 if d<10 else (1 if d<19 else 2)
            for k in 3:
                (obj.get_child(k) as MeshInstance3D).visible = level==k
            if obj.get_meta("part")=="Wagon":
                seen[level]=true
        await RenderingServer.frame_post_draw
        if i in [0,steps/2,steps]:
            var path := dest.path_join("%s_%02d.jpg" % [label,i])
            var result := get_viewport().get_texture().get_image().save_jpg(path,.93)
            assert(result==OK)


func _ready() -> void:
    dest = OS.get_cmdline_user_args()[1]
    stage()
    await get_tree().physics_frame
    await get_tree().physics_frame
    assert(samples.size()==models.size()+3)
    measure()
    await walk(Vector2(6.7,79.7),Vector2(-7.3,72.25),Vector3(-9.57,1.34,68.35),"market",60)
    await walk(Vector2(-10.2,72.5),Vector2(-11.48,70.45),Vector3(-11.40,1.29,69.40),"detail")
    await walk(Vector2(-11.8,66.74),Vector2(-7.6,67.3),Vector3(-6.72,1.23,64.90),"rack")
    await walk(Vector2(-9.46,63.55),Vector2(-5.9,63.73),Vector3(-6.6,1.22,61.42),"well")
    await walk(Vector2(-18.18,70.25),Vector2(-14.76,70.25),Vector3(-15.68,.37,70.30),"bridge")
    assert(seen.size()==3 and taps==165+models.size()-2)
    await walk(Vector2(-13.94,70.54),Vector2(-14.53,68.60),Vector3(-13.374,1.03,68.56),"water",12)
    for item in samples:
        item.hide()
    var reference := (load("res://reference.glb") as PackedScene).instantiate() as Node3D
    add_child(reference)
    reference.position = Vector3(-10.3,grade(-10.3,68.65).position.y,68.65)
    var dressed := lib.dress(reference,0.0,reference.position.y)
    assert(dressed>0)
    await walk(Vector2(-8.1,74),Vector2(-7.3,72.25),Vector3(-9.57,1.34,68.35),"facade",8)
    reference.hide()
    var count := samples.size()
    workshop()
    await get_tree().physics_frame
    await get_tree().physics_frame
    measure_parts(count)
    assert(taps==165+samples.size()-5)
    await walk(Vector2(60.05,63.52),Vector2(66.67,63.36),Vector3(63.06,1.31,61.73),"goods")
    await walk(Vector2(66.08,63.95),Vector2(66.13,63.19),Vector3(66.79,.15,62.69),"chips",8)
    await walk(Vector2(66.76,62.13),Vector2(66.89,64.63),Vector3(70.29,2.59,61.53),"signs")
    await walk(Vector2(71.64,62.13),Vector2(72.57,64.63),Vector3(75.16,2.59,61.53),"hoop")
    print("PASS light and props ",Vector2i(get_viewport().get_texture().get_size()),
          " models ",models.size()," rays ",taps," LOD ",seen.keys())
    for item in models.values():
        item.free()
    get_tree().quit()
