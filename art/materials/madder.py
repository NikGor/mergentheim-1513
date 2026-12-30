"""Общий цвет марены на шерсти у портного и на выносном столе."""


def shade_wool(mesh):
    # Верхние две ячейки атласа Sign. Красная начинается с U=304/2048.
    uv = mesh.uv_layers[0].data
    wear = mesh.color_attributes["Wear"].data
    for face in mesh.polygons:
        if mesh.materials[face.material_index].name != "MAT_Sign":
            continue
        if uv[face.loop_start].uv.x < .13:
            continue
        shade = .64 + .19 * (1 - abs(face.normal.z))
        for loop in face.loop_indices:
            wear[loop].color[1] = shade
