extends "res://northwest_views.gd"
## Листы 62 и 63. Настоящие прясла под ходом и срез земли из собранного города.
const START := Vector3(200.,7.178042,18.5)
const U := Vector3(.63438783,0.,.77301493)
const N := Vector3(.77301493,0.,-.63438783)
const NEW := ["schloss_nw","schloss_bastei","schloss_wehrsteg"]
var gallery: Node3D
var small: Node3D
var errors := 0


func inspected(id: String) -> bool:
    return id in NEW or id in ["gate_east","curtain_hofrain","curtain_burghof"]


func ground(folder: String,layout: Array) -> void:
    var stream:=FileAccess.open(folder.path_join("SM_Boden_Stadt.dat"),FileAccess.READ)
    var mesh:=ArrayMesh.new()
    var mat:=StandardMaterial3D.new()
    mat.albedo_color=Color(.47,.415,.315)
    mat.roughness=1.
    for batch: Array in layout:
        var arr: Array=[]
        arr.resize(Mesh.ARRAY_MAX)
        var count:=12*int(batch[1])
        arr[Mesh.ARRAY_VERTEX]=stream.get_buffer(count).to_vector3_array()
        arr[Mesh.ARRAY_NORMAL]=stream.get_buffer(count).to_vector3_array()
        arr[Mesh.ARRAY_INDEX]=stream.get_buffer(4*int(batch[2])).to_int32_array()
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
    var ob:=MeshInstance3D.new()
    ob.mesh=mesh
    world.add_child(ob)
    ob.material_override=mat
    ob.create_trimesh_collision()


func along(x: float,y: float=1.337,h: float=1.65) -> Vector3:
    return START+U*x+N*y+Vector3.UP*h


func check(path: Array[Vector3]) -> void:
    var body:=CapsuleShape3D.new()
    body.radius=.31
    body.height=1.78
    var state:=world.get_world_3d().direct_space_state
    var probe:=PhysicsShapeQueryParameters3D.new()
    probe.shape=body
    var total:=0
    var last: Vector3=path.front()
    for i in range(1,path.size()):
        var steps:=ceili(path[i].distance_to(path[i-1])/.055)
        for j in steps:
            var at:=path[i-1].lerp(path[i],float(j)/steps)
            var hit:=state.intersect_ray(PhysicsRayQueryParameters3D.create(at+Vector3.UP*.43,at-Vector3.UP*.43))
            if hit.is_empty():
                if errors<8: print("GAP ",at)
                errors+=1
                continue
            var foot: Vector3=hit.position
            probe.transform=Transform3D(Basis.IDENTITY,foot+Vector3.UP*.968)
            var hits:=state.intersect_shape(probe)
            if not hits.is_empty() or absf(foot.y-last.y)>.11:
                if errors<8: print("BLOCK ",foot," at ",(foot-START).dot(U)," ",(foot-START).dot(N),
                    " ",hits.front().collider.get_parent().name if not hits.is_empty() else "step")
                errors+=1
            total+=1
            last=foot
    print("CAPSULE ",total," errors ",errors)


func traverse(path: Array[Vector3],running: bool=false,minimum: float=.85) -> void:
    var player=load("res://player/walker.tscn").instantiate()
    player.automated=true
    world.add_child(player)
    player.place(path.front()+Vector3.UP*.025,0.)
    for tick in 9:
        await physics_frame
        player.step(Vector3.ZERO,false,1./60.)
    var total:=0
    var lost:=0
    for target: Vector3 in path:
        for tick in 2200:
            var delta: Vector3=target-player.position
            delta.y=0.
            if delta.length()<.045: break
            await physics_frame
            player.step(delta.normalized(),running,1./60.)
            total+=1
            if not player.is_on_floor(): lost+=1
            if tick==2199 or player.position.y<minimum:
                print("STOP ",player.position," ",target)
                errors+=1
                player.queue_free()
                return
    errors+=lost
    print("WALKER ",total," positions, no floor ",lost," end ",player.position)
    player.queue_free()
    await physics_frame


func follow_walk() -> void:
    cam.fov=65
    for i in 121:
        var x:=lerpf(46.43,1.3,float(i)/120.)
        cam.position=along(x)
        cam.look_at(along(x-5.,1.356,1.375))
        await RenderingServer.frame_post_draw
    print("WALK 121")


