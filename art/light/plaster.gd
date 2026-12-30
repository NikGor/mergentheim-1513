extends "res://facades.gd"

## Isolated Godot probe. Never save the diagnostic shader into the library.
const LIB := preload("res://materials/library.gd")
const OUTPUT := """
    if (kind == 4 && probe_layer > 0) {
        ALBEDO = probe_layer == 1 ? paint.rgb*tint : vec3(chip);
        ROUGHNESS = 1.;
        SPECULAR = 0.;
        NORMAL_MAP_DEPTH = 0.;
    }
}
"""


func run() -> void:
    var view := SubViewport.new()
    root.add_child(view)
    view.size = Vector2i(1280,720)
    view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    view.msaa_3d = Viewport.MSAA_2X
    var stage := load("res://afternoon.tscn").instantiate() as WorldEnvironment
    view.add_child(stage)
    stage.get_node("Sun").light_energy = 2.9
    RenderingServer.directional_soft_shadow_filter_set_quality(RenderingServer.SHADOW_QUALITY_SOFT_HIGH)
    var cam := Camera3D.new()
    view.add_child(cam)
    cam.fov = 52
    var shader := LIB.SURFACE
    var source := shader.code.strip_edges().trim_suffix("}")
    shader.code = source.replace("uniform int kind", "uniform int probe_layer = 0;\nuniform int kind") + OUTPUT
    var lib := LIB.new()
    var params := OS.get_cmdline_user_args()
    var tag := "layers" if params.is_empty() else params[0].validate_filename()
    var folder := ProjectSettings.globalize_path("res://../"+tag)
    DirAccess.make_dir_recursive_absolute(folder)
    for id in ["rush","altes-rathaus","o13_detail","wall8","wide8"]:
        var trial: bool = id in ["wall8","wide8"]
        var house: Node3D = wall(id=="wide8") if trial else load("res://"+id+".glb").instantiate()
        view.add_child(house)
        var panels := []
        var parts := house.find_children("*","MeshInstance3D",true,false)
        for obj: MeshInstance3D in parts:
            if not obj.name.contains("LOD"):
                obj.hide()
                continue
            if lib.dress(obj,0,0) <= 0:
                push_error("Material replacement failed: "+obj.name)
                quit(1)
                return
            for i in obj.mesh.get_surface_count():
                var mat := obj.get_active_material(i) as ShaderMaterial
                if mat.resource_name in ["MAT_Lime","MAT_Clay"]:
                    panels.append(mat)
        print(id," panels ",panels.size())
        var width: float = {"rush":3.405,"o13_detail":3.82,"altes-rathaus":7.5}.get(id,4.)
        var length_m: float = {"rush":11.2,"o13_detail":13.37,"altes-rathaus":18.48}.get(id,0.)
        var height: float = {"rush":3.2,"o13_detail":5.6,"altes-rathaus":7.5}.get(id,2.7)
        for side in (["front"] if trial else ["front","side","along"]):
            var normal := Vector3.BACK if side=="front" else Vector3.LEFT
            var point := Vector3.ZERO if side=="front" else Vector3(-width,0,-length_m*.5)
            if side=="along": point.z = -.8
            for dist in ([2,8,25] if trial else [2,8,25,46,145]):
                var aim := point + Vector3.UP*height
                if side=="along": aim.z = -length_m*.57
                if dist==2:
                    aim.y = 5. if id=="altes-rathaus" else 1.45
                    if side=="front": aim.x = -.52*width
                cam.position = point + normal*dist + Vector3.UP*1.65
                if dist==2 and side=="front": cam.position.x = aim.x
                if dist==2 and id=="altes-rathaus": cam.position.y = 4.65
                cam.look_at(aim)
                for lod in ([0,1] if dist==46 else ([1,2] if dist==145 else [0])):
                    for obj: MeshInstance3D in parts:
                        obj.visible = obj.name.ends_with("LOD%d"%lod)
                    for layer in [1,2,0]:
                        for panel: ShaderMaterial in panels:
                            panel.set_shader_parameter("probe_layer",layer)
                        for frame in 3:
                            await RenderingServer.frame_post_draw
                        var file := "%s-%s-%d-%d-%d.jpg"%[id,side,dist,lod,layer]
                        var im := view.get_texture().get_image()
                        if im.save_jpg(folder.path_join(file),.92)!=OK:
                            quit(1)
                            return
        house.free()
    quit()
