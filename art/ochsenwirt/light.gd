extends SceneTree

# Внутри дома. В кадре только проверяемый стык и белое небо.
const VIEWS := {
    "west": [Vector3(0,2.9,-6),Vector3(-3.62,2.9,-6),72],
    "east": [Vector3(0,2.9,-6),Vector3(3.62,2.9,-6),72],
    "under": [Vector3(0,1.3,-1.65),Vector3(0,2.8,.12),54],
    "ridge": [Vector3(.1,6,-6),Vector3(0,10.4,-5.7),54],
    "eaves": [Vector3(0,4,-6),Vector3(-3.6,5.78,-6),51],
    "yard": [Vector3(0,3,-7.95),Vector3(0,3,-11.86),69],
    "street": [Vector3(0,3,-3.9),Vector3(0,3,0),69],
    "gable": [Vector3(0,7,-4),Vector3(0,7,0),48],
}


# Скользящие лучи третьей приёмки. Общий вид фасада эти щели не разрешает.
const JOINTS := {
    "front_hatch": [Vector3(-.2,.68,-1.59),Vector3(-.2,7.54088,.24),2],
    "rear_hatch": [Vector3(-.2,.68,-10.16),Vector3(-.2,7.541,-11.86),2],
    "left_bar": [Vector3(-.2,.68,-1.59),Vector3(-1.65,5.0102,.24),2],
    "right_bar": [Vector3(-.2,.68,-1.59),Vector3(-.26,5.0102,.24),2],
}


func _initialize() -> void:
    call_deferred("_run")


func _run() -> void:
    var args := OS.get_cmdline_user_args()
    var stage := SubViewport.new()
    root.add_child(stage)
    stage.size = Vector2i(1640,1024)
    stage.msaa_3d = Viewport.MSAA_4X
    stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    var eye := Camera3D.new()
    stage.add_child(eye)
    eye.environment = Environment.new()
    eye.environment.background_mode = Environment.BG_COLOR
    eye.environment.background_color = Color.WHITE
    var black := StandardMaterial3D.new()
    black.cull_mode = BaseMaterial3D.CULL_DISABLED
    black.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    black.albedo_color = Color.BLACK
    var house := (load("res://Ochsenwirt.glb") as PackedScene).instantiate()
    stage.add_child(house)
    var failed := false
    for lod in 3:
        for part in house.get_children():
            if part is MeshInstance3D:
                part.visible = part.name.ends_with("_LOD%d" % lod)
                part.material_override = black
        var views := VIEWS.duplicate()
        if lod == 2:
            views.merge(JOINTS)
        for key in views:
            var view: Array = views[key]
            eye.position = view[0]
            eye.look_at(view[1])
            eye.fov = view[2]
            for i in 3:
                await RenderingServer.frame_post_draw
            var im := stage.get_texture().get_image()
            im.convert(Image.FORMAT_RGB8)
            var maximum := 0
            for value in im.get_data():
                if value > maximum:
                    maximum = value
            var label := "%s%d" % [key,lod]
            print(label," max ",maximum)
            failed = failed or maximum > 0
            if im.save_png(args[0].path_join(label+".png")) != OK:
                quit(2)
                return
    print("FAIL masks" if failed else "PASS masks")
    quit(1 if failed else 0)
