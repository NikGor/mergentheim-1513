extends SceneTree
# Этюд C. X вдоль стены к югу, +Z к полю. Только для внешнего стенда.
var center := Vector3(-209.66085,.911313,44.944917)
var tower := Node3D.new()
var camera := Camera3D.new()
var oak := Color("504034")
var ash := Color("b0a18a")
var older := Color("928673")
var tile := Color("984d37")
var fresh := Color("be9560")
var dark := Color("302723")
var lime := Color("d3c5a5")
var rng := RandomNumberGenerator.new()

func put(mesh:Mesh,c:Color)->MeshInstance3D:
    var node:=MeshInstance3D.new()
    node.mesh=mesh
    var m:=StandardMaterial3D.new()
    m.albedo_color=c
    m.roughness=.95
    m.cull_mode=BaseMaterial3D.CULL_DISABLED
    node.material_override=m
    tower.add_child(node)
    return node

func box(x,y,z,w,h,d,c)->MeshInstance3D:
    var m:=BoxMesh.new()
    m.size=Vector3(w,h,d)
    var node:=put(m,c)
    node.position=Vector3(x,y,z)
    return node

func stick(a:Vector3,b:Vector3,size:float,c:Color)->void:
    var p:Vector3=(a+b)*.5
    var node:=box(p.x,p.y,p.z,size,size,a.distance_to(b),c)
    node.look_at(tower.to_global(b),Vector3.UP)

func ladder(x:float,start:float,z:float,span:float,run:float,n:int)->void:
    for s in [-.45,.45]:
        stick(Vector3(x+s,start,z),Vector3(x+s,start+span,z+run),.125,oak)
    for i in range(1,n+1):
        var t:=float(i)/n
        box(x,start+span*t-.036,z+run*t,.94,.072,run/n+.07,oak)

func build()->void:
    rng.seed=903
    # Две кампании с уступом у настила и неравными по высоте плечами.
    for s in [-1,1]:
        var x:float=s*2.08
        box(x,2.1,0,.84,5.24,4,older)
        box(s*2.135,5.84,-.875,.73,2.24,2.25,ash)
        box(s*2.135,5.84,1.77,.73,2.24,.46,ash)
        box(s*2.135,9.11,0,.73,4.30,4,ash)
        for i in 37:
            var y:float=.15+i*.3
            var p:float=s*(2.08 if i<16 else 2.135)
            var k:float=.84 if i<16 else .73
            var col:=older if i<16 else ash
            var split:=rng.randf_range(.27,.63)
            for pair in [[0.,split],[split,1.]]:
                box(p+k*((pair[0]+pair[1])*.5-.5),y,-2.015,k*(pair[1]-pair[0])-.012,.282,rng.randf_range(.065,.115),col.darkened(rng.randf_range(.0,.17)))
        box(s*1.72,5.97,-1.78,.19,2.5,.20,oak)
        box(s*1.7,9.34,-1.78,.18,3.8,.2,oak)
        stick(Vector3(s*1.63,3.24,-1.73),Vector3(s*.47,4.43,-1.73),.17,fresh if s==-1 else oak)
        # Боевой ход перед внешней стеной башни. Два разных окончания навеса.
        for j in 4:
            var pos:float=s*(2.48+1.65+j*3.3)
            box(pos,4.62,1.3,3.31,.2,1.46,oak)
            box(pos,5.29,1.94,3.31,1.15,.22,older)
            for h in [5.06,5.62]: box(pos,h,.61,3.31,.115,.12,oak)
            box(pos-s*1.5,5.9,.65,.14,2.36,.15,oak)
            stick(Vector3(pos-s*1.5,3.44,2),Vector3(pos-s*1.5,4.53,.61),.155,oak)
            if s==1 or j<2:
                box(pos,7.01,1.49,3.33,.16,2.22,tile).rotation.x=.29
                box(pos,7.16,.54,3.32,.19,.16,oak)
    box(0,2.1,1.56,3.32,5.24,.88,older)
    box(0,7.99,1.64,3.54,6.54,.72,ash)
    for h in [4.72,7.5]:
        box(0,h-.23,-1.76,3.52,.26,.24,oak)
        box(0,h-.07,.82,3.5,.14,.94,oak)
        box(-.56 if h<6 else .56,h-.07,-.75,2.27,.14,2.24,oak)
    ladder(1.09,0,-1.94,4.72,2.43,19)
    ladder(-1.06,4.72,-1.53,2.78,1.95,12)
    for i in 12:
        box(-1.54+i*.28,5.67,-1.77,.27,1.9,.1,oak.darkened(rng.randf_range(.0,.32)))
    for h in [4.84,6.64,7.38,9.02,11.1]:
        box(0,h,-1.81,3.46,.18,.18,oak)
    for x in [-.47,.73]:
        box(x,9.32,-1.8,.17,3.58,.18,oak)
    for x in [-1.12,.13,1.2]:
        var w:=.98 if x<.3 else .79
        box(x,8.22,-1.78,w,1.45,.14,lime)
        box(x,10.06,-1.78,w,1.91,.14,lime)
    box(.11,9.62,-1.86,.52,1.0,.085,dark)
    box(-.274,9.62,-2.04,.45,.97,.075,oak).rotation.y=-.94
    stick(Vector3(-1.62,7.5,-1.87),Vector3(-.54,8.99,-1.87),.135,oak)
    stick(Vector3(.8,9.1,-1.87),Vector3(1.61,11,-1.87),.135,oak)
    box(0,11.24,0,5.36,.21,4.38,oak)
    var roof:=SurfaceTool.new()
    roof.begin(Mesh.PRIMITIVE_TRIANGLES)
    var pt:=[Vector3(-2.78,11.31,-2.3),Vector3(2.78,11.31,-2.3),Vector3(2.78,11.31,2.3),Vector3(-2.78,11.31,2.3),Vector3(-.64,13.8,0),Vector3(.64,13.8,0)]
    for i in [0,4,5,0,5,1,1,5,2,2,5,4,2,4,3,3,4,0]: roof.add_vertex(pt[i])
    roof.generate_normals()
    put(roof.commit(),tile)
    stick(pt[4],pt[5],.115,tile)

func _initialize()->void:
    run.call_deferred()

func run()->void:
    var doc:=GLTFDocument.new()
    var state:=GLTFState.new()
    var err:=doc.append_from_file(OS.get_cmdline_user_args()[0],state)
    assert(err==OK)
    var town:=doc.generate_scene(state)
    root.add_child(town)
    town.find_child("SM_turm-9",true,false).visible=false
    root.add_child(tower)
    tower.position=center
    tower.rotation.y=-atan2(18.,10.)
    build()
    root.add_child(load("res://day.tscn").instantiate())
    root.add_child(camera)
    root.msaa_3d=Viewport.MSAA_4X
    for shot in [["start",Vector3(-111.5,2.36893,56.623),36.,6.2],["near",Vector3(-184.676,2.4791,44.069),39.,6.4],["rear",tower.to_global(Vector3(0,1.65,-25)),39.,6.4]]:
        if shot[0]=="rear":
            for m in town.find_children("*","MeshInstance3D",true,false):
                m.visible=m.name in ["SM_Stadtmauer","SM_Boden_Stadt"]
        camera.position=shot[1]
        camera.fov=shot[2]
        camera.look_at(center+Vector3.UP*shot[3])
        for i in 6: await RenderingServer.frame_post_draw
        var img:=root.get_texture().get_image()
        print(shot[0]," ",img.get_size()," ",Vector2(camera.position.x-center.x,camera.position.z-center.z).length())
        img.save_jpg("res://"+shot[0]+".jpg",.96)
    quit()
