extends SceneTree
## Герой, свет, видимость и материалы из копии городской прогулки.
const Market = preload("res://world/market_lane.gd")
const VIEWS = {
    "arch":[Vector3(29.018,1.962,44.271),Vector3(35.7,2.486,33.46),63.],
    "court":[Vector3(41.02,1.999,41.37),Vector3(29.42,5.65,45.68),65.],
    "stable":[Vector3(38.33,2.025,45.22),Vector3(37.87,2.31,32.86),52.],
    "stair":[Vector3(36.62,1.97,47.73),Vector3(32.25,2.325,47.814),59.],
    "high":[Vector3(29.43,5.54,48.617),Vector3(37.88,1.38,41.873),67.],
    "manger":[Vector3(33.205,1.98,34.755),Vector3(30.42,1.36,33.234),60.],
    "water":[Vector3(37.163,1.98,44.437),Vector3(39.08,.67,47.016),56.],
    "rein":[Vector3(29.001,5.116,50.43),Vector3(20.14,4.918,48.89),68.],
    "skillet":[Vector3(31.31,5.19,40.392),Vector3(22.7,4.2,36.3),68.],
    "store":[Vector3(32.672,1.938,41.098),Vector3(37.002,2.4,32.043),55.],
    "fruit":[Vector3(28.917,1.951,38.988),Vector3(22.7,1.68,37.79),69.],
    "wide":[Vector3(28.115,1.959,43.665),Vector3(35.74,2.411,40.31),76.],
    "track":[Vector3(28.594,1.958,43.968),Vector3(36.63,2.618,36.59),74.],
    "pitch":[Vector3(43.561,2.14,40.68),Vector3(37.303,2.193,32.346),59.],
    "tread":[Vector3(36.049,1.956,48.33),Vector3(33.371,1.58,48.265),68.],
    "porch":[Vector3(28.246,1.947,43.897),Vector3(33.81,1.772,33.639),67.],
    "turn":[Vector3(28.78,1.96,43.677),Vector3(35.24,2.61,34.422),59.],
    "rise":[Vector3(36.8,1.937,49.667),Vector3(31.731,2.804,48.227),62.],
    "shed":[Vector3(44.69,2.043,42.307),Vector3(38.85,2.39,32.261),55.],
    "north":[Vector3(26.19,1.894,49.738),Vector3(17.458,2.51,48.946),61.],
    "rail":[Vector3(29.501,5.512,48.242),Vector3(29.973,5.11,42.743),76.],
    "rack":[Vector3(30.953,1.966,43.72),Vector3(37.925,2.189,32.273),68.],
    "entry":[Vector3(32.53,1.986,43.25),Vector3(29.05,2.267,43.583),71.]
}
var scene: Market
var work:String
func _initialize()->void:
    run.call_deferred()

func run()->void:
    var args:=OS.get_cmdline_user_args()
    work=args[0]
    scene=(load("res://world/market_lane.tscn") as PackedScene).instantiate() as Market
    scene.get_node("Walker").automated=true
    root.add_child(scene)
    current_scene=scene
    scene.get_node("Guide").hide()
    scene.get_node("UI").hide()
    await process_frame
    await process_frame
    if not scene.city.errors.is_empty():
        quit(2)
        return
    if args.has("test"):
        await travel()
        return
    root.size=Vector2i(1920,1080)
    var cam:=Camera3D.new()
    scene.add_child(cam)
    cam.make_current()
    cam.far=400.
    var light:=scene.sun
    var full:=light.transform
    var color:=light.light_color
    var power:=light.light_energy
    for key in VIEWS:
        if not (args.has(key) or args.has("all")):continue
        light.transform=full
        light.light_color=color
        light.light_energy=power
        if key=="court":
            light.look_at(-Vector3(-.946019425,.246418385,-.210535575))
            light.light_color=Color(1.,.809,.61)
            light.light_energy=.94
        var v:Array=VIEWS[key]
        cam.position=v[0]
        cam.look_at(v[1])
        cam.fov=v[2]
        cam.reset_physics_interpolation()
        for j in 18:await RenderingServer.frame_post_draw
        var frame:=root.get_texture().get_image()
        print(key," ",frame.get_size()," sun ",light.global_transform.basis.z)
        assert(frame.save_jpg(work+"/"+key+".jpg",.95)==OK)
        if key in ["court","arch"] and args.has("bench"):
            var times:Array[float]=[]
            for trial in 3:
                for j in 90:await RenderingServer.frame_post_draw
                var stamp:=Time.get_ticks_usec()
                var sample:Array[float]=[]
                for j in 360:
                    await RenderingServer.frame_post_draw
                    var now:=Time.get_ticks_usec()
                    sample.append((now-stamp)*.001)
                    stamp=now
                sample.sort()
                print(key," run ",trial+1," p95 ",sample[341])
                times.append_array(sample)
            times.sort()
            print(key," mean / p95 / max ", times.reduce(func(a,b):return a+b)/times.size()," ",times[1025]," ",times[-1])
    if args.has("motion"):
        for j in 147:
            var at:=j/146.
            cam.position=Vector3(23.805,1.934,42.285).lerp(Vector3(38.473,2.002,44.817),at)
            cam.look_at(cam.position+Vector3(4.,.35,lerpf(.584,-7.,smoothstep(.26,.65,at))))
            cam.fov=65.
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if j%18==0:root.get_texture().get_image().save_jpg(work+"/move%03d.jpg"%j,.77)
        # Дальние уровни проверяем по тем же правилам видимости с подъёма над крышами.
        for j in 121:
            var at:=j/120.
            cam.position=Vector3(36.,10.,46.)+Vector3(18.,184.,61.)*at
            cam.look_at(Vector3(36.,1.61,39.))
            cam.fov=39.
            cam.reset_physics_interpolation()
            await RenderingServer.frame_post_draw
            if j in [0,5,10,16,23,37,58,77,91,120]:
                root.get_texture().get_image().save_jpg(work+"/far%03d.jpg"%j,.82)
    quit()

func travel()->void:
    var walker=scene.walker
    var path: Array[Vector3]=[]
    for v in JSON.parse_string(FileAccess.get_file_as_string(work+"/walk.json")):
        path.append(Vector3(v[0],v[2]+.2113,v[1]))
    var fail:=0
    var dt:=1./Engine.physics_ticks_per_second
    for fast in [false,true]:
        for route in [[5,6],[6,5],[0,2,3,4],[3,2,0]]:
            walker.place(path[route[0]]+Vector3.UP*.052,0)
            for k in 12:
                await physics_frame
                walker.step(Vector3.ZERO,false,dt)
            for target in route.slice(1):
                var before:Vector3=walker.position
                var air:=0
                for j in 560:
                    var aim:Vector3=path[target]-walker.position
                    aim.y=0
                    if aim.length()<.084:break
                    var old:Vector3=walker.position
                    await physics_frame
                    walker.step(aim.normalized(),fast,dt)
                    if not walker.is_on_floor():air+=1
                    if old.distance_to(walker.position)<.00001:break
                var ok:bool=walker.position.distance_to(path[target])<.135 and air==0
                if target==4:ok=walker.position.y>3.85 and walker.position.distance_to(before)<.62 and air==0
                if not ok:fail+=1
                print("route ",route," target ",target," run ",fast," air ",air," ",walker.position," ",ok)
    quit(fail)
