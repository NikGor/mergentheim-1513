extends SceneTree
## Папка проверки из wachbach_check.py. Сцена и ресурсы выпуска доступны только на чтение.
var w:=OS.get_cmdline_user_args()[0]
var mode:=OS.get_cmdline_user_args()[1]
var scene
var cam:=Camera3D.new()
var faults:=0
var post:Node3D
var views:=[
    ["gate",Vector3(-246.46,3.01,12.30),Vector3(-316.,5.2,45.6),39.],
    ["near",Vector3(-252.45,3.13,15.78),Vector3(-316.,5.,44.),31.],
    ["exit",Vector3(-238.61,2.88,8.19),Vector3(-317.,4.,46.),42.],
    ["bend",Vector3(-279.,3.91,35.),Vector3(-318.,5.,35.),39.],
    ["road",Vector3(-296.55,4.52,49.12),Vector3(-318.,6.1,25.),46.],
    ["wall",Vector3(-234.04,7.44,18.55),Vector3(-317.,4.7,40.5),39.],
    ["sky",Vector3(-284.,52.,39.),Vector3(-318.,1.,34.),63.],
    ["east",Vector3(-264.91,3.825,24.21),Vector3(-273.,2.11,31.),54.],
    ["kiln",Vector3(-325.2,5.63,63.9),Vector3(-345.,6.46,53.35),51.],
    ["yard",Vector3(-331.68,6.11,65.35),Vector3(-344.3,6.44,53.14),55.],
    ["shed",Vector3(-349.3,6.63,78.6),Vector3(-362.,7.53,68.4),56.],
    ["ramp",Vector3(-258.56,3.32,20.36),Vector3(-270.,2.21,29.),49.],
    ["jet",Vector3(-309.95,4.92,20.73),Vector3(-315.44,2.38,22.26),46.],
    ["run",Vector3(-308.53,4.923,24.),Vector3(-315.44,2.51,22.2),43.],
    ["office",Vector3(-305.41,4.814,21.03),Vector3(-319.51,5.82,24.4),57.],
    ["lane",Vector3(-300.65,4.67,32.13),Vector3(-319.32,5.45,24.4),48.],
    ["high",Vector3(-232.32,7.53,26.8),Vector3(-310.,3.4,36.),32.],
    ["west",Vector3(-304.85,5.08,56.20),Vector3(-317.,4.,63.),55.],
    ["under",Vector3(-270.,.35,24.),Vector3(-273.,1.,30.),68.],
    ["stay",Vector3(-254.1,3.13,13.2),Vector3(-312.,5.,38.),30.],
    ["mouth",Vector3(-306.82,4.88,27.56),Vector3(-317.,4.62,24.38),56.],
    ["rotor",Vector3(-310.42,3.98,21.03),Vector3(-315.44,2.29,22.26),58.],
    ["port",Vector3(-308.56,4.88,29.24),Vector3(-317.05,4.43,28.),53.],
    ["over",Vector3(-309.82,3.98,33.42),Vector3(-315.5,2.23,30.50),54.],
    ["work",Vector3(-301.33,4.84,33.65),Vector3(-319.8,6.53,24.47),47.],
    ["out",Vector3(-309.65,4.85,13.8),Vector3(-316.41,3.15,23.12),64.],
    ["stair",Vector3(72.75,2.04,-50.5),Vector3(70.4,1.68,-45.14),53.]]
func _initialize()->void:
    scene=load("res://world/market_lane.tscn").instantiate()
    root.add_child(scene)
    current_scene=scene
    run.call_deferred()

func photo(label:String)->void:
    for i in 5:await RenderingServer.frame_post_draw
    var e:=root.get_texture().get_image().save_jpg(w+"/"+mode+"/"+label+".jpg",.969)
    assert(e==OK)
    print("Кадр ",mode," ",label)

func hit(a:Vector3,b:Vector3)->Dictionary:
    var space:=cam.get_world_3d().direct_space_state
    return space.intersect_ray(PhysicsRayQueryParameters3D.create(a,b))
func hide_old(id:String)->void:
    var old:=scene.town.get_node(id) as MeshInstance3D
    assert(old.visible)
    old.hide()
    old.get_node("Solid").collision_layer=0
    old.get_node("Solid").collision_mask=0

func install()->void:
    var data:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(w+"/city/rows.json"))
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
func travel(label:String,points:Array,running:=false)->void:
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
                if offset.length()<.025:break
                var h:float=walker.position.y
                walker.step(offset.normalized(),running and offset.length()>.12,1./60.)
                peak=maxf(peak,absf(walker.position.y-h))
                left-=1
                steps+=1
                if steps%32==0:await physics_frame
            if left==0 or absf(points[i].y-walker.position.y)>.25:
                print("Стоп ",label," ",way," ",i," ",walker.position," → ",points[i])
                missed+=1
                break
        if missed:break
        points.reverse()
    faults+=missed
    print(label," Walker ",steps," сбоев ",missed," скачок ",peak)
