extends SceneTree
var w:=OS.get_cmdline_user_args()[0]
var world:=Node3D.new()
var tower:=world
var faults:=0
func _initialize()->void:
    run.call_deferred()

func run()->void:
    root.add_child(world)
    var data:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(w+"/city/rows.json"))
    for surface in ["SM_Boden_Stadt","SM_Klostermauer"]:
        if not data.patches.has(surface):continue
        var f := FileAccess.open(w+"/city/"+surface+".dat",FileAccess.READ)
        for group:Array in data.patches[surface]:
            var arrays := []
            arrays.resize(Mesh.ARRAY_MAX)
            arrays[Mesh.ARRAY_VERTEX] = f.get_buffer(group[1]*12).to_vector3_array()
            arrays[Mesh.ARRAY_NORMAL] = f.get_buffer(group[1]*12).to_vector3_array()
            arrays[Mesh.ARRAY_INDEX] = f.get_buffer(group[2]*4).to_int32_array()
            var mesh := ArrayMesh.new()
            mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
            var part := MeshInstance3D.new()
            part.mesh = mesh
            world.add_child(part)
            part.create_trimesh_collision()
    for row:Dictionary in data.items:
        var doc:=GLTFDocument.new()
        var state:=GLTFState.new()
        assert(doc.append_from_file(row.file,state)==OK)
        var obj:=doc.generate_scene(state) as Node3D
        world.add_child(obj)
        obj.name=row.id
        obj.position=Vector3(row.origin[0],row.origin[2],row.origin[1])
        obj.rotation.y=atan2(row.front[0],row.front[1])
        for m:MeshInstance3D in obj.find_children("*","MeshInstance3D",true,false):
            if m.name.begins_with("COL_"):m.create_trimesh_collision()
    await physics_frame
    await physics_frame
    var points:=[]
    for p:Array in data.lane:points.append(Vector3(p[0],p[1],p[2]))
    sweep("Mauergasse",points,true)
    await travel("Mauergasse",points)
    for seq:Array in data.routes:
        var path:=[]
        for asset:String in seq:
            var row:Dictionary=data.items.filter(func(r:Dictionary)->bool:return r.asset==asset)[0]
            for i in row.stations.size():
                var p:Array=row.stations[i]
                var side:=Vector3.ZERO
                for j in [i-1,i+1]:
                    if j<0 or j>=row.stations.size():continue
                    var a:Array=row.stations[j]
                    side+=Vector3.UP.cross(Vector3(a[0]-p[0],0,a[1]-p[1]).normalized())*signi(j-i)
                var q:=Vector3(p[0],p[2]+4.72,p[1])-side.normalized()*.29
                if path.is_empty() or q.distance_to(path[-1])>.001:path.append(q)
        path[0]=path[0].move_toward(path[1],.55)
        path[-1]=path[-1].move_toward(path[-2],.55)
        sweep(seq[0],path)
        await travel(seq[0],path)
    if world.has_node("tower_11"):
        points.clear()
        for p:Array in data.bypass:points.append(Vector3(p[0],p[1],p[2]))
        sweep("Обход № 13",points,true)
        await travel("Обход № 13",points)
        var watch:=world.get_node("tower_11") as Node3D
        var route:=[]
        for z in [-1.71,-2.36,-2.86,-3.37]:
            route.append(watch.to_global(Vector3(0,4.72,z)))
        sweep("Караульня",route)
        await travel("Караульня",route)
    tower=Node3D.new()
    world.get_node("tower_10").add_child(tower)
    tower.position.z=-2.
    var stairs:=[]
    for p in [Vector3(.458,4.72,-2.31),Vector3(.458,4.72,-.96),Vector3(.458,6.03,.50),
              Vector3(.458,6.03,.915),Vector3(-.458,6.03,.915),Vector3(-.458,6.03,.50),
              Vector3(-.458,7.34,-.96),Vector3(-.458,7.34,-1.115),Vector3(.47,7.34,-1.115)]:
        stairs.append(tower.to_global(p))
    sweep("Ход — пост",stairs)
    await travel("Ход — пост",stairs)
    if world.has_node("tower_05"):
        tower=world.get_node("tower_05") as Node3D
        var route:=[]
        for p in [Vector3(.5725,4.72,-2.27),Vector3(.5725,4.72,-1.2),Vector3(.5725,6.525,.625),
                  Vector3(.5725,6.525,1.144),Vector3(-.5725,6.525,1.144),Vector3(-.5725,6.525,.625),
                  Vector3(-.5725,8.33,-1.2),Vector3(-.5725,8.33,-1.39),Vector3(.58,8.33,-1.39)]:
            route.append(tower.to_global(p-Vector3(0,0,2.50)))
        sweep("№ 5",route)
        await travel("№ 5",route)
    print("Ошибок ",faults)
    quit(1 if faults else 0)

func sweep(label:String,points:Array,street:=false) -> void:
    var state := world.get_world_3d().direct_space_state
    var shape := CapsuleShape3D.new()
    shape.height=1.85
    shape.radius=.31
    var q:=PhysicsShapeQueryParameters3D.new()
    q.shape=shape
    var count:=0
    var errors:=0
    var delta:=0.
    var prev:=Vector3.ZERO
    for way in 2:
        points.reverse()
        for i in range(1,points.size()):
            var a:Vector3=points[i-1]
            var b:Vector3=points[i]
            var n:=ceili(a.distance_to(b)/.065)
            for k in range(n+1):
                var p:=a.lerp(b,float(k)/n)
                var ray:=PhysicsRayQueryParameters3D.create(p+Vector3.UP*.28,p-Vector3.UP*.32)
                var hit:=state.intersect_ray(ray)
                if hit.is_empty():
                    if errors<4:print(label," нет опоры ",tower.to_local(p))
                    errors+=1
                    continue
                var floor_pos:Vector3=hit.position
                if count>0:delta=maxf(delta,absf(floor_pos.y-prev.y))
                var top:=floor_pos+Vector3.UP*(.97 if street else 1.078)
                q.transform=Transform3D(Basis.IDENTITY,top)
                q.motion=Vector3.ZERO if count==0 else prev-floor_pos
                var bumps:=state.intersect_shape(q,1)
                if not bumps.is_empty() or state.cast_motion(q)[0]<.999:
                    if errors<4:print(label," столкновение ",tower.to_local(floor_pos),bumps)
                    errors+=1
                prev=floor_pos
                count+=1
    print(label," capsule ",count," max dy ",delta," errors ",errors)
    faults+=errors

func travel(label:String,points:Array)->void:
    var body:=load("res://player/walker.tscn").instantiate() as CharacterBody3D
    body.set("automated",true)
    world.add_child(body)
    body.position=points[0]+Vector3.UP*.04
    var steps:=0
    var missed:=0
    for way in 2:
        for i in range(1,points.size()):
            var left:=ceili(points[i-1].distance_to(points[i])*70.)+55
            while left>0:
                await physics_frame
                var offset:Vector3=points[i]-body.position
                offset.y=0
                if offset.length()<.04:break
                body.call("step",offset.normalized(),false,1./60.)
                left-=1
                steps+=1
            if left==0 or absf(points[i].y-body.position.y)>.23:
                print(label," остановка ",tower.to_local(body.position)," цель ",tower.to_local(points[i]))
                missed+=1
                break
        if missed:break
        points.reverse()
    body.queue_free()
    faults+=missed
    print(label," Walker ",steps," сбоев ",missed)
