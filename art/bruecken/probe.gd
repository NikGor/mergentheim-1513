extends SceneTree

## Trial wrapper, local coordinates in metres. The bridge and the city use the same collision resources as export.
var scene: Node3D
var person: CharacterBody3D
var data: Dictionary
var k: String
var sites: Dictionary
var visuals: Array[MeshInstance3D] = []
var failures := 0
var library: RefCounted
var camera: Camera3D
var capture := false
var frames := 0
var sweep_count := 0

func _initialize() -> void:
    capture = "--views" in OS.get_cmdline_user_args()
    sites = JSON.parse_string(FileAccess.get_file_as_string("res://sites.json"))
    if capture:
        library = preload("res://materials/library.gd").new()
        library.break_repeats()
        DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://shots"))
    call_deferred("run")

func require(ok: bool, message: String) -> void:
    if not ok:
        failures += 1
        if failures < 10:
            push_error(k + " " + message)

func body(shape: Shape3D, at: Vector3, label: String) -> StaticBody3D:
    var node := StaticBody3D.new()
    var collision := CollisionShape3D.new()
    collision.shape = shape
    node.name = label
    node.add_child(collision)
    scene.add_child(node)
    node.position = at
    return node

func attach(key: String, offset: Vector3) -> void:
    var asset: Node3D = load("res://"+key+".glb").instantiate()
    scene.add_child(asset)
    asset.position = offset
    var count := 0
    var levels := [0,0,0]
    for node: Node in asset.find_children("*","MeshInstance3D",true,false):
        var mesh := node as MeshInstance3D
        if mesh.name.begins_with("COL_"):
            body(mesh.mesh.create_trimesh_shape(), offset, key+"_collision")
            mesh.visible = false
            count += 1
        else:
            var lod := int(mesh.name.right(1))
            levels[lod] += 1
            visuals.append(mesh)
            mesh.visible = lod == 0
            for i in mesh.mesh.get_surface_count():
                var f: int = mesh.mesh.surface_get_format(i)
                for flag in [Mesh.ARRAY_FORMAT_TANGENT,Mesh.ARRAY_FORMAT_COLOR,Mesh.ARRAY_FORMAT_TEX_UV,Mesh.ARRAY_FORMAT_TEX_UV2]:
                    require((f & flag) != 0, "канал GLB пропал")
            if capture:
                require(library.dress(mesh,0.,offset.y)>0, "материалы")
                for i in mesh.mesh.get_surface_count():
                    if mesh.mesh.surface_get_material(i).resource_name=="MAT_Foliage":
                        mesh.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED
    require(count==1 and levels.min()>0,"уровни и COL")

