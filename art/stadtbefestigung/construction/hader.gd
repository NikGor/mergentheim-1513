extends "res://torzwinger.gd"


# Участки стены на ломаной L60. Отдельно проходим лестницу восточного прясла.
func walk(row: Dictionary) -> int:
    var points: Array[Vector3] = []
    for i in row.stations.size():
        var p: Array = row.stations[i]
        var side := Vector3.ZERO
        for j in [i-1,i+1]:
            if j<0 or j>=row.stations.size():continue
            var a: Array = row.stations[j]
            side+=Vector3.UP.cross(Vector3(a[0]-p[0],0,a[1]-p[1]).normalized())*signi(j-i)
        points.append(Vector3(p[0],p[2]+5.74,p[1])-side.normalized()*.46)
    points[0]=points[0].move_toward(points[1],.58)
    points[-1]=points[-1].move_toward(points[-2],.58)
    var errors := route(points,row.id)
    if row.asset=="CurtainEast":
        var segment := row.duplicate()
        var a: Array = row.stations[0]
        var b: Array = row.stations[1]
        var length := Vector2(a[0],a[1]).distance_to(Vector2(b[0],b[1]))
        segment.length_m=length
        var u := length*(1.-1.5/roundf(length/2.45))
        points=[mark(segment,u-6.49,-1.90,1.10),mark(segment,u-.58,-1.90,5.84),
            mark(segment,u,-1.90,5.74),mark(segment,u,-.46,5.74)]
        errors+=route(points,"лестница")
    return errors


func route(points: Array[Vector3],label: String) -> int:
    var errors := 0
    var count := 0
    var shape := CapsuleShape3D.new()
    shape.height=1.85
    shape.radius=.31
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape=shape
    for way in 2:
        points.reverse()
        for i in range(1,points.size()):
            var a := points[i-1]
            var b := points[i]
            var n := ceili(a.distance_to(b)/.065)
            q.motion=(b-a)/n
            for j in n:
                var p := a.lerp(b,float(j)/n)
                q.transform=Transform3D(Basis.IDENTITY,p)
                var ray := PhysicsRayQueryParameters3D.create(p,p-Vector3.UP*1.35)
                if space.intersect_ray(ray).is_empty() or not space.intersect_shape(q,1).is_empty() or space.cast_motion(q)[0]<.999:
                    if errors<3:print(label," ход ",p," ",i," ",j)
                    errors+=1
                count+=1
    print(label," ход ",count," ошибок ",errors)
    return errors



# Привязка независима от теста дороги. Целимся от наружного торца
# мостового настила вдоль его оси, а не от пустышки самой заставы.
func barrier_test(data: Dictionary) -> int:
    var row: Dictionary = data.items.filter(func(r: Dictionary) -> bool: return r.id=="hadertor_steg")[0]
    var end := Vector3(row.end[0],row.end[2],row.end[1])
    var start := (world.get_node(row.id) as Node3D).position
    var axis := (end-start).normalized()
    var right := axis.cross(Vector3.UP)
    var boom := world.get_node("hader_sperre") as Node3D
    var errors := 0
    var count := 0
    for i in range(-2,17):
        var x := 2.08 if i==-2 else -2.08
        var y := .8
        if i>=0:
            x+=cos(deg_to_rad(76.))*.25*i
            y=1.31+sin(deg_to_rad(76.))*.25*i
        var p := end+right*x+Vector3.UP*y
        var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(p,p+axis*1.1))
        if hit.is_empty() or not boom.is_ancestor_of(hit.collider):errors+=1
        count+=1
    print("Шлагбаум ",count," сечений от устоя, ошибок ",errors)
    return errors


