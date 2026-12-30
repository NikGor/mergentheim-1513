extends "res://walk.gd"
## Один состав моделей и одинаковый поворот в проверке физики и на снимках.
var filming := "views" in OS.get_cmdline_user_args()

func start() -> void:
    root.add_child(world)
    spec = JSON.parse_string(FileAccess.get_file_as_string("res://travel.json"))
    var town := model("res://assets/stadt.glb")
    city.prepare(town)
    expect(city.errors.is_empty(),"Ошибка списка города")
    var hidden: Array = JSON.parse_string(FileAccess.get_file_as_string("res://hide.json"))
    hidden.append_array(["SM_Kubus_1m","SM_Figur_175cm","TreeNear","TreeFar"])
    var region := AABB(Vector3(0,-3,-95),Vector3(184,12,105))
    if spec.get("district","")=="funken":
        region=AABB(Vector3(-3,-3,42),Vector3(132,17,45))
    if spec.get("district","")=="rammel":
        region=AABB(Vector3(38,-3,-18),Vector3(63,17,100))
    if spec.get("district","")=="east":
        region=AABB(Vector3(-25,-3,-35),Vector3(62,14,112))
    if spec.get("district","")=="west":
        region=AABB(Vector3(-224,-4,-104),Vector3(258,12,174))
    if spec.get("district","")=="gates":
        region=AABB(Vector3(-43,-4,-22),Vector3(300,23,240))
    if spec.get("district","")=="north":
        region=AABB(Vector3(-48,-6,-256),Vector3(120,25,244))
    if spec.get("district","")=="mill":
        region=AABB(Vector3(-257,-5,-72),Vector3(266,24,142))
    for piece: MeshInstance3D in town.find_children("*","MeshInstance3D",true,false):
        var label := String(piece.name)
        if label in hidden:
            piece.hide()
            continue
        if label.begins_with("SM_stadtbach-") or label in ["SM_Wege","SM_Wiesen","SM_Wald","SM_Weinberge","SM_Aecker"]:
            continue
        var rect := piece.global_transform * piece.get_aabb()
        if not filming and rect.intersects(region):
            solid(piece)
    var lib = city.palette.library
    lib.break_repeats()
    if filming and spec.get("district","") in ["funken","rammel"]:
        var base := town.get_node("SM_Boden_Stadt") as MeshInstance3D
        var earth := StandardMaterial3D.new()
        earth.albedo_color=Color(.62,.60,.57)
        earth.albedo_texture=load("res://assets/city/materials/maps/earth_color.png")
        base.material_override=earth
        lib.fields(base)
    for row: Dictionary in city.rows:
        var scene := model("res://assets/city/"+row.id+".glb")
        if row.kind=="prop":
            scene.position = City.point(row.points[0])
            if row.points[0].size()>3: scene.rotation.y=deg_to_rad(row.points[0][3])
        elif row.kind != "terrain":
            scene.position = City.point(row.origin)
            scene.rotation.y = atan2(row.front[0],row.front[1])
        if not filming and row.get("collision",true):
            solid(scene.get_node("COL_"+row.asset))
        for part: MeshInstance3D in scene.find_children("*","MeshInstance3D",true,false):
            part.visible = part.name.ends_with("LOD0")
            if filming and part.visible:
                lib.dress(part,row.get("house_tone",0.),scene.position.y)
                preload("finish.gd").apply(part)
                if row.id=="ochsengasse":part.set_instance_shader_parameter("puddle",1.)
                if row.id=="burggraben":part.set_instance_shader_parameter("flow_speed",0.)
        if filming and row.has("house_age"):lib.house_age(scene,row.house_age,1.)
    if filming:
        await shoot()
        quit()
        return
    walker = (load("res://player/walker.tscn") as PackedScene).instantiate()
    walker.automated = true
    walker.collision_layer = 0
    world.add_child(walker)
    space = world.get_world_3d().direct_space_state
    await physics_frame
    await physics_frame
    for path: Array in spec.paths:
        for run in [false,true]:
            for backwards in [false,true]:
                await walk(path,run,backwards)
    print("WALK legs=",spec.paths.size()*4," distance=",walked," max_rise_walk=",step_max,
          " max_rise_run=",road_max," lost_floor=",flight)
    expect(flight==0,"Капсула покинула пол")
    for i in spec.wagon.size():
        wagon(spec.wagon[i],i)
    print("END probes=",probes," errors=",issues.size())
    quit(0 if issues.is_empty() else 1)