func test()->void:
    post=scene.city.roots.pfarrstieg
    for x in [-.39,0.,.39]:
        var path:=[]
        for i in range(15):
            var d:=i*.34-.68
            path.append(post.to_global(Vector3(x,clampf(d/3.4,0.,1.)*1.65,-d)))
        await travel("Pfarrgang "+str(x),path)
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
        install()
        motion()
        await physics_frame
        await physics_frame
        if mode=="yard":
            await visit_yard()
        else:
            await test()
            await roads()
    if mode not in ["test","yard"]:
        for v:Array in views:
            cam.position=v[1]
            cam.look_at(v[2])
            cam.fov=v[3]
            await photo(v[0])
        await wall_view()
        if mode!="initial":await in_motion()
    print("Ошибок ",faults)
    quit(1 if faults else 0)

func motion()->void:
    var drive:=preload("res://wachbach_drive.gd").new()
    drive.attach(scene.city.roots.obere_muehle)
    drive.set_process(false)
    for i in 288:drive.advance(1./48.)
    var mark:=absf(angle_difference(0.,drive.phase))
    drive.set_flow(0.)
    drive.advance(15.)
    print("Оборот ",mark," закрыто ",drive.ratio," подъём ",drive.gates[0].position.y)
    if mark>.0001 or drive.ratio>.0001:faults+=1
    drive.set_flow(10.)
    drive.advance(15.)
    if absf(drive.gates[0].position.y-.17)>.001:faults+=1
    drive.set_flow(drive.NOMINAL)
    drive.advance(15.)
    drive.set_process(true)

func route(points:Array)->Array:
    var path:=[]
    for p:Array in points:
        var q:=Vector3(p[0],p[2]+.82,p[1])
        var ground:=hit(q,q-Vector3.UP*2.)
        assert(not ground.is_empty())
        path.append(ground.position)
    return path

func wagon(label:String,path:Array)->void:
    var physics:=cam.get_world_3d().direct_space_state
    var gabarit:=BoxShape3D.new()
    gabarit.size=Vector3(2.80,2.38,.118)
    var query:=PhysicsShapeQueryParameters3D.new()
    query.shape=gabarit
    query.exclude=[scene.walker.get_rid()]
    var total:=0
    var stopped:=0
    var last:=-INF
    var peak:=0.
    for j in range(1,path.size()):
        var a:Vector3=path[j-1]
        var b:Vector3=path[j]
        var dir:=(b-a).slide(Vector3.UP).normalized()
        var basis:=Basis.looking_at(dir)
        var count:=ceili(a.distance_to(b)*10.)
        for k in count:
            var p:=a.lerp(b,float(k)/count)
            var top:=-INF
            for offset in [-1.4,0.,1.4]:
                var q:Vector3=p+Vector3.UP*.84+basis.x*offset
                var floor_hit:=hit(q,q-Vector3.UP*2.)
                if floor_hit.is_empty():
                    faults+=1
                    return
                top=maxf(top,floor_hit.position.y)
            if total:peak=maxf(peak,absf(top-last))
            last=top
            p.y=top+1.228
            query.transform=Transform3D(basis,p)
            var contacts:=physics.intersect_shape(query,1)
            if not contacts.is_empty():
                if stopped<3:print("Помеха ",p," ",contacts[0].collider.get_parent().name)
                stopped+=1
            total+=1
    print(label," воз 2,8 м ",total," сечений, препятствий ",stopped,", скачок ",peak)
    faults+=stopped
    if peak>.125:faults+=1

