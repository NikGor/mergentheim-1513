extends SceneTree

var world := Node3D.new()
var camera := Camera3D.new()
var library := preload("res://materials/library.gd").new()

func _initialize() -> void:
    run.call_deferred()

func load_layout() -> Dictionary:
    root.add_child(world)
    var day := load("res://day.tscn").instantiate() as WorldEnvironment
    world.add_child(day)
    world.add_child(camera)
    library.break_repeats()
    var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://rows.json"))
    for name: String in data.patches:
        if name.begins_with("SM_stadtbach"): continue
        var f := FileAccess.open("res://"+name+".dat",FileAccess.READ)
        for group: Array in data.patches[name]:
            var arrays := []
            arrays.resize(Mesh.ARRAY_MAX)
            arrays[Mesh.ARRAY_VERTEX] = f.get_buffer(group[1]*12).to_vector3_array()
            arrays[Mesh.ARRAY_NORMAL] = f.get_buffer(group[1]*12).to_vector3_array()
            arrays[Mesh.ARRAY_INDEX] = f.get_buffer(group[2]*4).to_int32_array()
            var mesh := ArrayMesh.new()
            mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
            var part := MeshInstance3D.new()
            part.mesh = mesh
            var mat := StandardMaterial3D.new()
            mat.albedo_color = Color("878371") if group[0]==0 else Color("968168")
            part.material_override = mat
            world.add_child(part)
            part.name = name+str(group[0])
            part.create_trimesh_collision()
    for row: Dictionary in data.items:
        var obj := load("res://"+row.id+".glb").instantiate() as Node3D
        world.add_child(obj)
        obj.name = row.id
        if row.has("origin"):
            obj.position = Vector3(row.origin[0],row.origin[2],row.origin[1])
            obj.rotation.y = atan2(row.front[0],row.front[1])
        for m: MeshInstance3D in obj.find_children("*","MeshInstance3D",true,false):
            m.visible = m.name.ends_with("LOD0")
            if m.name.begins_with("COL_"):
                m.create_trimesh_collision()
            else:
                assert(library.dress(m,row.get("house_tone",0.),obj.position.y)>0)
    await physics_frame
    await physics_frame
    return data

func run() -> void:
    var data := await load_layout()
    if OS.get_cmdline_user_args().has("distance"):
        await distant(data.road)
        quit()
        return
    var failures := 0
    for row: Dictionary in data.items:
        if row.get("walk_height") != null: failures += walk(row)
    for key: String in ["O","B"]:
        var south := key=="O"
        var model := world.get_node("gate_south" if south else "gate_east") as Node3D
        var bridge := world.get_node("oberes_tor_steg" if south else "burggassentor_steg") as Node3D
        failures += check(model)
        failures += wagon(model)
        if OS.get_cmdline_user_args().size()==0: continue
        for n in range(61):
            var dist := 20.-n*.45
            camera.fov = 68.
            camera.position = model.to_global(Vector3(.5,1.65+dist*(.05 if south else .035),-dist))
            camera.look_at(model.to_global(Vector3(.2,1.5,26.)))
            await RenderingServer.frame_post_draw
            if n in [8,20,30,40,52]:
                var sample := root.get_texture().get_image()
                sample.resize(360,254)
                sample.save_jpg(OS.get_cmdline_user_args()[0]+"/"+key+"walk"+str(n)+".jpg")
        camera.position = bridge.to_global(Vector3(.64,1.65+(.745 if south else .543),-14.8 if south else -16.7))
        camera.look_at(model.to_global(Vector3(0,9.17,-7.5)))
        await snap(key+"0",61. if south else 56.)
        await view(model,key+"1",Vector3(-3.2 if south else 3.2,1.2,17.5),Vector3(0,9,0),60.)
        await view(model,key+"2",Vector3(.53,2.24,-13.6),Vector3(0,2.1,-1.7),64.)
        await view(model,key+"3",Vector3(2.49,1.91,-11.),Vector3(2.49,1.91,-9.),36.)
        var sign_x := -1 if south else 1
        var door_y := -3.30 if south else -4.51
        await view(model,key+"4",Vector3(5.83*sign_x,6.35,door_y+.11),Vector3(3.3*sign_x,5.91,door_y),57.)
        await view(model,key+"5",Vector3(8.7*sign_x,2.,10.4),Vector3(4.5*sign_x,4.,-2.),53.)
        await view(model,key+"6",Vector3(1.,8.5,-17.),Vector3(-.2,10.,-9.),54.)
        await view(model,key+"7",Vector3(1.7*sign_x,1.65,2.55),Vector3(2.55*sign_x,1.59,0),43.)
        for lod in 3:
            for m: MeshInstance3D in model.find_children("*","MeshInstance3D",true,false):
                m.visible = m.name.ends_with("LOD"+str(lod))
            await view(model,key+"lod"+str(lod),Vector3(5.,3.,-37.),Vector3(0,10.,-4.),41.)
    if OS.get_cmdline_user_args().size():
        var had := load("res://Hadertor.glb").instantiate() as Node3D
        world.add_child(had)
        had.position = Vector3(44,55,-231)
        had.rotation.y = (world.get_node("gate_south") as Node3D).rotation.y
        for m: MeshInstance3D in had.find_children("*","MeshInstance3D",true,false):
            m.visible = m.name.ends_with("LOD0")
            if m.visible: assert(library.dress(m,.899,55.)>0)
        await view(had,"H3",Vector3(2.49,1.91,-9.),Vector3(2.49,1.91,-7.),36.)
    print("Ошибок ",failures)
    quit(1 if failures else 0)