func context() -> void:
    var file := FileAccess.open("res://"+k+".dat",FileAccess.READ)
    var mats := {"M_Boden":"MAT_Grass","M_Graben":"MAT_Grass","M_Weg":"MAT_Earth",
        "M_Hof":"MAT_Earth","M_Wasser":"MAT_Water","M_Opora":"MAT_Rubble","M_Dach":"MAT_Tile"}
    for row: Array in data.ground:
        var count := int(row[1])
        if count == 0:
            continue
        var raw := file.get_buffer(count*12).to_vector3_array()
        var mat: String = mats[row[0]]
        if mat != "MAT_Water":
            var col := ConcavePolygonShape3D.new()
            col.set_faces(raw)
            body(col,Vector3.ZERO,row[0])
        if not capture:
            continue
        var st := SurfaceTool.new()
        st.begin(Mesh.PRIMITIVE_TRIANGLES)
        for j in range(0,count,3):
            var normal := (raw[j+2]-raw[j]).cross(raw[j+1]-raw[j]).normalized()
            var u := Vector3.UP.cross(normal).normalized() if absf(normal.y)<.8 else Vector3.RIGHT
            if mat=="MAT_Water":
                u = Vector3(-.902,0,.432)
            var v := normal.cross(u).normalized()
            for i in range(j,j+3):
                st.set_normal(normal)
                st.set_tangent(Plane(u,1.0))
                st.set_uv(Vector2(u.dot(raw[i]),v.dot(raw[i])))
                st.set_color(Color(0.06,0.0,0.14,0.38))
                st.add_vertex(raw[i])
        var ob := MeshInstance3D.new()
        ob.mesh = st.commit()
        ob.material_override = library.materials[mat]
        scene.add_child(ob)
    if k=="O" and data.has("cover"):
        # This small street section is authored in city coordinates, in the cut made by trim_ground.
        var street: Node3D=load("res://"+data.cover+".glb").instantiate()
        var origin:=Vector3(data.origin[0],data.origin[2],data.origin[1])
        var axis:=Basis(Vector3.UP,-deg_to_rad(data.angle))
        street.transform=Transform3D(axis,axis*(-origin))
        scene.add_child(street)
        var street_parts:=0
        for node in street.find_children("*","MeshInstance3D",true,false):
            var part:=node as MeshInstance3D
            if part.name.begins_with("COL_"):
                var lid:=body(part.mesh.create_trimesh_shape(),Vector3.ZERO,"StreetLid")
                lid.transform=part.global_transform
                part.visible=false
            elif capture:
                require(library.dress(part,0.,0.)>0,"отделка крышки улиц")
            street_parts+=1
        require(street_parts==2,"состав городской крышки")
    elif k=="O":
        # Separate lid by the street team. Its surface and incline match the agreed end stations.
        var slope := atan(.20/1.55)
        var shape := BoxShape3D.new()
        shape.size = Vector3(1.20,.10,sqrt(1.55*1.55+.04))
        body(shape,Vector3(0,-.10-.05*cos(slope),.775-.05*sin(slope)),"StreetLid")
        var lid := scene.get_node("StreetLid") as StaticBody3D
        lid.rotation.x = slope
        var plate := MeshInstance3D.new()
        var box := BoxMesh.new()
        box.size=shape.size
        plate.mesh=box
        if capture:
            plate.material_override=library.materials["MAT_Oak_Old"]
        lid.add_child(plate)
    if k in ["H","O"] and ResourceLoader.exists("res://"+k+"_water.glb"):
        var channel: Node3D=load("res://"+k+"_water.glb").instantiate()
        scene.add_child(channel)
        var layers:=0
        for node in channel.find_children("*","MeshInstance3D",true,false):
            var part:=node as MeshInstance3D
            var expected:="Outfall" if k=="H" else "IntakeTrestles"
            var current:="HadertorRun" if k=="H" else "StadtFeed"
            require(expected in part.name or current in part.name,"чужой водовод")
            for i in part.mesh.get_surface_count():
                require((part.mesh.surface_get_format(i)&Mesh.ARRAY_FORMAT_TANGENT)!=0,
                    "потеряны касательные водовода")
            if part.name.begins_with("COL_"):
                body(part.mesh.create_trimesh_shape(),Vector3.ZERO,"Waterway")
                part.visible=false
            elif capture:
                require(library.dress(part,0.,0.)>0,"отделка водовода")
                if "Current" in part.name:
                    part.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            layers+=1
        require(layers==3,"оборудование, водная поверхность и коллизия")
        print(k," waterway ",layers)

func path_x(y: float) -> float:
    if k=="H":
        var curve: Array=sites.curve
        for i in range(1,curve.size()):
            var a: Array=curve[i-1]
            var b: Array=curve[i]
            if y < b[1] or i==curve.size()-1:
                return lerpf(a[0],b[0],(y-a[1])/(b[1]-a[1]))
    if k=="T" and y>73.:
        return -.014*(y-73.)*(y-73.)
    return 0.

func floor_at(x: float, y: float) -> float:
    var ray := PhysicsRayQueryParameters3D.create(Vector3(x,1.45,-y),Vector3(x,-4.,-y))
    ray.collision_mask=1
    ray.exclude = [person.get_rid()]
    var result := scene.get_world_3d().direct_space_state.intersect_ray(ray)
    require(not result.is_empty(),"нет опоры %s" % Vector2(x,y))
    return result.position.y if not result.is_empty() else -8.

