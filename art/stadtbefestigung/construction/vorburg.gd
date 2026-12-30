extends "res://torzwinger.gd"


func street(key: String,x: float,z: float,fov: float,aim: Vector3) -> void:
    var center := Vector3(x,0,z)
    var hit := space.intersect_ray(PhysicsRayQueryParameters3D.create(center+Vector3.UP*5.,center-Vector3.UP*5.))
    assert(not hit.is_empty())
    print(key," ",hit.position," ",hit.collider.get_parent().name)
    camera.position=hit.position+Vector3.UP*1.65
    camera.look_at(aim)
    await snap(key,fov)


func run() -> void:
    var data := await load_layout()
    var errors := verify_passage(data,"gate_east")
    if OS.get_cmdline_user_args().is_empty():
        quit(int(errors>0))
        return
    light_court()
    var sun := (world.get_child(0) as WorldEnvironment).get_node("Sun") as DirectionalLight3D
    sun.rotation_degrees=Vector3(-37.,22.,0.)
    var tower := gate.to_global(Vector3(0,8.4,-5.))
    await street("burgstrasse",125.,-10.14,54.,Vector3(157.,3.84,-10.05))
    await street("bend",169.,-4.75,47.,tower)
    await street("approach",210.,36.46,56.,tower)
    await street("weikersheim",256.,91.50,51.,tower)
    await view(gate,"house",Vector3(2.4,2.95,-42.9),Vector3(.34,4.24,-34.2),56.)
    await view(gate,"bridge",Vector3(.74,2.48,-29.4),Vector3(.0,9.,-9.),62.)
    await view(gate,"block",Vector3(-.84,2.34,-21.6),Vector3(.05,5.21,-12.1),54.)
    await view(gate,"ditch",Vector3(16.,4.47,-23.7),Vector3(0.,2.08,-22.3),53.)
    await view(gate,"deck",Vector3(.16,2.21,-17.2),Vector3(1.48,.9,-21.2),62.)
    await view(gate,"passage",Vector3(-1.,2.21,-14.91),Vector3(.32,2.19,1.),62.)
    await view(gate,"vault",Vector3(.55,1.93,-5.87),Vector3(.01,2.92,-13.1),63.)
    await view(gate,"hof",Vector3(-6.02,6.32,.19),Vector3(-3.4,5.78,-1.045),62.)
    await view(gate,"watch",Vector3(-2.44,7.36,-9.6),Vector3(.3,6.32,-14.4),63.)
    await view(gate,"parapet",Vector3(4.76,10.06,-14.19),Vector3(.0,6.65,-10.9),56.)
    await view(gate,"outside",Vector3(20.,4.76,-35.),Vector3(0,7.14,-15.),54.)
    await view(gate,"town",Vector3(1.,1.65,7.8),Vector3(0,3.54,0),58.)
    if ResourceLoader.exists("res://o13.glb"):
        var house := load("res://o13.glb").instantiate() as Node3D
        world.add_child(house)
        house.global_transform=gate.global_transform
        house.position=gate.to_global(Vector3(0,0,45))
        for m: MeshInstance3D in house.find_children("*","MeshInstance3D",true,false):
            m.visible=m.name.ends_with("LOD0")
            if m.visible: library.dress(m,.899,house.position.y)
        await view(house,"home",Vector3(1.,1.65,7.8),Vector3(0,3.54,0),58.)
        house.visible=false
    sun.rotation_degrees=Vector3(-36.,-18.,0.)
    await view(gate,"low",Vector3(-.84,2.34,-21.6),Vector3(.05,5.21,-12.1),54.)
    await view(gate,"crossing",Vector3(1.42,2.57,-29.12),Vector3(.0,9.,-9.),62.)
    await view(gate,"side",Vector3(21.3,4.35,-31.2),Vector3(.0,6.31,-16.2),56.)
    await view(gate,"field",Vector3(4.44,2.81,-42.1),Vector3(.0,4.1,-34.24),61.)
    camera.projection=Camera3D.PROJECTION_ORTHOGONAL
    camera.size=35.8
    var e := deg_to_rad(22.)
    var a := deg_to_rad(23.)
    var direction := Vector3(sin(a)*cos(e),sin(e),-cos(a)*cos(e))
    var target := Vector3(0,0,-4.5)+Basis.looking_at(-direction)*Vector3(4.87,5.2,0.)
    await view(gate,"labw",target+direction*82.,target,60.)
    camera.projection=Camera3D.PROJECTION_PERSPECTIVE
    for lod in [1,2,0]:
        for obj: String in ["gate_east","burggassentor_steg"]:
            for part: MeshInstance3D in world.get_node(obj).find_children("*","MeshInstance3D",true,false):
                part.visible=part.name.ends_with("LOD"+str(lod))
        await view(gate,"distant"+str(lod),Vector3(23.,5.6,-40.),Vector3(0,7.6,-16.),52.)
    camera.fov=65.
    for i in 121:
        var t := 39.-.35*i
        camera.position=floor_hit(path(t)).position+Vector3.UP*1.65
        camera.look_at(gate.to_global(path(t-6.))+Vector3.UP*(camera.position.y-gate.position.y+.83))
        await RenderingServer.frame_post_draw
        if i%10==0:
            var im := root.get_texture().get_image()
            im.resize(384,240)
            im.save_jpg(OS.get_cmdline_user_args()[0]+"/move%03d.jpg"%i)
    quit(int(errors>0))
