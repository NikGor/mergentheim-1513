extends "res://sanzen.gd"
# Уличная проба без кустов и дорожных нашивок. Старые и новые вырезы L60 чередуются.
func scene(path:String)->Node3D:
    var doc:=GLTFDocument.new()
    var state:=GLTFState.new()
    assert(doc.append_from_file(path,state)==OK)
    return doc.generate_scene(state)

func remnants(groups:Dictionary,dir:String)->Node3D:
    var holder:=Node3D.new()
    world.add_child(holder)
    for key:String in groups:
        var file:=FileAccess.open(dir+key+".dat",FileAccess.READ)
        for group:Array in groups[key]:
            var a:=[]
            a.resize(Mesh.ARRAY_MAX)
            a[Mesh.ARRAY_VERTEX]=file.get_buffer(group[1]*12).to_vector3_array()
            a[Mesh.ARRAY_NORMAL]=file.get_buffer(group[1]*12).to_vector3_array()
            a[Mesh.ARRAY_INDEX]=file.get_buffer(group[2]*4).to_int32_array()
            var mesh:=ArrayMesh.new()
            mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
            var o:=MeshInstance3D.new()
            o.mesh=mesh
            var mat:=StandardMaterial3D.new()
            mat.albedo_color=Color("908f8b")
            o.material_override=mat
            holder.add_child(o)
    return holder

func run()->void:
    var args:=OS.get_cmdline_user_args()
    var data:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://gaps.json"))
    root.add_child(world)
    world.add_child(camera)
    world.add_child(load("res://day.tscn").instantiate())
    library.break_repeats()
    tower=world
    var add:=[]
    var remove:=[]
    var hide:=[]
    var rows:={}
    for row:Dictionary in data.items:
        var node:=scene(row.file)
        rows[row.asset]=row
        world.add_child(node)
        node.name=row.id
        node.position=Vector3(row.origin[0],row.origin[2],row.origin[1])
        node.rotation.y=atan2(row.front[0],row.front[1])
        var extra:bool=row.id in data.added or row.asset in ["SchlossReturn0","SchlossReturn1","SchlossWalk"]
        if extra:add.append(node)
        if not extra:hide.append_array(row.replaces)
        for m:MeshInstance3D in node.find_children("*","MeshInstance3D",true,false):
            m.visible=m.name.ends_with("LOD0")
            if m.name.begins_with("COL_"):m.create_trimesh_collision()
            elif m.visible:assert(library.dress(m,row.get("house_tone",0.),node.position.y)>0)
    await physics_frame
    await physics_frame
    for pair in [["TauberRain","OberOst"],["OberWest","GerberRain"],["BurgSued","GrabenRain"]]:
        var path:=[]
        for key in pair:
            var stations:Array=rows[key].stations
            for i in stations.size():
                var p:Array=stations[i]
                var side:=Vector3.ZERO
                for j in [i-1,i+1]:
                    if j<0 or j>=stations.size():continue
                    var a:Array=stations[j]
                    side+=Vector3.UP.cross(Vector3(a[0]-p[0],0,a[1]-p[1]).normalized())*signi(j-i)
                var q:=Vector3(p[0],p[2]+4.72,p[1])-side.normalized()*.29
                if path.is_empty() or q.distance_to(path[-1])>.10:path.append(q)
        path[0]=path[0].move_toward(path[1],.62)
        path[-1]=path[-1].move_toward(path[-2],.62)
        sweep(pair[0],path)
        if args.is_empty():await travel(pair[0],path)
    print("Ошибок ",faults)
    if args.is_empty():
        quit(1 if faults else 0)
        return
    root.msaa_3d=Viewport.MSAA_4X
    var town:=scene(args[1])
    world.add_child(town)
    for m in town.find_children("*","MeshInstance3D",true,false):
        if m.name in hide or m.name in data.before:m.visible=false
        if m.name in ["SM_schlossmauer-tor","SM_schlossmauer-nordwest","SM_Schlosswehrgang"]:remove.append(m)
    add.append(remnants(data.after,"res://"))
    remove.append(remnants(data.before,"res://before/"))
    for shot in [["castle","Burgbruecke","Schlosstor",.03,7.],["south","ObererSteg","OberesTor",.97,7.],
                 ["east","Burggassensteg","Burggassentor",.98,6.]]:
        var r:Dictionary=rows[shot[1]]
        var v:Array=rows[shot[2]].origin
        var a:=Vector3(r.origin[0],r.origin[2],r.origin[1])
        var b:=Vector3(r.end[0],r.end[2],r.end[1])
        var eye:=a.lerp(b,shot[3])+Vector3.UP*1.65
        var target:=Vector3(v[0],v[2]+shot[4],v[1])
        for stage in [0,1]:
            for o in add:o.visible=stage==1
            for o in remove:o.visible=stage==0
            await view(world,shot[0]+str(stage),eye,target,69. if shot[0]=="castle" else (91. if shot[0]=="south" else 85.))
        for k in range(12):
            camera.position=eye.lerp((a+b)*.5+Vector3.UP*1.65,k/12.)
            camera.look_at(target)
            await RenderingServer.frame_post_draw
            if k in [5,11]:
                var img:=root.get_texture().get_image()
                img.resize(360,254)
                img.save_jpg(args[0]+"/"+shot[0]+"step"+str(k)+".jpg")
    quit(1 if faults else 0)
