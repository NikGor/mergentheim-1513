extends SceneTree
# Этюд C. X вдоль стены к югу, +Z к полю. Только для внешнего стенда.
var center:Vector3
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
    for row in [[8,4.,4.,12.6,3.4,.74],[10,4.,4.,11.66,3.54,0.],[7,4.,3.3,12.,3.,.56],[6,4.5,3.6,13.5,5.5,.015],[18,4.5,3.5,7.2,1.6,1.]]:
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
        if row[0]==10:
            for k in 2:
                var c=CylinderMesh.new()
                c.height=h if k==0 else t-h
                c.top_radius=w if k==0 else .03
                c.bottom_radius=w if k==0 else w+.28
                put(c,older if k==0 else tile).position.y=h*.5 if k==0 else (h+t)*.5
            for angle in [-.82,.38,1.52]:
                box(sin(angle)*w,9.95,-cos(angle)*w,.18,.84,.065,dark).rotation.y=-angle
        else:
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
            put(roof.commit(),tile)
            if row[0]==7:
                for i in 2:box(i*1.65-.82,9.3,-d,.79,.87,.04,ash)
            for s in [-1,1]:
                box(s*.78,h-1.42,-d,.31,.59,.05,dark)
                box(s*w,h-1.48,.21,.03,.69,.19,dark)
            if row[0]!=18:box(.14,h-3.77,-d,.16,.74,.05,dark)
        camera.position=Vector3(10,1.65,-22)
        camera.fov=49.
        camera.look_at(Vector3(0,t*.46,0))
        for i in 5: await RenderingServer.frame_post_draw
        var img=root.get_texture().get_image().get_region(Rect2i(565,0,790,1080))
        img.resize(553,756)
        img.save_jpg(OS.get_environment("WEST")+"/s"+str(row[0])+".jpg",.94)
        tower.queue_free()
    quit()
