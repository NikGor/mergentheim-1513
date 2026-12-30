extends SceneTree

var scene
var eye: Camera3D
var chapel: Node3D
var steg: Node3D
var folder := OS.get_cmdline_user_args()[0] + "/"

func _initialize():
    scene=load("res://world/market_lane.tscn").instantiate()
    root.add_child(scene)
    current_scene=scene
    call_deferred("run")

func at(u: float, v: float, h: float) -> Vector3:
    return chapel.to_global(Vector3(-v,h,-u))

func snap(tag: String, p: Vector3, target: Vector3, fov: float):
    eye.global_position=p
    eye.look_at(target)
    eye.fov=fov
    for i in 12:
        await process_frame
    await RenderingServer.frame_post_draw
    root.get_texture().get_image().save_jpg(folder+tag+".jpg",.96)
    print(tag," ",p," -> ",target)

func compare(trial: bool):
    for id in ["st-wolfgang","herrensteg"]:
        scene.city.roots[id].visible=trial
    for id in ["SM_st-wolfgang","SM_Steg_05","SM_Rampe_Steg_05_A","SM_Rampe_Steg_05_B"]:
        scene.town.get_node(id).visible=not trial

func run():
    scene.walker.automated=true
    for i in 22:await process_frame
    scene.get_node("UI").hide()
    scene.get_node("Guide").hide()
    eye=scene.walker.eyes
    eye.set_as_top_level(true)
    eye.physics_interpolation_mode=Node.PHYSICS_INTERPOLATION_MODE_OFF
    chapel=scene.city.roots["st-wolfgang"]
    steg=scene.city.roots["herrensteg"]
    print("SIZE ",root.size," WORLD ",chapel.global_transform," ",steg.global_transform)
    var bridge:=Vector3(166.85,.126,-647.16)
    var target:=at(3,0,5.75)
    if "bench" in OS.get_cmdline_user_args():
        await bench(bridge,target)
        quit()
        return
    # Проход камеры глаз от южного съезда и через смену уровней у Таубера.
    for leg in 2:
        for j in 121:
            var t := j/120.
            if leg==0:
                eye.global_position=steg.to_global(Vector3(.5*sin(t*PI),1.53+.11*sin(t*PI),4.-26.*t))
                eye.look_at(steg.to_global(Vector3(0,.34,-3.-26.*t)))
            else:
                eye.global_position=Vector3(152.2,.15,-610.).lerp(Vector3(174.2,.15,-665.7),t)
                eye.look_at(target)
            eye.fov=65.
            await process_frame
            if j in [5,36,65,87,117]:
                await RenderingServer.frame_post_draw
                root.get_texture().get_image().save_jpg(folder+"motion%d-%03d.jpg"%[leg,j],.87)
    await snap("west",at(-18.527,-22.225,1.65),at(3.56,-1.92,8.729),40.28)
    scene.city.roots["thorhaeuslein"].hide()
    # Для сверки с современным фото снимаем только преграды перед фасадом.
    scene.city.roots["tauberbruecke"].hide()
    await snap("westphoto",at(-18.527,-22.225,1.65),at(3.56,-1.92,8.729),40.28)
    scene.city.roots["tauberbruecke"].show()
    await snap("survey",at(-18.527,-22.225,1.65),at(3.56,-1.92,8.729),40.28)
    await snap("entry",at(-4.36,-1.47,1.64),at(0,0,2.13),58.)
    scene.city.roots["thorhaeuslein"].show()
    await snap("door",at(-2.39,-3.69,1.64),at(0,0,2.13),58.)
    await snap("portal",at(-.829,-.31,1.64),at(0,-1.12,2.03),41.)
    await snap("east",at(23,9.3,1.55),at(9.6,0,5.84),50.)
    await snap("south",at(5.36,-29,6.45),at(6.39,0,6.97),34.)
    await snap("canal",steg.to_global(Vector3(-1.01,1.52,4.2)),steg.to_global(Vector3(0,.27,-5.7)),56.)
    await snap("water",steg.to_global(Vector3(9.45,1.64,1.09)),steg.to_global(Vector3(0,-.344,-8.32)),57.)
    var other:Node3D=scene.city.roots["o13_detail"]
    await snap("cooper",other.to_global(Vector3(1.47,1.64,4.36)),other.to_global(Vector3(0,2.13,0)),58.)
    await snap("sill",at(-1.9,-2.51,1.65),at(-.59,0,.51),67.)
    await snap("glass",at(6.5,-8.92,1.5),at(7.5,-3.75,3.09),58.)
    await snap("side",steg.to_global(Vector3(-5.4,1.53,4.7)),steg.to_global(Vector3(0,-.8,-8.2)),55.)
    await snap("after",bridge,target,39.)
    compare(false)
    await snap("before",bridge,target,39.)
    quit()

func bench(p:Vector3,target:Vector3):
    var zoom := "zoom" in OS.get_cmdline_user_args()
    eye.fov=52 if zoom else 70
    for i in 8:
        compare(i%4==1 or i%4==2)
        var times:Array[float]=[]
        var then=Time.get_ticks_usec()
        for j in 470:
            var delta:=Vector3(3.9,0,-9.8)*sin(float(j)/135.)
            if zoom:
                eye.global_position=p+delta
            else:
                var t:=clampf((j-110)/359.,0.,1.)
                eye.global_position=Vector3(151.615,.125,-608.866).lerp(Vector3(174.235,.125,-665.717),t)
                eye.global_position.y+=.734*minf(t,1.-t)
            eye.look_at(target)
            await process_frame
            var now=Time.get_ticks_usec()
            if j>=110: times.append((now-then)*.001)
            then=now
        times.sort()
        print("RUN ",i," ",chapel.visible," mid ",times[180]," p95 ",times[341]," max ",times[-1])
