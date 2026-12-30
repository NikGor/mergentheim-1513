extends RefCounted

## Опыт для Forward+ с одним летним солнцем. Только примыкание улицы.
## Солнце затеняют модели и дома в обычном проходе. Отключается удалением PavementGI, UV2 не занят.
static func bake(hall: Node3D, approaches: Array[MeshInstance3D]) -> VoxelGI:
    var bounce := VoxelGI.new()
    bounce.name = "PavementGI"
    bounce.size = Vector3(24., 4.65, 28.)
    bounce.position = Vector3(0., 1.71, -8.8)
    bounce.subdiv = VoxelGI.SUBDIV_128
    hall.add_child(bounce)
    # Запекающий проход читает альбедо стандартного материала. Временные
    # экземпляры используют то же мощение и ту же геометрию, без излучения.
    var basis := Node3D.new()
    hall.add_child(basis)
    for part in approaches:
        var patch := MeshInstance3D.new()
        patch.mesh = part.mesh
        basis.add_child(patch)
        patch.global_transform = part.global_transform
        patch.gi_mode = GeometryInstance3D.GI_MODE_STATIC
        var ground := StandardMaterial3D.new()
        ground.albedo_color = Color(.56,.51,.45)
        patch.material_override = ground
    bounce.bake(basis)
    basis.free()
    assert(bounce.data != null)
    bounce.data.use_two_bounces = true
    bounce.data.energy = 2.1
    return bounce
