extends "res://sanzen.gd"

func run()->void:
    var data:=await load_layout()
    var model:=world.get_node("tower_08") as Node3D
    tower=Node3D.new()
    model.add_child(tower)
    tower.position.z=-2.
    var points:=[]
    for p:Array in data.lane:points.append(Vector3(p[0],p[1],p[2]))
    sweep("Mauergasse",points,true)
    var path:=[]
    for asset in ["WestNord","SchottenNord"]:
        var row:Dictionary=data.items.filter(func(r:Dictionary)->bool:return r.asset==asset)[0]
        for i in row.stations.size():
            var p:Array=row.stations[i]
            var side:=Vector3.ZERO
            for j in [i-1,i+1]:
                if j<0 or j>=row.stations.size():continue
                var a:Array=row.stations[j]
                side+=Vector3.UP.cross(Vector3(a[0]-p[0],0,a[1]-p[1]).normalized())*signi(j-i)
            var q:=Vector3(p[0],p[2]+4.72,p[1])-side.normalized()*.29
            if path.is_empty() or q.distance_to(path[-1])>.001:path.append(q)
    path[0]=path[0].move_toward(path[1],.55)
    path[-1]=path[-1].move_toward(path[-2],.55)
    sweep("Ход",path)
    var stairs:=[]
    for p in [Vector3(.458,4.72,-1.49),Vector3(.458,4.72,-.96),Vector3(.458,6.03,.50),
              Vector3(.458,6.03,.915),Vector3(-.458,6.03,.915),Vector3(-.458,6.03,.50),
              Vector3(-.458,7.34,-.96),Vector3(-.458,7.34,-1.115),
              Vector3(.47,7.34,-1.115)]:
        stairs.append(tower.to_global(p))
    sweep("Ход — пост",stairs)
    if OS.get_cmdline_user_args().size()==0:
        await travel("Улица",points)
        await travel("Стена",path)
        await travel("Ход — пост",stairs)
        print("Ошибок ",faults)
        quit(1 if faults else 0)
        return
    root.msaa_3d=Viewport.MSAA_4X
    var doc:=GLTFDocument.new()
    var state:=GLTFState.new()
    assert(doc.append_from_file(OS.get_cmdline_user_args()[1],state)==OK)
    var town:=doc.generate_scene(state)
    world.add_child(town)
    for m in town.find_children("*","MeshInstance3D",true,false):
        if m.name in ["SM_turm-8","SM_Stadtmauer","SM_Boden_Stadt"]: m.visible=false
    for i in 2:
        var p:Array=data.views[i]
        camera.position=Vector3(p[0],p[1],p[2])
        camera.look_at(tower.global_position+Vector3.UP*6.5)
        await snap("lane"+str(i),38.)
    for i in 32:
        camera.position=points[0].lerp(points[1],i/31.)+Vector3.UP*1.65
        camera.look_at(tower.global_position+Vector3.UP*(6.-.06*i))
        camera.fov=52.
        await RenderingServer.frame_post_draw
        if i%6==0:
            var im:=root.get_texture().get_image()
            im.resize(360,254)
            im.save_jpg(OS.get_cmdline_user_args()[0]+"/step"+str(i)+".jpg")
    town.visible=false
    await view(tower,"face",Vector3(.8,1.65,14),Vector3(0,6.1,0),57.)
    await view(tower,"south",Vector3(-4.05,1.65,2.52),Vector3(-1.74,2.15,-.76),61.)
    await view(tower,"north",Vector3(4.,1.65,2.),Vector3(1.71,2.37,-.76),65.)
    await view(tower,"mend",Vector3(-.48,1.65,4.23),Vector3(.1,1.07,1.92),59.)
    await view(tower,"entry",Vector3(-3.79,6.37,-1.44),Vector3(.07,5.99,-1.),65.)
    await view(tower,"turn",Vector3(.43,6.37,-1.72),Vector3(.06,5.81,.65),69.)
    await view(tower,"look",Vector3(-.43,8.99,-1.02),Vector3(1.24,9.12,1.12),65.)
    await view(tower,"cap",Vector3(3.76,12.67,5.2),Vector3(0,11.67,0),43.)
    for lod in 3:
        for host in [model,world.get_node("curtain_schotten_north"),world.get_node("curtain_west_north")]:
            for obj:MeshInstance3D in host.find_children("*","MeshInstance3D",true,false):
                obj.visible=obj.name.ends_with("LOD"+str(lod))
        await view(tower,"level"+str(lod),Vector3(-16.,1.65,19.),Vector3(0,6.35,0),39.)
    quit(1 if faults else 0)