func run() -> void:
    root.add_child(world)
    var args:=OS.get_cmdline_user_args()
    dest=args[0]
    var folder:=args[1]
    var rows: Array=JSON.parse_string(FileAccess.get_file_as_string(dest.path_join("city.json"))).items
    var own: Dictionary={}
    for row: Dictionary in rows:
        own[row.id]=row
    var names:=["gate_east","curtain_hofrain","curtain_burghof","curtain_burgsued","curtain_burggraben",
        "burggassentor_steg","kapuziner","burgstrasse","burggasse-6","burggasse-8"]
    light()
    var manifest: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("manifest.json")))
    ground(folder,manifest.patches.SM_Boden_Stadt)
    for row: Dictionary in manifest.items:
        if row.id in NEW: continue
        if row.kind in ["house","complex"] and row.has("origin") and row.origin[0]>82 and row.origin[0]<230 and absf(row.origin[1])<77.:
            names.append(row.id)
        if row.id in names or own.has(row.id):
            if own.has(row.id) and own[row.id].has("house_age"):
                row.house_age=own[row.id].house_age
            var file:=str(row.id)+".glb"
            var source:=dest if FileAccess.file_exists(dest.path_join(file)) else folder
            place(source.path_join(file),row)
    for id: String in NEW:
        var row: Dictionary=own[id]
        var p:=Vector2(row.origin[0],row.origin[1])
        var front: Vector2
        if row.kind=="bridge":
            front=(p-Vector2(row.end[0],row.end[1])).normalized()
        else:
            front=(Vector2(row.street[0],row.street[1])-p).normalized()
        row.front=[front.x,front.y]
        var ob:=place(dest.path_join(id+".glb"),row)
        if id=="schloss_bastei": tower=ob
        if id=="schloss_wehrsteg": gallery=ob
        if id=="schloss_nw": small=ob
    world.add_child(cam)
    cam.make_current()
    await physics_frame
    await physics_frame
    var path: Array[Vector3]=[along(48.55,1.58,0),along(46.,1.363,0),along(.866,1.363,0),
        along(.866,3.073,0),along(1.77,3.073,0),along(10.325,3.073,-5.394),along(11.9,3.073,-5.394)]
    if FileAccess.file_exists(dest.path_join("gate_east.glb")):
        # От центра коробки двери на полметра наружу. Проверяем закрытую
        # створку по коллизии новых ворот, затем подходим по настилу.
        var eye:=along(48.1191,1.4335)
        var query:=PhysicsRayQueryParameters3D.create(eye,along(48.168,.32))
        var hit:=world.get_world_3d().direct_space_state.intersect_ray(query)
        if hit.is_empty() or hit.collider.get_parent().name!="COL_Burggassentor":
            push_error("Не найдена дверь Burggassentor на уровне хода")
            errors+=1
        else:
            print("DOOR ",hit.position," from floor ",eye.y-START.y)
        path.push_front(along(48.1191,1.4335,0))
    if FileAccess.file_exists(dest.path_join("burggraben.glb")):
        # По утоптанному следу снаружи башни, пока не подойдём к глухой стене.
        for point in [Vector2(13.,4.18),Vector2(16.,5.72),Vector2(19.85,6.52),
                Vector2(22.,6.33),Vector2(26.,5.39),Vector2(31.,4.19),
                Vector2(37.,3.55),Vector2(43.,3.36),Vector2(48.14,4.12),Vector2(51.,4.23)]:
            var pos:=along(point.x,point.y)
            path.append(at_foot(pos.x,pos.z)-Vector3.UP*1.65)
    check(path)
    path.reverse()
    check(path)
    if args.has("physics"):
        await traverse(path)
        path.reverse()
        await traverse(path)
        quit(errors)
        return
    var focus:=along(20.229,0,2.95)
    if args.has("court"):
        await shot("burg153",at_foot(153.,-9.852),focus,28.)
        await shot("door",along(44.,1.62),along(48.21,.97,1.34),53.)
        await shot("joint",along(47.7,1.51),along(48.21,.71,.24),67.)
        await shot("overlook",along(28.,24.,10.4),along(17.,0.,.03),55.)
        await shot("landing",along(15.,7.,-3.68),along(6.,3.06,-4.56),56.)
        await shot("reeds",Vector3(204.,-1.6,13.),Vector3(207.,-2.95,15.95),53.)
        await shot("slope",along(5.,3.075,-.31),along(14.,5.87,-5.34),63.)
        await shot("pass",along(18.,7.14,-3.65),along(32.,5.2,-4.84),66.)
        await shot("trail",along(12.,17.,7.1),along(33.,2.85,-3.1),45.)
        await shot("approach",along(48.12,1.948),along(48.18,.75,1.04),90.)
        for x in [7.65,13.68,29.22]:
            await shot("chip"+str(int(x)),along(x+.51,1.46),along(x,.34,1.07),49.)
        await follow_walk()
        quit(errors)
        return
    for x in [131.,143.,148.9,153.]:
        await shot("burg"+str(int(x)),at_foot(x,-4.45-.074*(x-80.)),focus,28.)
    await shot("lane",at_foot(161.,-4.),focus,35.)
    await shot("bend",at_foot(148.9,-57.),Vector3(175,10.,-51.),56.)
    await shot("window",Vector3(167.3,9.43,-60.45),Vector3(170.5,9.47,-58.87),42.)
    await shot("bank",along(3.,-26.,-3.74),focus,44.)
    await shot("pier",along(12.,-12.4,6.65),along(20.,0.,8.12),38.)
    await shot("wall",along(12.7,-9.,-3.775),along(6.,0.,.71),53.)
    await shot("court",along(25.,28.,-3.93),along(16.,0.,1.23),49.)
    await shot("feet",along(14.,6.,-3.818),along(4.,2.,-1.566),61.)
    await shot("gate",along(38.),along(48.,1.3,1.24),61.)
    await shot("step",along(12.1,3.075,-3.729),along(3.,3.06,.153),61.)
    await shot("inside",along(19.,1.337),along(28.,1.42,1.18),71.)
    await shot("door",along(44.,1.62),along(48.21,.97,1.34),53.)
    await shot("walk",along(33.1),along(22.,1.24,1.48),62.)
    await shot("slits",along(11.85,1.46),along(6.9,.13,1.1),67.)
    await shot("fromgate",along(46.,1.58),along(23.,1.3,1.45),47.)
    await shot("top",along(7.5,-15.9,10.2),along(20.,0.,6.15),41.)
    await shot("overlook",along(28.,24.,10.4),along(17.,0.,.03),55.)
    await shot("rise",along(14.,-26.,12.),focus,44.)
    for n in 3:
        level(n)
        for part: MeshInstance3D in gallery.find_children("*","MeshInstance3D",true,false):
            part.visible=part.name.ends_with("LOD"+str(n))
        await shot("lod"+str(n),along(9.,-42.,9.1),focus,41.)
    if args.size()>2:
        quit(errors)
        return
    level(0)
    for part: MeshInstance3D in gallery.find_children("*","MeshInstance3D",true,false):
        part.visible=part.name.ends_with("LOD0")
    await follow_walk()
    quit(errors)
