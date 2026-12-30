extends RefCounted
## Отдельная проба для автора палитры. Только run.sh sky, без записи в материалы.
## Пропуск короткого луча заменяется цветом ProceduralSkyMaterial сцены.
func install(road: MeshInstance3D, sky: ProceduralSkyMaterial) -> void:
    for i in road.mesh.get_surface_count():
        if road.mesh.surface_get_material(i).resource_name != "MAT_Water":
            continue
        var mat := road.get_active_material(i).duplicate() as ShaderMaterial
        var code := mat.shader.code
        assert(code.contains("return vec3(.017,.011,.006);"))
        code = code.replace("uniform vec3 tint;", """uniform vec3 tint;
uniform vec3 zenith;
uniform vec3 horizon;
uniform float curve;
uniform float energy;""")
        code = code.replace("vec3 p, vec3 ray, mat4 proj", "vec3 p, vec3 ray, mat4 inv_view, mat4 proj")
        code = code.replace("reflect(-VIEW,n),PROJECTION_MATRIX","reflect(-VIEW,n),INV_VIEW_MATRIX,PROJECTION_MATRIX")
        code = code.replace("return vec3(.017,.011,.006);", """
    float y = (inv_view*vec4(ray,0.)).y;
    if (y <= 0.) return vec3(.017,.011,.006);
    return energy * mix(horizon, zenith, pow(clamp(asin(y)*.63662,0.,1.),curve));""")
        code = code.replace(".043+.33*pow(1.-cosine,4.)",".045+.52*pow(1.-cosine,3.8)")
        code = code.replace("mix(.25,.68,pool)","mix(.17,.70,pool)")
        code = code.replace("smoothstep(0.,.002,film)", "smoothstep(.0008,.010,film)")
        mat.shader = Shader.new()
        mat.shader.code = code
        mat.set_shader_parameter("zenith", Vector3(sky.sky_top_color.r,sky.sky_top_color.g,sky.sky_top_color.b))
        mat.set_shader_parameter("horizon", Vector3(sky.sky_horizon_color.r,sky.sky_horizon_color.g,sky.sky_horizon_color.b))
        mat.set_shader_parameter("curve",sky.sky_curve)
        mat.set_shader_parameter("energy",sky.sky_energy_multiplier)
        road.set_surface_override_material(i,mat)
