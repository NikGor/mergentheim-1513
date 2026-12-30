extends "res://delivery.gd"

var gate: Node3D
var curve: Array
var space: PhysicsDirectSpaceState3D

func path(t: float) -> Vector3:
    var j := (t+10.)*40.
    return Vector3(lerpf(curve[floori(j)],curve[floori(j)+1],j-floorf(j)),0,-t)


func floor_hit(local: Vector3) -> Dictionary:
    var p := gate.to_global(local)
    return space.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*3.1,p-Vector3.UP*1.2))


func transit(signum: int, last: float) -> int:
    var errors := 0
    var prev := Vector3.ZERO
    var step := 0.
    var player := CapsuleShape3D.new()
    player.radius = .31
    player.height = 1.85
    var box := BoxShape3D.new()
    var q := PhysicsShapeQueryParameters3D.new()
    for i in 941:
        var t := lerpf(-3.,last,float(i if signum==1 else 940-i)/940.)
        var a := path(t)
        var hit := floor_hit(a)
        if hit.is_empty():
            errors+=1
            continue
        var here: Vector3 = hit.position + Vector3.UP*.975
        q.shape=player
        q.transform=Transform3D(Basis.IDENTITY,here)
        q.motion=Vector3.ZERO if i==0 else prev-here
        if not space.intersect_shape(q,1).is_empty() or space.cast_motion(q)[0]<.999:
            if errors<4: print("Капсула ",t," ",here)
            errors+=1
        if i>0: step=maxf(step,absf(prev.y-here.y))
        prev=here
        q.motion=Vector3.ZERO
        q.shape=box
        for kind in 2:
            var length := 3.6 if kind==0 else 3.4
            var width := 2.4 if kind==0 else 1.88
            var height := 2.8 if kind==0 else 2.35
            var dt := length*signum*(1 if kind==1 else -1)
            for k in 6:
                var dx := path(t+dt).x-a.x
                dt=signf(dt)*sqrt(length*length-dx*dx)
            var b := path(t+dt)
            var p := (a+b)*.5
            var basis := Basis.looking_at(b-a)
            var support := -INF
            for u in [-.5,0.,.5]:
                for slice in 13:
                    var v := (slice-6)/12.
                    var h := floor_hit(p+basis*Vector3(width*u,0,length*v))
                    if h.is_empty(): errors+=1
                    else: support=maxf(support,h.position.y)
            if not is_finite(support): continue
            box.size=Vector3(width,height,length)
            var pt := gate.to_global(p)
            pt.y=support+.035+height*.5
            q.transform=Transform3D(gate.global_basis*basis,pt)
            var touch := space.intersect_shape(q,1)
            if not touch.is_empty():
                if errors<3: print("Воз ",t," ",gate.to_local(space.collide_shape(q,1)[0])," низ ",support+.035-gate.position.y)
                errors+=1
    print("Проход ",signum," 941 капсула + 1882 части воза. Перепад ",step," ошибок ",errors)
    return errors + int(step>.16)


func bridge_test(row: Dictionary) -> int:
    var obj := world.get_node(row.id) as Node3D
    var start := obj.position
    var end := Vector3(row.end[0],row.end[2],row.end[1])
    var errors := 0
    var seam := 0.
    var length := Vector2(end.x-start.x,end.z-start.z).length()
    var count := ceili(length*4.-.0001)
    for j in range(-1,count+2):
        var t := clampf(float(j)/count,.01/length,1.-.01/length)
        if j==-1: t=-.01/length
        if j==count+1: t=1.+.01/length
        var p := start.lerp(end,t)
        var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*2,p-Vector3.UP))
        if hit.is_empty() or (j>=0 and j<=count and not obj.is_ancestor_of(hit.collider)):
            print("Мост ",j," ",hit)
            errors+=1
        elif j in [-1,0,count,count+1]: seam=maxf(seam,absf(hit.position.y-p.y))
    for signum in [-1,1]:
        var mid := start.lerp(end,.5)+Vector3.UP*.5
        var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(mid,mid+obj.basis.x*signum*20.))
        if hit.is_empty() or not obj.is_ancestor_of(hit.collider):
            print("Борт ",signum," ",hit)
            errors+=1
    print("Мост, ",count+3," сечений и оба борта. Шов ",seam," ошибок ",errors)
    return errors+int(seam>.02)


func verify_passage(data: Dictionary,gate_name: String) -> int:
    gate=world.get_node(gate_name)
    curve=data.axis
    space=world.get_world_3d().direct_space_state
    var errors := 0
    for row: Dictionary in data.items:
        if row.get("walk_height")!=null: errors+=walk(row)
        if row.kind=="bridge": errors+=bridge_test(row)
    for signum in [-1,1]: errors+=transit(signum,data.get("axis_end",44.))
    print("Итого ошибок ",errors)
    return errors


