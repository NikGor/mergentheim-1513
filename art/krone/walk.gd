extends "res://tests/city.gd"
## Местная ось Z движка идёт к рынку. Маршрут идёт с рынка к дальнему засову.
const MIDDLE := -2.035
const CART := Vector3(2.06,2.075,6.238)
const SKEW := .01755

func _initialize() -> void:
    if OS.get_cmdline_user_args().has("motion"):
        travel.call_deferred()
    else:
        super._initialize()

func travel() -> void:
    world=(load("res://world/market_lane.tscn") as PackedScene).instantiate() as World
    world.get_node("Walker").automated=true
    root.add_child(world)
    await physics_frame
    await physics_frame
    space=world.get_world_3d().direct_space_state
    var node: Node3D=world.city.roots["house_196_436"]
    var player=world.walker
    for run in [false,true]:
        for x in [MIDDLE,.32]:
            var a:=node.to_global(Vector3(x-7*SKEW,0,7))
            var end:=13.2 if x==MIDDLE else -.367
            var b:=node.to_global(Vector3(x+end*SKEW,0,-end))
            for backwards in [false,true]:
                var start:=b if backwards else a
                var goal:=a if backwards else b
                var here: Vector3=ray(start+Vector3.UP,start-Vector3.UP).position
                player.position=here+Vector3.UP*.004
                player.velocity=Vector3.ZERO
                var air:=0
                var jump:=0.
                var dt:=1./Engine.physics_ticks_per_second
                var steps:=0
                for j in 8:
                    await physics_frame
                    player.step(Vector3.ZERO,false,dt)
                for i in range(1000):
                    var aim: Vector3=goal-player.position
                    aim.y=0
                    if aim.length()<.09:
                        break
                    var prev: Vector3=player.position
                    await physics_frame
                    player.step(aim.normalized(),run,dt)
                    jump=maxf(jump,absf(player.position.y-prev.y))
                    if not player.is_on_floor():air+=1
                    steps+=1
                    if player.position.distance_squared_to(prev)<.000001:
                        break
                print("Walker ",x," run ",run," back ",backwards," steps ",steps," rise ",jump," air ",air," end ",node.to_local(player.position))
                expect(steps>1 and steps<1000 and air==0 and Vector2(player.position.x-goal.x,player.position.z-goal.z).length()<.09,"Walker "+str(player.position))
    for msg in errors:push_error(msg)
    quit(0 if errors.is_empty() else 1)


func structure(row: Dictionary, node: Node3D, body: StaticBody3D) -> void:
    super.structure(row,node,body)
    if row.id != "house_196_436":
        return
    var anchor := node.find_child("ANCHOR_place__inn_crown",true,false) as Node3D
    expect(anchor != null and anchor.global_position.distance_to(Vector3(14.65,.2703,42.7)) < .001,"Привязка")
    expect(world.city.claims.get("SM_Haus_116") == row.id, "Чужая замена")
    for lod in 3:
        var part := node.get_node("SM_Krone156_LOD%d" % lod) as MeshInstance3D
        var age: Vector4 = part.get_instance_shader_parameter("building_age")
        print("Krone156 ",lod," age ",age)
        expect(is_equal_approx(age.w,1.) and is_equal_approx(age.x,1.) and is_equal_approx(age.y,36./55.),"Возраст")
    for x in [MIDDLE-1.399,MIDDLE,MIDDLE+1.399]:
        for y in [.28,1.31,2.22]:
            expect(ray(node.to_global(Vector3(x-SKEW,y,1)),node.to_global(Vector3(x+13.55*SKEW,y,-13.55))).is_empty(),"Сужение")
        var rear := ray(node.to_global(Vector3(x+13.55*SKEW,1.3,-13.55)),node.to_global(Vector3(x+14.5*SKEW,1.3,-14.5)))
        expect(rear.get("collider") == body,"Дальние створки")
    var capsule := CapsuleShape3D.new()
    capsule.radius=.31
    capsule.height=1.78
    var cart := BoxShape3D.new()
    cart.size=CART
    follow(node,capsule,MIDDLE,-3.3,13.29)
    follow(node,capsule,.32,-3.3,-.346)
    follow(node,cart,MIDDLE,-7.,10.516)

func follow(node: Node3D, shape: Shape3D, x: float, start: float, end: float) -> void:
    var query := PhysicsShapeQueryParameters3D.new()
    query.shape = shape
    query.exclude = [world.walker.get_rid()]
    query.margin=.0002
    var steps := ceili((end-start)/.04)
    var delta := 0.
    var previous := -INF
    var cart := shape is BoxShape3D
    var high := 0.
    for i in range(steps+1):
        var station := lerpf(start,end,float(i)/steps)
        var at := node.to_global(Vector3(x+SKEW*station,0,-station))
        var hit := ray(at+Vector3.UP*1.25,at+Vector3.DOWN*1.2)
        if hit.is_empty():
            expect(false,"Нет земли " + str(at))
            return
        var foot: Vector3 = hit.position
        if previous != -INF:
            delta = maxf(delta,absf(previous-foot.y))
        previous=foot.y
        high=foot.y
        if not cart:
            # При подъёме первым опирается передний край полусферы.
            for j in range(-10,11):
                var offset:=.024*j
                var test:=at+node.global_basis.z*offset
                var support:=ray(test+Vector3.UP,test-Vector3.UP)
                if not support.is_empty():
                    high=maxf(high,support.position.y-.31+sqrt(.31*.31-offset*offset))
        if cart:
            # Нижняя грань охватывающего ящика выше наиболее высокой опоры.
            # Колёса проверяются землёй и высотой ступени, борт — полным габаритом.
            for u in [-.79,.79]:
                for v in [-3.119,-1.12,1.12,3.119]:
                    var probe := node.to_global(Vector3(x+u+(station-v)*SKEW,0,-station+v))
                    var support := ray(probe+Vector3.UP*1.2,probe+Vector3.DOWN*1.2)
                    if support.is_empty():
                        expect(false,"Колея без опоры " + str(probe))
                        return
                    high=maxf(high,support.position.y)
        var center:=Vector3(foot.x,high + (CART.y*.5+.045 if cart else .917),foot.z)
        query.transform=Transform3D(node.global_basis.rotated(Vector3.UP,-atan(SKEW)),center)
        var contacts:=space.intersect_shape(query,3)
        if not contacts.is_empty():
            expect(false,"Преграда " + str(contacts[0].collider.get_path()) + " у " + str(foot)+" на "+str(station))
            return
    expect(delta<.08,"Превышение ступени "+str(delta))
    print("Krone156 ",shape.get_class()," x ",x," probes ",steps+1," step ",delta," top ",high)