func roads()->void:
    var first:Node3D=scene.city.roots.muehlwehrtor_steg
    for d in [-2.6,-1.2,-.25,1.1]:
        var center:=first.to_global(Vector3(0,.84,-d))
        for sign in [-1,1]:
            var h:=hit(center,center+first.basis.x*sign*4.)
            if not h.is_empty():print("Борт ",d," ",h.collider.get_parent().name," ",first.to_local(h.position).x)
    var lane:=route([[-237.,7.22,1.08],[-238.497,8.047,1.22],[-251.3978,15.198,1.44],
        [-257.489,18.575,1.61],[-264.291,23.875,2.049],[-277.251,33.975,2.496],
        [-280.3,36.07,2.34],[-289.,42.,2.62],[-303.,55.,3.12],[-305.414,56.524,3.46],
        [-320.629,64.554,3.94],[-324.,66.33,3.79],[-330.,69.5,4.0]])
    var mill:=route([[-297.3,48.2,2.81],[-297.5,41.6,2.86],[-298.1,36.9,2.87],[-299.05,33.2,2.94],
        [-300.4,30.9,2.97],[-302.3,29.3,3.04],[-304.4,28.8,3.11],[-307.4,28.8,3.21],[-315.34,28.8,3.68]])
    wagon("Boxberg",lane)
    wagon("Подвоз",mill)
    mill.append(Vector3(-316.89,3.76,28.8))
    await travel("Boxberg",lane)
    await travel("Помост",mill)
    await travel("Осмотр",route([[-307.,23.,3.2],[-309.,23.,3.25],[-309.44,17.4,3.25],[-309.44,26.,3.25]]))
    for bridge in ["wachbach_oststeg","wachbach_weststeg","muehlwehrtor_steg"]:
        var node:Node3D=scene.city.roots[bridge]
        var far:=16.4308 if bridge=="wachbach_oststeg" else (17.204 if bridge=="wachbach_weststeg" else 14.75)
        var rise:=.4473 if bridge=="wachbach_oststeg" else (.4806 if bridge=="wachbach_weststeg" else .222)
        for side in [-1.38,0.,1.38]:
            var paths:=[]
            for d:float in [-2.6,-1.2,0.,far/2,far,far+1.2,far+2.6]:
                # Сначала узкая щека передних ворот (±1,64), затем край настила (±2,02).
                var shift:float=side*.88 if bridge=="muehlwehrtor_steg" and d<.01 else side
                var p:=node.to_global(Vector3(shift,rise*d/far,-d))
                paths.append([p.x,p.z,p.y])
            await travel(bridge+" "+str(side),route(paths),true)

func in_motion()->void:
    var start:=Vector3(-309.44,4.90,25.81)
    var end:=Vector3(-309.44,4.90,17.79)
    var times:=[]
    cam.fov=51.
    for i in 24:await RenderingServer.frame_post_draw
    for i in 77:
        var began:=Time.get_ticks_usec()
        cam.position=start.lerp(end,i/76.)
        cam.look_at(Vector3(-315.27,2.38,22.17))
        await RenderingServer.frame_post_draw
        if i%19==0:await photo("walk"+str(i))
        elif i>6:times.append((Time.get_ticks_usec()-began)/1000.)
    times.sort()
    print("Кадр в движении, мс ",times.size()," медиана ",times[times.size()/2]," p95 ",times[floori(times.size()*.95)])
    for shot in [["detail",Vector3(-309.98,4.90,22.24),Vector3(-315.41,2.305,22.20),49.],
        ["ledge",Vector3(-309.54,4.90,20.06),Vector3(-315.44,2.33,22.25),51.],
        ["desk",Vector3(-308.91,4.90,23.96),Vector3(-315.4,2.64,22.25),55.],
        ["ford",Vector3(-308.89,4.88,33.05),Vector3(-314.,1.98,30.70),53.],
        ["bay",Vector3(-305.68,4.80,18.02),Vector3(-317.,4.89,24.5),61.],
        ["bank",Vector3(-307.4,4.84,20.18),Vector3(-316.9,4.73,24.),63.],
        ["shop",Vector3(-333.9,6.11,64.63),Vector3(-343.45,6.28,53.42),51.],
        ["step",Vector3(70.36,2.07,-51.03),Vector3(70.,1.31,-45.14),55.],
        ["arch",Vector3(-249.32,3.04,13.43),Vector3(-316.,5.2,46.),38.]]:
        cam.position=shot[1]
        cam.look_at(shot[2])
        cam.fov=shot[3]
        await photo(shot[0])
    cam.fov=58.
    for v:Array in [["tower",scene.city.roots.o13_detail],["mill",scene.city.roots.obere_muehle],["stair",post]]:
        var obj:Node3D=v[1]
        cam.position=obj.to_global(Vector3(0,1.65,8.))
        if v[0]=="mill":
            cam.position=obj.to_global(Vector3(8.,1.65,0.))
        cam.look_at(obj.to_global(Vector3(0,1.65,0.)))
        await photo(v[0]+"8")

