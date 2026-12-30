extends "res://core_walk.gd"
## Лист 58. Высоты от пола двора. Наклонный COL под ступенями.
const PORTAL := Vector3(222.18575,2.4665,-44.63488)
const BELL := Vector3(225.17674,23.30,-45.6213)
const A := Vector3(235.55,2.4665,-25.5)
const D := Vector3(-.09360431,0,-.99560948)
const N := Vector3(-.99560948,0,.09360431)

func where(x:float,y:float,h:float) -> Vector3:
    return A+x*D+y*N+Vector3.UP*h

func ray(p:Vector3,t:Vector3) -> Dictionary:
    return space.intersect_ray(PhysicsRayQueryParameters3D.create(p,t,1,[world.walker.get_rid()]))

func segments(points:Array,steps:bool,tag:String) -> void:
    var cap := CapsuleShape3D.new()
    cap.radius=.34
    cap.height=1.80
    var q:=PhysicsShapeQueryParameters3D.new()
    q.shape=cap
    q.exclude=[world.walker.get_rid()]
    var count:=0
    var misses:=0
    var worst:=0.
    for j in points.size()-1:
        var a:Vector3=points[j]
        var b:Vector3=points[j+1]
        var k:=ceili(a.distance_to(b)/.05)
        for i in k+1:
            var p:=a.lerp(b,float(i)/k)
            var hit:=ray(p+Vector3.UP*.31,p-Vector3.UP*.28)
            if hit.is_empty():
                if misses<3:
                    print("Нет пола ",p)
                misses+=1
                continue
            worst=maxf(worst,absf(hit.position.y-p.y))
            q.transform=Transform3D(Basis(),p+Vector3.UP*(.99 if steps else .95))
            var collisions:=space.intersect_shape(q,1)
            if not collisions.is_empty():
                if misses<3:
                    print("Капсула ",p," ",collisions[0].collider.get_path())
                misses+=1
            if count%7==0:
                cam.position=p+Vector3.UP*1.65
                cam.look_at(cam.position+(b-a).normalized()+Vector3.UP*.042)
                await RenderingServer.frame_post_draw
            count+=1
    print(tag," положений ",count,", ошибок ",misses,", отклонение пола ",worst)
    if misses or worst>.02:
        failed+=1

func climb() -> void:
    var player=world.walker
    player.place(where(1.35,3.,.01),0.)
    var was_up:=false
    for target in [where(9.4,3.,4.72),where(9.4,1.39,4.72),where(13.,1.39,4.72),
                   where(9.4,1.39,4.72),where(9.4,3.,4.72),where(1.35,3.,0.)]:
        var arrived:=false
        for i in 480:
            await physics_frame
            var delta:Vector3=target-player.global_position
            if Vector2(delta.x,delta.z).length()<.09:
                arrived=absf(delta.y)<.13
                break
            var direction:=Vector3(delta.x,0,delta.z).normalized()
            player.step(direction,false,1./60.)
            cam.position=player.global_position+Vector3.UP*1.65
            cam.look_at(cam.position+direction)
        print("Walker ",target," -> ",player.global_position," ",arrived)
        if not arrived:
            for i in player.get_slide_collision_count():
                var hit=player.get_slide_collision(i)
                print("Упор ",hit.get_collider().get_path(),hit.get_position(),hit.get_normal())
            failed+=1
            return
        if player.global_position.y>7.1:
            was_up=true
    if not was_up:
        failed+=1

func inspect() -> void:
    await setup_day()
    var c:=Vector3(200.,4.1165,-33.)
    var b:=Vector3(262.,2.384812,-30.)
    assert(absf(c.y-floor_at(c)-1.65)<.001 and absf(b.y-floor_at(b)-1.65)<.001)
    await photo("court_after",c,Vector3(223.,9.,-40.8),53.)
    await photo("moat_after",b,Vector3(239.,7.7,-42.),59.)
    await photo("portal",Vector3(217.,4.1165,-44.86),PORTAL+Vector3.UP*1.92,53.)
    await photo("walk",Vector3(223.25,4.1165,-32.24),where(6.7,1.9,3.04),47.)
    await photo("joint",Vector3(214.4,4.1165,-50.34),Vector3(219.5,8.,-52.97),67.)
    await photo("deck",where(14.,1.41,6.37),where(7.,1.65,5.51),63.)
    await photo("landing",Vector3(227.,4.1165,-39.15),where(6.7,2.1,2.91),52.)
    await photo("outlet",Vector3(242.46,10.96,-62.87),Vector3(239.,8.44,-59.4),42.)
    await photo("filled",Vector3(231.9,9.55,-37.32),Vector3(230.55,9.,-42.12),56.)
    await photo("moat_top",Vector3(247.,11.1,-28.),Vector3(233.,10.,-46.),42.)
    await photo("gutter",Vector3(215.,11.95,-51.),Vector3(220.,8.93,-53.07),32.)
    for x in [30,75,80,85,90,95,100]:
        var eye:=Vector3(x,0.,-3.3 if x==30 else -2.-.214*(x-75))
        eye.y=floor_at(eye)+1.65
        var center:=BELL-Vector3.UP*7.7
        await photo("road"+str(x),eye,center,22.)
    await photo("bell",Vector3(210.,6.36,-33.5),BELL-Vector3.UP*1.,19.)
    await drive()
    var s:=Vector3.UP*2.4665
    await segments([s+Vector3(216.,0,-53.),s+Vector3(218.,0,-48.),
        s+Vector3(221.138,0,-44.299),s+Vector3(221.4,0,-39.),
        s+Vector3(224.4,0,-36.),s+Vector3(229.,0,-36.),
        s+Vector3(230.,0,-27.),where(1.2,3.,0.)],false,"Двор")
    await segments([where(1.2,3.,0.),where(2.10,3.,0.),where(8.7,3.,4.72),
        where(9.4,3.,4.72),where(9.4,1.39,4.72),where(16.2,1.39,4.72),
        where(.2,1.39,4.72),s+Vector3(232.,4.72,-20.)],true,"Лестница и ход")
    var shots:=0
    for y in range(5):
        for i in range(-5,6):
            var p:=PORTAL+Vector3.UP*(.31+.476*y)+Vector3(-.30514,0,-.9523)*(.163*i)
            var hit:=ray(p+Vector3(-3.,0.,.96),p+Vector3(1.,0.,-.32))
            if hit.get("collider")==world.city.roots.schlosskapelle.get_node("Solid"):
                shots+=1
    print("Закрытая створка ",shots,"/55")
    if shots!=55:
        failed+=1
    await climb()
    print("Ошибок ",failed)
    quit(1 if failed else 0)