func walk(start: float, finish: float, pace: float) -> void:
    var pos := Vector3(path_x(start),0,-start)
    pos.y=floor_at(pos.x,start)+.012
    person.position=pos
    person.velocity=Vector3.ZERO
    var ahead:=signf(finish-start)
    var air:=0
    var max_air:=0
    var worst:=0.
    var ticks:=0
    while (finish+person.position.z)*ahead>.04 and ticks < int(absf(finish-start)*85/pace)+60:
        await physics_frame
        var y: float=-person.position.z
        var direction := Vector3(path_x(y+ahead*.4)-person.position.x,0,-ahead*.4).normalized()
        person.velocity=direction*pace+Vector3.UP*(0.0 if person.is_on_floor() else person.velocity.y-9.8/60.)
        person.move_and_slide()
        worst=maxf(worst,absf(person.position.x-path_x(-person.position.z)))
        air=0 if person.is_on_floor() else air+1
        max_air=maxi(air,max_air)
        ticks+=1
        if person.position.y< -4:
            break
    print(k," walk ",pace," m/s  frames ",ticks,"  x error ",snappedf(worst,.001),"  air ",max_air," end ",person.position)
    require(absf(finish+person.position.z)<.13 and worst<.06 and max_air<7,"капсула заблокирована")

func query_box(start: Vector3, finish: Vector3, width: float, low: float, high: float, label: String) -> void:
    var box := BoxShape3D.new()
    box.size = Vector3(width,high-low,start.distance_to(finish))
    var q := PhysicsShapeQueryParameters3D.new()
    q.shape=box
    var basis := Basis.looking_at((finish-start).normalized())
    q.transform=Transform3D(basis,(start+finish)*.5+basis.y*(high+low)*.5)
    q.exclude=[person.get_rid()]
    var res:=scene.get_world_3d().direct_space_state.intersect_shape(q,1)
    if not res.is_empty():
        require(false,"%s %s @ %s" % [label,res[0].collider.name,start])
    sweep_count+=1

func wagon(first: float, last: float) -> void:
    # Front/rear axles and shafts follow separate tangents. Check the heavier load as well.
    var y := first
    var max_steer:=0.
    var station:=0
    var worst_cross:=0.
    while y<last:
        var x := path_x(y)
        var heading:=Vector3(path_x(y+.025)-path_x(y-.025),0,-.05).normalized()
        var rear:=Vector3(x,0,-y)
        var front:=rear+heading*2.24
        var cross:=heading.cross(Vector3.UP)
        var steer:=0.
        if k=="H" and y>sites.curve[1][1] and y<sites.curve[-2][1]:
            steer=-atan(2.24/14.)
        var direction:=heading.rotated(Vector3.UP,steer)
        max_steer=maxf(max_steer,absf(rad_to_deg(steer)))
        for wheel: int in [0,1]:
            var axis: Vector3=(rear if wheel==0 else front)
            var diff: Vector3=(cross if wheel==0 else direction.cross(Vector3.UP))*.79
            var left:=floor_at(axis.x-diff.x,-axis.z+diff.z)
            var right:=floor_at(axis.x+diff.x,-axis.z-diff.z)
            worst_cross=maxf(worst_cross,absf(left-right))
            if wheel==0:
                rear.y=(left+right)*.5
            else:
                front.y=(left+right)*.5
        var d:=(front-rear).normalized()
        direction=d.rotated(Vector3.UP,steer)
        query_box(rear-d*.67,front+d*.60,2.06,.185,2.668,"кузов и груз")
        query_box(front-direction*.59,front+direction*.59,2.06,.18,1.18,"передок")
        query_box(front,front+direction*3.378,.96,.46,1.15,"дышло")
        y+=.04
        station+=1
    print(k," wagon poses ",station," steer ",max_steer," wheel height difference ",worst_cross)
    require(worst_cross<.14 and max_steer<=20.0,"воз")

func load_cart(label: String) -> Node3D:
    # The origin lies midway between the axles, +X points along the pole.
    var cart: Node3D=load("res://"+label+".glb").instantiate()
    scene.add_child(cart)
    var count:=0
    for node in cart.find_children("*","MeshInstance3D",true,false):
        var mesh:=node as MeshInstance3D
        mesh.visible=mesh.name.ends_with("LOD0")
        if mesh.visible:
            var box:=mesh.get_aabb()
            require(box.position.x>=-1.791 and box.end.x<=4.499 and box.size.z<=2.061
                and box.end.y<=2.668 and box.size.x>6.23, "габарит "+label)
            if capture:
                require(library.dress(mesh,0.,0.)>0,"отделка воза")
            count+=1
        elif mesh.name.begins_with("COL_"):
            var obstacle:=StaticBody3D.new()
            var shape:=CollisionShape3D.new()
            shape.shape=mesh.mesh.create_trimesh_shape()
            obstacle.collision_layer=2
            obstacle.add_child(shape)
            cart.add_child(obstacle)
            count+=1
    require(count==2,"сетка и COL "+label)
    return cart

