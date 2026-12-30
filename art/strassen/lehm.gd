extends RefCounted

## После dress на земле Ochsengasse. У соседних площадок остаётся общий MAT_Earth.
static func apply(ground: MeshInstance3D) -> void:
    if ground.name != "SM_Ochsengasse_LOD0":
        return
    for i in ground.mesh.get_surface_count():
        if ground.mesh.surface_get_material(i).resource_name != "MAT_Earth":
            continue
        var earth := ground.get_active_material(i) as ShaderMaterial
        assert(earth != null)
        var local := earth.duplicate() as ShaderMaterial
        local.set_shader_parameter("tint",Vector3(.86,.82,.70))
        ground.set_surface_override_material(i,local)
