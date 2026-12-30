extends "res://bastei_views.gd"
## Листы 64 и 65. Вырез плана по маскам сборщика, проверка полного проезда в обе стороны.
const EAST := ["schloss_ostturm","schloss-east","schloss-footbridge","schloss_feldwest","schloss_feldost"]
const GATE := Vector3(320.154102,-2.238777,-189.705848)
const OUT := Vector3(.68196594,0.,-.73138393)
const ACROSS := Vector3(.73138393,0.,.68196594)
const WATCH := Vector3(252.26,2.27133,55.518)
var east: Array[Node3D]=[]


func inspected(id: String) -> bool:
    return id in EAST or id in ["schloss_weide","schloss_traenke","gate_east","burggassentor_steg","curtain_burggraben","curtain_auerain"]


func patch(folder: String,key: String,layout: Array) -> void:
    if layout.is_empty(): return
    var stream:=FileAccess.open(folder.path_join(key+".dat"),FileAccess.READ)
    var mesh:=ArrayMesh.new()
    for batch: Array in layout:
        var arr: Array=[]
        arr.resize(Mesh.ARRAY_MAX)
        var count:=12*int(batch[1])
        arr[Mesh.ARRAY_VERTEX]=stream.get_buffer(count).to_vector3_array()
        arr[Mesh.ARRAY_NORMAL]=stream.get_buffer(count).to_vector3_array()
        arr[Mesh.ARRAY_INDEX]=stream.get_buffer(4*int(batch[2])).to_int32_array()
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arr)
        var mat:=StandardMaterial3D.new()
        if key=="SM_Boden_Stadt":
            mat.resource_name=["M_Boden","M_Weg","M_Hof","M_Wasser","M_Graben"][int(batch[0])]
        mat.albedo_color=Color(.40,.385,.36)
        mat.roughness=1.
        mesh.surface_set_material(mesh.get_surface_count()-1,mat)
    var ob:=MeshInstance3D.new()
    ob.mesh=mesh
    world.add_child(ob)
    if key=="SM_Boden_Stadt":
        # Та же подложка и маска рва, что в tools/vorschau/overlay/overlay.gd.
        var earth:=StandardMaterial3D.new()
        earth.albedo_color=Color(.62,.60,.57)
        earth.albedo_texture=load("res://materials/maps/earth_color.png")
        earth.roughness=1.
        earth.uv1_triplanar=true
        earth.uv1_world_triplanar=true
        earth.uv1_scale=Vector3.ONE*.45
        ob.material_override=earth
        library.fields(ob)
    ob.create_trimesh_collision()


func axis(y: float,x: float=0.,z: float=0.) -> Vector3:
    return GATE+OUT*y+ACROSS*x+Vector3.UP*z


func stand(y: float,x: float=0.) -> Vector3:
    var p:=axis(y,x)
    var ray:=PhysicsRayQueryParameters3D.create(p+Vector3.UP*1.1,p-Vector3.UP*5.)
    var hit:=world.get_world_3d().direct_space_state.intersect_ray(ray)
    assert(not hit.is_empty(),str(p))
    return hit.position+Vector3.UP*1.65


func walk_to_field(x: float) -> Array[Vector3]:
    var path: Array[Vector3]=[]
    for y in [-12.,-2.,.5,5.,6.05,11.8,15.55,19.3,23.,28.99,34.]:
        path.append(stand(y,x)-Vector3.UP*1.65)
    check(path)
    path.reverse()
    check(path)
    return path


func show(n: int) -> void:
    for ob in east:
        tower=ob
        level(n)


func journey() -> void:
    cam.fov=65.
    for i in 161:
        var y:=lerpf(33.,-8.,float(i)/160.)
        cam.position=stand(y,.38)
        cam.look_at(axis(y-6.,0.,1.66))
        await RenderingServer.frame_post_draw
        if i%20==0:
            root.get_texture().get_image().save_jpg(dest.path_join("walk"+str(i)+".jpg"),.90)
    print("WALK 161")


