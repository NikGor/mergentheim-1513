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

func build()->void:
    # Низ закрыт, боевой ход сквозной. Обе щеки у опор лестницы целые.
    box(0,1.96,0,4.,5.5,3.3,older)
    for s in [-1,1]:
        box(s*1.72,6.73,-.84,.56,4.04,1.62,ash)
        box(s*1.72,6.73,1.44,.56,4.04,.42,ash)
        box(s*1.72,7.86,.6,.56,1.78,1.31,older)
        box(s*1.73,6.93,.6,.64,.19,1.47,older)
    # Передняя стена с одним смещённым отверстием.
    for p in [[-2.,-.75],[-.57,2.]]:
        box((p[0]+p[1])*.5,6.73,1.36,p[1]-p[0],4.04,.58,older)
    box(-.66,5.2,1.36,.18,.98,.58,older)
    box(-.66,7.68,1.36,.18,2.14,.58,older)
    box(-.66,6.11,1.09,.18,1.,.04,dark)
    box(0,4.63,.18,4.,.19,2.41,oak)
    # Низкая обшивка тыла, наветренный край закрыт каменной щекой.
    for k in 14:
        box(-1.32+k*.202,5.23,-1.47,.19,1.01,.07,oak if k!=4 else Color("8b6c48"))
    for x in [-1.34,.66,1.34]:
        box(x,6.74,-1.46,.17,4.12,.18,oak)
    box(0,5.79,-1.47,2.94,.13,.16,oak)
    box(0,8.48,-1.47,3.,.24,.22,oak)
    for x in [-1.19,-.6,.02,.65,1.18]:box(x,8.55,-.24,.18,.26,2.96,oak)
    # Подъём из-за полосы хода к люку.
    for dx in [-.27,.27]:
        box(.57+dx,6.86,-.76,.08,4.52,.11,oak).rotation.x=.20
    for j in 13:box(.57,4.99+j*.313,-1.14+j*.063,.58,.055,.061,oak)
    box(0,8.71,0,4.,.18,3.3,older)
    box(.57,8.812,-.4,.84,.05,1.11,oak)
    for i in 4:
        var side:=Node3D.new()
        tower.add_child(side)
        side.rotation.y=i*PI/2
        var span:=4. if i%2==0 else 3.3
        var distance:=1.43 if i%2==0 else 1.78
        if i==2:
            for x in [-1.84,-.9,.05,1.,1.84]:box(x,9.24,distance,.13,1.18,.13,oak).reparent(side,false)
            for y in [9.19,9.74]:box(0,y,distance,3.94,.14,.12,oak).reparent(side,false)
            continue
        box(0,9.05,distance,span,.53,.44,ash).reparent(side,false)
        for k in 3:
            var w:float=(span-1.06)/3.
            var x:float=-span*.5+w*.5+k*(w+.53)
            box(x,9.61,distance,w,.61,.44,ash).reparent(side,false)
            box(x,9.955,distance,w+.065,.09,.54,older).reparent(side,false)
    for s in [-1,1]:
        for j in 19:
            if j in [3,11,15]:continue
            var length:=.31+.077*sin(4.41*j+s)+.11*(j%2)
            box(s*(2.-length*.5),.23+.455*j,1.65,length,.419,.068,ash)
            box(2.*s,.23+.455*j,1.65-(.73-length)*.5,.063,.419,.73-length,ash)
    box(1.09,8.75,1.89,.32,.16,.81,ash).rotation.x=.095
    box(.27,2.78,-1.655,.17,.76,.021,dark)
    box(.27,3.19,-1.69,.55,.14,.12,ash)

func world_point(p:Array)->Vector3:
    return Vector3(p[0],p[2],p[1])

func stretch(points:Array)->void:
    for j in range(points.size()-1):
        var a:=world_point(points[j])
        var b:=world_point(points[j+1])
        var span:=a.distance_to(b)
        var wall:=Node3D.new()
        root.add_child(wall)
        wall.position=a
        wall.rotation.y=-atan2(b.z-a.z,b.x-a.x)
        wall.rotation.z=asin((b.y-a.y)/span)
        for part in [[1.94,0.,5.10,1.6,older],[5.49,-.58,2.01,.44,ash],[4.61,.48,.22,1.71,oak],[5.73,1.19,.14,.14,oak]]:
            box(span*.5,part[0],part[1],span+.023,part[2],part[3],part[4]).reparent(wall,false)
        var n:=maxi(1,roundi(span/2.5))
        for k in n:
            var x:float=(k+.5)*span/n
            box(x,5.76,1.15,.14,2.38,.14,oak).reparent(wall,false)
            box(x,4.15,.99,.14,1.06,.17,oak).reparent(wall,false)
            (wall.get_child(-1) as Node3D).rotation.x=.57
            box(x,5.97,-.807,.15,.57,.02,dark).reparent(wall,false)
        if span<1.6:continue
        for signum in [-1,1]:
            box(span*.5,7.32,.22+signum*.68,span+.11,.15,1.84,tile).reparent(wall,false)
            (wall.get_child(-1) as Node3D).rotation.x=signum*.72

func _initialize()->void:
    run.call_deferred()

func run()->void:
    var data:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://seven.json"))
    var doc:=GLTFDocument.new()
    var state:=GLTFState.new()
    assert(doc.append_from_file(OS.get_cmdline_user_args()[0],state)==OK)
    var town:=doc.generate_scene(state)
    root.add_child(town)
    town.find_child("SM_turm-7",true,false).visible=false
    town.find_child("SM_Stadtmauer",true,false).visible=false
    center=world_point(data.center)
    root.add_child(tower)
    tower.position=center
    tower.rotation.y=-atan2(22.,-8.)
    build()
    stretch(data.near)
    stretch(data.far)
    root.add_child(load("res://day.tscn").instantiate())
    root.add_child(camera)
    root.msaa_3d=Viewport.MSAA_4X
    for shot in [["city",tower.to_global(Vector3(3.1,1.65,-5.7)),78.,5.4],
                 ["field",tower.to_global(Vector3(-7.,.1,17.)),36.,5.3],
                 ["platform",tower.to_global(Vector3(-6.,14.,-7.5)),43.,8.2],
                 ["lane9",world_point(data.views[0])+Vector3.UP*1.65,33.,6.],
                 ["lane14",world_point(data.views[1])+Vector3.UP*1.65,33.,6.]]:
        camera.position=shot[1]
        camera.fov=shot[2]
        camera.look_at(center+Vector3.UP*shot[3])
        for i in 6:await RenderingServer.frame_post_draw
        root.get_texture().get_image().save_jpg("res://"+shot[0]+".jpg",.95)
    quit()
