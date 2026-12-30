extends "res://tests/city.gd"
## Местная ось Z движка идёт от двери к улице.
const CART := Vector3(6.238,2.075,2.06)
const ROUTES := {
    "lane": [Vector3(-5.4,0,2.6),Vector3(5.4,0,2.6)],
    "door": [Vector3(0,0,7.3),Vector3(0,0,.387)],
    "blades": [Vector3(-2.127,0,6.42),Vector3(-2.127,0,.48)],
    "wheel": [Vector3(1.893,0,6.42),Vector3(1.893,0,2.017)],
}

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
    var node: Node3D=world.city.roots["house_1214_-226"]
    var player=world.walker
    for run in [false,true]:
        for x in ROUTES:
            var a:=node.to_global(ROUTES[x][0])
            var b:=node.to_global(ROUTES[x][1])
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
    if row.id != "house_1214_-226":
        return
    var anchor := node.find_child("ANCHOR_place__swordsmith",true,false) as Node3D
    expect(anchor != null and anchor.global_position.distance_to(Vector3(125.2,1.124496,-18.05)) < .001,"Привязка")
    expect(world.city.claims.get("SM_Haus_043") == row.id, "Чужая замена")
    for lod in 3:
        var part := node.get_node("SM_Schwertfeger_LOD%d" % lod) as MeshInstance3D
        var age: Vector4 = part.get_instance_shader_parameter("building_age")
        print("Schwertfeger ",lod," age ",age)
        expect(is_equal_approx(age.w,1.) and is_equal_approx(age.x,1.) and is_equal_approx(age.y,1.),"Возраст")
    var capsule := CapsuleShape3D.new()
    capsule.radius=.31
    capsule.height=1.78
    for route in ROUTES.values():
        follow(node,capsule,route[0],route[1])
    var cart := BoxShape3D.new()
    cart.size=CART
    # Метровые сечения оси с учётом ухода колеи у поворота Burgstraße, s=111…122.
    var track: Array[Vector2] = [
        Vector2(-5.107,8.581),Vector2(-4.108,8.509),Vector2(-3.114,8.4),Vector2(-2.123,8.251),
        Vector2(-1.127,8.165),Vector2(-.122,8.173),Vector2(.882,8.174),Vector2(1.879,8.092),
        Vector2(2.875,7.968),Vector2(3.869,7.777),Vector2(4.838,7.459),Vector2(5.711,6.928)
    ]
    for i in track.size()-1:
        var a:=track[i]
        var b:=track[i+1]
        follow(node,cart,Vector3(a.x,0,a.y),Vector3(b.x,0,b.y))
    for pos in [Vector3(.922,1.3,1.73),Vector3(1.893,1.,.75),Vector3(2.94,.39,.62)]:
        var hit:=ray(node.to_global(pos+Vector3.BACK*2.),node.to_global(pos))
        expect(hit.get("collider")==body,"Нет преграды "+str(pos))

func follow(node: Node3D, shape: Shape3D, start: Vector3, end: Vector3) -> void:
    var query := PhysicsShapeQueryParameters3D.new()
    query.shape = shape
    query.exclude = [world.walker.get_rid()]
    query.margin=.0002
    var steps := ceili(start.distance_to(end)/.04)
    var delta := 0.
    var previous := -INF
    var cart := shape is BoxShape3D
    var high := 0.
    var axes:=node.global_basis.rotated(Vector3.UP,atan2(start.z-end.z,end.x-start.x) if cart else 0.)
    for i in range(steps+1):
        var station := start.lerp(end,float(i)/steps)
        var at := node.to_global(station)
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
            for u in [-1.03,-.79,0.,.79,1.03]:
                for v in [-3.119,-2.1,-1.12,0.,1.12,2.1,3.119]:
                    var probe := at+axes*Vector3(v,0,u)
                    var support := ray(probe+Vector3.UP*1.2,probe+Vector3.DOWN*1.2)
                    if support.is_empty():
                        expect(false,"Колея без опоры " + str(probe))
                        return
                    high=maxf(high,support.position.y)
        var center:=Vector3(foot.x,high + (CART.y*.5+.045 if cart else .917),foot.z)
        query.transform=Transform3D(axes,center)
        var contacts:=space.intersect_shape(query,3)
        if not contacts.is_empty():
            expect(false,"Преграда " + str(contacts[0].collider.get_path()) + " у " + str(foot)+" на "+str(station))
            return
    expect(delta<.08,"Превышение ступени "+str(delta))
    print("Schwertfeger ",shape.get_class()," from ",start," probes ",steps+1," step ",delta," top ",high)
