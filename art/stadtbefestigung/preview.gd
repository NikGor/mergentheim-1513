extends SceneTree

## Проверка только во временном проекте. Система площадки совпадает с осями Blender.
const ANGLE := -16.949210
const LIBRARY := preload("res://materials/library.gd")
const VIEWS := {
    "towfield": [Vector2(-35.25,24.8), Vector3(-32.8,-1.7,6.6), 36.],
    "towpath": [Vector2(-30.94,-1.88), Vector3(-33.46,-2.76,6.1), 78.],
    "tower_entry": [Vector2(-34.78,-2.16), Vector3(-32.71,-2.54,6.17), 73.],
    "stone": [Vector2(-5.71,-3.7), Vector3(-3.23,0,3.98), 45.],
    "corner": [Vector2(-4.83,-2.14), Vector3(-3.16,0,1.52), 55.],
    "repair": [Vector2(-3.7,-5.1), Vector3(-2.15,0,1.97), 43.0],
    "approach": [Vector2(-4.,-21), Vector3(-.25,.84,9.26), 59.0],
    "vault": [Vector2(-.59,4.67), Vector3(.15,0,2.36), 63.0],
    "tower": [Vector2(-27.,-20.5), Vector3(-32.88,-4.8,6.42), 56.0],
    "keeper": [Vector2(1.70,-7.76), Vector3(3.55,-2.36,1.66), 47.0],
    "field": [Vector2(3.43,25.9), Vector3(0,7,9.08), 56.0],
    "wall": [Vector2(18,-4.7), Vector3(0,2,8.2), 63.0],
    "walk": [Vector2(-19.1,-.38), Vector3(0,2.15,10.48), 61.0],
    "lock": [Vector2(-.49,2.42), Vector3(0,5.81,2.02), 68.0],
    "detail": [Vector2(-1.31,4.23), Vector3(-1.46,5.80,1.91), 45.0],
    "ensemble": [Vector2(4.01,-35.2), Vector3(-10.2,0,6.12), 42.0],
}
const WEST_VIEWS := {
    "ensemble": [Vector2(-20.5,31.8),Vector3(-.8,4.,12.65),55.],
    "approach": [Vector2(3.2,-24),Vector3(-.84,0,10.96),57.],
    "field": [Vector2(-1.22,24.5),Vector3(-.78,8.,10.4),68.],
    "vault": [Vector2(.44,5.46),Vector3(-.24,0.,2.19),62.],
    "walk": [Vector2(-21.03,5.42),Vector3(-4.3,4.2,12.4),64.],
    "repair": [Vector2(-3.8,13.4),Vector3(-2.2,8.,2.0),43.],
    "keeper": [Vector2(-1.36,-7.2),Vector3(-3.9,-2.36,1.66),50.],
    "wall": [Vector2(-18.5,-4.),Vector3(-4.,2.,8.34),64.],
    "lock": [Vector2(-.49,3.42),Vector3(0,6.81,2.02),68.],
    "detail": [Vector2(-1.31,5.23),Vector3(-1.46,6.80,1.91),45.]
}
var west := false
var bridge: Node3D
var model: Node3D
var camera := Camera3D.new()
var world := Node3D.new()
var library := LIBRARY.new()
var player: AnimationPlayer
var terrain: MeshInstance3D
var errors: int
var count: int
var bodies: int
var physics_bodies: Dictionary = {}
var out := ""


func _initialize() -> void:
    run.call_deferred()


func expect(condition: bool, message: String) -> void:
    if not condition:
        push_error(message)
        errors += 1


func absolute(x: float, y: float, h: float) -> Vector3:
    return model.to_global(Vector3(x,h,-y))


func solid(m: MeshInstance3D, ground := false) -> void:
    var body := StaticBody3D.new()
    var shape := CollisionShape3D.new()
    shape.shape = m.mesh.create_trimesh_shape()
    body.collision_layer = 2 if ground else 1
    body.add_child(shape)
    m.add_child(body)
    physics_bodies[m.name] = body
    bodies += 1


