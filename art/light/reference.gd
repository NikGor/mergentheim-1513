extends SceneTree

## Street and Step have positive vertical shift. Render the overscan
## below the frame, then crop the top rectangle without changing perspective.
const VIEWS := {
    "street": [Vector3(2.16,1.65,12.92), Vector3(0,3.13,0), 32., 1440,1900,.207],
    "step": [Vector3(3.21,1.65,5.36), Vector3(.3,1.626,.08), 26., 1920,1280,.04],
    "joint": [Vector3(-.34,3.371,2.985),Vector3(.055,4.085,0),45.,1540,1820,0.]
}
var lib := preload("library.gd").new()
var eye := Camera3D.new()
var stage := SubViewport.new()
var dest: String


func _initialize() -> void:
    call_deferred("_run")


func photo(name_: String, shot: Array) -> void:
    var rect := Rect2i(0,0,shot[3],shot[4])
    var sensor := maxi(rect.size.x,rect.size.y)
    stage.size = rect.size + Vector2i(0, 2*roundi(shot[5]*sensor))
    eye.position = shot[0]
    eye.look_at(shot[1])
    eye.fov = rad_to_deg(2*atan(18.0*stage.size.y/(sensor*shot[2])))
    for i in 12:
        await RenderingServer.frame_post_draw
    var im := stage.get_texture().get_image().get_region(rect)
    if im.save_jpg(dest.path_join(name_+".jpg"),.95) != OK:
        push_error(name_)


## Follow the approach at the same eye height. Only use this in the test set.
func approach() -> void:
    stage.size = Vector2i(1280,720)
    eye.fov = 58.
    for i in 97:
        var t := float(i)/96.
        eye.position = Vector3(2.16,1.65,12.92).lerp(Vector3(3.21,1.65,5.36),t)
        eye.look_at(Vector3(0,2.4,0).lerp(Vector3(.3,1.24,.08),t))
        await RenderingServer.frame_post_draw
        if i%8 == 0:
            var im := stage.get_texture().get_image()
            if im.save_jpg(dest.path_join("approach_%03d.jpg"%i),.90) != OK:
                push_error("Could not save approach")


func dress(node: Node) -> void:
    if node is Node3D and (node.name.ends_with("_LOD1") or node.name.ends_with("_LOD2") or
            node.name.begins_with("COL_") or node.name.begins_with("UCX_")):
        node.hide()
        return
    if node is MeshInstance3D:
        if lib.dress(node,0.,0.) <= 0:
            push_error("Material slots: "+node.name)
        return
    for child in node.get_children():
        dress(child)


func ground() -> MeshInstance3D:
    var terrain := MeshInstance3D.new()
    var plane := PlaneMesh.new()
    plane.size = Vector2(70,70)
    var a := plane.get_mesh_arrays()
    var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
    for j in uv.size():
        uv[j] *= 70.
    a[Mesh.ARRAY_TEX_UV] = uv
    var wear := PackedColorArray()
    wear.resize(uv.size())
    wear.fill(Color(0,0,0,0))
    a[Mesh.ARRAY_COLOR] = wear
    terrain.mesh = ArrayMesh.new()
    terrain.mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a)
    terrain.material_override = lib.materials["MAT_Earth"]
    terrain.position.y = -.018
    stage.add_child(terrain)
    return terrain


## Same two interior bounce approximations as the game-house comparison set.
## These live on the set, not in the daylight resource used for the town.
func bounce(pos: Vector3, dir: Vector3, energy: float, reach: float) -> void:
    var fill := SpotLight3D.new()
    stage.add_child(fill)
    fill.position = pos
    fill.look_at(pos+dir)
    fill.light_color = Color(1,.87,.72)
    fill.light_energy = energy
    fill.light_specular = .07
    fill.spot_range = reach
    fill.spot_angle = 72
    fill.spot_attenuation = .39
    fill.spot_angle_attenuation = .51


func _run() -> void:
    dest = OS.get_cmdline_user_args()[1]
    root.add_child(stage)
    stage.msaa_3d = Viewport.MSAA_2X
    stage.render_target_update_mode = SubViewport.UPDATE_ALWAYS
    stage.add_child(eye)
    eye.current = true
    lib.break_repeats()
    var floor_mesh := ground()
    for model: String in ["wall","ox","house"]:
        var path := "res://"+model+".glb"
        if not ResourceLoader.exists(path):
            continue
        var house := (load(path) as PackedScene).instantiate() as Node3D
        floor_mesh.visible = model != "wall"
        if model == "house" and ResourceLoader.exists("res://Context.glb"):
            var setting := (load("res://Context.glb") as PackedScene).instantiate() as Node3D
            stage.add_child(setting)
            bounce(Vector3(-1.89,1.811,-.16),Vector3(.22,-.43,-1),.72,2.95)
            bounce(Vector3(-1.651,4.995,-.215),Vector3(.15,-.737,-1),1.25,1.47)
            stage.msaa_3d = Viewport.MSAA_4X
            if lib.dress(setting,.48,0.,0.) <= 0:
                push_error("No context materials")
            if setting.has_node("Water"):
                setting.get_node("Water").set_instance_shader_parameter("puddle",1.)
                setting.get_node("Water").cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            floor_mesh.hide()
        stage.add_child(house)
        dress(house)
        var lights := ["day","afternoon"]
        if model == "house":
            # Lock one exposure on the walk and all three cameras, including the
            # enclosed upper storey. The town route uses its own fixed exposure.
            var camera := CameraAttributesPractical.new()
            camera.exposure_multiplier = 1.28
            eye.attributes = camera
            lights.append("studio")
        for day: String in lights:
            var resource := "afternoon" if day == "studio" else day
            var light := (load("res://"+resource+".tscn") as PackedScene).instantiate() as WorldEnvironment
            light.environment = light.environment.duplicate()
            stage.add_child(light)
            if day == "afternoon" and light.environment.tonemap_mode != Environment.TONE_MAPPER_AGX:
                push_error("AgX required")
            if day == "studio":
                preload("late.gd").apply(light.get_node("Sun"),light.environment,true)
            for key: String in VIEWS:
                if key == "joint" and model != "house":
                    continue
                await photo(model+"_"+day+"_"+key, VIEWS[key])
            if day == "studio":
                await approach()
            light.free()
        house.free()
    print("PASS light ", root.size)
    quit()
