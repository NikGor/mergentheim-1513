extends "res://batch.gd"

func _run() -> void:
    output=OS.get_cmdline_user_args()[0]
    root.add_child(stage)
    stage.render_target_update_mode=SubViewport.UPDATE_ALWAYS
    stage.add_child(eye)
    eye.current=true
    stage.msaa_3d=Viewport.MSAA_4X
    var light:=preload("day.tscn").instantiate() as WorldEnvironment
    stage.add_child(light)
    sky=light.environment
    sky.ssr_enabled=false
    sky.sky=preload("cloudy.tres").sky
    sky.background_energy_multiplier=1.24
    sky.ambient_light_color=Color(.921,.953,1)
    sky.ambient_light_energy=.62
    sky.ssao_radius=.48
    sky.ssao_detail=.9
    sky.ssao_power=2.4
    sky.ssao_intensity=4.5
    var sun:=light.get_node("Sun") as DirectionalLight3D
    sun.light_energy=1.23
    lib.break_repeats()
    var job:Dictionary=JSON.parse_string(FileAccess.get_file_as_string("res://series.json"))
    for row in job.rows:
        var inst:=model(row)
        level(inst,0)
        if row.get("kind")=="terrain":
            for body in inst.get_children():
                if body is MeshInstance3D:preload("res://finish.gd").apply(body)
        if row.has("house_age"):lib.house_age(inst,row.house_age,1.)
    district(job.boxes)
    plots=job.plots
    var obj:Node3D=models["Oberbad"]
    for hour in ["11","18"]:
        sun.look_at(-vec(job.sun[hour]))
        for data in [["pond",2.,5.64,-4.5,43.],["bend",2.4,5.30,-3.69,52.],["close",3.41,5.32,-3.1,62.],["court",0.,5.56,-1.,59.],["end",3.,5.66,-4.1,50.],
                    ["far",.86,5.,-.5,63.],["door",6.53,1.54,.13,56.],["fire",-6.8,1.69,0.,57.],
                    ["upper",5.5,4.52,0.,43.],["side",10.7,4.88,-4.86,96.],["corner",8.2,2.52,0.,66.],
                    ["wood",-8.1,.94,.33,52.]]:
            await shot(data[0]+hour,vec(job.spots[data[0]]),obj.to_global(Vector3(data[1],data[2],data[3])),data[4],Vector2i(1900,1100))
    await inspect_models(sun)
