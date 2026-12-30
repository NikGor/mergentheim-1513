extends SceneTree
# Этюд C. X вдоль стены к югу, +Z к полю. Только для внешнего стенда.
var center := Vector3(-229.621628,.792666,-21.952703)
var tower := Node3D.new()
var camera := Camera3D.new()
var oak := Color("504034")
var ash := Color("b0a18a")
var older := Color("928673")
var tile := Color("984d37")
var dark := Color("302723")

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

func drum(y:float,h:float,r:float,end:float,c:Color)->void:
    var mesh:=CylinderMesh.new()
    mesh.radial_segments=48
    mesh.bottom_radius=r
    mesh.top_radius=end
    mesh.height=h
    put(mesh,c).position.y=y+h*.5

func patch(angle:float,y:float,w:float,h:float,r:float,c:Color)->void:
    box(sin(angle)*r,y,cos(angle)*r,w,h,.052,c).rotation.y=angle

func build()->void:
    # Глухой низ. Дверь с хода за стволом, свет в лестнице и на верхнем посту.
    drum(-.6,1.56,2.,2.,older)
    drum(.96,9.20,2.,1.97,ash)
    drum(10.16,.16,1.98,2.045,older)
    drum(10.32,.14,2.055,2.055,oak)
    drum(10.46,.17,2.22,2.055,tile)
    drum(10.63,3.37,2.055,.019,tile)
    for slot in [[1.87,5.85,.108,.64],[3.32,7.37,.13,.56],[2.30,9.04,.23,.79],
                 [4.05,9.12,.148,.71],[.68,8.96,.14,.67],[-1.28,5.86,.11,.61]]:
        patch(slot[0],slot[1],slot[2],slot[3],1.992,dark)
        patch(slot[0],slot[1]+slot[3]*.5+.055,slot[2]+.22,.11,2.,older)
        patch(slot[0],slot[1]-slot[3]*.5-.05,slot[2]+.15,.095,2.012,older)
    patch(0.,5.63,.88,1.82,1.98,oak)
    # Короткий пробный фрагмент на настоящем изломе L60. Продолжение к воротам условное.
    for j in 2:
        var a:=Vector3(-232.,center.y,-25.5)
        var b:=Vector3(-235.,center.y,-1.5) if j==0 else Vector3(-224.,center.y,-55.5)
        var wall:=Node3D.new()
        tower.add_child(wall)
        wall.global_position=a
        wall.rotation.y=-atan2(b.z-a.z,b.x-a.x)-tower.rotation.y
        var span:=a.distance_to(b)
        var s:=1. if j==0 else -1.
        var n:=roundi(span/2.5)
        for seg in [[2.,0.,5.,1.6,older],[5.50,.57*s,2.03,.46,ash],[4.61,-.44*s,.22,1.74,oak],
                    [5.4,-1.21*s,.13,.14,oak],[5.79,-1.21*s,.11,.14,oak]]:
            box(span*.5,seg[0],seg[1],span+.08,seg[2],seg[3],seg[4]).reparent(wall,false)
        for k in n:
            var x:float=(k+.5)*span/n
            if j==0 and k<=2: continue
            box(x,5.77,-1.21*s,.16,2.32,.16,oak).reparent(wall,false)
            box(x,4.19,-1.02*s,.15,1.03,.15,oak).reparent(wall,false)
            (wall.get_child(-1) as Node3D).rotation.x=-s*.56
            for signum in [-1,1]:
                box(x,7.28,-.22*s+signum*.68,span/n+.01,.14,1.86,tile).reparent(wall,false)
                (wall.get_child(-1) as Node3D).rotation.x=signum*.72

func _initialize()->void:
    run.call_deferred()

func run()->void:
    var doc:=GLTFDocument.new()
    var state:=GLTFState.new()
    var err:=doc.append_from_file(OS.get_cmdline_user_args()[0],state)
    assert(err==OK)
    var town:=doc.generate_scene(state)
    root.add_child(town)
    town.find_child("SM_turm-8",true,false).visible=false
    town.find_child("SM_Stadtmauer",true,false).visible=false
    root.add_child(tower)
    tower.position=center
    tower.rotation.y=-atan2(24.,-3.)
    build()
    root.add_child(load("res://day.tscn").instantiate())
    root.add_child(camera)
    root.msaa_3d=Viewport.MSAA_4X
    for shot in [["north",Vector3(-220.465223,2.197999,-45.215504),38.,6.5],["south",Vector3(-222.608579,2.534016,2.043377),38.,6.5]]:
        camera.position=shot[1]
        camera.fov=shot[2]
        camera.look_at(center+Vector3.UP*shot[3])
        for i in 6: await RenderingServer.frame_post_draw
        var img:=root.get_texture().get_image()
        print(shot[0]," ",img.get_size()," ",Vector2(camera.position.x-center.x,camera.position.z-center.z).length())
        img.save_jpg("res://"+shot[0]+".jpg",.96)
    quit()
