extends RefCounted

## После dress. Локальные копии, без правки исходника замка и общей палитры.
const LOAM := Vector3(.86,.82,.70)

# В замковой земле треугольники развёрнуты отдельно. Одинаковая проекция
# с улицей у лавки и по ходу к мосту. За откосом остаётся исходная земля.
static func court(source: ShaderMaterial) -> ShaderMaterial:
    var code := source.shader.code
    var marker := "void fragment() {"
    assert(code.contains(marker))
    code = code.replace("vec2(UV.x, UV.y - 1.0) / period","gate_uv / period")
    code = code.replace(marker, marker + """
    vec3 gate_pos = (INV_VIEW_MATRIX * vec4(VERTEX,1.)).xyz;
    vec2 lane = gate_pos.xz - vec2(149.5,-59.);
    float bank = length(lane - vec2(9.,-13.)*clamp(dot(lane,vec2(9.,-13.))/250.,0.,1.));
    float track = 1.-smoothstep(4.,8.,bank + .46*sin(lane.x*1.6)+.28*sin(lane.y*2.7));
    vec2 gate_uv=vec2(UV.x, UV.y-1.);
    if (track>0.) {
        gate_uv = vec2(gate_pos.x,-gate_pos.z);
        vec3 east = VIEW_MATRIX[0].xyz;
        TANGENT = normalize(east-NORMAL*dot(east,NORMAL));
        BINORMAL = cross(NORMAL,TANGENT);
    }
""")
    var end := code.rfind("}")
    return variant(source, code.left(end) + """
    ALBEDO *= mix(vec3(1.),vec3(.86,.82,.70)/tint,track);
}""")

static func variant(source: ShaderMaterial, code: String) -> ShaderMaterial:
    var local := source.duplicate() as ShaderMaterial
    var shader := Shader.new()
    shader.code = code
    local.shader=shader
    for param in source.shader.get_shader_uniform_list():
        var value=source.get_shader_parameter(param.name)
        if value!=null:local.set_shader_parameter(param.name,value)
    return local

# Только на сухих обочинах мельничной улицы. Вершины задают площадь,
# мелкое зерно общего материала разбивает белёсый край.
static func flour(source: ShaderMaterial) -> ShaderMaterial:
    var code := source.shader.code
    var local := variant(source, code.left(code.rfind("}")) + """
    float dust = smoothstep(.44,.94,COLOR.a+.47*(grain.r-.5)) * (1.-wet);
    ALBEDO = mix(ALBEDO,vec3(.49,.42,.31)*(.49+.76*grain.b),.76*dust);
}""")
    local.set_shader_parameter("tint",LOAM)
    return local

# По краю Funkengasse вернуть ту же проекцию, что у SM_Boden_Stadt в fields().
static func lane_edge(source: ShaderMaterial) -> ShaderMaterial:
    var code := source.shader.code
    var local := variant(source, code.left(code.rfind("}")) + """
    vec3 plan_pos = (INV_VIEW_MATRIX * vec4(VERTEX,1.)).xyz;
    vec3 q = plan_pos * vec3(.45,-.45,.45);
    vec3 w = abs((INV_VIEW_MATRIX * vec4(NORMAL,0.)).xyz);
    w /= max(.001,dot(w,vec3(1.)));
    vec3 field_base = vec3(.3424,.3185,.2846)*(texture(pigment,q.xy).rgb*w.z +
        texture(pigment,q.xz).rgb*w.y + texture(pigment,q.zy*vec2(-1.,1.)).rgb*w.x);
    float edge = smoothstep(.33,.96,COLOR.a + (.96-COLOR.a)*.32*(grain.b-.5));
    float sod = smoothstep(.47,.95,COLOR.r+.24*(grain.r-.5));
    ALBEDO *= mix(vec3(1.),vec3(.54,.84,.42),sod);
    ALBEDO = mix(ALBEDO,field_base,edge);
    ROUGHNESS = mix(ROUGHNESS,1.,edge);
    NORMAL_MAP_DEPTH *= 1.-edge;
}""")
    local.set_shader_parameter("tint",LOAM)
    return local

