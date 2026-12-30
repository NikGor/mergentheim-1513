extends RefCounted

## Уникальный рисунок ратуши. Вызывать на экземпляре после library.dress().
## Остальные ячейки атласа, параметры общего материала и другие дома не меняются.
static func apply(building: Node3D, paper: Texture2D) -> int:
    var count := 0
    for part in building.get_children():
        if not (part is MeshInstance3D and part.name.ends_with("_LOD0")):
            continue
        for i in part.mesh.get_surface_count():
            var slot: Material = part.mesh.surface_get_material(i)
            if slot.resource_name!="MAT_Sign":
                continue
            var shared: ShaderMaterial = part.get_surface_override_material(i)
            var painted := shared.duplicate() as ShaderMaterial
            var image := Shader.new()
            var code := shared.shader.code
            code=code.replace("void fragment() {","""uniform sampler2D bread : source_color, filter_linear_mipmap, repeat_disable;
            void fragment() {""")
            # В общем атласе 10 — светлая заплата. Для этого экземпляра на ней лежит лист.
            code=code.replace("ALBEDO = paint.rgb","""vec2 paper_uv=(UV-vec2(.5078125))/.234375;
            vec4 sheet=texture(bread,paper_uv);
            if(all(greaterThanEqual(paper_uv,vec2(-.01))) && all(lessThanEqual(paper_uv,vec2(1.01)))) {
                paint=sheet;
                texel=paper_uv*vec2(textureSize(bread,0));
            }
            ALBEDO = paint.rgb""")
            assert(code.contains("paint=sheet"))
            image.code=code
            painted.shader=image
            painted.set_shader_parameter("motif",shared.get_shader_parameter("motif"))
            painted.set_shader_parameter("bread",paper)
            part.set_surface_override_material(i,painted)
            count+=1
    return count