func load_scene() -> void:
    root.add_child(world)
    var day := load("res://day.tscn").instantiate() as WorldEnvironment
    world.add_child(day)
    model = load("res://trial.glb").instantiate()
    west = model.find_child("ANCHOR_place__gate_west",true,false)!=null
    model.rotation_degrees.y = 119. if west else ANGLE
    world.add_child(model)
    library.break_repeats()
    # Тон строки или штатный тон по порогу. В trial.glb несколько корпусов.
    var rows: Array = JSON.parse_string(FileAccess.get_file_as_string("res://west.json" if west else "res://placement.json"))
    var ends: Array = JSON.parse_string(FileAccess.get_file_as_string("res://bridge.json"))
    var a: Array = ends[0]
    var b: Array = ends[1]
    bridge = load("res://bridge.glb").instantiate()
    world.add_child(bridge)
    bridge.position = Vector3(a[0]-44.273167,a[2]+1.097345,a[1]+229.115067)
    if west:
        bridge.position = Vector3(a[0]+229.064211,a[2]-.943478,a[1]-2.818357)
    bridge.rotation.y = atan2(a[0]-b[0],a[1]-b[1])
    for m: MeshInstance3D in bridge.find_children("*","MeshInstance3D",true,false):
        m.visible = m.name.ends_with("LOD0")
        if m.name.begins_with("COL_"):
            solid(m)
        elif m.visible:
            expect(library.dress(m,0.,bridge.position.y)>0,"Материал моста")
    for node in model.find_children("*", "MeshInstance3D", true, false):
        var m := node as MeshInstance3D
        if m.name.begins_with("COL_"):
            m.visible = false
            solid(m)
            continue
        if m.name.begins_with("Review_Ground"):
            terrain = m
            solid(m,true)
        for i in m.mesh.get_surface_count():
            var flags: int = m.mesh.surface_get_format(i)
            for attr in [Mesh.ARRAY_FORMAT_TEX_UV, Mesh.ARRAY_FORMAT_COLOR, Mesh.ARRAY_FORMAT_TANGENT]:
                expect((flags & attr) != 0, "Пропал атрибут у "+str(m.name))
            if not "Review" in str(m.name):
                expect((flags & Mesh.ARRAY_FORMAT_TEX_UV2) != 0, "Пропал Piece у "+str(m.name))
        # dress обходит поддерево. Потомки-створки и COL проверяются отдельно.
        var children := m.get_children()
        for child in children:
            m.remove_child(child)
        var tone := 0.
        var floor_y := 0.
        for row in rows:
            if m.name.begins_with("SM_"+str(row.asset)+"_"):
                var p: Array=row.origin
                tone=row.get("house_tone",sin(p[0]*17.+p[1]))
                floor_y=p[2]-rows[0].origin[2]
                break
        var local_count := library.dress(m,tone,floor_y)
        for child in children:
            m.add_child(child)
        count += local_count
        expect(local_count>0,"Материал "+str(m.name))
    world.add_child(camera)
    camera.near = .045
    camera.far = 560.
    camera.current = true
    var items := model.find_children("*","AnimationPlayer",true,false)
    expect(items.size()==1,"Нет анимации")
    if items.size()==1:
        player = items[0] as AnimationPlayer
        # Blender отдаёт отдельную дорожку на каждое подвижное тело.
        var motion := Animation.new()
        for key in player.get_animation_list():
            if key!="RESET":
                var clip := player.get_animation(key)
                motion.length = maxf(motion.length,clip.length)
                for i in clip.get_track_count():
                    if clip.track_get_key_count(i)>1:
                        clip.copy_track(i,motion)
        expect(motion.get_track_count()==3,"Нет движения обеих створок и засова")
        player.get_animation_library("").add_animation("gate",motion)
        player.play("gate")
        player.pause()
    expect(bodies==(8 if west else 10),"Число тел "+str(bodies))
    expect(terrain!=null,"Покрытие площадки не найдено")
    expect(west or model.find_child("ANCHOR_place__gate_north",true,false)!=null,"Якорь")


