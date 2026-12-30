extends "res://visit_shop.gd"

# Оси камеры от середины фасада, +Z на улицу.
func inspect(studio,job:Dictionary,sun:DirectionalLight3D) -> void:
    show=studio
    for key in show.plots:
        show.models[show.plots[key].previous].hide()
    if show.plots.has("Steam"):
        preload("res://smoke.gd").attach(show.models["Steam"])
    for hour in ["11","18"]:
        sun.look_at(-show.vec(job.sun[hour]))
        if show.plots.has("Escort"):
            await shot("Escort",hour,Vector3(1.51,1.65,5.24),Vector3(-.2,3.694,-1.03),78,Vector2i(1540,1136))
            await shot("Escort","Side"+hour,Vector3(5.41,1.65,4.72),Vector3(-.2,3.407,-1.53),76)
            await shot("Escort","Work"+hour,Vector3(-2.81,1.65,3.54),Vector3(-1.83,1.36,-.23),52)
        if show.plots.has("Steam"):
            await shot("Steam","Portal"+hour,Vector3(-1.41,1.65,2.52),Vector3(-1.95,1.13,0),52,Vector2i(1050,1110))
            await shot("Steam",hour,Vector3(1.63,1.65,9.12),Vector3(.1,4.01,-.65),62,Vector2i(1540,1120))
            await shot("Steam","Work"+hour,Vector3(-3.8,1.65,4.6),Vector3(-.53,1.54,-.22),41)
            await shot("Steam","Drain"+hour,Vector3(6.6,1.01,-6.27),Vector3(4.98,.2,-7.15),41)
            await shot("Steam","Well"+hour,Vector3(-.15,2.77,-4.65),Vector3(-2.37,1.14,-6.37),54)
        elif show.plots.has("Receiver"):
            await shot("Receiver",hour,Vector3(-1.74,1.65,7.12),Vector3(0,4.162,-.65),74,Vector2i(1440,1350))
            await shot("Receiver","Work"+hour,Vector3(-1.53,1.65,1.624),Vector3(-.74,1.37,0),49)
            await shot("Receiver","Rear"+hour,Vector3(-2.721,1.65,-13.7),Vector3(-.1,1.43,-8.84),45)
            await shot("Receiver","Gate"+hour,Vector3(3.43,1.65,-12.411),Vector3(1.19,.984,-14.023),49)
            await shot("Factor",hour,Vector3(2.33,1.65,8.61),Vector3(0,4.7,-.81),69,Vector2i(1440,1408))
            await shot("Factor","Work"+hour,Vector3(3.05,1.65,3.821),Vector3(.477,1.174,-.04),48)
        if show.plots.has("Suetzel"):
            await shot("Suetzel","Portal"+hour,Vector3(1.38,1.65,3.54),Vector3(-.25,1.42,0),47,Vector2i(1350,1380))
            await shot("Suetzel","Window"+hour,Vector3(2.12,1.65,2.52),Vector3(3.35,1.52,0),43,Vector2i(1550,1060))
            await shot("Suetzel","Step"+hour,Vector3(-.47,.51,1.53),Vector3(.23,.18,0),34,Vector2i(1210,842))
            await shot("Suetzel",hour,Vector3(-4.27,1.65,15.52),Vector3(0,6.11,-.155),55,Vector2i(1540,1480))
            await shot("Suetzel","Square"+hour,Vector3(-9.32,1.65,14.73),Vector3(2.42,5.195,-1.61),61,Vector2i(1900,1140))
            await shot("Suetzel","Bridge"+hour,Vector3(16.24,2.1,10.36),Vector3(-1.3,4.23,7.27),60,Vector2i(1900,1130))
            await shot("Suetzel","Court"+hour,Vector3(-12.28,1.65,7.68),Vector3(1.47,4.32,1.98),69,Vector2i(1900,1130))
            await shot("Suetzel","Front"+hour,Vector3(0,1.65,16.9),Vector3(0,6.834,0),51,Vector2i(1416,1584))
            await shot("Suetzel","Work"+hour,Vector3(2.71,1.65,3.1),Vector3(.27,1.602,-.04),49)
    await show.inspect_models(sun)
