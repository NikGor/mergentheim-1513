extends "res://tests/city.gd"
## В частной сборке с Marktplatz. Крест развёрнут по осям мира.
const SIDES := [Vector3.LEFT, Vector3.RIGHT, Vector3.FORWARD, Vector3.BACK]

func _initialize() -> void:
    if OS.get_cmdline_user_args().has("motion"):
        travel.call_deferred()
    else:
        super._initialize()


func travel() -> void:
    world = (load("res://world/market_lane.tscn") as PackedScene).instantiate() as World
    world.get_node("Walker").automated = true
    root.add_child(world)
    await physics_frame
    await physics_frame
    space = world.get_world_3d().direct_space_state
    var node: Node3D = world.city.roots["marktkreuz"]
    for run in [false, true]:
        for side: Vector3 in SIDES:
            var turn := side.cross(Vector3.UP)
            await cross_steps(node, run, side*2.85, side*.619)
            await cross_steps(node, run, side*.619, side*2.85)
            await cross_steps(node, run, side*.626-turn*2.45, side*.626+turn*2.45)
    for msg in errors:
        push_error(msg)
    quit(0 if errors.is_empty() else 1)


func cross_steps(node: Node3D, run: bool, a: Vector3, b: Vector3) -> void:
    var player := world.walker
    var start := node.to_global(a)
    var goal := node.to_global(b)
    var here: Vector3 = ray(start+Vector3.UP, start-Vector3.UP).position
    player.place(here+Vector3.UP*.004, 0)
    var dt := 1./Engine.physics_ticks_per_second
    for j in 10:
        await physics_frame
        player.step(Vector3.ZERO, false, dt)
    var rise := 0.
    var high := player.position.y-node.position.y
    var air := 0
    var steps := 0
    for i in 300:
        var aim := goal-player.position
        aim.y = 0.
        if aim.length() < .05:
            break
        var prev := player.position
        await physics_frame
        player.step(aim.normalized(), run, dt)
        high = maxf(high, player.position.y-node.position.y)
        rise = maxf(rise, absf(player.position.y-prev.y))
        if not player.is_on_floor():
            air += 1
        steps += 1
        if player.position.distance_squared_to(prev) < .000001:
            break
    var miss := Vector2(player.position.x-goal.x, player.position.z-goal.z).length()
    print("Walker ",a," -> ",b," run ",run," steps ",steps," rise ",rise," air ",air," top ",high," miss ",miss)
    expect(steps>1 and steps<300 and air==0 and high>.29 and high<.36 and miss<.05, "Walker "+str(player.position))


func structure(row: Dictionary, node: Node3D, body: StaticBody3D) -> void:
    super.structure(row, node, body)
    if row.id != "marktkreuz":
        return
    for old in ["SM_marktkreuz_1", "SM_marktkreuz_2"]:
        expect(world.city.claims.get(old) == row.id, "Чужая замена "+old)
    for side: Vector3 in SIDES:
        for sample in [Vector2(.867,.161), Vector2(.53,.34)]:
            var at := node.to_global(side*sample.x)
            var hit := ray(at+Vector3.UP, at-Vector3.UP)
            expect(hit.get("collider")==body and absf(hit.position.y-at.y-sample.y)<.002, "Ступень "+str(at))
    for pos in [Vector3(-.66,2.41,0), Vector3(.66,2.41,0), Vector3(0,1.66,0)]:
        var at := node.to_global(pos)
        expect(ray(at+Vector3.FORWARD*2., at).get("collider")==body, "Нет камня "+str(pos))
    cart_path()


# Ось колей wheel в art/strassen/markt/platz.py на последнем отрезке до Z=69.
func track(z: float) -> Vector3:
    return Vector3(-.6 + (z-39.)*.035 + .15*sin(.43*z), .29, z)


func cart_path() -> void:
    var cart := BoxShape3D.new()
    cart.size = Vector3(2.06,2.075,6.238)
    var query := PhysicsShapeQueryParameters3D.new()
    query.shape = cart
    query.exclude = [world.walker.get_rid()]
    for i in 201:
        var at := track(59.+.04*i)
        var axis := Basis.looking_at(track(at.z+.02)-at, Vector3.UP)
        var ground := -INF
        for x in [-1.03,-.79,0.,.79,1.03]:
            for z in [-3.119, -1.5, 0., 1.5, 3.119]:
                var p := at+axis*Vector3(x,0,z)
                var hit := ray(p+Vector3.UP,p-Vector3.UP)
                expect(not hit.is_empty(), "Пустая колея "+str(p))
                ground = maxf(ground, hit.position.y)
        at.y = ground+cart.size.y*.5+.045
        query.transform = Transform3D(axis, at)
        expect(space.intersect_shape(query,1).is_empty(), "Преграда возу "+str(at))
