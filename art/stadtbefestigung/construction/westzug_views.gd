extends SceneTree
var w:=OS.get_cmdline_user_args()[0]
var scene
var cam:=Camera3D.new()
var added:=[]
var models:={}
func _initialize()->void:
    scene=load("res://world/market_lane.tscn").instantiate()
    root.add_child(scene)
    current_scene=scene
    run.call_deferred()

func photo(label:String,angle:float)->void:
    cam.fov=angle
    for i in 5:await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_jpg(w+"/"+label+".jpg",.96)
    print("Снято ",label)

func view(model:Node3D,label:String,p:Vector3,q:Vector3,fov:float)->void:
    cam.global_position=model.to_global(p)
    cam.look_at(model.to_global(q))
    await photo(label,fov)

func levels(n:int)->void:
    for m in added:m.visible=m.name.ends_with("LOD"+str(n))

func gate(model:Node3D,label:String)->void:
    await view(model,label,Vector3(4.,2.,-35.),Vector3(0,11.3,-7.),51.)
    await view(model,label+"zoom",Vector3(-6.,15.2,-22.),Vector3(.1,19.5,-9.),29.)
    await view(model,label+"back",Vector3(4.,1.65,14.),Vector3(0,11.,0.),67.)

func run()->void:
    for i in 15:await process_frame
    var ui=scene.get_node("UI")
    ui.open(ui.Screen.WALK)
    ui.hud.quiet=true
    ui.hide()
    ui.settings.values.vsync=false
    ui.settings.values.fps_cap=0
    ui.settings.apply(scene,root)
    scene.walker.automated=true
    scene.add_child(cam)
    cam.far=7500
    cam.near=.11
    cam.make_current()
    scene.get_node("Day").environment.fog_enabled=false
    scene.sun.rotation_degrees=Vector3(-36,-51,0)
    scene.sun.directional_shadow_max_distance=155
    root.msaa_3d=Viewport.MSAA_4X
    if not ("--details" in OS.get_cmdline_user_args() or "--north" in OS.get_cmdline_user_args() or "--east" in OS.get_cmdline_user_args()):await gate(scene.city.roots["gate_west"],"before")
    var data:Dictionary=JSON.parse_string(FileAccess.get_file_as_string(w+"/city/rows.json"))
    var old=scene.town.get_node("SM_Stadtmauer")
    var f := FileAccess.open(w+"/city/SM_Stadtmauer.dat",FileAccess.READ)
    var mesh:=ArrayMesh.new()
    for group:Array in data.patches.SM_Stadtmauer:
        var arrays := []
        arrays.resize(Mesh.ARRAY_MAX)
        arrays[Mesh.ARRAY_VERTEX] = f.get_buffer(group[1]*12).to_vector3_array()
        arrays[Mesh.ARRAY_NORMAL] = f.get_buffer(group[1]*12).to_vector3_array()
        arrays[Mesh.ARRAY_INDEX] = f.get_buffer(group[2]*4).to_int32_array()
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,arrays)
        mesh.surface_set_material(mesh.get_surface_count()-1,old.mesh.surface_get_material(mini(int(group[0]),old.mesh.get_surface_count()-1)))
    old.mesh=mesh
    for row:Dictionary in data.items:
        if not row.id in data.added:continue
        if row.id in scene.city.roots:scene.city.roots[row.id].hide()
        for ref in row.replaces:scene.town.get_node(ref).hide()
        var doc:=GLTFDocument.new()
        var state:=GLTFState.new()
        assert(doc.append_from_file(row.file,state)==OK)
        var obj:=doc.generate_scene(state) as Node3D
        scene.add_child(obj)
        obj.position=Vector3(row.origin[0],row.origin[2],row.origin[1])
        obj.rotation.y=atan2(row.front[0],row.front[1])
        for m:MeshInstance3D in obj.find_children("*","MeshInstance3D",true,false):
            m.visible=false
            if m.name.begins_with("COL_"):continue
            assert(scene.city.palette.dress(m,.899,obj.position.y))
            added.append(m)
        models[row.asset]=obj
    levels(0)
    if "--details" in OS.get_cmdline_user_args():
        await details()
        quit()
        return
    if "--east" in OS.get_cmdline_user_args():
        await eastern()
        quit()
        return
    if "--north" in OS.get_cmdline_user_args():
        await northern()
        quit()
        return
    await gate(models.Muehlwehrtor,"after")
    var nrs=[8,10,7,18,6]
    var heights=[16.,15.2,15.,8.8,19.]
    var depths=[2.,2.,1.65,1.75,1.8]
    if models.has("Tower19"):
        nrs.append_array([19,11,12,13])
        heights.append_array([17.,9.,9.,16.5])
        depths.append_array([3.,1.4,2.,2.5])
    for i in nrs.size():
        var n:int=nrs[i]
        var m:Node3D=models["Tower%02d"%n]
        var h:float=heights[i]
        var c:float=depths[i]
        var target:=Vector3(0,h*.45,-c)
        var eye:=Vector3(.59*h,1.65,-h*1.14-c)
        if n==18:eye=Vector3(7.5,1.65,-15.)
        if n==13:eye=Vector3(10.,1.65,-26.)
        if n==19:eye=Vector3(11.,1.65,-23.)
        if n in [12,11]:eye=Vector3(5.,1.65,-15.)
        if n==6:eye=Vector3(6.7,1.65,-26.)
        for k in 3:
            levels(k)
            await view(m,"t%d_%d"%[n,k],eye,target,46.)
        levels(0)
        var rear:=Vector3(-h*.43,1.65,h*.82)
        if n in [7,6]:rear=Vector3(-8.1,1.65,3.8)
        if n==13:rear=Vector3(10.,1.65,3.8)
        if n==19:rear=Vector3(-8.,1.65,5.75)
        if n==18:rear=Vector3(-7.,1.65,4.2)
        await view(m,"rear%d"%n,rear,target,69. if n in [7,6] else 58.)
        await view(m,"foot%d"%n,Vector3(3.88,1.65,2.77),Vector3(1.,1.81,-.71),67.)
        await view(m,"patch%d"%n,Vector3(-2.51,1.65,3.84),Vector3(-.25,1.41,0),57.)
        await view(m,"high%d"%n,Vector3(h*.36,h*.64,-c-h*.54),Vector3(0,h*(.78 if n==13 else .73),-c),52. if n==13 else 48.)
        await view(m,"entry%d"%n,Vector3(-4.3,6.37,-2*c+.8+.29),Vector3(0,5.94,-2*c+1.12),67.)
    if models.has("Tower11"):
        await view(models.Tower11,"inside11",Vector3(0,6.37,-1.62),Vector3(0,5.9,-4.7),74.)
        await view(models.Tower11,"step11",Vector3(-3.3,1.65,-8.),Vector3(0,4.27,-3.1),46.)
        await view(models.Tower13,"cloister",Vector3(-13.,1.65,2.4),Vector3(0,4.2,2.),68.)
        await view(models.Tower19,"corner",Vector3(-1.,6.37,-4.84),Vector3(3.,6.07,-4.8),68.)
        await view(models.Tower12,"gable",Vector3(1.,4.9,-11.5),Vector3(0,6.72,-3.9),48.)
        await view(models.Tower19,"open19",Vector3(-10.,1.65,-24.),Vector3(0,7.9,-3.),44.)
        await view(models.Tower12,"lime12",Vector3(-22.,2.15,-13.),Vector3(-20.,4.,-3.5),43.)
        await view(models.Tower13,"roof13",Vector3(10.,12.,16.),Vector3(0,7.,-2.),53.)
        await view(models.Tower19,"roof19",Vector3(12.,17.,13.),Vector3(0,6.,-3.),55.)
        for i in data.bypass.size():
            var point:Array=data.bypass[i]
            cam.position=Vector3(point[0],point[1]+1.65,point[2])
            cam.look_at(models.Tower13.to_global(Vector3(0,3.8,-1.)))
            cam.fov=71.
            await RenderingServer.frame_post_draw
            if i%4==0:await photo("pass13_%02d"%i,71.)
    scene.sun.directional_shadow_max_distance=1950
    cam.near=3.
    cam.position=Vector3(-1363,313,700)
    cam.rotation_degrees=Vector3(-11.81,-62.54,0)
    levels(2)
    await photo("merian",12.602729)
    for i in nrs.size():
        var m:Node3D=models["Tower%02d"%nrs[i]]
        var p:=m.to_global(Vector3(0,heights[i],-depths[i]))
        if nrs[i]==11:p=m.to_global(Vector3(0,9.,-3.21))
        print(nrs[i]," кадр ",cam.unproject_position(p))
    cam.near=.1
    levels(0)
    scene.sun.directional_shadow_max_distance=155
    var j:=0
    for i in range(1,data.lane.size()):
        var a:Array=data.lane[i-1]
        var b:Array=data.lane[i]
        for k in 6:
            cam.position=Vector3(a[0],a[1],a[2]).lerp(Vector3(b[0],b[1],b[2]),k/6.)+Vector3.UP*1.65
            cam.look_at(models.Tower08.to_global(Vector3(0,5.6,-2)))
            cam.fov=61.
            await RenderingServer.frame_post_draw
            if j%5==0:
                var im:=root.get_texture().get_image()
                im.resize(540,304)
                im.save_jpg(w+"/lane%02d.jpg"%j,.91)
            j+=1
    quit()

