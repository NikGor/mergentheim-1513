extends "res://delivery.gd"

var tower: Node3D
var faults := 0

func sweep(label:String,points:Array,street:=false) -> void:
    var state := world.get_world_3d().direct_space_state
    var shape := CapsuleShape3D.new()
    shape.height=1.85
    shape.radius=.31
    var q:=PhysicsShapeQueryParameters3D.new()
    q.shape=shape
    var count:=0
    var errors:=0
    var delta:=0.
    var prev:=Vector3.ZERO
    for way in 2:
        points.reverse()
        for i in range(1,points.size()):
            var a:Vector3=points[i-1]
            var b:Vector3=points[i]
            var n:=ceili(a.distance_to(b)/.065)
            for k in range(n+1):
                var p:=a.lerp(b,float(k)/n)
                var ray:=PhysicsRayQueryParameters3D.create(p+Vector3.UP*.28,p-Vector3.UP*.32)
                var hit:=state.intersect_ray(ray)
                if hit.is_empty():
                    if errors<4:print(label," нет опоры ",tower.to_local(p))
                    errors+=1
                    continue
                var floor_pos:Vector3=hit.position
                if count>0:delta=maxf(delta,absf(floor_pos.y-prev.y))
                var top:=floor_pos+Vector3.UP*(.97 if street else 1.078)
                q.transform=Transform3D(Basis.IDENTITY,top)
                q.motion=Vector3.ZERO if count==0 else prev-floor_pos
                var bumps:=state.intersect_shape(q,1)
                if not bumps.is_empty() or state.cast_motion(q)[0]<.999:
                    if errors<4:print(label," столкновение ",tower.to_local(floor_pos),bumps)
                    errors+=1
                prev=floor_pos
                count+=1
    print(label," capsule ",count," max dy ",delta," errors ",errors)
    faults+=errors

