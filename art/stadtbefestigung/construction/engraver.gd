extends SceneTree
var w:=OS.get_cmdline_user_args()[0]
var mode:=OS.get_cmdline_user_args()[1]
var scene
var cam:=Camera3D.new()
var views:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(w+"/views.json"))
var pts:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(w+"/pts.json"))
var change:=[9,19,17,6,7,2]
func _initialize()->void:
    scene=load("res://world/market_lane.tscn").instantiate()
    root.add_child(scene)
    current_scene=scene
    run.call_deferred()

func photo(label:String)->void:
    for i in 6:await RenderingServer.frame_post_draw
    var im:=root.get_texture().get_image()
    print("Кадр ",mode," ",label," ",im.get_size())
    assert(im.save_jpg(w+"/"+mode+"/"+label+".jpg",.965)==OK)

func check_post(nine:Node3D)->int:
    # Как в sanzen.gd, маршрут от порога до верхнего ограждения и ответвление на ход.
    var start:=[Vector3(-1.1,0.,3.55),Vector3(-1.1,0.,2.13),Vector3(-1.1,2.51,-1.16),
        Vector3(-1.1,2.51,-1.54),Vector3(0,2.51,-1.54),Vector3(0,2.51,-1.16),
        Vector3(0,4.72,1.04),Vector3(0,4.72,1.48)]
    var post:=[Vector3(1.1,4.72,1.48),Vector3(1.1,4.72,1.04),Vector3(1.1,7.5,-1.88),
        Vector3(1.1,7.5,-2.52),Vector3(-1.13,7.5,-2.52),Vector3(-1.13,7.5,.51)]
    var walk:=[Vector3(-1.08,4.72,1.48),Vector3(-1.08,4.72,-2.36)]
    var space:=nine.get_world_3d().direct_space_state
    var player:=CapsuleShape3D.new()
    player.radius=.31
    player.height=1.85
    var query:=PhysicsShapeQueryParameters3D.new()
    query.shape=player
    var errors:=0
    var samples:=0
    for route:Array in [start+post,start+walk]:
        for way in 2:
            route.reverse()
            var prev:=Vector3.ZERO
            for i in range(1,route.size()):
                var a:=nine.to_global(route[i-1]+Vector3.FORWARD*2.)
                var b:=nine.to_global(route[i]+Vector3.FORWARD*2.)
                var count:=ceili(a.distance_to(b)/.05)
                for j in count+1:
                    var p:=a.lerp(b,float(j)/count)
                    var floor_hit:=space.intersect_ray(PhysicsRayQueryParameters3D.create(p+Vector3.UP*.28,p-Vector3.UP*.32))
                    samples+=1
                    if floor_hit.is_empty():
                        errors+=1
                        continue
                    var at:Vector3=floor_hit.position+Vector3.UP*1.078
                    query.transform=Transform3D(Basis.IDENTITY,at)
                    query.motion=Vector3.ZERO if prev==Vector3.ZERO else prev-at
                    if not space.intersect_shape(query,1).is_empty() or space.cast_motion(query)[0]<.999:
                        errors+=1
                    prev=at
    print("Tower09 ",samples," проб, ошибок ",errors)
    return errors