func run() -> void:
    var data := await load_layout()
    var errors := verify_passage(data,"gate_north")
    if world.has_node("hader_sperre"):errors+=barrier_test(data)
    if OS.get_cmdline_user_args().is_empty():
        quit(int(errors>0))
        return
    light_court()
    var sun := (world.get_child(0) as WorldEnvironment).get_node("Sun") as DirectionalLight3D
    sun.rotation_degrees=Vector3(-39.,72.,0.)
    await view(gate,"town",Vector3(-3.2,1.65,26.8),Vector3(0,10.22,-1.2),48.)
    await view(gate,"rear",Vector3(-6.,12.8,11.),Vector3(0,14.55,0),47.)
    await view(gate,"keeper",Vector3(-3.2,1.65,8.8),Vector3(2.,3.54,0),52.)
    var wall: Dictionary = data.items.filter(func(r: Dictionary) -> bool: return r.asset=="CurtainWest")[0]
    var u: Array = wall.stations[-2]
    var v: Array = wall.stations[-1]
    var forward := Vector3(v[0]-u[0],0,v[1]-u[1]).normalized()
    var threshold := Vector3(v[0],v[2]+5.79,v[1])-Vector3.UP.cross(forward)*.46
    camera.position=threshold-forward*4.85+Vector3.UP*.60
    camera.look_at(threshold)
    await snap("walk",55.)
    sun.rotation_degrees=Vector3(-38.,-46.,0.)
    await view(gate,"long",Vector3(1.,2.81,-46.5),Vector3(.1,9.7,-9.),43.)
    await view(gate,"bridge",Vector3(2.84,1.86,-24.95),Vector3(.05,8.35,-7.),61.)
    await view(gate,"field",Vector3(-9.,3.12,-36.),Vector3(.05,8.12,-8.),46.)
    await view(gate,"barrel",Vector3(-.06,1.82,-13.6),Vector3(.61,3.07,-6.8),61.)
    await view(gate,"jamb",Vector3(1.43,1.98,-9.6),Vector3(2.42,2.06,-7.),62.)
    await view(gate,"vault",Vector3(.14,1.78,-2.7),Vector3(1.,2.15,-7.),64.)
    await view(gate,"x",Vector3(3.,14.13,-17.5),Vector3(.13,14.33,-7.),39.)
    await view(gate,"coat",Vector3(-3.42,10.05,-11.5),Vector3(-.12,11.31,-7.),61.)
    await view(gate,"lever",Vector3(5.5,2.39,-28.),Vector3(1.,1.93,-25.5),49.)
    await view(gate,"deck",Vector3(1.54,1.99,-10.3),Vector3(1.84,1.71,-18.68),65.)
    await view(gate,"approach",Vector3(6.54,1.87,-35.),Vector3(.14,9.52,-5.7),46.)
    await view(gate,"gable",Vector3(-18.05,15.92,-6.7),Vector3(-4.2,16.76,-4.32),48.)
    await view(gate,"post",Vector3(-.85,1.83,-26.85),Vector3(1.,1.15,-25.45),57.)
    if world.has_node("hader_sperre"):
        var lever := world.get_node("hader_sperre") as Node3D
        await view(lever,"pivot",Vector3(-3.39,1.58,-1.34),Vector3(-2.08,1.07,0),57.)
        await view(lever,"boom",Vector3(-3.49,1.82,-5.7),Vector3(.1,2.4,-.01),60.)
        await view(lever,"foothold",Vector3(-3.68,1.94,1.93),Vector3(-1.81,.06,0),49.)
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    for shot in [["merian",-119.,14.,30.,0.,10.],["north",-16.,19.,36.,-1.6,6.65]]:
        camera.size=shot[3]
        var e := deg_to_rad(shot[2])
        var a := deg_to_rad(shot[1])
        var direction := Vector3(sin(a)*cos(e),sin(e),-cos(a)*cos(e))
        var target := Vector3(0,0,-4.5)+Basis.looking_at(-direction)*Vector3(shot[4],shot[5],0.)
        await view(gate,shot[0],target+direction*82.,target,60.)
    camera.size=26.
    for side in 4:
        var target := Vector3(0,11,-3.5)
        var direction := Vector3.BACK.rotated(Vector3.UP,side*PI/2.)
        await view(gate,"face"+str(side),target+direction*82.,target,60.)
    # По направлению со склона Ketterberg. Угол места в источнике неизвестен.
    var from_hill := gate.to_local(Vector3(180,63,-875))
    camera.size=26.
    await view(gate,"hill",from_hill.normalized()*82.+Vector3(0,11,-3.5),Vector3(0,11,-3.5),60.)
    camera.projection=Camera3D.PROJECTION_PERSPECTIVE
    sun.rotation_degrees=Vector3(-26.,-97.,0.)
    for lod in [1,2,0]:
        for obj: String in ["gate_north","hader_sperre","hadertor_steg"]:
            if not world.has_node(obj):continue
            for part: MeshInstance3D in world.get_node(obj).find_children("*","MeshInstance3D",true,false):
                part.visible=part.name.ends_with("LOD"+str(lod))
        await view(gate,"distant"+str(lod),Vector3(17.,4.6,-40.),Vector3(0,7.6,-14.),48.)
    sun.rotation_degrees=Vector3(-36.,-47.,0.)
    await view(gate,"eye",Vector3(2.93,1.85,-25.15),Vector3(-.5,6.18,-6.8),75.)
    camera.fov=65.
    for i in 121:
        var t := 30.-.275*i
        camera.position=floor_hit(path(t)).position+Vector3.UP*1.65
        camera.look_at(gate.to_global(path(t-6.))+Vector3.UP*(camera.position.y-gate.position.y+.83))
        await RenderingServer.frame_post_draw
        if i%10==0:
            var im := root.get_texture().get_image()
            im.resize(384,240)
            im.save_jpg(OS.get_cmdline_user_args()[0]+"/move%03d.jpg"%i)
    quit(int(errors>0))