func check(model: Node3D) -> int:
    var state := world.get_world_3d().direct_space_state
    var shape := CapsuleShape3D.new()
    shape.height = 1.85
    shape.radius = .31
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape = shape
    var errors := 0
    var step := 0.
    var count := 0
    for x: float in [-1.2,0.,1.2]:
        var pts: Array[Vector3] = []
        for n in 191:
            var p := model.to_global(Vector3(x,0.,3.-.1*n))
            var hit := state.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*1.7,p-Vector3.UP))
            if hit.is_empty():
                errors += 1
                print("Нет опоры ",p)
                continue
            p.y = hit.position.y+1.
            pts.append(p)
        for way in 2:
            pts.reverse()
            for i in range(1,pts.size()):
                q.transform = Transform3D(model.global_basis,pts[i-1])
                q.motion = pts[i]-pts[i-1]
                if absf(q.motion.y)>step and absf(q.motion.y)>.019: print("Подход ",model.to_local(pts[i])," перепад ",q.motion.y)
                step = maxf(step,absf(q.motion.y))
                count += 1
                if not state.intersect_shape(q,1).is_empty() or state.cast_motion(q)[0]<.999:
                    if errors<5: print("Помеха ",pts[i],state.intersect_shape(q,1))
                    errors += 1
    print(model.name," capsule ",count," step ",step," errors ",errors)
    return errors

func view(model: Node3D,key: String,eye: Vector3,target: Vector3,fov: float) -> void:
    camera.position = model.to_global(eye)
    camera.look_at(model.to_global(target))
    await snap(key,fov)

func snap(key: String,fov: float) -> void:
    camera.fov = fov
    for n in 7: await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_jpg(OS.get_cmdline_user_args()[0]+"/"+key+".jpg",.953)

func mark(row: Dictionary,u: float,y: float,h: float) -> Vector3:
    var a: Array = row.stations[0]
    var b: Array = row.stations[1]
    var axis := Vector3(b[0]-a[0],0,b[1]-a[1]).normalized()
    var normal := Vector3.UP.cross(axis)
    var cut := []
    for c: Array in row.cuts:
        var v := Vector3(c[0],0,c[1])
        cut.append(v/v.dot(normal))
    var l := Vector3(a[0],a[2]+h,a[1])
    var r := Vector3(b[0],b[2]+h,b[1])
    return (l+cut[0]*y).lerp(r+cut[1]*y,u/row.length_m)