func ground(x: float,y: float,upper:=false) -> float:
    var top := 5.29 if upper else .82
    var query := PhysicsRayQueryParameters3D.create(absolute(x,y,top),absolute(x,y,-4.),1 if upper else 3 if y>8.0 else 2)
    var hit := world.get_world_3d().direct_space_state.intersect_ray(query)
    expect(not hit.is_empty(), "Пропущена поверхность "+str(Vector2(x,y)))
    return 0. if hit.is_empty() else hit.position.y


func corridor(shut: bool) -> void:
    var volume := BoxShape3D.new()
    volume.size = Vector3(2.40,2.35,.07)
    var query := PhysicsShapeQueryParameters3D.new()
    query.shape = volume
    query.collision_mask = 1
    var distance := 13.
    query.transform = Transform3D(model.global_basis,absolute(0,-3.,1.40))
    query.motion = model.global_basis * Vector3(0,0,-distance)
    var state := world.get_world_3d().direct_space_state
    var fractions := state.cast_motion(query)
    expect(fractions.size()==2,"Нет проверки перемещения")
    if fractions.size()==2:
        print("Проезд, замок ",shut,". Путь до упора ",distance*fractions[0])
        expect(fractions[0]>.999 if not shut else fractions[0]>.55 and fractions[0]<(.78 if west else .73),"Проезд в COL")
    if not shut:
        # Через обе рампы и ещё метр по полевую сторону.
        query.transform = Transform3D(bridge.global_basis,bridge.to_global(Vector3(0,1.50 if west else 1.30,1.6)))
        query.motion = bridge.global_basis * Vector3(0,0,-19.43)
        var span := state.cast_motion(query)
        expect(span[0]>.999,"Преграда на мосту")
        print("Путь через мост ",19.43*span[0])
        for i in 195:
            for x in [-1.2,0.,1.2]:
                var q := model.to_local(bridge.to_global(Vector3(x,0.,1.6-i*.1)))
                var h := ground(q.x,-q.z)
                expect(h>-.10 and h<(.57 if west else .35),"Нет опоры на мосту")
    var samples := 0
    for i in range(151):
        var y := -3.+.08*i
        for x in [-1.20,0.,1.20]:
            var h := ground(x,y)
            expect(h>-.32 and h<.35,"Разрыв временного грунта")
            samples+=1
    print(samples," точек дороги")


func capsule() -> void:
    var shape := CapsuleShape3D.new()
    shape.height = 1.85
    shape.radius = .31
    var query := PhysicsShapeQueryParameters3D.new()
    query.shape = shape
    query.collision_mask = 1
    var state := world.get_world_3d().direct_space_state
    var paths := []
    for x in [-1.2,0.,1.2]:
        var road := []
        for i in 53:
            var y := -3.+.25*i
            road.append(absolute(x,y,ground(x,y)+1.))
        paths.append(road)
    for side in [-1.,1.]:
        if west:
            var door := 4.15183 if side<0 else 3.11371
            var level := 4.76929 if side<0 else 4.77335
            var edge := -5.45 if side<0 else 3.85
            var x: float = -3.27 if side<0 else 2.64
            paths.append([absolute(edge,door,level+.96),absolute(x,door,level+.96),
                          absolute(x,door+.31,level+.96),absolute(x,door+.59,level+1.15),
                          absolute(x,6.36,8.0),absolute(x,6.82,7.81),absolute(0,6.82,7.81)])
            continue
        var y := 1.65475 if side<0 else 2.15183
        var h := 4.71784 if side<0 else 4.72134
        var u: float = side*2.57
        paths.append([absolute(side*4.,y,h+.96),absolute(u,y,h+.96),
                      absolute(u,2.7,h+.96),absolute(u,2.98,h+1.07),
                      absolute(u,5.28,7.92),absolute(u,5.76,7.81),absolute(0,5.76,7.81)])
    # Подъём из города вдоль восточного прясла и поворот на крытый ход.
    if west:
        paths.append([absolute(-17.85,3.73,1.16),absolute(-11.91,3.26,5.94),
                      absolute(-11.33,3.21,5.81),absolute(-11.29,4.65,5.81),absolute(-5.45,4.18,5.75)])
    else:
        paths.append([absolute(7.57,.87,1.10),absolute(13.47,1.09,5.86),
                  absolute(14.05,1.11,5.77),absolute(14.,2.55,5.77),absolute(4.,2.18,5.70)])
    if not west:
        # Через дверь со стороны города к ходу, включая поворот внутри башни.
        var tower_path := []
        for v in [Vector3(-5.38,-2.6,1.15),Vector3(.53,-2.6,5.87),
                  Vector3(1.11,-2.6,5.70),Vector3(1.11,.12,5.70),
                  Vector3(0,.12,5.70),Vector3(0,2.4,5.70),Vector3(2.94,2.4,5.70)]:
            var plan := Vector2(v.x,v.y).rotated(.153924)+Vector2(-32.888152,-4.512625)
            tower_path.append(absolute(plan.x,plan.y,v.z+.142687))
        paths.append(tower_path)
    var tests := 0
    for path: Array in paths:
        for i in range(1,path.size()):
            query.transform = Transform3D(model.global_basis,path[i-1])
            query.motion = path[i]-path[i-1]
            expect(state.intersect_shape(query,1).is_empty(),"Старт капсулы "+str(path[i-1]))
            var travel := state.cast_motion(query)
            expect(travel[0]>.999,"Капсула "+str(path[i-1])+" → "+str(path[i])+" "+str(travel))
            tests+=1
    print("Капсула 0.62 × 1.85, участков ",tests)


