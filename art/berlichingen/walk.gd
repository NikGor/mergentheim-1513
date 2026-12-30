extends "res://tests/city.gd"
## Проверка остановки капсулы у закрытых створок, затем выход назад на улицу.
func _initialize() -> void:
    walk.call_deferred()

func walk() -> void:
    world=(load("res://world/market_lane.tscn") as PackedScene).instantiate() as World
    world.get_node("Walker").automated=true
    root.add_child(world)
    await physics_frame
    await physics_frame
    space=world.get_world_3d().direct_space_state
    var node: Node3D=world.city.roots["berlichingen"]
    var player=world.walker
    var dt:=1./Engine.physics_ticks_per_second
    for run in [false,true]:
        for x in [3.51,4.371,4.864]:
            var a:=node.to_global(Vector3(x,0,3.8))
            var here: Vector3=ray(a+Vector3.UP,a-Vector3.UP).position
            player.place(here+Vector3.UP*.004,0.)
            for j in 8:
                await physics_frame
                player.step(Vector3.ZERO,false,dt)
            for sign in [-1,1]:
                var air:=0
                for i in range(195):
                    await physics_frame
                    player.step(sign*node.basis.z,run,dt)
                    if not player.is_on_floor():air+=1
                    if sign>0 and node.to_local(player.position).z>3.74: break
                var foot:=node.to_local(player.position)
                var reached:=absf(foot.z-.046)<.022 if sign<0 else foot.z>=3.74
                expect(reached and air==0,"Подход %s, воздух %d"%[foot,air])
                print("Walker ",x," run ",run," direction ",sign," air ",air," end ",foot)
    for problem in errors:
        push_error(problem)
    quit(1 if errors.size() else 0)
