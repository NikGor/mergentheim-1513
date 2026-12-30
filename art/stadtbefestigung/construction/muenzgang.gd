extends SceneTree
## Папка проверки из muenzgang_check.py. Сцена и ресурсы выпуска доступны только на чтение.
var w:=OS.get_cmdline_user_args()[0]
var mode:=OS.get_cmdline_user_args()[1]
var scene
var cam:=Camera3D.new()
var faults:=0
var tower:Node3D
var post:Node3D
var views:=[
    ["front",Vector3(141.51,2.0,-113.76),Vector3(144.96,4.55,-121.4),65.],
    ["passage",Vector3(140.32,2.1,-125.92),Vector3(144.7,4.87,-121.37),77.],
    ["street",Vector3(141.88,2.05,-112.91),Vector3(145.33,4.96,-121.90),60.],
    ["top",Vector3(69.54,3.71,-42.25),Vector3(70.29,1.24,-45.9),58.],
    ["rear",Vector3(139.04,1.98,-124.9),Vector3(144.36,5.63,-121.76),77.],
    ["watch",Vector3(141.23,2.02,-115.5),Vector3(144.7,6.51,-121.72),58.],
    ["deck",Vector3(147.63,6.40,-123.62),Vector3(146.03,6.78,-121.77),81.],
    ["throat",Vector3(146.8,6.16,-151.66),Vector3(145.95,5.95,-145.45),67.],
    ["tie",Vector3(151.3,1.49,-120.88),Vector3(147.94,3.8,-118.19),65.],
    ["swell",Vector3(72.75,2.04,-50.5),Vector3(70.4,1.68,-45.14),53.],
    ["lane",Vector3(144.7,2.1,-104),Vector3(145.5,4.23,-122),44.],
    ["north",Vector3(142,1.9,-132.3),Vector3(145,4.58,-121.4),56.],
    ["bend",Vector3(142.8,1.85,-138),Vector3(146.,3.1,-155.7),39.],
    ["gang",Vector3(147.22,6.45,-128.85),Vector3(146.63,6.65,-120.22),64.],
    ["join",Vector3(154.17,8.35,-110.33),Vector3(147.91,4.53,-119.27),56.],
    ["platform",Vector3(144.83,10.6,-120.49),Vector3(147.56,6.,-128.75),72.],
    ["joint",Vector3(150.31,9.25,-154.2),Vector3(146.68,4.25,-147.65),63.],
    ["city",Vector3(165.99,2.34,-66.92),Vector3(147.75,4.05,-123),22.],
    ["low",Vector3(71.78,2.03,-51.43),Vector3(70.24,1.59,-44.9),44.],
    ["high",Vector3(69.25,3.72,-41.42),Vector3(70.4,.91,-45.86),52.],
    ["foot",Vector3(69.34,2.04,-48.3),Vector3(70.16,.83,-46.17),56.],
    ["side",Vector3(76.4,2.11,-48.5),Vector3(70.1,1.38,-44.85),47.]]

func _initialize()->void:
    scene=load("res://world/market_lane.tscn").instantiate()
    root.add_child(scene)
    current_scene=scene
    run.call_deferred()

func hide_old(id:String)->void:
    var old:=scene.town.get_node(id) as MeshInstance3D
    assert(old.visible)
    old.hide()
    old.get_node("Solid").collision_layer=0
    old.get_node("Solid").collision_mask=0

func install()->void:
    var data:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(w+"/city/rows.json"))
    # Проверка без узких торцов, даже если сборщик пока выводит их в .dat.
    hide_old("SM_Stadtmauer")
    for row:Dictionary in data.items:
        for id:String in row.replaces:hide_old(id)
        var doc:=GLTFDocument.new()
        var state:=GLTFState.new()
        var status:=doc.append_from_file(w+"/city/"+row.id+".glb",state)
        assert(status==OK)
        var obj:=doc.generate_scene(state) as Node3D
        var proxy:=obj.find_child("COL_"+row.asset,true,false) as MeshInstance3D
        var pieces:=obj.find_children("SM_*","MeshInstance3D",true,false)
        assert(pieces.size()==3 and proxy!=null)
        obj.name=row.id
        scene.add_child(obj)
        scene.city.roots[row.id]=obj
        scene.city.install(obj,row,pieces,proxy)
    assert(scene.city.errors.is_empty())
    # Маршруты считаются от оси L60, как при построении площадок.
    tower=scene.city.roots.curtain_muenz_post
    post=scene.city.roots.pfarrstieg

