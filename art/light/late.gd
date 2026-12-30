extends RefCounted

## Optional override for afternoon.tscn. The town uses geographic north.
## Only the isolated house comparison uses the local axes of the Cycles set.
static func apply(sun: DirectionalLight3D, sky: Environment, closeup := false) -> void:
    sun.rotation_degrees = Vector3(-27.988738,-86.755448,0.)
    sun.light_energy = 2.34
    sky.adjustment_contrast = 1.062
    sky.adjustment_saturation = .97
    sky.ssao_radius = .92
    sky.ssao_light_affect = .47
    sky.ssao_power = 1.86
    if closeup:
        sun.look_at(Vector3(.779,-.571,-.740))
        sun.shadow_bias = .028
        sun.shadow_normal_bias = .64
        sun.directional_shadow_max_distance = 56
