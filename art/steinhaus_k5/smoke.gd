extends RefCounted

## Малый дымный выход на щипце. Вызывать на установленной модели, после импорта GLB.
static func attach(model: Node3D) -> CPUParticles3D:
    var port := model.find_child("ANCHOR_smoke__hearth",true,false) as Node3D
    if not port:
        return null
    if port.has_node("HearthSmoke"):
        return port.get_node("HearthSmoke") as CPUParticles3D
    port.visible=true
    var cloud := CPUParticles3D.new()
    cloud.name="HearthSmoke"
    cloud.cast_shadow=GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    cloud.visibility_range_end=48.
    cloud.visibility_range_end_margin=4.
    cloud.amount=23
    cloud.lifetime=3.8
    cloud.preprocess=3.8
    cloud.local_coords=true
    cloud.direction=Vector3(-.2,.51,.73)
    cloud.spread=11.
    cloud.gravity=Vector3(-.091,.192,.019)
    cloud.initial_velocity_min=.28
    cloud.initial_velocity_max=.43
    cloud.scale_amount_min=.31
    cloud.scale_amount_max=.56
    var growth:=Curve.new()
    growth.max_value=3.2
    growth.add_point(Vector2(0,.35))
    growth.add_point(Vector2(1,3.2))
    cloud.scale_amount_curve=growth
    var tones:=Gradient.new()
    tones.offsets=PackedFloat32Array([0,.12,.43,1])
    tones.colors=PackedColorArray([Color(.35,.34,.31,0),Color(.31,.30,.29,.12),Color(.53,.52,.49,.068),Color(.66,.65,.63,0)])
    cloud.color_ramp=tones
    var mat:=StandardMaterial3D.new()
    mat.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA
    mat.shading_mode=BaseMaterial3D.SHADING_MODE_UNSHADED
    mat.vertex_color_use_as_albedo=true
    mat.billboard_mode=BaseMaterial3D.BILLBOARD_ENABLED
    mat.billboard_keep_scale=true
    var soft:=GradientTexture2D.new()
    soft.gradient=Gradient.new()
    soft.gradient.colors=PackedColorArray([Color.WHITE,Color(1,1,1,0)])
    soft.fill=GradientTexture2D.FILL_RADIAL
    soft.fill_from=Vector2(.5,.5)
    soft.fill_to=Vector2(.99,.5)
    mat.albedo_texture=soft
    var quad:=QuadMesh.new()
    quad.material=mat
    cloud.mesh=quad
    port.add_child(cloud)
    return cloud
