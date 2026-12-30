extends "res://luecken.gd"

func run()->void:
    var args:=OS.get_cmdline_user_args()
    var data:Array=JSON.parse_string(FileAccess.get_file_as_string("res://well.json"))
    root.add_child(world)
    world.add_child(camera)
    world.add_child(load("res://day.tscn").instantiate())
    library.break_repeats()
    var old:Node3D
    var hide:=["SM_Figur_175cm","SM_Kubus_1m","SM_well_06","SM_Boden_Stadt","SM_stadtbach-east","SM_stadtbach-west"]
    data.append({"asset":"Marktplatz","file":ProjectSettings.globalize_path("res://marktplatz.glb"),"origin":[0,0,0],"front":[0,1]})
    for r:Dictionary in data:
        if args.is_empty() and not r.asset in ["Marktplatz","Marktbrunnen"]:continue
        var node:=scene(r.file)
        world.add_child(node)
        if r.asset=="Well":
            old=node
            node.position=Vector3(12,.032,-6)
        else:
            node.position=Vector3(r.origin[0],r.origin[2],r.origin[1])
            node.rotation.y=atan2(r.front[0],r.front[1])
            hide.append_array(r.get("replaces",[]))
        if r.asset=="Marktbrunnen":tower=node
        for m:MeshInstance3D in node.find_children("*","MeshInstance3D",true,false):
            m.visible=m.name.ends_with("LOD0")
            if m.name.begins_with("COL_") and r.asset!="Well":m.create_trimesh_collision()
            elif m.visible or (r.asset=="Marktbrunnen" and m.name.begins_with("SM_")):
                assert(library.dress(m,r.get("house_tone",0.),node.position.y,0. if r.asset=="Marktbrunnen" else .25)>0)
                preload("res://finish.gd").apply(m)
    await physics_frame
    await physics_frame
    var loop:=[]
    for k in range(25):
        var a:=TAU*k/24.
        loop.append(tower.to_global(Vector3(1.47*cos(a),0,1.47*sin(a))))
    sweep("Brunnen",loop,true)
    if args.is_empty():
        await travel("Brunnen",loop)
        quit(1 if faults else 0)
        return
    var town:=scene(args[1])
    world.add_child(town)
    for m in town.find_children("*","MeshInstance3D",true,false):
        if m.name in hide:m.visible=false
    root.msaa_3d=Viewport.MSAA_4X
    var eye:=Vector3(2.17,1.65,3.38)
    var center:=Vector3(0,1.46,0)
    tower.visible=false
    await view(tower,"old",eye,center,49.)
    tower.visible=true
    old.visible=false
    await view(tower,"street",eye,center,49.)
    await view(tower,"rim",Vector3(.32,1.65,1.22),Vector3(-.06,.87,0),58.)
    await view(tower,"crank",Vector3(1.52,1.65,.91),Vector3(.43,1.35,0),56.)
    await view(tower,"stream",Vector3(4.5,1.55,2.1),Vector3(1.4,1.02,0),57.)
    await view(tower,"square",Vector3(-5.4,1.67,4.55),Vector3(0,1.7,0),55.)
    for k in 48:
        var a:=k*TAU/48
        camera.position=tower.to_global(Vector3(3.2*cos(a),1.65,3.2*sin(a)))
        camera.look_at(tower.to_global(center))
        await RenderingServer.frame_post_draw
        if k%8==0:
            var im:=root.get_texture().get_image()
            im.resize(340,240)
            im.save_jpg(args[0]+"/step"+str(k)+".jpg")
    for level in 3:
        for m:MeshInstance3D in tower.find_children("*","MeshInstance3D",true,false):
            m.visible=m.name.ends_with("LOD"+str(level))
        await view(tower,"level"+str(level),Vector3(4.1,1.65,8.),center,49.)
    quit(1 if faults else 0)