func northern()->void:
    scene.sun.rotation_degrees=Vector3(-36,139,0)
    for v in [[5,2.50,14.2],[4,1.675,13.],[17,1.60,15.]]:
        var n:int=v[0]
        var m:Node3D=models["Tower%02d"%n]
        var c:float=v[1]
        var h:float=v[2]
        var target:=Vector3(0,h*.46,-c)
        var eye:=Vector3(9.,1.65,-20.5) if n!=4 else Vector3(12.,1.65,-17.5)
        for k in 3:
            levels(k)
            await view(m,"t%d_%d"%[n,k],eye,target,46.)
        levels(0)
        await view(m,"high%d"%n,Vector3(-7.6,.70*h,-c-.59*h),Vector3(0,.73*h,-c),46.)
        var z:float=-4.77 if n==5 else -2*c+1.09
        await view(m,"entry%d"%n,Vector3(-4.3,6.37,z),Vector3(.1,5.98,z),73.)
        await view(m,"rear%d"%n,Vector3(-8.,1.65,2.6 if n==4 else 6.4),Vector3(0.,5.,-c),72.)
    await view(models.Tower05,"watch5",Vector3(.46,9.98,-3.86),Vector3(-.25,10.14,0.),79.)
    await view(models.Tower04,"bank",Vector3(13.,1.65,-7.),Vector3(8.,.61,-3.39),53.)
    await view(models.Tower17,"join",Vector3(22.,2.,-17.),Vector3(30.,4.,.1),54.)
    await view(models.Tower17,"river",Vector3(31.,14.5,-50.),Vector3(-41.,5.,-1.),45.)
    await view(models.Tower05,"river5",Vector3(-35.,14.,-41.),Vector3(55.,6.,-1.),44.)
    for i in 7:
        await view(models.Tower04,"pace%d"%i,Vector3(13.-3.8*i,1.65,-8.),Vector3(.3,4.,-2.),68.)
    scene.sun.rotation_degrees=Vector3(-36,-51,0)
    await view(models.KreuzRain,"prediger",Vector3(9.,2.,-17.),Vector3(35.,4.,0.),61.)
    await view(models.KreuzRain,"to13",Vector3(3.,16.,-27.),Vector3(39.,7.,-4.),44.)
    await view(models.Tower13,"east",Vector3(-13.,1.65,-16.),Vector3(-33.,4.,-5.),61.)
    await view(models.KreuzRain,"end14",Vector3(12.,1.65,-11.),Vector3(2.,4.,-1.),52.)

