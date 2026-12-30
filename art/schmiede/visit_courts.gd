extends "res://visit_shop.gd"

# Одна траектория камеры для макета и сборки. Во двор возвращается
# малый пресс, на улице остаются только две бочки и обруч.
func street(era:String,job:Dictionary) -> void:
    for key in show.plots:
        show.models[show.plots[key].previous].visible=era=="Before"
        show.models[key].visible=era=="After"
    for row:Dictionary in job.rows:
        if row.has("earlier"):
            var site:Array=row.earlier if era=="Before" else row.origin
            show.models[row.asset].position=Vector3(site[0],site[2],site[1])
    for key in show.plots:
        var vantage:Vector3={
            "Vintner":Vector3(-6.14,1.65,8.14),"Brewer":Vector3(6.65,1.65,8.54),
            "Tanner":Vector3(6.82,1.65,11.31),"Weaver":Vector3(-6.8,1.65,8.92)
        }[key]
        await shot(key,era,vantage,Vector3(.0,4.67,-.84),66,Vector2i(1776,1000))


func inspect(studio,job:Dictionary,sun:DirectionalLight3D) -> void:
    show=studio
    sun.look_at(-show.vec(job.sun["11"]))
    for era in ["Before","After"]:
        await street(era,job)
    if show.plots.has("Vintner"):
        preload("res://smoke.gd").attach(show.models["Brewer"])
        add_body(show.models["Boden_Stadt"],true)
        for k:String in show.models:
            if show.plots.has(k) or k.begins_with("Gear_") or k.begins_with("Film"):
                for part in show.models[k].get_children():
                    if part.name.begins_with("COL_"):
                        add_body(part,k.begins_with("Film"))
        await show.physics_frame
        if not drive("Vintner",false):
            show.quit(1)
            return
        for body in colliders:body.queue_free()
    elif not await to_wachbach():
        show.quit(1)
        return
    for hour in ["11","18"]:
        sun.look_at(-show.vec(job.sun[hour]))
        for key in show.plots:
            var eye:Vector3={
                "Vintner":Vector3(-2.87,1.65,8.31),"Brewer":Vector3(1.94,1.65,7.33),
                "Tanner":Vector3(4.36,1.65,10.79),"Weaver":Vector3(-2.97,1.65,8.41)
            }[key]
            await shot(key,hour,eye,Vector3(.0,4.74,-.93),67,Vector2i(1512,1400))
            await shot(key,"Work"+hour,Vector3(-1.648,1.66,6.11),Vector3(.12,1.54,.15),36)
        if show.plots.has("Vintner"):
            await shot("Vintner","Cellar"+hour,Vector3(-1.52,1.64,3.98),Vector3(-2.844,1.32,.08),46)
            await shot("Vintner","Vine"+hour,Vector3(1.01,1.65,3.71),Vector3(2.62,1.94,.09),52)
            await shot("Vintner","Press"+hour,Vector3(-1.23,1.65,-13.7),Vector3(1.82,1.25,-11.68),50)
            await shot("Vintner","Lane"+hour,Vector3(.05,1.65,2.4),Vector3(-.69,1.38,-9.6),64)
            await shot("Brewer","Copper"+hour,Vector3(1.443,1.65,3.73),Vector3(1.836,1.269,.0),44)
            await shot("Brewer","Wreath"+hour,Vector3(.9,1.65,4.28),Vector3(-.73,1.62,.08),48)
        else:
            await shot("Tanner","Frame"+hour,Vector3(.07,1.65,3.86),Vector3(1.798,1.12,.1),44)
            await shot("Tanner","Loft"+hour,Vector3(2.18,4.54,5.98),Vector3(0,6.944,-.16),34)
            await shot("Weaver","Cloth"+hour,Vector3(-2.82,1.65,4.87),Vector3(-1.235,1.382,.25),43)
            await shot("Weaver","Light"+hour,Vector3(.74,1.65,2.91),Vector3(-1.634,1.94,.26),31)
    # Линейка силуэтов на одной дистанции. На реальных улицах
    # в тридцати метрах перед фасадом уже стоит другой ряд.
    for obj in show.models.values():obj.visible=false
    for key in show.plots:
        var target:Node3D=show.models[key]
        target.visible=true
        show.level(target,1)
        await shot(key,"Thirty",Vector3(0,1.65,30),Vector3(0,5.63,0),25.,Vector2i(890,960))
        target.visible=false
    await show.inspect_models(sun)


# Чаны остаются за городской стеной. Здесь проверяем выход от дома,
# западные ворота и настил моста до внешнего берега.
func to_wachbach() -> bool:
    var house:Node3D=show.models.Tanner
    add_body(show.models["Boden_Stadt"],true)
    for k:String in show.models:
        if k.begins_with("Haus_") and show.models[k].visible:
            add_body(show.models[k],false)
        for part in show.models[k].get_children():
            if part is MeshInstance3D and part.name.begins_with("COL_"):
                add_body(part,k in ["FilmMuehlwehr","Muehlwehrsteg"])
    await show.physics_frame
    var path:=[house.to_global(Vector3(-.63,0.,.616)),Vector3(-223.4,0.,-37.6),
        Vector3(-224.17,0.,-19.83),Vector3(-223.1,0.,-6.02),Vector3(-222.067,0.,-1.06),
        Vector3(-229.064209,0.,2.818357),Vector3(-238.49712,0.,8.047103),Vector3(-251.397761,0.,15.198045)]
    var capsule:=CapsuleShape3D.new()
    capsule.radius=.31
    capsule.height=1.78
    var hull:=CollisionShape3D.new()
    hull.shape=capsule
    hull.position.y=.89
    var body:=CharacterBody3D.new()
    body.add_child(hull)
    show.stage.add_child(body)
    body.collision_mask=3
    body.floor_snap_length=.24
    body.floor_max_angle=.802851
    body.floor_constant_speed=true
    var space:=house.get_world_3d().direct_space_state
    var length:=0.
    for direction in [1,-1]:
        var start:Vector3=path.front()
        var ray:=PhysicsRayQueryParameters3D.create(start+Vector3.UP*2.,start-Vector3.UP,1)
        var hit:=space.intersect_ray(ray)
        if hit.is_empty():
            push_error("No ground at "+str(start))
            return false
        body.position=hit.position+Vector3.UP*.021
        for i in range(1,path.size()):
            var dest:Vector3=path[i]
            var delta:Vector3=dest-path[i-1]
            delta.y=0
            if direction==1:length+=delta.length()
            var steps:=ceili(delta.length()/.047)
            for j in steps:
                body.velocity=delta/steps/show.stage.get_physics_process_delta_time()+Vector3.DOWN*.86
                body.move_and_slide()
                if body.is_on_wall() or (j>4 and not body.is_on_floor()):
                    push_error("Tanner blockage "+str(body.position)+" direction "+str(direction))
                    return false
            if Vector2(body.position.x-dest.x,body.position.z-dest.z).length()>.18:
                push_error("Tanner drift "+str(body.position)+" at "+str(dest))
                return false
        path.reverse()
    print("PASS Tanner to Muehlwehrsteg %.2f m each way" % length)
    body.queue_free()
    for c in colliders:c.queue_free()
    return true
