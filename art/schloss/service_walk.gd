extends "res://detail.gd"

const FACADES := {1:[Vector3(204.49,0,-153.47),Vector3(247.23,0,-183.4)],
                  3:[Vector3(286.40,0,-85.10),Vector3(303.60,0,-69.40)]}

func yard(n: int, x: float, z: float, y:=0.) -> Vector3:
    var a: Vector3 = FACADES[n][0]
    var b: Vector3 = FACADES[n][1]
    var d := a.direction_to(b)
    var p := (a+b)/2 + d*x + d.cross(Vector3.UP)*z
    p.y = y
    if y==0.:
        p.y = floor_at(p)+1.65
    return p

func inspect() -> void:
    var sun := await setup_day()
    for n: int in [1,3]:
        var stem := "shed%d_"%n
        var big := n==1
        await photo(stem+"court",yard(n,-40 if big else -23,23 if big else 20),yard(n,-9 if big else -3, -3,3.4),35 if big else 39)
        await photo(stem+"face",yard(n,1 if big else -2,37 if big else 21),yard(n,0,-1,3.81),46 if big else 51)
        await photo(stem+"side",yard(n,39 if big else 19,18),yard(n,11 if big else 4,-3,3.6),39 if big else 45)
        if dest.ends_with("before"):
            continue
        var model: Node3D = world.city.roots["schloss_barn_%d"%n]
        var gate := -17.65 if big else -3.13
        var half := 26.089 if big else 11.644
        var at := Vector3(-half,6.6,-5.18 if big else -4.55)
        await photo(stem+"gate",yard(n,gate-3.1,7.3),model.to_global(Vector3(gate,2.38,0)),46)
        await photo(stem+"joint",yard(n,gate+1.32,1.97),model.to_global(Vector3(gate+2.42,1.15,0)),46)
        await photo(stem+"loft",model.to_global(at+Vector3(-6,-1.2,3.8)),model.to_global(at),47)
        await photo(stem+"entry",yard(n,-half-7.5,-1.),model.to_global(at+Vector3(0,-2.13,0)),65.)
        await photo(stem+"back",yard(n,-half*.3,-13.6),model.to_global(Vector3(-half*.3+1.6,2.52,-10)),53.)
        var day := sun.transform
        sun.look_at(-Vector3(-.946019,.246418,-.210536))
        await photo(stem+"evening",yard(n,gate-3.1,7.3),model.to_global(Vector3(gate,2.38,0)),46)
        sun.transform=day
        await drive_up(model,n)
        var levels := model.find_children("SM_*LOD*","MeshInstance3D",true,false)
        assert(levels.size()==3)
        for i in [2,1,0]:
            for part: MeshInstance3D in levels:
                part.visibility_parent=NodePath()
                part.visibility_range_begin=0
                part.visibility_range_end=0
                part.visible=str(part.name).ends_with(str(i))
            await photo(stem+"level"+str(i),yard(n,-40 if big else -23,23 if big else 20),yard(n,-9 if big else -3,-3,3.4),35 if big else 39)
        var black:=StandardMaterial3D.new()
        black.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
        black.cull_mode=BaseMaterial3D.CULL_DISABLED
        black.albedo_color=Color(.01,.01,.01)
        var nearest:=model.get_node("SM_SchlossBarn%d_LOD0"%n) as MeshInstance3D
        nearest.material_override=black
        for sign_x in [-1,1]:
            var eye := model.to_global(Vector3(sign_x*(half-5.),2.55,-4.55))
            await photo(stem+"inside"+str(sign_x),eye,model.to_global(Vector3(sign_x*half,5.1,-4.55)),108.)
        nearest.material_override=null
    quit(1 if failed else 0)

func drive_up(model: Node3D,n: int) -> void:
    var shape:=CapsuleShape3D.new()
    shape.height=1.8
    shape.radius=.34
    var q:=PhysicsShapeQueryParameters3D.new()
    q.shape=shape
    q.exclude=[world.walker.get_rid()]
    var count:=0
    var gates: Array=[-17.65,-1.32,16.4] if n==1 else [-3.13]
    var solid:=model.get_node("Solid") as StaticBody3D
    for gate: float in gates:
        for track: float in [-1.2,0.,1.2]:
            for i in 152:
                var p:=yard(n,gate+track,8.35-.05*i)-Vector3.UP*1.65
                q.transform=Transform3D(Basis(),p+Vector3.UP*.95)
                if not space.intersect_shape(q,1).is_empty():
                    failed+=1
                count+=1
                if track==0. and i%9==0:
                    cam.position=p+Vector3.UP*1.65
                    cam.look_at(model.to_global(Vector3(gate,1.94,0)))
                    await RenderingServer.frame_post_draw
            var start:=model.to_global(Vector3(gate+track,1.81,.87))
            var end:=model.to_global(Vector3(gate+track,1.81,-.32))
            var hit:=space.intersect_ray(PhysicsRayQueryParameters3D.create(start,end))
            if hit.get("collider")!=solid or absf(model.to_local(hit.position).z)>.001:
                failed+=1
        var grade:=model.to_local(yard(n,gate,.59)).y-1.65
        print("Перепад у ворот ",gate," м, грунт на оси ",grade)
    var half:=26.08 if n==1 else 11.64
    for i in 127:
        cam.position=yard(n,lerpf(-half,half,i/126.),2.4)
        cam.look_at(model.to_global(Vector3(lerpf(-half,half,i/126.)+1.,2.15,0)))
        await RenderingServer.frame_post_draw
    print("Служба ",n,", подходов по 5 см ",count,", попаданий ",gates.size()*3,", ошибок ",failed)