func shoot() -> void:
    var sky=preload("afternoon.tscn").instantiate()
    root.add_child(sky)
    preload("late.gd").apply(sky.get_node("Sun"),sky.environment,true)
    if spec.get("district","") in ["east","funken","rammel"]:
        preload("late.gd").apply(sky.get_node("Sun"),sky.environment)
    else:
        sky.get_node("Sun").rotation_degrees=Vector3(-38,53,0)
    sky.environment.ssr_enabled=false
    var eye:=Camera3D.new()
    eye.attributes=CameraAttributesPractical.new()
    eye.attributes.exposure_multiplier=1.28
    root.add_child(eye)
    eye.current=true
    root.msaa_3d=Viewport.MSAA_4X
    var route: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://shots.json"))
    var folder:=ProjectSettings.globalize_path("res://").path_join("..")
    for shot in route.shots:
        eye.position=horizontal(shot[1])+Vector3.UP*shot[4]
        eye.look_at(Vector3(shot[2][0],shot[2][1],shot[2][2]))
        eye.fov=shot[3]
        for i in 12:await RenderingServer.frame_post_draw
        var image=root.get_texture().get_image()
        assert(image.save_jpg(folder.path_join("burg-"+shot[0]+".jpg"),.94)==OK)
    eye.fov=56.
    for i in route.movie.size()-6:
        var p: Array = route.movie[i]
        var q: Array = route.movie[i+6]
        eye.position=Vector3(p[0],p[1],p[2])
        eye.look_at(Vector3(q[0],q[1]-.23,q[2]))
        await RenderingServer.frame_post_draw
        if i%15==0:
            var image=root.get_texture().get_image()
            assert(image.save_jpg(folder.path_join("tour-%02d.jpg"%i),.91)==OK)


func wagon(poses: Array,k: int) -> void:
    var previous := PackedFloat32Array()
    var high := 0.0
    var cant := 0.0
    var contacts := 0
    var query := PhysicsShapeQueryParameters3D.new()
    var envelope := BoxShape3D.new()
    query.shape = envelope
    # Северный свод ниже абсолютных +4 м. Начинать луч над дорогой внутри проезда.
    var datum := -1.1 if spec.get("district","")=="north" else 0.
    for pose: Array in poses:
        var heights := PackedFloat32Array()
        for wheel: Array in pose[0]:
            var g := footing(horizontal(wheel)+Vector3.UP*datum)
            heights.append(g)
            if not previous.is_empty():
                high=maxf(high,absf(g-previous[heights.size()-1]))
        previous=heights
        cant=maxf(cant,maxf(absf(heights[0]-heights[1]),absf(heights[2]-heights[3])))
        var rear := (horizontal(pose[0][0])+horizontal(pose[0][1]))*.5
        var front := (horizontal(pose[0][2])+horizontal(pose[0][3]))*.5
        rear.y=(heights[0]+heights[1])*.5
        front.y=(heights[2]+heights[3])*.5
        for index in 3:
            var rect: Array = pose[1][index]
            var p := horizontal(rect[0])
            var a := horizontal(rect[1])-p
            var b := horizontal(rect[3])-p
            var center := p+(a+b)*.5
            # Кузов опирается на оси, дышло идёт от передней оси к упряжи.
            var ride := front-rear
            var anchor := rear
            var slope := (heights[1]-heights[0]+heights[3]-heights[2])*.5
            if index>0:
                anchor=front
                slope=heights[3]-heights[2]
                if index==2:
                    var end:=front+a
                    end.y=footing(Vector3(end.x,datum,end.z) if spec.get("district","") in ["gates","mill","north"] else end)
                    ride=end-front
            var pitch := ride.y/Vector2(ride.x,ride.z).length()
            center.y=anchor.y+pitch*(center-anchor).dot(a.normalized())
            var x_axis := (a.normalized()+Vector3.UP*pitch).normalized()
            var across := b.normalized()+Vector3.UP*slope/horizontal(pose[0][2]).distance_to(horizontal(pose[0][3]))
            var up := across.cross(x_axis).normalized()
            envelope.size=Vector3(a.length(),2.53,b.length())
            query.transform=Transform3D(Basis(x_axis,up,x_axis.cross(up)),center+up*1.405)
            var collisions := space.intersect_shape(query,1)
            if not collisions.is_empty():
                if contacts in [0,5,12]: print("Intersection ", center, " ",collisions[0].collider.get_path()," ",heights)
                contacts+=1
    print("WAGON ",k," poses=",poses.size()," hits=",contacts,
          " high=",high," transverse=",cant)
    expect(contacts==0 and high<.09,"Воз вышел за габарит")
