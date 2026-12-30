extends RefCounted

## Отдельные позиции, Wear и буферы теней. Габариты берутся из 437 разных участков.
static func vary(source: ArrayMesh, scale: Vector3, index: int, shadow := false) -> ArrayMesh:
    var mesh := ArrayMesh.new()
    var transform := Transform3D(Basis.from_scale(scale), Vector3.ZERO)
    for i in source.get_surface_count():
        var arrays := source.surface_get_arrays(i)
        var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
        arrays[Mesh.ARRAY_VERTEX] = transform * points
        if not shadow:
            var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
            var age := .1 + .85 * index / 437.0
            for j in colors.size():
                colors[j].a = age
            arrays[Mesh.ARRAY_COLOR] = colors
        mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
        mesh.surface_set_material(i, source.surface_get_material(i))
    if source.shadow_mesh and not shadow:
        mesh.shadow_mesh = vary(source.shadow_mesh, scale, index, true)
    return mesh


static func proportions(plot: MeshInstance3D) -> Vector3:
    var box := plot.get_aabb()
    return Vector3(box.size.z / 7.56, box.end.y / 12.49, box.size.x / 12.95)


static func levels(template: Node3D) -> Array[ArrayMesh]:
    var meshes: Array[ArrayMesh] = []
    for i in 3:
        var piece := template.get_node("SM_Probe_LOD%d" % i) as MeshInstance3D
        meshes.append(piece.mesh)
    return meshes