func wall_view()->void:
    for pt in [Vector3(-230.64952,0.,9.47105),Vector3(-235.,0.,-1.50)]:
        var north:bool=pt.z<0.
        var far:=Vector3(-232.921,0.,-18.1308) if north else Vector3(-222.37346,0.,27.67837)
        var side:=Vector3.UP.cross(far-pt).normalized()
        for i in [3,6,9,12,15]:
            var p:Vector3=pt+(far-pt).normalized()*i+side*(.041 if north else -.041)
            var deck:=hit(p+Vector3.UP*6.38,p+Vector3.UP*4.6)
            if deck.is_empty():continue
            if deck.collider.get_parent().name not in ["curtain_west_south","curtain_west_north"]:
                print("Уточнить ход ",deck.collider.get_parent().name," ",deck.position)
            cam.position=deck.position+Vector3.UP*1.65
            cam.look_at(Vector3(-315.,4.47,37.3))
            cam.fov=32.
            var title:=("north" if north else "south")+str(i)
            print(title," место ",cam.position," ",deck.collider.get_parent().name)
            await photo(title)
    for i in [0,1,2,3]:
        cam.position=Vector3(-232.855,2.64,5.83)+i*Vector3(-1.72,.058,.952)
        cam.look_at(Vector3(-305.,4.7,41.))
        cam.fov=43.
        await photo("tunnel"+str(i))
    if mode=="initial":return
    scene.sun.rotation_degrees=Vector3(-41,59,0)
    for i in 8:await RenderingServer.frame_post_draw
    for v:Array in views:
        if v[0] in ["work","jet","lane","shop","yard","step","bank","east","port","west","over","out","kiln","shed","office","stair","mouth","run","road"]:
            cam.position=v[1]
            cam.look_at(v[2])
            cam.fov=v[3]
            await photo(v[0]+"am")

func visit_yard()->void:
    # Подъезд идёт по следам обода, от середины дороги до площадки перед топкой.
    var run_in:=route([[-330.28,69.36,3.98],[-332.16,67.,4.06],[-333.79,64.7,4.14],
                       [-335.23,62.35,4.25],[-336.92,59.97,4.32]])
    wagon("Ziegelhof",run_in)
    await travel("К печи",run_in,true)
    await travel("К сушилке",route([[-334.,62.,4.2],[-331.6,56.,4.12],[-333.,51.5,4.24],
                                  [-336.7,49.,4.45],[-337.2,44.,4.55],[-336.,40.,4.61]]))
    await travel("К яме",route([[-337.,62.,4.29],[-341.,61.2,4.5],[-343.6,60.5,4.67]]))
    cam.fov=52.
    for i in 121:
        var eye:=Vector3(-285.3,4.28,40.5).lerp(Vector3(-332.24,6.1,65.35),i/120.)
        cam.position=eye
        cam.look_at(Vector3(-338.62,6.54,55.78))
        await RenderingServer.frame_post_draw
        if i%20==0:await photo("road"+str(i))
    var shots:=[
        ["tunnel1",Vector3(-234.575,2.698,6.782),Vector3(-305.,4.7,41.),43.],
        ["hands",Vector3(-341.56,6.21,59.87),Vector3(-343.48,5.11,56.99),54.],
        ["pots",Vector3(-342.25,6.22,60.89),Vector3(-343.57,5.15,57.82),48.],
        ["split",Vector3(-342.57,6.23,57.77),Vector3(-343.43,5.05,55.55),51.],
        ["shelf",Vector3(-337.6,6.14,46.6),Vector3(-339.37,5.86,45.68),48.],
        ["angle",Vector3(-332.25,5.72,59.12),Vector3(-338.57,5.35,55.57),58.],
        ["arch",Vector3(-249.32,3.04,13.43),Vector3(-316.,5.2,46.),38.],
        ["shop",Vector3(-333.9,6.11,64.63),Vector3(-343.45,6.28,53.42),51.],
        ["oven",Vector3(-334.71,5.92,61.76),Vector3(-338.62,5.56,55.78),56.],
        ["fire",Vector3(-335.46,5.91,60.20),Vector3(-337.62,4.93,57.22),47.],
        ["stock",Vector3(-341.02,6.20,61.55),Vector3(-343.65,5.27,57.24),61.],
        ["rack",Vector3(-336.9,6.09,50.35),Vector3(-339.28,6.16,46.6),56.],
        ["row",Vector3(-336.81,6.05,46.7),Vector3(-338.85,6.13,45.55),52.],
        ["pit",Vector3(-341.13,6.18,65.03),Vector3(-344.71,5.00,62.3),54.],
        ["trail",Vector3(-331.91,5.68,67.26),Vector3(-338.28,5.56,56.99),52.],
        ["aerial",Vector3(-329.06,22.64,68.12),Vector3(-342.5,4.55,55.35),62.]]
    for shot in views:
        if shot[0] in ["west","yard","kiln","shed","gate","exit","near"]:shots.append(shot)
    for side in [0,1]:
        scene.sun.rotation_degrees=Vector3(-38,-51,0) if not side else Vector3(-41,59,0)
        for shot in shots:
            cam.position=shot[1]
            cam.look_at(shot[2])
            cam.fov=shot[3]
            await photo(shot[0]+("am" if side else ""))