func walk(row: Dictionary) -> int:
    var state := world.get_world_3d().direct_space_state
    var shape := CapsuleShape3D.new()
    shape.height = 1.85
    shape.radius = .31
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape = shape
    var length: float = row.length_m
    var u := length*(1.-1.5/roundf(length/2.45))
    var path: Array[Vector3] = []
    if row.asset!="OberWest":
        path.append(mark(row,u-6.49,-1.90,1.10))
        path.append(mark(row,u-.58,-1.90,5.84))
        path.append(mark(row,u,-1.90,5.74))
        path.append(mark(row,u,-.46,5.74))
    else:
        path.append(mark(row,length-.61,-.46,5.74))
    path.append(mark(row,length-.58 if row.asset=="OberOst" else .58,-.46,5.74))
    var errors := 0
    var count := 0
    for way in 2:
        path.reverse()
        for i in range(1,path.size()):
            var n := ceili(path[i].distance_to(path[i-1])/.1)
            for k in n:
                var p := path[i-1].lerp(path[i],float(k)/n)
                q.transform = Transform3D(Basis.IDENTITY,p)
                q.motion = (path[i]-path[i-1])/n
                var ray := PhysicsRayQueryParameters3D.create(p,p-Vector3.UP*1.35)
                if state.intersect_ray(ray).is_empty() or not state.intersect_shape(q,1).is_empty() or state.cast_motion(q)[0]<.999:
                    if errors<3: print("Ход ",row.id," ",p," ",state.intersect_shape(q,1),state.intersect_ray(ray),state.cast_motion(q),i,k)
                    errors += 1
                count += 1
    print(row.id," ход ",count," ошибок ",errors)
    return errors

func wagon(model: Node3D) -> int:
    var state := world.get_world_3d().direct_space_state
    var shape := BoxShape3D.new()
    shape.size = Vector3(2.40,2.95,3.44)
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape = shape
    var errors := 0
    var rays := 0
    for n in 191:
        var p := model.to_global(Vector3(0,0,3.-n*.1))
        var floor_y := -INF
        for x: float in [-1.2,0.,1.2]:
            for z: float in [-1.72,0.,1.72]:
                var pt := p+model.global_basis*Vector3(x,0,z)
                var hit := state.intersect_ray(PhysicsRayQueryParameters3D.create(pt+Vector3.UP*2.,pt-Vector3.UP))
                rays += 1
                if hit.is_empty():
                    errors += 1
                else:
                    floor_y = maxf(floor_y,hit.position.y)
        if not is_finite(floor_y): continue
        p.y = floor_y+1.475+.04
        q.transform = Transform3D(model.global_basis,p)
        if not state.intersect_shape(q,1).is_empty():
            if errors<3: print("Воз ",n,p,state.intersect_shape(q,1)[0].collider.get_path())
            errors += 1
    print(model.name," воз 191 × 9 = ",rays," ошибок ",errors)
    return errors

# Принудительное переключение при неизменной проекции, затем движение по дороге.
func distant(views: Array) -> void:
    var model := world.get_node("gate_east") as Node3D
    var parts := model.find_children("*","MeshInstance3D",true,false)
    var target := model.to_global(Vector3(0,10.,-4.5))
    camera.far = 600.
    for i in views.size():
        var p: Array = views[i]
        var dist: int = [60,120,250][i]
        camera.position = Vector3(p[0],p[1],p[2])
        camera.look_at(target)
        print("Камера ",camera.position," цель ",target)
        for lod in 3:
            for m: MeshInstance3D in parts:
                m.visible = m.name.ends_with("LOD"+str(lod))
            var key := "road"+str(dist)+"_"+str(lod)
            await snap(key,70.)
            await snap(key+"zoom",rad_to_deg(2.*atan(16./dist)))
        camera.fov = 70.
        for n in 30:
            for m: MeshInstance3D in parts:
                m.visible = m.name.ends_with("LOD"+str(n/10))
            camera.position += camera.global_basis.x*.035
            camera.look_at(target)
            await RenderingServer.frame_post_draw
            if n in [8,12,18,22]:
                var image := root.get_texture().get_image()
                var size := Vector2i(320,400)
                image.get_region(Rect2i((image.get_size()-size)/2,size)).save_jpg(
                    OS.get_cmdline_user_args()[0]+"/motion"+str(dist)+"_"+str(n)+".jpg",.96)
