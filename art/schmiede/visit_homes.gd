extends "res://visit_shop.gd"

# Оси камеры от середины фасада. Положительное Z смотрит на улицу.
func inspect(studio,job:Dictionary,sun:DirectionalLight3D) -> void:
    show=studio
    for key in show.plots:
        show.models[show.plots[key].previous].hide()
    add_body(show.models["Boden_Stadt"],true)
    for k:String in show.models:
        if show.plots.has(k) or k.begins_with("Gear_") or k.begins_with("Film"):
            for part in show.models[k].get_children():
                if part.name.begins_with("COL_"):
                    add_body(part,k.begins_with("Film"))
    await show.physics_frame
    if not drive("Carpenter",false):
        show.quit(1)
        return
    for body in colliders:body.queue_free()
    for hour in ["11","18"]:
        sun.look_at(-show.vec(job.sun[hour]))
        for key in show.plots:
            var eye:Vector3={
                "Carpenter":Vector3(-1.83,1.65,9.13),"Midwife":Vector3(.34,1.65,6.49),
                "Greta":Vector3(-3.65,1.65,8.36),"Kin":Vector3(-.16,1.65,5.981)
            }[key]
            var gable:bool=key in ["Greta","Carpenter"]
            await shot(key,hour,eye,Vector3(0,4.51 if gable else 3.94,-.81),66 if gable else 78,Vector2i(1496,1224) if gable else Vector2i(1696,1080))
        for key in ["Midwife","Kin"]:
            await shot(key,"Side"+hour,Vector3(4.39,1.65,4.811),Vector3(-1.57,3.8,-1.03),83,Vector2i(1536,1120))
        await shot("Carpenter","Work"+hour,Vector3(1.05,1.65,3.54),Vector3(2.48,1.09,.49),43)
        await shot("Midwife","Work"+hour,Vector3(.32,1.65,3.14),Vector3(1.89,1.65,.18),43)
        await shot("Greta","Work"+hour,Vector3(-.25,1.65,3.43),Vector3(-1.69,1.08,.12),43)
        await shot("Kin","Work"+hour,Vector3(-.67,1.65,3.89),Vector3(-1.81,1.08,.14),40)
        await shot("Carpenter","Yard"+hour,Vector3(2.023,2.214,-13.737),Vector3(3.643,.37,-10.84),51)
        await shot("Carpenter","Laid"+hour,Vector3(3.421,4.27,-12.31),Vector3(3.643,.37,-10.84),43)
        await shot("Kin","Sack"+hour,Vector3(-.72,1.34,.874),Vector3(-1.37,.211,.416),38)
        await shot("Midwife","Dry"+hour,Vector3(2.338,1.65,1.56),Vector3(2.472,1.871,.295),41)
        await shot("Carpenter","Gate"+hour,Vector3(-1.021,1.65,3.62),Vector3(-.736,1.28,-8.054),56)
    await show.inspect_models(sun)