func photo(label:String)->void:
    for i in 5:await RenderingServer.frame_post_draw
    var e:=root.get_texture().get_image().save_jpg(w+"/"+mode+"/"+label+".jpg",.969)
    assert(e==OK)
    print("Кадр ",mode," ",label)

func hit(a:Vector3,b:Vector3)->Dictionary:
    var space:=cam.get_world_3d().direct_space_state
    return space.intersect_ray(PhysicsRayQueryParameters3D.create(a,b))

func old_volume()->void:
    var rect:=root.get_visible_rect().size
    var prev:=""
    for i in range(34,76):
        var from:=cam.global_position
        var object:=hit(from,from+cam.project_ray_normal(rect*Vector2(i*.01,.485))*100.)
        if object.is_empty():continue
        var name:=str(object.collider.get_parent().name)
        if name!=prev:print("Исходник ",i," % ",name," ",object.position)
        prev=name

func views_from_street()->void:
    for v:Array in views:
        cam.position=v[1]
        cam.look_at(v[2])
        cam.fov=v[3]
        await photo(v[0])
        if v[0]=="lane" and mode=="initial":old_volume()
    if mode=="initial":return
    for v:Array in [["tower",tower],["garden",post],["house",scene.city.roots.o13_detail]]:
        var obj:Node3D=v[1]
        var focus:=Vector3(0,3.75,0)
        if obj==post:focus=Vector3(0,1.26,-1.7)
        if obj==tower:focus.z=4.
        cam.global_position=obj.to_global(Vector3(0,1.65,focus.z+8.))
        if obj==tower:
            var offset:=Vector3(sqrt(64.-2.1*2.1),0.,2.1)
            cam.global_position=obj.to_global(Vector3(0,1.65,4.)+offset)
            focus.y=4.94
        cam.look_at(obj.to_global(focus))
        cam.fov=58.
        await photo(v[0])
    for i in 49:
        cam.position=Vector3(141.36,2.01,-115.-i*.273)
        cam.look_at(Vector3(144.28,5.18,-121.85))
        cam.fov=83.
        await RenderingServer.frame_post_draw
        if i%12==0:await photo("pass"+str(i))
    for i in 45:
        var t:=i/44.
        cam.position=Vector3(70.,2.05+clampf(t*6.-1.3,0.,3.4)*.4853,-48.+6.*t)
        cam.look_at(Vector3(69.64,1.35+1.91*t,cam.position.z+2.6))
        cam.fov=66.
        await RenderingServer.frame_post_draw
        if i%11==0:await photo("step"+str(i))

func travel(label:String,points:Array)->void:
    var walker=scene.walker
    var missed:=0
    var steps:=0
    var peak:=0.
    walker.place(points[0]+Vector3.UP*.04,0.,0.)
    for j in 9:walker.step(Vector3.ZERO,false,1./60.)
    for way in 2:
        for i in range(1,points.size()):
            var left:=ceili(points[i-1].distance_to(points[i])*80.)+66
            while left>0:
                var offset:Vector3=points[i]-walker.position
                offset.y=0
                if offset.length()<.026:break
                var h:float=walker.position.y
                walker.step(offset.normalized(),false,1./60.)
                peak=maxf(peak,absf(walker.position.y-h))
                left-=1
                steps+=1
                if steps%32==0:await physics_frame
            if left==0 or absf(points[i].y-walker.position.y)>.25:
                print("Стоп ",label," ",way," ",i," ",walker.position," → ",points[i]," №16 ",tower.to_local(walker.position))
                missed+=1
                break
        if missed:break
        points.reverse()
    faults+=missed
    print(label," Walker ",steps," сбоев ",missed," скачок ",peak)