func place_cart(cart: Node3D, y: float) -> void:
    # Straight approach only. Sample the contact line at the four iron tyres.
    var rear:=(floor_at(-.79,y-1.12)+floor_at(.79,y-1.12))*.5
    var front:=(floor_at(-.79,y+1.12)+floor_at(.79,y+1.12))*.5
    var along:=Vector3(0,front-rear,-2.24).normalized()
    cart.transform=Transform3D(Basis(along,Vector3.RIGHT.cross(along),Vector3.RIGHT),
        Vector3(0,(rear+front)*.5,-y))

func sidestep(goal: float, y: float) -> void:
    for i in 120:
        if absf(person.position.x-goal)<.01:
            break
        await physics_frame
        person.velocity=Vector3(clampf((goal-person.position.x)*60.,-1.45,1.45),-.17,0.)
        person.move_and_slide()
    require(absf(person.position.x-goal)<.01 and absf(person.position.z+y)<.02
        and person.is_on_floor(),"вход или выход из кармана")

func passing(label: String, pier: int) -> void:
    var y: float=data.length*float(pier)/5.
    person.position=Vector3(0,floor_at(0.,y)+.01,-y)
    await sidestep(1.96,y)
    var cart:=load_cart(label)
    var query:=PhysicsShapeQueryParameters3D.new()
    query.shape=(person.get_child(0) as CollisionShape3D).shape
    query.collision_mask=2
    var world:=scene.get_world_3d().direct_space_state
    var controls:=0
    for i in 201:
        place_cart(cart,y-5.+float(i)*.04)
        await physics_frame
        query.transform=Transform3D(Basis.IDENTITY,person.position+Vector3.UP*.89)
        require(world.intersect_shape(query,1).is_empty(),"наезд на человека в кармане")
        # A second capsule standing in the lane must meet the passing cart.
        query.transform=Transform3D(Basis.IDENTITY,Vector3(.80,floor_at(.80,y)+.89,-y))
        if not world.intersect_shape(query,1).is_empty():
            controls+=1
    require(controls>30,"контрольная капсула не встретила "+label)
    cart.queue_free()
    await physics_frame
    await sidestep(0.,y)
    print("P",pier," ",label," refuge clear 201 / controls in lane ",controls)

