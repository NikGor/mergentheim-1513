extends RefCounted

var show
var colliders := []
var passed := true

func shot(key: String, tag: String, pos: Vector3, target: Vector3, angle: float, size := Vector2i(1540,1080)) -> void:
    var obj: Node3D=show.models[key]
    await show.shot(key+tag,obj.to_global(pos),obj.to_global(target),angle,size)

func inspect(studio,job: Dictionary, sun: DirectionalLight3D) -> void:
    show=studio
    for key in show.plots:
        show.models[show.plots[key].previous].hide()
    preload("res://smoke.gd").attach(show.models["Smithy"])
    add_body(show.models["Boden_Stadt"],true)
    for k:String in show.models:
        if show.plots.has(k) or k.begins_with("Gear_") or k.begins_with("Film"):
            for part in show.models[k].get_children():
                if part.name.begins_with("COL_"):
                    add_body(part,k.begins_with("Film"))
    await show.physics_frame
    for key in show.plots:
        passed=drive(key,false) and passed
    passed=drive("Smithy",true) and passed
    for body in colliders:body.queue_free()
    for hour in ["11","18"]:
        sun.look_at(-show.vec(job.sun[hour]))
        if hour=="11":
            for era in ["Before","After"]:
                for key in show.plots:
                    show.models[show.plots[key].previous].visible=era=="Before"
                    show.models[key].visible=era=="After"
                for row:Dictionary in job.rows:
                    if row.has("earlier"):
                        var site:Array=row.earlier if era=="Before" else row.origin
                        show.models[row.asset].position=Vector3(site[0],site[2],site[1])
                await show.shot("Cross"+era,Vector3(83.05,2.62,48.95),Vector3(89.8,4.3,40.5),66)
                await show.shot("CrossEast"+era,Vector3(98.13,3.15,59.42),Vector3(104.7,5.3,49.05),56)
                await show.shot("Corner"+era,Vector3(95.2,26.06,72.59),Vector3(95.14,3.8,43.6),45)
        await shot("Smithy",hour,Vector3(-1.7,1.65,10.3),Vector3(0,4.18,-.4),56)
        await shot("Wright",hour,Vector3(-1.28,1.65,10.65),Vector3(0,4.44,0),58,Vector2i(1260,1410))
        await shot("Smithy","Work"+hour,Vector3(-3.17,1.47,4.01),Vector3(-3.21,1.27,0),49)
        await shot("Wright","Work"+hour,Vector3(.34,1.71,4.09),Vector3(2.28,1.15,.49),52)
        if hour=="11":
            for key in show.plots:
                var spec: Dictionary=show.plots[key]
                var x: float=(spec.passage[0][0]+spec.passage[0][1])/2
                await shot(key,"Arch",Vector3(x+.52,1.65,3.8),Vector3(x-.18,1.41,-.49),54)
                await shot(key,"Lane",Vector3(x-.2,1.65,-spec.depth*.7),Vector3(x,1.34,.4),58)
                await shot(key,"Court",Vector3(-3.17,1.69,-spec.depth-5.3) if key=="Wright" else Vector3(1.71,1.69,-spec.depth-7.9),Vector3(.25,3.88,-spec.depth),79 if key=="Wright" else 67)
            await shot("Wright","Frame",Vector3(.34,3.8,7.23),Vector3(0,7.49,-.13),36,Vector2i(1776,907))
            await shot("Wright","Tiles",Vector3(1.7,4.2,3.57),Vector3(2.35,2.52,.88),33)
            await shot("Smithy","Tiles",Vector3(-3.2,4.01,3.41),Vector3(-3.88,2.55,.83),31)
            await shot("Smithy","Ten",Vector3(-3.76,1.52,10.),Vector3(-3.6,1.71,0),33)
            await shot("Smithy","Mouth",Vector3(-4.48,1.51,2.73),Vector3(-3.92,1.13,0),54)
            await shot("Wright","Hub",Vector3(1.76,1.57,2.32),Vector3(2.52,.88,.84),54)
    if not passed:
        show.quit(1)
        return
    await show.inspect_models(sun)

func add_body(mesh: MeshInstance3D, ground: bool) -> void:
    var body:=StaticBody3D.new()
    var col:=CollisionShape3D.new()
    col.shape=mesh.mesh.create_trimesh_shape()
    body.collision_layer=1 if ground else 2
    body.add_child(col)
    show.stage.add_child(body)
    body.global_transform=mesh.global_transform
    if mesh==show.models["Boden_Stadt"]:
        body.position.y+=.004
    colliders.append(body)

func drive(key:String, foot:bool) -> bool:
    var obj:Node3D=show.models[key]
    var s:Dictionary=show.plots[key]
    var space:=obj.get_world_3d().direct_space_state
    var line:Array=s.axes
    var axis:=Vector3(line[1][0]-line[0][0],0.,line[0][1]-line[1][1]).normalized()
    var x:float=s.passage[0][0]+1.435
    if key in ["Vintner","Carpenter"]:x=(s.passage[0][0]+s.passage[0][1])*.5
    if foot:
        axis=Vector3(.16,0,-1).normalized()
        x=-.52
    var forward:=obj.global_basis*axis
    var begin:=obj.to_global(Vector3(x,0,0))-forward*2.35
    var steps:=ceili((s.depth+4.7)/.035)
    var capsule:=CapsuleShape3D.new()
    capsule.height=1.78
    capsule.radius=.31
    var cart:=BoxShape3D.new()
    cart.size=Vector3(2.8,1.94,3.58)
    var test:=PhysicsShapeQueryParameters3D.new()
    test.collision_mask=2
    var body:=CharacterBody3D.new()
    var hull:=CollisionShape3D.new()
    hull.shape=capsule
    hull.position.y=.89
    body.add_child(hull)
    show.stage.add_child(body)
    body.collision_mask=3
    body.floor_snap_length=.24
    body.floor_max_angle=.802851
    body.floor_constant_speed=true
    var points:Array[Vector3]=[]
    for i in steps+1:
        var p:=begin+forward*i*.035
        var ray:=PhysicsRayQueryParameters3D.create(p+Vector3.UP,p-Vector3.UP,1)
        var hit:=space.intersect_ray(ray)
        if hit.is_empty():
            push_error("Под проездом нет земли "+str(p))
            return false
        p.y=hit.position.y
        points.append(p)
        test.transform=Transform3D(Basis.looking_at(forward),p+Vector3.UP*1.10)
        test.shape=cart
        if not foot and not space.intersect_shape(test,1).is_empty():
            push_error(key+" Воз упёрся "+str(p))
            return false
    for direction in [-1,1]:
        var start:Vector3=points.front() if direction>0 else points.back()
        body.position=start+Vector3.UP*.025
        for i in range(steps+14):
            body.velocity=forward*direction*(.035/show.stage.get_physics_process_delta_time())+Vector3.DOWN*.6
            body.move_and_slide()
            if body.is_on_wall() or absf(body.position.y-start.y)>.46:
                push_error(key+" Капсула упёрлась "+str(body.position))
                return false
        if not body.is_on_floor() or (body.position-start).dot(forward)*direction<s.depth+4.6:
            push_error(key+" Недостаточный ход "+str(body.position))
            return false
    body.queue_free()
    print("PASS capsule ",key," both directions ",steps," points ", "foot" if foot else "cart 2.8 x 3.58")
    return true
