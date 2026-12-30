extends "res://torzwinger.gd"

# Повторяем ориентированные коробки city.scatter. Во дворе остаётся настоящий trimesh.
func mount(data: Dictionary) -> void:
    for row: Dictionary in data.items:
        if row.kind!="prop" or not row.get("collision",true): continue
        var root_obj := world.get_node(row.id) as Node3D
        for mesh: MeshInstance3D in root_obj.find_children("*","MeshInstance3D",true,false):
            if not mesh.name.begins_with("COL_"): continue
            for body in mesh.get_children():
                if body is StaticBody3D: body.free()
            var rigid := StaticBody3D.new()
            var collider := CollisionShape3D.new()
            var bounds := mesh.get_aabb()
            var box := BoxShape3D.new()
            box.size=bounds.size
            collider.shape=box
            collider.position=bounds.get_center()
            rigid.add_child(collider)
            mesh.add_child(rigid)
    await physics_frame
    await physics_frame


func xyz(point: Array) -> Vector3:
    return Vector3(point[0],point[2],point[1])


func patrol(track: Array,reverse: bool) -> int:
    var player := CapsuleShape3D.new()
    player.radius=.31
    player.height=1.85
    var shape := PhysicsShapeQueryParameters3D.new()
    shape.shape=player
    var previous := Vector3.ZERO
    var errors := 0
    var step := 0.
    for j in track.size():
        var index := track.size()-1-j if reverse else j
        var p := xyz(track[index])
        var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*.48,p-Vector3.UP*.4))
        if hit.is_empty():
            errors+=1
            continue
        var at: Vector3 = hit.position+Vector3.UP*.975
        shape.transform=Transform3D(Basis.IDENTITY,at if j==0 else previous)
        shape.motion=Vector3.ZERO if j==0 else at-previous
        if j: step=maxf(step,absf(at.y-previous.y))
        if not space.intersect_shape(shape,1).is_empty() or space.cast_motion(shape)[0]<.999:
            if errors<4:print("Помеха на тропе ",index," ",at," ",space.intersect_shape(shape,1))
            errors+=1
        previous=at
    print("Тропа ",reverse," позиций ",track.size()," скачок ",step," ошибок ",errors)
    return errors+int(step>.05)


func ends(track: Array) -> int:
    var errors:=0
    var cart:=BoxShape3D.new()
    cart.size=Vector3(1.05,1.8,1.88)
    var q:=PhysicsShapeQueryParameters3D.new()
    q.shape=cart
    q.transform=gate.global_transform*Transform3D(Basis.IDENTITY,Vector3(-9.55,1.55,-5.80))
    if space.intersect_shape(q,1).is_empty():errors+=1
    var p:=xyz(track[-1])+Vector3.UP
    var up:=world.get_node("zwinger_13") as Node3D
    var hit:=space.intersect_ray(PhysicsRayQueryParameters3D.create(p,up.position+Vector3.UP+up.basis.z))
    if hit.is_empty() or not up.is_ancestor_of(hit.collider):errors+=1
    print("Воз и глухой торец, ошибок ",errors)
    return errors


func run() -> void:
    var data:=await load_layout()
    await mount(data)
    var court:=data.duplicate(false)
    court.items=data.items.filter(func(r: Dictionary):return r.id in ["curtain_oberost","curtain_oberwest","oberes_tor_steg"])
    var errors:=verify_passage(court,"gate_south")
    var track: Array=data.track
    for reverse in [false,true]:errors+=patrol(track,reverse)
    errors+=ends(track)
    print("D44 итог ",errors)
    if OS.get_cmdline_user_args().is_empty():
        quit(int(errors>0))
        return
    light_court()
    var wall:=world.get_node("zwinger_01") as Node3D
    # В локальных осях секции -Z в сторону города. Начало в середине пролёта.
    await view(gate,"road",Vector3(-3.1,3.54,-53.),Vector3(-14.,7.1,-13.),49.)
    await view(gate,"south",Vector3(-6.48,3.54,-51.),Vector3(-10.,7.14,-11.2),52.)
    await view(gate,"roadside",Vector3(-12.2,3.9,-41.),Vector3(-14.,6.22,-8.4),56.)
    await view(gate,"wicket",Vector3(-5.61,2.1,-6.83),Vector3(-9.49,1.83,-5.73),54.)
    await view(wall,"passage",Vector3(-1.,1.56,-3.22),Vector3(-14.,1.43,-3.11),61.)
    await view(wall,"bed",Vector3(-4.65,1.52,-3.51),Vector3(-10.,.83,-1.89),59.)
    await view(wall,"sun",Vector3(10.,1.84,-3.18),Vector3(-13.5,2.77,-2.62),54.)
    await view(wall,"step",Vector3(-11.5,1.43,-3.42),Vector3(-14.18,1.23,-3.31),56.)
    await view(wall,"patch",Vector3(-6.48,1.41,-2.36),Vector3(-3.94,1.22,-.38),56.)
    await view(wall,"outside",Vector3(4.,2.,11.),Vector3(-10.,2.99,0),57.)
    await view(wall,"verge",Vector3(-8.,1.83,16.),Vector3(14.,2.74,0),45.)
    await view(wall,"field",Vector3(-8.1,1.44,.95),Vector3(6.,1.95,.2),59.)
    await view(wall,"joint",Vector3(-12.2,1.41,-2.3),Vector3(-14.97,1.17,-3.17),62.)
    await view(wall,"east",Vector3(-12.65,1.35,-3.1),Vector3(14.,1.86,-3.22),56.)
    for row: Dictionary in data.items:
        if row.id!="curtain_oberost":continue
        camera.position=mark(row,5.46,.75,6.21)
        camera.look_at(wall.to_global(Vector3(.5,.42,-.19)))
        await snap("walk",58.)
        camera.position=mark(row,6.17,.82,6.27)
        camera.look_at(wall.to_global(Vector3(-7.3,.52,-1.34)))
        await snap("above",57.)
    var east:=world.get_node("zwinger_13") as Node3D
    await view(east,"turn",Vector3(0,1.93,-6.3),Vector3(-.84,1.25,0),61.)
    await view(east,"bank",Vector3(-9.,9.85,8.5),Vector3(-1.,1.,-.66),55.)
    var middle:=world.get_node("zwinger_07") as Node3D
    await view(middle,"middle",Vector3(-13.,1.8,-3.22),Vector3(14.,2.36,-2.27),55.)
    await view(middle,"ditch",Vector3(-5.,2.97,16.),Vector3(13.,2.63,0.),53.)
    camera.fov=65.
    for j in 145:
        var index:=roundi(j*float(track.size()-1)/144.)
        camera.position=xyz(track[index])+Vector3.UP*1.65
        camera.look_at(xyz(track[mini(index+103,track.size()-1)])+Vector3.UP*1.58 if j<144 else east.position+Vector3.UP)
        await RenderingServer.frame_post_draw
        if j%12==0:
            var im:=root.get_texture().get_image()
            im.resize(416,260)
            im.save_jpg(OS.get_cmdline_user_args()[0]+"/move%03d.jpg"%j)
    quit(int(errors>0))
