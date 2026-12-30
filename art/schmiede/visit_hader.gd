extends "res://visit_shop.gd"

# Маршрут идёт с улицы в боковой двор, затем к пекарю. На обоих концах
# оставляем окружающие дома и расстановку прочих мастеров.
func inspect(studio,job: Dictionary, sun: DirectionalLight3D) -> void:
    show=studio
    for key in show.plots:
        show.models[show.plots[key].previous].hide()
    preload("res://smoke.gd").attach(show.models["Bakehouse"])
    add_body(show.models["Boden_Stadt"],true)
    var parked: Array[MeshInstance3D]=[]
    for row in job.rows:
        var key:String=row.asset
        for mesh in show.models[key].get_children():
            if not mesh.name.begins_with("COL_"):continue
            if row.has("scatter"):
                for point in row.scatter:
                    if Vector2(point[0]-15.,point[1]+205.).length()>12:continue
                    add_body(mesh,false)
                    var scale:=float(point[4])
                    var basis:=Basis(Vector3.UP,deg_to_rad(point[3])).scaled(Vector3.ONE*scale)
                    colliders.back().transform=Transform3D(basis,Vector3(point[0],point[2],point[1]))
                continue
            if key.begins_with("Gear_Wagon") or key.begins_with("Gear_Leiter"):
                parked.append(mesh)
            else:
                add_body(mesh,key.begins_with("Film"))
    await show.physics_frame
    if not lane(false) or not turn():
        show.quit(1)
        return
    for vehicle in parked:add_body(vehicle,false)
    await show.physics_frame
    if parked.size()!=2 or not lane(true):
        show.quit(1)
        return
    for body in colliders:body.queue_free()
    for hour in ["11","18"]:
        sun.look_at(-show.vec(job.sun[hour]))
        await shot("Wagoner",hour,Vector3(-4.83,1.76,10.32),Vector3(-.2,4.76,-.34),54,Vector2i(1496,1360))
        await shot("Wagoner","Work"+hour,Vector3(-.22,1.67,4.63),Vector3(1.81,1.42,.34),43)
        await shot("Bakehouse",hour,Vector3(-3.92,1.68,9.21),Vector3(-.18,4.34,-.67),59,Vector2i(1392,1470))
        await shot("Bakehouse","Work"+hour,Vector3(-1.45,1.55,4.86),Vector3(.34,1.45,.31),42)
        await show.shot("WagonerYard"+hour,Vector3(15.91,.73,-197.12),Vector3(16.79,.65,-205.6),58)
        if hour=="11":
            await show.shot("WagonerGate",Vector3(12.04,.71,-204.3),Vector3(19.44,2.4,-210.58),65)
            await show.shot("WagonerPlan",Vector3(15.6,15.2,-201.5),Vector3(16.,0.,-205.53),59)
            await shot("Wagoner","Trough",Vector3(3.35,1.12,2.714),Vector3(1.9,1.15,.24),53)
            await shot("Bakehouse","Oven",Vector3(-.54,1.37,2.686),Vector3(.12,1.17,.23),40)
            await shot("Bakehouse","Wood",Vector3(-3.86,1.66,3.825),Vector3(-2.87,1.58,-1.02),48)
            await shot("Bakehouse","Counter",Vector3(.26,1.79,3.1),Vector3(1.50,1.24,.61),44)
            await shot("Bakehouse","Chimney",Vector3(-3.18,10.83,4.89),Vector3(0,8.94,-1.6),50)
    await show.inspect_models(sun)

func lane(occupied:bool) -> bool:
    var obj:Node3D=show.models["Wagoner"]
    var pts:Array=show.plots.Wagoner.drive.path
    var a:=Vector3(pts[0][0],0.,pts[0][1])
    var b:=Vector3(pts[1][0],0.,pts[1][1])
    var direction:=(b-a).normalized()
    var length:=9. if occupied else a.distance_to(b)
    var space:=obj.get_world_3d().direct_space_state
    var box:=BoxShape3D.new()
    box.size=Vector3(2.8,1.97,3.58)
    var test:=PhysicsShapeQueryParameters3D.new()
    test.shape=box
    test.collision_mask=2
    var capsule:=CapsuleShape3D.new()
    capsule.height=1.78
    capsule.radius=.31
    var count:=ceili(length/.025)
    var delta:=length/count
    # Весь след воза в пределах указанного отрезка, включая торцы.
    for sign_dir in [1,-1]:
        for sample in count+1:
            var i:int=sample if sign_dir>0 else count-sample
            var point:=a+direction*i*delta
            var ray:=PhysicsRayQueryParameters3D.create(point+Vector3.UP*2.,point-Vector3.UP*3.,1)
            var hit:=space.intersect_ray(ray)
            if hit.is_empty():
                push_error("Земля пропала "+str(point))
                return false
            point.y=hit.position.y
            test.shape=capsule
            test.transform=Transform3D(Basis.IDENTITY,point+Vector3.UP*.92)
            if not space.intersect_shape(test,1).is_empty():
                push_error("Капсула во дворе "+str(point))
                return false
            var mid:=point+direction*(clampf(i*delta,1.79,length-1.79)-i*delta)
            test.shape=box
            test.transform=Transform3D(Basis.looking_at(direction*sign_dir),mid+Vector3.UP*1.10)
            if not space.intersect_shape(test,1).is_empty():
                push_error("Занят въезд "+str(mid))
                return false
    print("PASS Wagoner lane ",length,"m, capsule and 2.80 x 3.58, parked ",occupied," samples each way ",count+1)
    return true

func turn() -> bool:
    var stream:=FileAccess.open("res://turn.txt",FileAccess.READ)
    var obj: Node3D=show.models["Wagoner"]
    var space:=obj.get_world_3d().direct_space_state
    var lengths:=[3.582,1.192,3.379]
    var shapes:Array[BoxShape3D]=[]
    for i in 3:
        var box:=BoxShape3D.new()
        box.size=Vector3(lengths[i],1.96 if i==0 else .88,2.06 if i<2 else .96)
        shapes.append(box)
    var test:=PhysicsShapeQueryParameters3D.new()
    test.collision_mask=2
    var count:=0
    while not stream.eof_reached():
        var row:=stream.get_csv_line()
        if row.size()<4:break
        var rear:=Vector3(float(row[0]),0.,float(row[1]))
        var ray:=PhysicsRayQueryParameters3D.create(rear+Vector3.UP*2.,rear-Vector3.UP*3.,1)
        var hit:=space.intersect_ray(ray)
        if hit.is_empty():
            push_error("Разворот без грунта "+str(rear))
            return false
        rear.y=hit.position.y
        var heading:=-deg_to_rad(float(row[2]))
        var along:=Basis(Vector3.UP,heading)
        var axle:=Basis(Vector3.UP,heading-deg_to_rad(float(row[3])))
        var pivot:=rear+along.x*2.24
        var centers:=[rear+along.x*1.12+Vector3.UP*1.10,pivot+Vector3.UP*.60,pivot+axle.x*1.6895+Vector3.UP*.64]
        for i in 3:
            test.shape=shapes[i]
            test.transform=Transform3D(along if i==0 else axle,centers[i])
            if not space.intersect_shape(test,1).is_empty():
                push_error("Разворот "+str(count)+" часть "+str(i)+" у "+str(centers[i]))
                return false
        count+=1
    print("PASS Wagoner turn: ",count," positions with pole, both parking places free")
    return count>10000