func eastern()->void:
    for v in [[14,1.65,9.45],[15,1.85,13.],[2,1.4,11.2],[1,1.9,15.]]:
        var n:int=v[0]
        var m:Node3D=models["Tower%02d"%n]
        var c:float=v[1]
        var h:float=v[2]
        scene.sun.rotation_degrees=Vector3(-37,52 if n>10 else 106,0)
        var eye:=Vector3(.51*h,1.65,-h*1.18-c)
        for k in 3:
            levels(k)
            await view(m,"t%d_%d"%[n,k],eye,Vector3(0,h*.45,-c),48.)
        levels(0)
        await view(m,"high%d"%n,Vector3(-.43*h,.72*h,-c-.53*h),Vector3(0,.725*h,-c),49.)
        await view(m,"rear%d"%n,Vector3(7.,1.65,5.),Vector3(0.,4.7,-c),67.)
        var z:float=-2*c+1.09
        await view(m,"entry%d"%n,Vector3(-4.3,6.37,z),Vector3(.1,5.98,z),73.)
    for i in 6:
        await view(models.Tower02,"stroll%d"%i,Vector3(11.-3.5*i,1.65,-9.),Vector3(.3,5.,-2.),69.)
    scene.sun.rotation_degrees=Vector3(-36,-51,0)
    scene.sun.directional_shadow_max_distance=1950
    cam.near=3.
    cam.position=Vector3(171.9,149.06,754.13)
    cam.rotation_degrees=Vector3(-10.51,10.24,0)
    for k in 3:
        levels(k)
        await photo("labw%d"%k,25.128)
    for id in ["Tower14","Tower15"]:
        print(id," LABW ",cam.unproject_position(models[id].to_global(Vector3(0.,9.45 if id=="Tower14" else 13.,-1.7))))
    levels(0)
    cam.near=.1
    await view(models.Tower15,"burg",Vector3(20.,6.,-48.),Vector3(-15.,8.,1.),35.)
    await view(models.Tower14,"arc",Vector3(21.,15.,-39.),Vector3(-21.,6.,-1.),41.)

func details()->void:
    scene.sun.rotation_degrees=Vector3(-36,139,0)
    for i in 3:
        levels(i)
        await view(models.Tower04,"roof4_%d"%i,Vector3(-5.,12.8,-8.),Vector3(0,11.1,-1.7),39.)
        await view(models.Tower05,"roof5_%d"%i,Vector3(5.,10.4,-10.4),Vector3(0,10.17,-2.5),39.)
        await view(models.Tower05,"cover5_%d"%i,Vector3(-5.,9.2,-10.4),Vector3(0,10.17,-2.5),39.)
        await view(models.Tower17,"roof17_%d"%i,Vector3(2.,11.1,-10.),Vector3(0,12.2,-1.7),43.)
    levels(0)
    await view(models.Tower05,"watch5",Vector3(.46,9.98,-3.86),Vector3(-.25,10.14,0.),79.)
    scene.sun.rotation_degrees=Vector3(-36,-51,0)
    await view(models.Tower08,"lime",Vector3(-3.3,9.,-12.),Vector3(0,9.85,-2.),42.)
    await view(models.Tower11,"wet",Vector3(-.7,1.65,-9.),Vector3(0,2.1,-2.),44.)