static func apply(ground: MeshInstance3D) -> void:
    if ground.name in ["SM_Funkengasse_LOD0","SM_Rammelgasse_LOD0"]:
        ground.set_instance_shader_parameter("puddle",1.)
        ground.set_instance_shader_parameter("flow_speed",0.)
        for i in ground.mesh.get_surface_count():
            if ground.name=="SM_Rammelgasse_LOD0" and ground.mesh.surface_get_material(i).resource_name=="MAT_Limestone":
                var stone := ground.get_active_material(i).duplicate() as ShaderMaterial
                stone.set_shader_parameter("tint",Vector3(.58,.47,.34))
                ground.set_surface_override_material(i,stone)
            if ground.mesh.surface_get_material(i).resource_name=="MAT_Foliage":
                var leaves := ground.get_active_material(i) as ShaderMaterial
                var grass := leaves.shader.code.replace("ALBEDO = leaf.rgb;", """
    if (4.*floor(UV.y*4.)+floor(UV.x*4.) == 14.) {
        float bleach = clamp(-3.-UV2.y,0.,1.);
        leaf.rgb *= mix(vec3(.48,.91,.32),vec3(1.42,1.13,.53),bleach);
        leaf.rgb *= 1.-.71*COLOR.r;
        NORMAL = normalize(mix(NORMAL,(VIEW_MATRIX*vec4(0.,1.,0.,0.)).xyz,.64));
    } else {
        leaf.rgb *= vec3(1.47,1.28,.39);
    }
    ALBEDO = leaf.rgb;""")
                ground.set_surface_override_material(i,variant(leaves,grass))
            if ground.mesh.surface_get_material(i).resource_name=="MAT_Earth":
                ground.set_surface_override_material(i,lane_edge(ground.get_active_material(i)))
        return
    var castle := ground.name == "SM_SchlossCourt_LOD0"
    var paving := ground.name in ["SM_HafnerTor_LOD0","SM_KapuzinerTor_LOD0","SM_MuehlwehrTor_LOD0","SM_HadergasseTor_LOD0","SM_JohanniterSteg_LOD0","SM_JohanniterSteg_LOD1","SM_JohanniterSteg_LOD2"]
    if not castle and not paving and ground.name not in ["SM_Marktplatz_LOD0", "SM_MarktOst_LOD0", "SM_Burgstrasse_LOD0","SM_BurgSpuren_LOD0","SM_Ochsengasse_LOD0","SM_OchsenWest_LOD0","SM_JohanniterUfer_LOD0","SM_Hafner_LOD0","SM_HafnerStand_LOD0","SM_Kapuziner_LOD0","SM_Muehlwehr_LOD0","SM_Hadergasse_LOD0","SM_LederUfer_LOD0"]:
        return
    for i in ground.mesh.get_surface_count():
        var key := ground.mesh.surface_get_material(i).resource_name
        var mat := ground.get_active_material(i) as ShaderMaterial
        if paving and key=="MAT_Limestone":
            var worn := mat.duplicate() as ShaderMaterial
            worn.set_shader_parameter("tint",Vector3(.93,.79,.60))
            ground.set_surface_override_material(i,worn)
        elif key == "MAT_Clay" and ground.name == "SM_HafnerStand_LOD0":
            var fired := mat.duplicate() as ShaderMaterial
            fired.set_shader_parameter("tint",Vector3(1.13,.37,.17))
            ground.set_surface_override_material(i,fired)
        elif key == "MAT_Earth" and ground.name=="SM_Muehlwehr_LOD0":
            ground.set_surface_override_material(i,flour(mat))
        elif key == "MAT_Earth" and castle:
            ground.set_surface_override_material(i,court(mat))
        elif key == "MAT_Earth" or (ground.name != "SM_Ochsengasse_LOD0" and not castle and key=="MAT_Water"):
            var local := mat.duplicate() as ShaderMaterial
            local.set_shader_parameter("tint",LOAM if key=="MAT_Earth" else Vector3(.036,.030,.021))
            ground.set_surface_override_material(i,local)