func meet(folder: String,id: String,offset: float) -> void:
    # По образцу art/bruecken/probe.gd. Положительное X воза идёт вдоль оглобли.
    var cart:=place(folder.path_join(id+".glb"),{"id":id,"kind":"prop","origin":[0.,0.,0.],"front":[0.,1.]})
    var loaded:=false
    for ob: MeshInstance3D in cart.find_children("*","MeshInstance3D",true,false):
        if ob.name.begins_with("COL_"):
            var solid:=StaticBody3D.new()
            var shape:=CollisionShape3D.new()
            shape.shape=ob.mesh.create_trimesh_shape()
            solid.collision_layer=2
            solid.add_child(shape)
            cart.add_child(solid)
            loaded=true
        elif ob.visible:
            var size:=ob.mesh.get_aabb().size
            print("LOAD ",id," ",size)
            assert(size.x>6.2 and size.z<2.1 and size.y<2.75)
    assert(loaded)
    var test:=PhysicsShapeQueryParameters3D.new()
    var body:=CapsuleShape3D.new()
    body.radius=.31
    body.height=1.78
    test.shape=body
    test.collision_mask=2
    var state:=world.get_world_3d().direct_space_state
    var blocked:=0
    var hits:=0
    var step:=0.
    var station:=18.
    var rest:=stand(station,offset)-Vector3.UP*.73
    var lane:=stand(station,.79)-Vector3.UP*.73
    for i in 201:
        var y:=station-5.+float(i)*.04
        var left_a:=stand(y-1.12,-.79).y-1.65
        var left_b:=stand(y+1.12,-.79).y-1.65
        var right_a:=stand(y-1.12,.79).y-1.65
        var right_b:=stand(y+1.12,.79).y-1.65
        var back:=(left_a+right_a)*.5
        var front:=(left_b+right_b)*.5
        var forward:=(OUT*2.24+Vector3.UP*(front-back)).normalized()
        var pos:=axis(y)
        pos.y=(back+front)*.5
        cart.transform=Transform3D(Basis(forward,ACROSS.cross(forward),ACROSS),pos)
        step=maxf(step,maxf(absf(left_a-right_a),absf(left_b-right_b)))
        await physics_frame
        if not OS.get_cmdline_user_args().has("physics") and i==96:
            await shot(id,stand(22.9,offset),axis(y-1.,0.,1.43),57.)
            cart.queue_free()
            await physics_frame
            return
        test.transform=Transform3D(Basis.IDENTITY,rest)
        if not state.intersect_shape(test,1).is_empty(): blocked+=1
        test.transform=Transform3D(Basis.IDENTITY,lane)
        if not state.intersect_shape(test,1).is_empty(): hits+=1
    print("CART ",id," 201 frames, contacts by rail ",blocked,", in lane ",hits,", wheel delta ",step)
    if blocked or hits<30 or step>.02: errors+=1
    cart.queue_free()
    await physics_frame


func run() -> void:
    root.add_child(world)
    var args:=OS.get_cmdline_user_args()
    dest=args[0]
    var folder:=args[1]
    var test: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(dest.path_join("compare/manifest.json")))
    var manifest: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("manifest.json")))
    light()
    patch(folder,"SM_Boden_Stadt",manifest.patches.SM_Boden_Stadt)
    for key: String in test.patches:
        patch(dest,key,test.patches[key])
    for row: Dictionary in test.items:
        var file:=str(row.id)+".glb"
        var source:=dest if FileAccess.file_exists(dest.path_join(file)) else folder
        if row.kind=="prop":
            for point: Array in row.points:
                var instance:=place(source.path_join(file),{"id":row.id,"kind":"prop",
                    "origin":point.slice(0,3),"front":[0.,1.]})
                instance.rotation.y=deg_to_rad(point[3])
                east.append(instance)
            continue
        var ob:=place(source.path_join(file),row)
        if row.id in EAST or row.id.begins_with("schloss_ring_"): east.append(ob)
    var names:=["gate_east","curtain_hofrain","curtain_burghof","curtain_burgsued","curtain_burggraben",
        "curtain_auerain","burggassentor_steg","burggassentor_steg_bank","kapuziner","burgstrasse","burggasse-6","burggasse-8"]
    for row: Dictionary in manifest.items:
        if row.kind=="house" and row.origin[0]>82 and row.origin[0]<230 and absf(row.origin[1])<77.:
            names.append(row.id)
        if row.id in names:
            if row.kind=="prop":
                var loc: Array=row.points.front()
                row.origin=[loc[0],loc[1],loc[2]]
                row.front=[0.,1.]
            var file:=str(row.id)+".glb"
            var source:=dest if FileAccess.file_exists(dest.path_join(file)) else folder
            place(source.path_join(file),row)
    world.add_child(cam)
    cam.make_current()
    await physics_frame
    await physics_frame
    walk_to_field(-1.39)
    walk_to_field(1.39)
    var path:=walk_to_field(0.)
    if args.has("curtain"):
        var entry: Array[Vector3]=[]
        for point in [Vector2(-1.,-12.),Vector2(-4.,-13.),Vector2(-6.93,-13.93),Vector2(-11.,-14.),Vector2(-14.,-14.)]:
            entry.append(stand(point.y,point.x)-Vector3.UP*1.65)
        check(entry)
        entry.reverse()
        check(entry)
        if args.has("physics"):
            await traverse(entry,false,-3.)
        else:
            await curtains()
            quit(errors)
            return
    if args.has("physics"):
        for run_fast in [false,true]:
            await traverse(path,run_fast,-3.)
            path.reverse()
            await traverse(path,run_fast,-3.)
        await meet(folder,"gear_wagon",1.56)
        await meet(folder,"gear_leiter",-1.56)
        quit(errors)
        return
    var upper:=WATCH+Vector3.UP*12.
    await shot("southern",Vector3(241.,12.,107.),Vector3(242.,13.,57.),34.)
    await shot("burg153",at_foot(153.,-9.852),upper,28.)
    await shot("town",at_foot(210.,25.),upper,39.)
    await shot("track",at_foot(260.,84.),upper,54.)
    await shot("wall",at_foot(272.,83.),upper,50.)
    await shot("front",at_foot(256.,77.),upper,69.)
    await shot("field",at_foot(264.,76.),upper,66.)
    await shot("slope",at_foot(273.,65.),upper,68.)
    await shot("portal",at_foot(245.3,76.1),upper,67.)
    await shot("road",at_foot(249.,81.4),upper,65.)
    await shot("loop",at_foot(245.,42.),upper,76.)
    await shot("wicket",at_foot(245.,54.),WATCH+Vector3.UP*1.16,59.)
    await shot("lights",Vector3(258.,16.,63.),WATCH+Vector3.UP*14.15,45.)
    await shot("cap",Vector3(258.,23.7,66.),WATCH+Vector3.UP*22.2,51.)
    await shot("along",stand(-17.,-3.1),axis(1.,0.,3.12),31.)
    await shot("target",stand(30.,3.70),axis(3.,0.,2.34),26.)
    await shot("face",stand(14.,-.87),axis(6.,0.,3.51),62.)
    await shot("gatehouse",stand(-12.,4.46),axis(1.,0.,3.68),42.)
    await shot("under",stand(8.,-.94),axis(3.,.03,1.74),65.)
    await shot("leaf",stand(1.67,.31),axis(4.5,1.83,1.65),63.)
    await shot("lock",stand(3.12,.54),axis(4.,1.92,1.31),54.)
    await shot("board",stand(9.25,1.18),axis(10.68,1.714,.4),58.)
    await shot("jamb",stand(8.42,.48),axis(5.8,1.66,2.3),58.)
    await shot("train",stand(2.94,-.74),axis(16.,.2,1.343),56.)
    await shot("gate",stand(18.,.55),axis(6.,0.,3.17),48.)
    await shot("meadow",stand(31.,-2.44),axis(6.,0.,2.347),31.)
    await shot("counter",stand(26.63,9.78),axis(10.,0.,2.35),36.)
    await shot("far",stand(27.,-12.),axis(11.,0.,1.48),38.)
    await shot("ditch",stand(17.,8.09),axis(15.7,0.,-.575),55.)
    await shot("abutment",stand(13.,-5.),axis(11.,0.,-1.),56.)
    await shot("joint",stand(27.,-.28),axis(29.,-.17,-.05),57.)
    for n in 3:
        show(n)
        await shot("tower"+str(n),at_foot(266.,82.),upper,55.)
        await shot("gate"+str(n),stand(34.,-6.),axis(11.,0.,2.01),27.)
    show(0)
    await journey()
    await meet(folder,"gear_wagon",1.56)
    await meet(folder,"gear_leiter",-1.56)
    quit(errors)



