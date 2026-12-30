extends SceneTree
# Этюд C. X вдоль стены к востоку, +Z к полю. Только для внешнего стенда.
var center:Vector3
var tower:Node3D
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
func _initialize():
    run.call_deferred()

func run():
    var sun=DirectionalLight3D.new()
    root.add_child(sun)
    sun.rotation_degrees=Vector3(-36,139,0)
    sun.shadow_enabled=true
    var e=WorldEnvironment.new()
    e.environment=Environment.new()
    e.environment.background_mode=Environment.BG_COLOR
    e.environment.background_color=Color("acc6d0")
    e.environment.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    e.environment.ambient_light_color=Color(.62,.65,.68)
    e.environment.ambient_light_energy=.55
    root.add_child(e)
    root.add_child(camera)
    for row in [[14,4.5,3.3,7.83,1.62,0.78],[15,4.5,3.7,10.18,2.82,0.],[2,4.5,2.8,8.94,2.26,0.],[1,4.5,3.8,11.73,3.27,.53]]:
        tower=Node3D.new()
        root.add_child(tower)
        var w:float=row[1]/2
        var d:float=row[2]/2
        var h:float=row[3]
        var t:float=h+row[4]
        var a:float=row[5]
        box(0,-.2,0,180.,.4,180.,Color("737050"))
        box(0,2.4,-d+.8,46.,4.8,1.6,older)
        for s in [-1,1]:
            box((10+w*.5)*s,5.76,-d+.22,20.-w,2.22,.44,ash)
            for i in [-1,1]:
                box((10+w*.5)*s,7.32,-d+.92+i*.64,20.-w,.14,1.89,tile).rotation.x=i*.74
            for i in 7:box(s*(w+.9+i*2.4),6.2,-d+1.83,.14,2.92,.17,oak)
        if row[0] in [1,14]:
            box(0,h/2,0,w*2,h,d*2,older)
            var roof=SurfaceTool.new()
            roof.begin(Mesh.PRIMITIVE_TRIANGLES)
            for s in [-1,1]:
                var p=Vector3(-a,t,0)
                var q=Vector3(a,t,0)
                var l=Vector3(-w-.3,h,s*(d+.31))
                var r=Vector3(w+.3,h,s*(d+.31))
                for v in [p,l,r,p,r,q,Vector3(s*a,t,0),Vector3(s*(w+.3),h,d+.31),Vector3(s*(w+.3),h,-d-.31)]:
                    roof.add_vertex(v)
            roof.generate_normals()
            var shell=put(roof.commit(),tile)
            box(.32,h-1.42,-d,.15,.65,.065,dark)
        else:
            box(0,h/2.,0,2*w,h,2*d,older)
            var outer=row[0]==15
            var half=(w if outer else d)+.22
            var depth=(d if outer else w)+.24
            var pitch=atan2(t-h,half)
            for i in [-1,1]:
                var r=box(i*half*.5 if outer else 0.,(h+t)*.5,0 if outer else i*half*.5,half/cos(pitch) if outer else depth*2.,.13,depth*2 if outer else half/cos(pitch),tile)
                if outer:r.rotation.z=-i*pitch
                else:r.rotation.x=i*pitch
            var cap=SurfaceTool.new()
            cap.begin(Mesh.PRIMITIVE_TRIANGLES)
            for i in [-1,1]:
                for v in [Vector3(-half,h,i*(depth-.24)),Vector3(half,h,i*(depth-.24)),Vector3(0,t,i*(depth-.24))]:
                    cap.add_vertex(v if outer else Vector3(v.z,v.y,v.x))
            cap.generate_normals()
            put(cap.commit(),ash)
            box(.36,h-1.42,-d,.15,.65,.065,dark)
        camera.position=Vector3(12,1.65,-17) if row[0]==2 else Vector3(8,1.65,-20) if t>10 else Vector3(5,1.65,-12)
        camera.fov=49.
        camera.look_at(Vector3(0,t*.46,0))
        for i in 5: await RenderingServer.frame_post_draw
        var img=root.get_texture().get_image().get_region(Rect2i(565,0,790,1080))
        img.resize(553,756)
        img.save_jpg(OS.get_environment("WEST")+"/s"+str(row[0])+".jpg",.94)
        tower.queue_free()
    quit()
