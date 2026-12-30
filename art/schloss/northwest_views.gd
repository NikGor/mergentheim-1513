extends SceneTree
## Осмотр изолированной башенки среди уже поставленных соседей. Папка выпуска только для чтения.
const Library = preload("res://materials/library.gd")
const Finish = preload("res://finish.gd")
var library := Library.new()
var world := Node3D.new()
var cam := Camera3D.new()
var tower: Node3D
var dest: String


func _initialize() -> void:
    run.call_deferred()


func inspected(id: String) -> bool:
    return id=="schloss_nw"


func place(file: String,row: Dictionary) -> Node3D:
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    assert(doc.append_from_file(file,state)==OK,file)
    var scene := doc.generate_scene(state) as Node3D
    world.add_child(scene)
    if row.kind!="terrain":
        scene.position=Vector3(row.origin[0],row.origin[2],row.origin[1])
        scene.rotation.y=atan2(row.front[0],row.front[1])
    for part: MeshInstance3D in scene.find_children("*","MeshInstance3D",true,false):
        var solid := part.name.begins_with("COL_")
        part.visible=part.name.ends_with("LOD0")
        if solid:
            if row.kind=="terrain" or inspected(row.id):
                part.create_trimesh_collision()
            continue
        if not part.visible and not inspected(row.id):
            continue
        assert(library.dress(part,row.get("house_tone",0.),scene.position.y,
            0. if row.kind=="terrain" else .25,row.get("oak_finish","natural"))>0)
        Finish.apply(part)
    if row.has("house_age"):
        library.house_age(scene,row.house_age,1.)
    return scene


func at_foot(x: float,z: float) -> Vector3:
    var ray := PhysicsRayQueryParameters3D.create(Vector3(x,4,z),Vector3(x,-7,z))
    var hit := world.get_world_3d().direct_space_state.intersect_ray(ray)
    assert(not hit.is_empty(),str(x,z))
    return hit.position+Vector3.UP*1.65


func level(n: int) -> void:
    for piece: MeshInstance3D in tower.find_children("*","MeshInstance3D",true,false):
        piece.visible=piece.name.ends_with("LOD"+str(n))


func shot(key: String,p: Vector3,focus: Vector3,fov: float) -> void:
    cam.position=p
    cam.look_at(focus)
    cam.fov=fov
    cam.reset_physics_interpolation()
    for i in 8:
        await RenderingServer.frame_post_draw
    assert(root.get_texture().get_image().save_jpg(dest.path_join(key+".jpg"),.95)==OK)
    print(key," ",p," -> ",focus)


func light() -> void:
    var day:=preload("res://day.tscn").instantiate() as WorldEnvironment
    var env:=day.environment
    env.sky=preload("res://cloudy.tres").sky
    env.background_energy_multiplier=1.24
    env.ambient_light_sky_contribution=0.
    env.ambient_light_color=Color(.921,.953,1)
    env.ambient_light_energy=.62
    env.ssao_power=1.31
    env.ssao_intensity=1.94
    env.tonemap_exposure=.97
    day.get_node("Sun").light_energy=1.23
    world.add_child(day)
    library.break_repeats()


func run() -> void:
    root.add_child(world)
    var args:=OS.get_cmdline_user_args()
    dest=args[0]
    var folder:=args[1]
    var rows: Array=JSON.parse_string(FileAccess.get_file_as_string(dest.path_join("city.json"))).items
    var names:=["burgstrasse","burggasse-6","burggasse-8","house_1438_-612"]
    for row: Dictionary in rows:
        names.append(row.id)
    light()
    var manifest: Dictionary=JSON.parse_string(FileAccess.get_file_as_string(folder.path_join("manifest.json")))
    for row: Dictionary in manifest.items:
        if row.id.begins_with("house_") and row.has("origin") and row.origin[0]>82 and row.origin[0]<157 and absf(row.origin[1])<28.:
            names.append(row.id)
        if row.id in names and row.id!="schloss_nw":
            place(folder.path_join(row.id+".glb"),row)
    var nw: Dictionary=rows.filter(func(r: Dictionary):return r.id=="schloss_nw").front()
    nw.front=[-1.,0.]
    tower=place(dest.path_join("schloss_nw.glb"),nw)
    world.add_child(cam)
    cam.make_current()
    await physics_frame
    await physics_frame
    var focus:=Vector3(173.763,10.,-58.909)
    var street:=at_foot(148.9,-57.)
    var bridge:=at_foot(153.4,-70.9)
    for i in [91,117,131,138]:
        var eye:=at_foot(i,-4.45-.074*(i-80))
        await shot("burg"+str(i),eye,Vector3(178.,11.,-40.),33. if i<130 else 44.)
    tower.hide()
    await shot("before",street,Vector3(175,10.,-51.),56.)
    tower.show()
    await shot("street",street,Vector3(175,10.,-51.),56.)
    await shot("bridge",bridge,focus,58.)
    await shot("source",Vector3(165.,.05,-68.),Vector3(173.6,4.1,-58.8),52.)
    await shot("window",Vector3(167.3,9.43,-60.45),Vector3(170.5,9.47,-58.87),42.)
    await shot("roof",Vector3(163.,14.1,-60.1),Vector3(172.,14.74,-58.9),48.)
    await shot("foot",Vector3(166.4,1.14,-57.6),Vector3(170.24,2.48,-58.99),52.)
    for n in 3:
        level(n)
        await shot("lod"+str(n),bridge,focus,58.)
    level(0)
    for i in 59:
        var z:=lerpf(-56.97,-70.9,float(i)/58.)
        var x:=148.9+maxf(0.,-z-60.)*.41
        cam.position=at_foot(x,z)
        cam.look_at(focus)
        await RenderingServer.frame_post_draw
    print("NW PASS 59")
    quit()