func run()->void:
    var data:=await load_layout()
    var model:=world.get_node("tower_09") as Node3D
    tower=Node3D.new()
    model.add_child(tower)
    tower.position.z=-2.
    var points:=[]
    for p:Array in data.lane:points.append(Vector3(p[0],p[1],p[2]))
    sweep("Mauergasse",points,true)
    var path:=[]
    for asset in ["SanzenSued","SanzenNord","WestSued"]:
        var row:Dictionary=data.items.filter(func(r:Dictionary)->bool:return r.asset==asset)[0]
        for i in row.stations.size():
            var p:Array=row.stations[i]
            var side:=Vector3.ZERO
            for j in [i-1,i+1]:
                if j<0 or j>=row.stations.size():continue
                var a:Array=row.stations[j]
                side+=Vector3.UP.cross(Vector3(a[0]-p[0],0,a[1]-p[1]).normalized())*signi(j-i)
            path.append(Vector3(p[0],p[2]+4.72,p[1])-side.normalized()*.29)
    path[0]=path[0].move_toward(path[1],.55)
    path[-1]=path[-1].move_toward(path[-2],.55)
    sweep("Ход",path)
    var stairs:=[]
    for p in [Vector3(-1.1,0.,3.55),Vector3(-1.1,0.,2.13),Vector3(-1.1,2.51,-1.16),Vector3(-1.1,2.51,-1.54),
              Vector3(0,2.51,-1.54),Vector3(0,2.51,-1.16),Vector3(0,4.72,1.04),Vector3(0,4.72,1.48)]:
        stairs.append(tower.to_global(p))
    sweep("Подъём",stairs)
    var approach:=[stairs[-1]]
    for p in [Vector3(-1.08,4.72,1.48),Vector3(-1.08,4.72,-2.36)]:
        approach.append(tower.to_global(p))
    sweep("К стене",approach)
    var post:=[stairs[-1]]
    for p in [Vector3(1.1,4.72,1.48),Vector3(1.1,4.72,1.04),Vector3(1.1,7.5,-1.88),
              Vector3(1.1,7.5,-2.52),Vector3(-1.13,7.5,-2.52),Vector3(-1.13,7.5,.51)]:
        post.append(tower.to_global(p))
    sweep("Пост",post)
    if OS.get_cmdline_user_args().size()==0:
        await travel("Улица",points)
        await travel("Стена",path)
        await travel("Земля — пост",stairs+post.slice(1))
        await travel("Земля — ход",stairs+approach.slice(1))
    print("Ошибок ",faults)
    if OS.get_cmdline_user_args().size()==0:
        quit(1 if faults else 0)
        return
    root.msaa_3d=Viewport.MSAA_4X
    var doc:=GLTFDocument.new()
    var state:=GLTFState.new()
    assert(doc.append_from_file(OS.get_cmdline_user_args()[1],state)==OK)
    var town:=doc.generate_scene(state)
    world.add_child(town)
    for m in town.find_children("*","MeshInstance3D",true,false):
        if m.name in ["SM_turm-9","SM_Stadtmauer","SM_Boden_Stadt"]: m.visible=false
    for i in 2:
        var p:Array=data.views[i]
        camera.position=Vector3(p[0],p[1],p[2])
        camera.look_at(tower.global_position+Vector3.UP*(6.2 if i==0 else 6.4))
        await snap("street"+str(i),36. if i==0 else 39.)
    for i in 36:
        camera.position=Vector3(-184.676-i*.44,2.4791,44.069+.016*i)
        camera.look_at(tower.global_position+Vector3.UP*(6.-.066*i))
        camera.fov=52.
        await RenderingServer.frame_post_draw
        if i%7==0:
            var im:=root.get_texture().get_image()
            im.resize(360,254)
            im.save_jpg(OS.get_cmdline_user_args()[0]+"/approach"+str(i)+".jpg")
    town.visible=false
    await view(tower,"base",Vector3(.32,1.65,7.3),Vector3(-.2,2.79,1.9),62.)
    await view(tower,"field",Vector3(-6,1.65,-22.),Vector3(0,6.6,-1.),43.)
    await view(tower,"patch",Vector3(-8.,1.65,4.7),Vector3(-6.,1.89,-1.),45.)
    await view(tower,"drip",Vector3(-20.9,2.1,3.8),Vector3(-20.9,3.72,1.58),40.)
    await view(tower,"wall",Vector3(12.,1.65,10.),Vector3(5.,3.8,-1.),54.)
    await view(tower,"shield",Vector3(-2.4,5.84,4.4),Vector3(-.2,5.66,1.9),47.)
    await view(tower,"return",Vector3(0,4.19,-1.47),Vector3(0,5.4,1.67),65.)
    await view(tower,"elbow",Vector3(1.1,9.15,-2.57),Vector3(-.45,8.5,-1.5),64.)
    await view(tower,"walk",Vector3(6.,6.37,-2.36),Vector3(-2.,6.,-2.36),67.)
    await view(tower,"post",Vector3(-1.,9.15,-.83),Vector3(.1,9.46,2.),71.)
    for lod in 3:
        for host in [model,world.get_node("curtain_sanzen_south"),world.get_node("curtain_sanzen_north")]:
            for obj:MeshInstance3D in host.find_children("*","MeshInstance3D",true,false):
                obj.visible=obj.name.ends_with("LOD"+str(lod))
        await view(tower,"lod"+str(lod),Vector3(-8.,1.65,23.),Vector3(0,6.32,0),39.)
    quit(1 if faults else 0)

func travel(label:String,points:Array)->void:
    var body:=load("res://player/walker.tscn").instantiate() as CharacterBody3D
    body.set("automated",true)
    world.add_child(body)
    body.position=points[0]+Vector3.UP*.04
    var steps:=0
    var missed:=0
    for way in 2:
        for i in range(1,points.size()):
            var left:=ceili(points[i-1].distance_to(points[i])*70.)+55
            while left>0:
                await physics_frame
                var offset:Vector3=points[i]-body.position
                offset.y=0
                if offset.length()<.04:break
                body.call("step",offset.normalized(),false,1./60.)
                left-=1
                steps+=1
            if left==0 or absf(points[i].y-body.position.y)>.23:
                print(label," остановка ",tower.to_local(body.position)," цель ",tower.to_local(points[i]))
                missed+=1
                break
        if missed:break
        points.reverse()
    body.queue_free()
    faults+=missed
    print(label," Walker ",steps," сбоев ",missed)
