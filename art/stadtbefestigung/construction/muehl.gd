extends "res://torzwinger.gd"


# Западная стена с поворотом. Лестница на третьем с конца пролёте к югу,
# на северном прясле идём по настилу до и после поворота.
func walk(row: Dictionary) -> int:
    var points: Array[Vector3] = []
    var length: float = row.length_m
    if row.asset=="WestSued":
        var u := length*(1.-2.5/roundf(length/2.45))
        points.append(mark(row,u-6.49,-1.90,1.10))
        points.append(mark(row,u-.58,-1.90,5.84))
        points.append(mark(row,u,-1.90,5.74))
        points.append(mark(row,u,-.46,5.74))
        points.append(mark(row,.58,-.46,5.74))
        points.append(mark(row,length-.58,-.46,5.74))
    else:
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
                    if errors<3:print(row.id," ход ",p," ",i," ",j)
                    errors+=1
                count+=1
    print(row.id," ход ",count," ошибок ",errors)
    return errors


func run() -> void:
    var data := await load_layout()
    var errors := verify_passage(data,"gate_west")
    if OS.get_cmdline_user_args().is_empty():
        quit(int(errors>0))
        return
    light_court()
    var sun := (world.get_child(0) as WorldEnvironment).get_node("Sun") as DirectionalLight3D
    sun.rotation_degrees=Vector3(-39.,72.,0.)
    await view(gate,"town",Vector3(2.,1.65,24.5),Vector3(0,10.22,-1.2),56.)
    await view(gate,"rear",Vector3(-2.,12.8,11.),Vector3(0,12.95,0),67.)
    await view(gate,"keeper",Vector3(1.,1.65,7.8),Vector3(0,3.54,0),58.)
    var south: Dictionary = data.items.filter(func(r: Dictionary) -> bool: return r.asset=="WestSued")[0]
    camera.position=mark(south,12.85,-.46,6.37)
    camera.look_at(gate.to_global(Vector3(-3.85,5.87,-2.62)))
    await snap("walk",58.)
    sun.rotation_degrees=Vector3(-38.,-46.,0.)
    await view(gate,"bridge",Vector3(.88,2.16,-25.5),Vector3(.05,8.35,-8.),61.)
    await view(gate,"field",Vector3(-11.,3.12,-36.),Vector3(.05,8.12,-8.),49.)
    await view(gate,"barrel",Vector3(-.06,2.03,-15.5),Vector3(.61,3.07,-9.),65.)
    await view(gate,"jamb",Vector3(1.43,1.98,-12.6),Vector3(2.42,2.06,-10.51),62.)
    await view(gate,"vault",Vector3(.14,1.78,-5.7),Vector3(1.,2.15,-11.),64.)
    await view(gate,"x",Vector3(3.,14.13,-17.5),Vector3(.13,14.33,-8.),39.)
    await view(gate,"dormer",Vector3(-4.42,19.65,-13.1),Vector3(.12,17.41,-6.84),45.)
    await view(gate,"lean",Vector3(8.7,7.39,-14.13),Vector3(.78,4.52,-9.6),51.)
    await view(gate,"deck",Vector3(1.94,1.99,-10.3),Vector3(.84,1.71,-18.68),65.)
    await view(gate,"approach",Vector3(.80,2.38,-33.5),Vector3(.14,9.52,-5.7),46.)
    await view(gate,"gable",Vector3(-18.05,15.92,-6.7),Vector3(-4.2,15.56,-4.32),42.)
    await view(gate,"roof",Vector3(.18,2.39,-12.1),Vector3(1.02,4.52,-10.65),63.)
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.size=26.
    var e := deg_to_rad(14.)
    var a := deg_to_rad(-24.)
    var direction := Vector3(sin(a)*cos(e),sin(e),-cos(a)*cos(e))
    var target := Vector3(.8,0,-4.5)+Basis.looking_at(-direction)*Vector3(.6,9.2,0.)
    await view(gate,"merian",target+direction*82.,target,60.)
    camera.projection=Camera3D.PROJECTION_PERSPECTIVE
    sun.rotation_degrees=Vector3(-26.,-97.,0.)
    for lod in [1,2,0]:
        for obj: String in ["gate_west","gate_west_foregate","muehlwehrtor_steg"]:
            for part: MeshInstance3D in world.get_node(obj).find_children("*","MeshInstance3D",true,false):
                part.visible=part.name.ends_with("LOD"+str(lod))
        await view(gate,"distant"+str(lod),Vector3(17.,4.6,-40.),Vector3(0,7.6,-14.),48.)
    camera.fov=65.
    for i in 121:
        var t := 27.-.25*i
        camera.position=floor_hit(path(t)).position+Vector3.UP*1.65
        camera.look_at(gate.to_global(path(t-6.))+Vector3.UP*(camera.position.y-gate.position.y+.83))
        await RenderingServer.frame_post_draw
        if i%10==0:
            var im := root.get_texture().get_image()
            im.resize(384,240)
            im.save_jpg(OS.get_cmdline_user_args()[0]+"/move%03d.jpg"%i)
    quit(int(errors>0))
