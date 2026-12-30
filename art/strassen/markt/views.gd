extends SceneTree
var lib = preload("assets/city/materials/library.gd").new()
var eye := Camera3D.new()
var args := OS.get_cmdline_user_args()
func _initialize():
    call_deferred("run")

func model(file:String)->Node3D:
    var doc := GLTFDocument.new()
    var state := GLTFState.new()
    assert(doc.append_from_file(file,state)==OK)
    var obj := doc.generate_scene(state) as Node3D
    root.add_child(obj)
    return obj

func run():
    var sky=preload("afternoon.tscn").instantiate()
    root.add_child(sky)
    preload("late.gd").apply(sky.get_node("Sun"),sky.environment,true)
    sky.get_node("Sun").rotation_degrees=Vector3(-38,53,0)
    sky.environment.ssr_enabled=false
    eye.attributes=CameraAttributesPractical.new()
    eye.attributes.exposure_multiplier=1.28
    root.add_child(eye)
    eye.current=true
    root.msaa_3d=Viewport.MSAA_4X
    var city=model(args[0]+"/game/assets/stadt.glb")
    var patch=preload("world/city.gd").new()
    patch.prepare(city)
    assert(patch.errors.is_empty())
    for m in city.find_children("*","MeshInstance3D",true,false):
        if m.name in ["SM_Kubus_1m","SM_Figur_175cm","TreeNear","TreeFar","SM_markt-4","SM_markt-8","SM_altes-rathaus"]:
            m.hide()
    lib.break_repeats()
    for r in JSON.parse_string(FileAccess.get_file_as_string(args[0]+"/art/rathaus/city.json")).items:
        var obj=model(args[0]+"/art/rathaus/"+r.asset+".glb")
        obj.position=Vector3(r.origin[0],r.origin[2],r.origin[1])
        obj.rotation.y=atan2(r.street[0]-r.origin[0],r.street[1]-r.origin[1])
        for child in obj.get_children():
            child.visible=child.name.ends_with("LOD0")
            if child.visible:lib.dress(child,r.house_tone,r.origin[2])
    var ground=model(args[1]+"/proj/assets/city/marktplatz.glb")
    for part in ground.get_children():
        if part.name.begins_with("COL_"):part.hide()
        else:
            lib.dress(part,0.,0.)
            preload("finish.gd").apply(part)
    var shots := [
        ["tuch",Vector3(-11.8,1.558736,-17.35),Vector3(-16.28,.97,-10.51),57.],
        ["burg",Vector3(24.,1.694886,-7.52),Vector3(5.,1.7,-16.46),61.],
        ["side",Vector3(-12.2,1.67116,-4.7),Vector3(-16.,1.29,-11.65),56.],
        ["cross",Vector3(-8.1,1.99223,67.5),Vector3(-4.,.14,63.),58.],
        ["bed",Vector3(-13.1,1.62531,-11.7),Vector3(-14.9,.05,-10.51),57.],
        ["ruts",Vector3(-.2,1.73,1.1),Vector3(.1,.18,-1.7),54.]
    ]
    var heights: Array = JSON.parse_string(FileAccess.get_file_as_string("res://eyes.json"))
    for index in shots.size():
        var shot: Array = shots[index]
        eye.position=shot[1]
        eye.position.y=heights[index]
        eye.look_at(shot[2])
        eye.fov=shot[3]
        for i in 12:await RenderingServer.frame_post_draw
        var image=root.get_texture().get_image()
        assert(image.save_jpg(args[1]+"/"+args[2]+"-"+shot[0]+".jpg",.94)==OK)
    eye.fov=57.
    for i in 96:
        var t := i/95.
        eye.position=Vector3(-11.8,1.559,-17.35).lerp(Vector3(-12.25,1.67,-4.7),t)
        eye.position.y=heights[shots.size()+i]
        eye.look_at(Vector3(-16.28,.97,-10.51))
        await RenderingServer.frame_post_draw
        if i%16==0:
            var frame=root.get_texture().get_image()
            assert(frame.save_jpg(args[1]+"/move-%02d.jpg"%i,.91)==OK)
    quit()