func views() -> void:
    camera=Camera3D.new()
    camera.fov=65.
    scene.add_child(camera)
    camera.current=true
    var day:=preload("res://day.tscn").instantiate()
    scene.add_child(day)
    (day.get_node("Sun") as DirectionalLight3D).rotation.y-=deg_to_rad(data.angle)
    var sets: Array
    if k=="T":
        sets=[["crossing",0.,3.,1.65,.4,19.,1.3],["bay",.82,21.,1.65,1.69,25.,.74],
              ["portal",-.1,55.,1.65,.18,67.,2.05],["bank",8.,59.,1.65,.0,37.,-2.2],
              ["joint",1.17,58.,1.65,1.52,59.2,.72],["hinge",-.7,62.9,1.65,-1.49,64.1,1.7],
              ["wall",39.81,-382.41,7.,0.,32.,0.],["tower",40.45,-390.05,21.,0.,32.,0.]]
    else:
        sets=[["approach",0.,-1.6,1.65,0.,11.,.66],["deck",-.99,4.4,1.65,.57,9.52,.47],
              ["return",.42,10.2,1.65,.05,0.,1.66],["pin",1.61,3.31,1.65,2.24,4.15,1.01],["frame",6.2,7.,-.28,.6,6.,-1.03]]
    if k=="O" and ResourceLoader.exists("res://O_water.glb"):
        sets.append(["lid",.91,1.22,1.65,-.04,-.82,-.19])
        sets.append(["flume",.22,8.2,-.12,0.,3.2,-.32])
        sets.append(["trestles",4.15,6.35,-.73,.0,7.23,-.83])
    if k=="H" and ResourceLoader.exists("res://H_water.glb"):
        sets.append(["chute",-5.1,7.83,-1.30,-1.85,4.0,-1.57])
    var cart: Node3D
    if k=="T" and "Wagon" in sites.carts:
        cart=load_cart("Wagon")
        place_cart(cart,25.)
        sets.push_front(["refuge",1.96,24.474,1.65,.0,26.,1.39])
        sets.push_front(["wagon",1.04,21.25,1.65,.7,25.3,1.3])
    for shot: Array in sets:
        if cart:
            cart.visible=shot[0] in ["wagon","refuge"]
        var pos:=Vector3(shot[1],shot[3],-shot[2])
        if shot[0] in ["wall","tower"]:
            camera.fov=10.
            for ob in visuals:
                ob.visible=ob.name.ends_with("LOD2")
        else:
            if shot[0] not in ["frame","flume","trestles","chute"]:
                pos.y+=floor_at(pos.x,-pos.z)
        camera.position=pos
        camera.look_at(Vector3(shot[4],shot[6],-shot[5]))
        for j in 3:
            await RenderingServer.frame_post_draw
        var img:=root.get_texture().get_image()
        require(img.save_jpg("res://shots/"+k+"-"+shot[0]+".jpg",.91)==OK,"кадр")
    camera.fov=65.
    for i in 36:
        var y:=lerpf(0.,data.length,float(i)/35.)
        var x:=.48*sin(float(i)*.27)
        camera.position=Vector3(x,floor_at(x,y)+1.65,-y)
        camera.look_at(Vector3(-x,camera.position.y-1.,-y-6.))
        for ob in visuals:
            ob.visible=ob.name.ends_with("LOD0")
        await RenderingServer.frame_post_draw
        if i in [0,11,23,35]:
            var sample:=root.get_texture().get_image()
            sample.resize(512,288,Image.INTERPOLATE_LANCZOS)
            require(sample.save_jpg("res://shots/%s-walk%02d.jpg" % [k,i],.91)==OK,"путь с высоты глаза")
        frames+=1
    # Render the same alignment across both hand-made changes of silhouette.
    for level: int in [0,1,2,1,0]:
        var distance: float=[12.,58.,142.][level]
        var center:=Vector3(0.,0.,-.5*float(data.length))
        camera.position=center+Vector3(.40,.27,.87).normalized()*distance
        camera.look_at(center)
        var seen:=0
        for ob in visuals:
            ob.visible=ob.name.ends_with("LOD"+str(level))
            seen+=int(ob.visible)
        require(seen==(2 if k=="T" else 1),"LOD "+str(level))
        await RenderingServer.frame_post_draw
        frames+=1

func run() -> void:
    for key: String in sites.items:
        if key=="G":
            continue
        k=key
        data=sites.items[k]
        scene=Node3D.new()
        root.add_child(scene)
        visuals.clear()
        attach(k,Vector3.ZERO)
        if k=="T":
            attach("G",Vector3(0,-.205,-63.6856))
        context()
        person=CharacterBody3D.new()
        var collider := CollisionShape3D.new()
        var capsule := CapsuleShape3D.new()
        capsule.radius=.31
        capsule.height=1.78
        collider.shape=capsule
        collider.position.y=.89
        person.add_child(collider)
        person.floor_snap_length=.25
        scene.add_child(person)
        await physics_frame
        await physics_frame
        if k=="O" and data.has("cover"):
            var peak:=0.
            for step in range(1,156):
                var y:=-.01*float(step)
                for x: float in [-.58,0.,.58]:
                    peak=maxf(peak,absf(floor_at(x,y)-.20*y/1.55))
            print("O upperdeck 465 rays / max mm ",peak*1000.)
            require(peak<.001,"положение покрытия у входа лотка")
        if capture:
            await views()
        else:
            var start: float=data.near[0]-1.
            var finish: float=data.far[0]+1.
            if k!="T":
                start=-12.5
            if k=="T":
                finish=74.
            await walk(start,finish,1.65)
            await walk(finish,start,5.2)
            wagon(start,finish-.5)
            if k=="T":
                for label: String in sites.carts:
                    for pier: int in [2,3]:
                        await passing(label,pier)
        scene.queue_free()
        await process_frame
    print("BRIDGES queries ",sweep_count," frames ",frames," errors ",failures)
    quit(1 if failures>0 else 0)
