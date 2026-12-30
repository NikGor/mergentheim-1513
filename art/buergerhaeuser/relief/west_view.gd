extends SceneTree
# Одноразовая примерка в копии выпуска до этих замен. Файлы города не меняются.
var work:=OS.get_cmdline_user_args()[0]
var source:=OS.get_cmdline_user_args()[1]
var scene
var eye:=Camera3D.new()
var failed:=false


func _initialize()->void:
    scene=load("res://world/market_lane.tscn").instantiate()
    root.add_child(scene)
    current_scene=scene
    run.call_deferred()


func view(tag:String, version:String, pos:Vector3, focus:Vector3, fov:float)->void:
    eye.near=10. if tag=="969" else .05
    eye.position=pos
    eye.look_at(focus)
    eye.fov=fov
    for i in 7:await RenderingServer.frame_post_draw
    var image:=root.get_texture().get_image()
    var path:=work.path_join("shots/film"+tag+version+".jpg")
    assert(image.save_jpg(path,.94)==OK)
    print(tag," ",version," ",pos)


func put(row:Dictionary)->void:
    if row.current:
        var prior:Node3D=scene.city.roots[row.id]
        prior.hide()
        prior.get_node("Solid").collision_layer=0
        prior.name="Earlier"+row.asset
    else:
        var old=scene.city.locate(row.replaces[0],scene.town,scene.placeholders)
        assert(old and old.visible and old.name=="SM_"+row.previous)
        scene.set_placeholder_enabled(old.name,false)
    var doc:=GLTFDocument.new()
    var state:=GLTFState.new()
    assert(doc.append_from_file(source.path_join(row.asset+".glb"),state)==OK)
    var home:=doc.generate_scene(state) as Node3D
    var pieces:=home.find_children("SM_*","MeshInstance3D",true,false)
    var proxy:=home.find_child("COL_"+row.asset,true,false) as MeshInstance3D
    assert(proxy and pieces.size()==3)
    var face:=Vector2(row.street[0]-row.origin[0],row.street[1]-row.origin[1]).normalized()
    row.front=[face.x,face.y]
    home.name=row.id
    scene.add_child(home)
    scene.city.install(home,row,pieces,proxy)
    scene.city.palette.library.house_age(home,row.house_age,1.)
    assert(scene.city.errors.is_empty())


func run()->void:
    for i in 18:await process_frame
    var ui=scene.get_node("UI")
    ui.open(ui.Screen.WALK)
    ui.hud.quiet=true
    ui.hide()
    scene.walker.automated=true
    scene.add_child(eye)
    eye.far=7500
    eye.make_current()
    scene.get_node("Day").environment.fog_enabled=false
    scene.sun.rotation_degrees=Vector3(-36,-51,0)
    scene.sun.directional_shadow_max_distance=155
    root.msaa_3d=Viewport.MSAA_4X
    var rows:Array=JSON.parse_string(FileAccess.get_file_as_string(work.path_join("west.json")))
    # В черновом выпуске overlay.batch_houses объединяет видимые серые
    # коробки. На стенде надо снова переключать только по одной.
    var paint:Material
    for part in scene.placeholders.values():
        if part.visible and part.layers==0 and (part.name.begins_with("SM_Haus_") or part.name.begins_with("SM_Scheune_")):
            paint=part.material_override
            part.layers=1
            part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_ON
    if paint:
        for group in scene.town.get_children():
            if group is MeshInstance3D and group.material_override==paint and group.name not in scene.placeholders:
                group.hide()
    for row in rows:
        if row.prior:put(row)
    for version in ["old","new"]:
        if version=="new":
            for row in rows:
                if not row.prior:put(row)
            await physics_frame
            await physics_frame
        # ring_check.fit, поза M листа 95. Поворачиваем объектив к западной стене.
        await view("969",version,Vector3(-1355.2898,312.1384,696.1425),Vector3(-150,7,-126),3.7)
        for shot in [["968",-159.,-175.,-137.,5.3,-165.,54.],["976",-145.,-114.,-167.,5.25,-105.,55.],
                     ["977",-136.,-113.4,-117.,5.8,-106.,54.],["989",-185.,99.,-164.,5.4,94.,57.],
                     ["990",-120.,115.,-140.,5.65,102.,55.],["991",-90.,-3.,-83.,5.3,-19.,57.]]:
            var pos:=Vector3(shot[1],0,shot[2])
            var ray:=PhysicsRayQueryParameters3D.create(pos+Vector3.UP*5.,pos-Vector3.UP*6.)
            var hit:=eye.get_world_3d().direct_space_state.intersect_ray(ray)
            assert(not hit.is_empty())
            pos.y=hit.position.y+1.65
            await view(shot[0],version,pos,Vector3(shot[3],shot[4],shot[5]),shot[6])
    var routes:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(work.path_join("routes.json")))
    var clear:=0
    for label in routes:
        clear+=cart(label,routes[label])
    if failed:
        quit(1)
        return
    print("PASS west ",rows.size()," yards ",routes.size()," sections ",clear)
    quit()

# Поперечный габарит как на стенде зелени. Отступ до закрытой створки 35 см.
func cart(label:String, data:Array)->int:
    var space:=eye.get_world_3d().direct_space_state
    var line:Array=data[2]
    var box:=BoxShape3D.new()
    box.size=Vector3(1.2,1.76,.14)
    var query:=PhysicsShapeQueryParameters3D.new()
    query.shape=box
    query.exclude=[scene.walker.get_rid()]
    var total:=0
    var bad:=0
    var y:float=data[0]
    for i in range(1,line.size()):
        var a:=Vector2(line[i-1][0],line[i-1][1])
        var b:=Vector2(line[i][0],line[i][1])
        if i==1:a=a.move_toward(b,.35)
        var steps:=ceili(a.distance_to(b)/.1)
        var axis:=Basis(Vector3.UP,atan2(b.x-a.x,b.y-a.y))
        for j in steps+1:
            var q:=a.lerp(b,float(j)/steps)
            var p:=Vector3(q.x,y,q.y)
            var ray:=PhysicsRayQueryParameters3D.create(p+Vector3.UP*1.25,p-Vector3.UP*1.5)
            ray.exclude=query.exclude
            var ground:=space.intersect_ray(ray)
            total+=1
            if ground.is_empty():
                if not bad:print("BLOCK ",label," грунт ",q)
                bad+=1
                continue
            query.transform=Transform3D(axis,ground.position+Vector3.UP*1.02)
            var hits:=space.intersect_shape(query,1)
            if not hits.is_empty():
                if not bad:print("BLOCK ",label," ",q," ",hits[0].collider.get_path())
                bad+=1
            else:
                y=ground.position.y
    if bad:failed=true
    print("YARD ",label," ",data[1]," ",total-bad,"/",total)
    return total-bad