func curtains() -> void:
    var west:=axis(3.,-3.4)
    var east_end:=axis(3.,3.4)
    var u:=(Vector3(288.,GATE.y,-229.)-west).normalized()
    var v:=(Vector3(348.,GATE.y,-169.5)-east_end).normalized()
    var arch:=west+u*8.78+Vector3.UP*1.34
    await shot("gate",stand(18.,.55),axis(6.,0.,3.17),48.)
    await shot("gatehouse",stand(-12.,4.46),axis(1.,0.,3.68),42.)
    await shot("along",stand(-17.,-3.1),axis(1.,0.,3.12),31.)
    await shot("long",stand(26.65,-1.47),axis(1.,-7.9,2.06),52.)
    await shot("curtain",stand(-24.57,5.63),axis(3.,-4.9,2.62),54.)
    await shot("field",at_foot(264.,76.),WATCH+Vector3.UP*12.,66.)
    await shot("lights",Vector3(258.,16.,63.),WATCH+Vector3.UP*14.15,45.)
    await shot("lime",stand(13.07,-1.03),axis(6.,-1.6,3.4),42.)
    await shot("wicket",at_foot(245.,54.),WATCH+Vector3.UP*1.16,59.)
    await shot("burg153",at_foot(153.,-9.852),WATCH+Vector3.UP*12.,28.)
    await shot("postern",stand(-.46,-10.65),arch,50.)
    await shot("joints",stand(-.56,-8.5),arch+Vector3.UP*.43,39.)
    await shot("infill",stand(-.03,-12.47),arch,58.)
    await shot("frombank",stand(8.7,-8.46),arch,41.)
    await shot("crest",axis(6.6,-21.,6.03),west+u*11.7+Vector3.UP*4.74,36.)
    await shot("east",stand(-1.33,26.86),east_end+v*6.+Vector3.UP*2.35,55.)
    await shot("west",stand(-1.27,-27.),west+u*10.+Vector3.UP*2.75,58.)
    await shot("pen",stand(-4.,-.27),axis(-14.6,-9.41,1.3),49.)
    await shot("rails",stand(-17.,-1.83),axis(-13.,-11.73,1.4),54.)
    await shot("water",stand(-14.23,-8.),axis(-10.9,-9.5,.78),56.)
    await shot("court",stand(-53.,1.37),axis(0.,-5.,2.34),29.)
    await shot("plan",axis(-40.,2.,32.),axis(-9.,-4.,.33),63.)
    for n in 3:
        show(n)
        await shot("far"+str(n),stand(34.,-6.),axis(11.,0.,2.01),27.)
    show(0)
    await journey()