func cart(label:String)->void:
    var space:=cam.get_world_3d().direct_space_state
    var box:=BoxShape3D.new()
    box.size=Vector3(2.40,2.35,.12)
    var query:=PhysicsShapeQueryParameters3D.new()
    query.shape=box
    query.exclude=[scene.walker.get_rid()]
    var minimum:=INF
    var narrow:=0.
    var names:=[]
    var step:=0.
    var prev:=0.
    var blocked:=0
    for i in range(541):
        var z:=-165.+i*.10
        var x:=143.4-1.2*clampf((z+152.)/15.,0.,1.)+2.35*clampf((z+119.)/8.,0.,1.)
        var ground:=-INF
        for side in [-1.2,0.,1.2]:
            for delta in [-.06,.06]:
                var q:=Vector3(x+side,1.33,z+delta)
                var floor_hit:=hit(q,q-Vector3.UP*3.1)
                if floor_hit.is_empty():
                    faults+=1
                    return
                ground=maxf(ground,floor_hit.position.y)
        if i:step=maxf(step,absf(prev-ground))
        prev=ground
        query.transform=Transform3D(Basis.IDENTITY,Vector3(x,ground+1.215,z))
        var obstructions:=space.intersect_shape(query,1)
        if not obstructions.is_empty():
            if blocked<3:print("Воз ",i," ",z," ",obstructions[0].collider.get_path())
            blocked+=1
        for h in [.35,1.45,2.35]:
            var a:=Vector3(x,ground+h,z)
            var left:=hit(a,a-Vector3.RIGHT*12.)
            var right:=hit(a,a+Vector3.RIGHT*12.)
            if left.is_empty() or right.is_empty():continue
            var width:float=right.position.x-left.position.x
            if width<minimum:
                minimum=width
                narrow=z
                names=[left.collider.get_parent().name,right.collider.get_parent().name]
    print(label," воз 541 сечение, минимум ",minimum," при Z ",narrow," ",names," скачок ",step," преград ",blocked)
    faults+=blocked
    if step>.16:faults+=1

func test()->void:
    for x in [-.39,0.,.39]:
        var path:=[]
        for i in range(15):
            var d:=i*.34-.68
            path.append(post.to_global(Vector3(x,clampf(d/3.4,0.,1.)*1.65,-d)))
        await travel("Pfarrgang "+str(x),path)
    var route:=[]
    for p:Vector3 in [Vector3(-3.26,4.85,.22),Vector3(-1.54,4.78,.22),Vector3(-1.54,4.72,1.69),
        Vector3(-1.13,4.72,1.69),Vector3(1.13,6.84,1.69),Vector3(1.53,6.84,1.69),
        Vector3(1.53,6.84,3.1),Vector3(1.13,6.84,3.1),Vector3(-1.13,8.96,3.1),
        Vector3(-1.54,8.96,3.1),Vector3(-1.54,8.96,1.65),Vector3(1.48,8.96,1.65)]:
        route.append(tower.to_global(p))
    await travel("Башня",route)
    var walk:=[]
    for p:Array in [[148.68,-166.4,4.37],[148.29,-165.,4.39],[146.24,-149.2,4.59],[146.13,-148.,4.61],[145.99,-146.,4.64],
        [147.51,-126.7,4.9],[147.63,-124.25,4.8],[147.78,-122.,4.7],[148.,-118.24,4.42]]:
        walk.append(Vector3(p[0],p[2],p[1]))
    await travel("Боевой ход",walk)
    var lane:=[]
    for i in range(55):
        var z:=-165.+i
        var x:=143.4 if z< -143 else 142.2
        var q:=hit(Vector3(x,1.35,z),Vector3(x,-2,z))
        assert(not q.is_empty())
        lane.append(q.position)
    await travel("Münzgasse",lane)

func run()->void:
    for i in 15:await process_frame
    var ui=scene.get_node("UI")
    ui.open(ui.Screen.WALK)
    ui.hud.quiet=true
    ui.hide()
    scene.walker.automated=true
    scene.add_child(cam)
    cam.near=.078
    cam.make_current()
    scene.sun.rotation_degrees=Vector3(-38,-51,0)
    scene.sun.directional_shadow_max_distance=155
    root.msaa_3d=Viewport.MSAA_4X
    if mode!="initial":
        cart("До")
        install()
        await physics_frame
        await physics_frame
    if mode!="initial":cart("После")
    if mode!="test":await views_from_street()
    if mode!="initial":await test()
    print("Ошибок ",faults)
    quit(1 if faults else 0)