func run()->void:
    for i in 18:await process_frame
    var ui=scene.get_node("UI")
    ui.open(ui.Screen.WALK)
    ui.hud.quiet=true
    ui.hide()
    scene.walker.automated=true
    scene.add_child(cam)
    cam.far=7500
    cam.near=.23
    cam.make_current()
    scene.get_node("Day").environment.fog_enabled=false
    scene.sun.rotation_degrees=Vector3(-36,-51,0)
    scene.sun.directional_shadow_max_distance=155
    root.msaa_3d=Viewport.MSAA_4X
    if mode=="final":
        var ids:Array=change.map(func(n:int):return pts[str(n)].id)
        ids.append("curtain_sanzen_north")
        for id:String in ids:
            var obj:Node3D=scene.city.roots[id]
            var doc:=GLTFDocument.new()
            var state:=GLTFState.new()
            assert(doc.append_from_file(w+"/city/"+id+".glb",state)==OK)
            var replacement:=doc.generate_scene(state) as Node3D
            var row:Dictionary=scene.city.rows.filter(func(r:Dictionary):return r.id==id)[0]
            var proxy:=replacement.find_child("COL_"+row.asset,true,false) as MeshInstance3D
            var pieces:=replacement.find_children("SM_*","MeshInstance3D",true,false)
            assert(pieces.size()==3 and proxy!=null)
            var parent:=obj.get_parent()
            parent.remove_child(obj)
            obj.free()
            scene.city.roots[id]=replacement
            replacement.name=id
            parent.add_child(replacement)
            scene.city.install(replacement,row,pieces,proxy)
        assert(scene.city.errors.is_empty())
        await physics_frame
        await physics_frame
    for tag in ["M","L"]:
        var f:Array=views[tag].cam
        cam.position=Vector3(f[0],f[2],f[1])
        cam.rotation_degrees=Vector3(-f[4],-f[3],0)
        cam.fov=rad_to_deg(2.*atan(1080./f[5]))
        await photo(tag)
        for key in views[tag].refs:
            var p:Array=pts[key].xyz
            print(tag,key," на снимке ",cam.unproject_position(Vector3(p[0],p[2],p[1])))
    cam.near=.065
    for n in change+[8,13]:
        var v:Array=pts[str(n)].xyz
        var mid:=Vector3(v[0],v[2]-pts[str(n)].peak,v[1])
        var h:float={9:19.,19:17.,17:15.,6:21.,7:17.,2:15.,8:16.,13:16.5}[n]
        var dir:=Vector3(-1.,.04,.46).normalized()
        if n==19 or n==13:dir=Vector3(.40,.115,1.).normalized()
        if n==17:dir=Vector3(-1.,.093,-.57).normalized()
        if n==2:dir=Vector3(-1.,.117,-.985).normalized()
        cam.position=mid+dir*27.+Vector3.UP*h*.48
        cam.look_at(mid+Vector3.UP*h*.62)
        cam.fov=rad_to_deg(2.*atan(h*.51/27.))
        await photo(str(n))
        # Дальние щипцы Мериана обращены на запад. Снимаем и с городской
        # стороны, где закрывающая нижний ярус застройка меняет контур.
        if n in [2,17]:
            for i in 2:
                var from_west:=Vector3(-1.,.23 if i else .14,.57 if i else .28).normalized()
                cam.position=mid+from_west*27.+Vector3.UP*h*.48
                cam.look_at(mid+Vector3.UP*h*.62)
                await photo(str(n)+"west"+str(i))
        if mode=="final":
            var front:Array=pts[str(n)].front
            var city:=Vector3(front[0],0,front[1])
            cam.position=mid+city*8.5+Vector3.UP*6.86
            if n==9:
                cam.position=Vector3(-184.676,2.4791,44.069)
            cam.look_at(mid+Vector3.UP*9.2)
            cam.fov=78.
            await photo("back"+str(n))
    cam.position=Vector3(-6,2.,-7)
    cam.look_at(Vector3(-210,15.,45))
    cam.fov=52
    await photo("market")
    var nine:Node3D=scene.city.roots["tower_09"]
    var errors:=check_post(nine)
    cam.position=Vector3(-111.5,2.1,56.623)
    cam.look_at(nine.global_position+Vector3.UP*7)
    cam.fov=36.
    await photo("ochsengasse")
    cam.position=nine.to_global(Vector3(-4.,12.5,-11.))
    cam.look_at(nine.to_global(Vector3(-1.86,10.82,-4.47)))
    cam.fov=27
    await photo("eaves")
    for j in 49:
        var a:=lerpf(-.81,.95,j/48.)
        cam.position=nine.to_global(Vector3(21.*sin(a),1.65,-2.-21.*cos(a)))
        cam.look_at(nine.to_global(Vector3(0,8.4,-2.)))
        cam.fov=56
        await RenderingServer.frame_post_draw
        if j%12==0:await photo("walk"+str(j))
    if errors:
        quit(1)
        return
    print("PASS ring")
    quit()