func seek(frame: int) -> void:
    player.seek((frame-1)/24.,true)
    await physics_frame
    await physics_frame


func view(at: Vector2, target: Vector3, fov: float, key: String) -> void:
    var z := ground(at.x,at.y,key in ["walk","towpath","tower_entry"])+1.65
    if key=="ensemble":
        z = 14.4
    camera.global_position = absolute(at.x,at.y,z)
    camera.look_at(absolute(target.x,target.y,target.z))
    camera.fov = fov
    if key:
        print("Камера ", key," ",at," h=",z," угол ",fov)


func save_view(key: String) -> void:
    for i in 4:
        await RenderingServer.frame_post_draw
    var shot := root.get_texture().get_image()
    expect(shot.save_png(out+"/"+key+".png")==OK,"Кадр "+key)


func walk() -> void:
    for i in range(151):
        var y := lerpf(-8.,9.26,i/150.)
        var x := .24*sin(i/30.)
        view(Vector2(x,y),Vector3(-.27,y+4.4,1.89),61.,"")
        await RenderingServer.frame_post_draw
        if i in [31,76,108,140]:
            await save_view("move"+str(i))
    for i in 96:
        var q := model.to_local(bridge.to_global(Vector3(0,0,1.-i*.2)))
        view(Vector2(q.x,-q.z),Vector3(q.x+.86,4.4-q.z,1.78),61.,"")
        await RenderingServer.frame_post_draw
        if i in [9,56,91]:
            await save_view("bridge"+str(i))
    print("Маршрут ворот и моста, 247 положений камеры")


func run() -> void:
    load_scene()
    if errors>0 or not player:
        quit(1)
        return
    await seek(1)
    corridor(false)
    capsule()
    expect(preload("res://cart.gd").verify(model,bridge,world.get_world_3d().direct_space_state,[],3,west),
           "Габарит воза на стенде")
    await seek(69)
    corridor(true)
    await seek(150)
    corridor(false)
    print("Поверхностей ",count," тел ",bodies)
    if not OS.get_cmdline_user_args().is_empty():
        out=OS.get_cmdline_user_args()[0]
        await seek(1)
        await walk()
        var cameras := WEST_VIEWS if west else VIEWS
        for key: String in cameras:
            await seek(69 if key in ["lock","detail"] else 1)
            var spec: Array=cameras[key]
            view(spec[0],spec[1],spec[2],key)
            await save_view(key)
    print(("PASS Godot 40 m" if west else "PASS Godot 50 m") if errors==0 else "FAIL Godot "+str(errors))
    quit(0 if errors==0 else 1)