func light_court() -> void:
    for part in world.get_children():
        if not part is MeshInstance3D or not part.name.begins_with("SM_Boden_Stadt"): continue
        var mat := part.material_override as StandardMaterial3D
        mat.albedo_color=Color.WHITE
        mat.albedo_texture=load("res://materials/maps/earth_color.png")
        var soil := StandardMaterial3D.new()
        soil.resource_name="M_Boden"
        part.mesh.surface_set_material(0,soil)
        library.fields(part)
    var day := world.get_child(0) as WorldEnvironment
    day.environment.sky=(load("res://cloudy.tres") as Environment).sky
    day.environment.ambient_light_energy=.66
    day.environment.ssao_intensity=1.6
    var sun := day.get_node("Sun") as DirectionalLight3D
    sun.rotation_degrees=Vector3(-42.,37.,0.)
    sun.light_energy=1.46


func run() -> void:
    var data := await load_layout()
    var errors := verify_passage(data,"gate_south")
    if OS.get_cmdline_user_args().is_empty():
        quit(int(errors>0))
        return
    light_court()
    await view(gate,"ashlar",Vector3(1.78,2.74,-29.22),Vector3(.99,2.44,-27.86),65.)
    await view(gate,"leaf",Vector3(-.84,3.05,-24.99),Vector3(-1.85,2.45,-26.91),61.)
    await view(gate,"coping",Vector3(-8.14,8.52,-13.6),Vector3(-9.45,7.23,-19.),47.)
    await view(gate,"road",Vector3(-.84,3.39,-47.),Vector3(.1,8.75,-9.),48.)
    await view(gate,"arch",Vector3(2.84,3.09,-29.47),Vector3(-.39,4.59,-8.),68.)
    await view(gate,"court",Vector3(3.41,2.96,-24.86),Vector3(-.23,7.36,-7.8),71.)
    for row: Dictionary in data.items:
        if row.asset!="OberOst": continue
        # Вторая бойница от башни. Прижимаемся к откосу изнутри.
        for shot in [["walk",.722,57.],["post",.82,65.]]:
            camera.position=mark(row,16.21,shot[1],6.17)
            camera.look_at(gate.to_global(Vector3(.32,3.52,-21.)))
            await snap(shot[0],shot[2])
    await view(gate,"planks",Vector3(1.13,2.7,-16.2),Vector3(2.4,1.03,-19.95),65.)
    await view(gate,"bench",Vector3(.5,2.78,-21.6),Vector3(-3.8,2.57,-26.4),56.)
    await view(gate,"keeper",Vector3(-3.,3.12,-36.),Vector3(-.57,3.53,-28.),58.)
    if ResourceLoader.exists("res://o13.glb"):
        # Сравнение материалов. Никаких изменений в размещении города.
        var house := load("res://o13.glb").instantiate() as Node3D
        world.add_child(house)
        house.global_transform=gate.global_transform
        house.position=gate.to_global(Vector3(0,0,45))
        for m: MeshInstance3D in house.find_children("*","MeshInstance3D",true,false):
            m.visible=m.name.ends_with("LOD0")
            if m.visible: library.dress(m,.899,house.position.y)
        await view(house,"home",Vector3(1.,1.65,7.8),Vector3(0,3.54,0),58.)
        await view(gate,"town",Vector3(1.,1.65,7.8),Vector3(0,3.54,0),58.)
        house.visible=false
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.size=36.
    var angle := deg_to_rad(20.)
    var direction := Vector3(-sin(deg_to_rad(15.))*cos(angle),sin(angle),-cos(deg_to_rad(15.))*cos(angle))
    var target := Vector3(3.16,7.4,-5.45)
    await view(gate,"labw",target+direction*82.,target,60.)
    camera.projection=Camera3D.PROJECTION_PERSPECTIVE
    camera.fov=65.
    for i in 121:
        var t := 38.-.32*i
        camera.position=floor_hit(path(t)).position+Vector3.UP*1.65
        camera.look_at(gate.to_global(path(t-6.))+Vector3.UP*(camera.position.y-gate.position.y+.83))
        await RenderingServer.frame_post_draw
        if i%15==0:
            var im := root.get_texture().get_image()
            im.resize(384,216)
            im.save_jpg(OS.get_cmdline_user_args()[0]+"/move%03d.jpg"%i)
    quit(int(errors>0))
