extends RefCounted

## После library.fields(). Первые 4608 строк RGB8, шаг 10 см от (-240,-256).
## Ниже 512 строк для дороги на Boxberg и двух съездов вне основного плана.
## Последние 1024 строки вдоль дороги к Тауберу и поперёк виноградника.
## Стандартный M_Hof и дорожные срезы используют одно поле в мировых координатах.
const SOIL := """shader_type spatial;
#define FRIARY
uniform sampler2D earth : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D weather : repeat_enable, filter_linear_mipmap;
uniform vec4 tint : source_color;
void fragment() {
    vec3 world = (INV_VIEW_MATRIX * vec4(VERTEX,1.)).xyz;
    ALBEDO = tint.rgb*texture(earth,world.xz*vec2(.45,-.45)).rgb;
    ROUGHNESS = 1.;
    vec3 surface_mask = texture(gardens,(world.xz+vec2(240.,256.))/vec2(512.,614.4),-.36).rgb;
    if (world.x < -240. || world.z > 204.7) surface_mask = vec3(0.,.502,.502);
    float moss_edge = 0.;
    if ((world.x > 3. && world.x < 112. && world.z > 125. && world.z < 187.) ||
        (world.x > 116. && world.x < 226. && world.z > 16. && world.z < 151.) ||
        (world.x < 43. && world.z < -113.) ||
        (world.x < -42. && world.x > -215. && world.z > -115. && world.z < 165.) ||
        (world.x < -193. && world.z < 2.) ||
        (world.x > 137. && world.x < 153. && world.z > -188. && world.z < -141.)) {
        vec2 st = world.xz;
        vec2 use_map = surface_mask.gb*2.-vec2(1.004);
        vec2 grain = texture(weather,st*.32).rb-.5;
        float packed = smoothstep(.015,.72,use_map.x+.16*grain.x);
        float shade = smoothstep(.02,.84,use_map.y+.16*grain.y);
        ALBEDO *= .99+.32*grain.x+.21*grain.y;
        ALBEDO *= mix(vec3(1.),vec3(1.61,1.53,1.37),packed);
        ALBEDO *= mix(vec3(1.),vec3(.63,.62,.56),smoothstep(.04,.49,-use_map.x));
        moss_edge = shade*clamp(.86+.84*grain.x,.2,1.);
    }
}
"""
# В B хранится ширина следа за пределами города. По обе стороны границы
# M_Weg и M_Boden на обочине один рисунок травы и почвы.
const TRACK := """
vec3 boxberg(vec2 p, vec3 base) {
    vec2 lane = vec2((p.x+562.)*1.6,p.y+.53*p.x+141.);
    if (lane.x<0. || lane.x>511.9 || lane.y<.1 || lane.y>51.1) return base;
    vec3 patch = texture(gardens,(lane+vec2(0.,460.8))/vec2(512.,614.4)).rgb;
    if (patch.b < .005) return base;
    vec2 grain = texture(weather,p*.37).rb-.5;
    float worn = patch.g*2.-1.+grain.y*.16;
    vec3 earthwork = tint.rgb*texture(earth,p*vec2(.45,-.45)).rgb;
    earthwork *= (.96+.40*grain.x+.16*grain.y)*(1.+.69*worn);
    vec3 blade = texture(meadow,p*.5+.07*grain).rgb;
    vec3 turf = blade*mix(vec3(.39,.50,.48),vec3(.76,.67,.57),.48+grain.x);
    float cover = patch.r+patch.r*(1.-patch.r)*(grain.y*2.+blade.g-.18);
    return mix(base,mix(earthwork,turf,cover),patch.b*smoothstep(-551.,-534.,p.x));
}
"""
const DECL := """
uniform sampler2D gardens : filter_linear_mipmap, repeat_disable;
uniform sampler2D meadow : source_color, filter_linear_mipmap, repeat_enable;
"""
# Одинаковая зелень поверх земли, настила улицы и края рва. В редкой траве
# возле колёс виднее сухие кончики и пыль.
const VERGE := """
vec3 verge(vec2 p,float cover) {
    vec3 blade = texture(meadow,p*.5).rgb;
    return mix(blade,vec3(blade.g),.16)*mix(vec3(.43,.48,.45),vec3(.76,.59,.48),1.-cover);
}
"""
const TURF := """
#ifdef FRIARY
    vec2 gp = world.xz;
    float cover = surface_mask.r;
#else
    vec2 gp = (INV_VIEW_MATRIX * vec4(VERTEX,1.)).xz;
    vec2 yard = (gp+vec2(240.,256.))/vec2(512.,614.4);
    float cover = texture(gardens,yard,-.36).r;
#endif
    if (cover > .008) {
        float far_mix = smoothstep(25.,48.,-VERTEX.z);
        vec2 wash = texture(weather,gp*.079).rb-.5;
        float dry = clamp(.40+.55*wash.x+.32*wash.y,0.,1.);
        vec3 grass = mix(vec3(.048,.090,.028),vec3(.118,.118,.045),dry);
        if (far_mix < 1.) {
            vec2 fleck = texture(weather,gp*1.17).rb-.5;
            vec3 blade = texture(meadow,gp*.5+.09*wash).rgb;
            vec3 turf = blade*mix(vec3(.36,.52,.52),vec3(.82,.71,.65),dry);
            grass = mix(turf,grass,.18+.82*far_mix);
            // Рваная кромка только в переходной зоне. Середина остаётся зелёной.
            float speck = 1.24*fleck.x+.78*fleck.y+1.6*(blade.g-.18);
            cover = clamp(cover+cover*(1.-cover)*speck*(1.-far_mix),0.,1.);
        }
        if (gp.x>105. && gp.x<161. && gp.y < 0. && gp.y > -77.)
            grass = verge(gp,cover);
        ALBEDO = mix(ALBEDO,grass,.94*cover);
    }
#ifdef FRIARY
    ALBEDO *= mix(vec3(1.),vec3(.39,.54,.42),moss_edge);
    if (gp.x < -242.) ALBEDO = boxberg(gp,ALBEDO);
#endif
}
"""

# У дорог свой рельеф. В цвете не повторяем синусы из вершинных Wear и Piece.
# Сохраняем общие карты земли, метрическую проекцию и параметры света.
const ROAD := """
uniform sampler2D common_soil : source_color, filter_linear_mipmap, repeat_enable;
uniform vec4 common_tint : source_color;
float edge_distance(vec2 p, vec2 a, vec2 b) {
    vec2 line = b-a;
    return length(p-a-line*clamp(dot(p-a,line)/dot(line,line),0.,1.));
}
void fragment() {
    vec2 p = (INV_VIEW_MATRIX * vec4(VERTEX,1.)).xz;
    vec3 surface_mask = texture(gardens,(p+vec2(240.,256.))/vec2(512.,614.4)).rgb;
    vec2 trace = surface_mask.gb*2.-vec2(1.004);
    vec2 st = p*vec2(1.,-1.) / period;
    vec2 grain = texture(weather,st*.246).rb - .5;
    vec2 fine = mat2(vec2(.8,.6),vec2(-.6,.8))*st*1.83;
    vec3 chips = texture(pigment,fine).rgb;
    float small = clamp(.25-trace.y,0.,1.);
    vec3 clay = mix(texture(pigment,st+.045*grain).rgb,chips,small);
    float direct = smoothstep(.01,.83,trace.x)*clamp(.91+.78*grain.y,.3,1.);
    float wet = smoothstep(.015,.68,-trace.x+.15*grain.x);
    float moss = smoothstep(.16,.53,trace.y+.48*grain.y+.24*texture(weather,st*2.7).r-.12);
    vec3 loam = clay*tint*(.82+.42*grain.x+.16*grain.y);
    loam = mix(loam,loam*vec3(1.41,1.43,1.47),direct);
    loam = mix(loam,loam*vec3(.42,.40,.37),wet);
    loam = mix(loam,(vec3(.045,.054,.023)+clay*.10)*(.78+grain.y),.61*moss);
    // Северная кромка marktplatz и поворот hadergasse у погоста из city.json.
    float border = 1.;
    if (p.y < -27. && p.y > -61. && p.x < 15. && p.x > -19.) {
        vec2 corner = vec2(3.111111,-29.);
        float d = min(edge_distance(p,vec2(-17.,-29.),corner),
                      edge_distance(p,corner,vec2(5.,-46.)));
        d = min(d,edge_distance(p,vec2(5.,-46.),vec2(13.,-59.)));
        border = smoothstep(.03,1.38,d+.3*grain.x*min(d,1.));
        vec3 soil = common_tint.rgb*texture(common_soil,st*period*.45).rgb;
        loam = mix(soil,loam,border);
    }
    ALBEDO = loam;
    NORMAL_MAP = texture(relief,st).rgb;
    NORMAL_MAP_DEPTH = (.77-.47*direct)*border;
    NORMAL = normalize(mix(NORMAL,VIEW_MATRIX[1].xyz,.68));
    ROUGHNESS = .95-.08*wet;
    SPECULAR = .12;
"""

# У замка свой материал откосов. Два канала маски нужны только перед настилом.
const APPROACH := """
    vec2 gp = (INV_VIEW_MATRIX * vec4(VERTEX,1.)).xz;
    if (gp.x>143. && gp.x<160. && gp.y < -53. && gp.y > -76.) {
        vec2 trace = texture(gardens,(gp+vec2(240.,256.))/vec2(512.,614.4)).rg;
        vec3 sod = verge(gp,trace.r);
        float lip = smoothstep(.02,.73,trace.r);
        ALBEDO = mix(ALBEDO*(1.+.39*(trace.g*2.-1.004)),sod,lip);
        NORMAL = normalize(mix(NORMAL,VIEW_MATRIX[1].xyz,lip));
        NORMAL_MAP_DEPTH = 1.-lip;
        SPECULAR = mix(.5,.12,lip);
    }
}
"""


static func variant(source: ShaderMaterial, meadow: Texture2D, mask: Texture2D, road := false, district := "") -> ShaderMaterial:
    var code := source.shader.code
    var mat := source.duplicate() as ShaderMaterial
    mat.shader = Shader.new()
    if road:
        var verge := TURF
        if district=="burgstrasse":
            # Повторно используем зерно колеи и маску, уже прочитанную дорожным материалом.
            verge = """
    if (surface_mask.r>.008) {
        vec3 sod = verge(p,surface_mask.r);
        float edge = surface_mask.r + surface_mask.r*(1.-surface_mask.r)*1.3*grain.x;
        float lip = smoothstep(.02,.73,edge);
        ALBEDO = mix(ALBEDO,sod,lip);
        NORMAL = normalize(mix(NORMAL,VIEW_MATRIX[1].xyz,lip));
        NORMAL_MAP_DEPTH = (.77-.47*direct)*(1.-lip);
    }
}
"""
        mat.shader.code = code.left(code.find("void fragment()"))+DECL+VERGE+ROAD+verge
    else:
        if not code.contains("uniform sampler2D gardens"):
            code = code.replace("void fragment()",DECL+"void fragment()")
        code = code.replace("void fragment()",VERGE+"void fragment()")
        mat.shader.code = code.left(code.rfind("}"))+(APPROACH if district=="burggraben" else TURF)
    for param in source.shader.get_shader_uniform_list():
        var value = source.get_shader_parameter(param.name)
        if value != null:
            mat.set_shader_parameter(param.name,value)
    mat.set_shader_parameter("gardens",mask)
    mat.set_shader_parameter("meadow",meadow)
    return mat


static func apply(ground: MeshInstance3D, mask: Texture2D) -> Array:
    var fields: ShaderMaterial
    var changes := []
    for i in ground.mesh.get_surface_count():
        if ground.mesh.surface_get_material(i).resource_name == "M_Boden":
            fields = ground.get_surface_override_material(i) as ShaderMaterial
    if not fields:
        push_error("Нужен материал земли после library.fields()")
        return changes
    var base := ShaderMaterial.new()
    base.shader = Shader.new()
    base.shader.code = SOIL.replace("void fragment()",DECL+TRACK+"void fragment()")
    for key in ["earth","tint","weather"]:
        base.set_shader_parameter(key,fields.get_shader_parameter(key))
    var meadow := fields.get_shader_parameter("meadow") as Texture2D
    var garden := variant(base,meadow,mask)
    # Внешняя бровка рва у Hadertor входит в M_Boden, внутри лежит M_Weg.
    var bank := fields.duplicate() as ShaderMaterial
    bank.shader = Shader.new()
    var field_code := fields.shader.code
    bank.shader.code = field_code.left(field_code.rfind("}")).replace("void fragment()","uniform sampler2D gardens : filter_linear_mipmap, repeat_disable;\n"+TRACK+"void fragment()") + """
    if (p.x < -242.) ALBEDO = boxberg(p,ALBEDO);
    if (p.y < -209. && p.y > -246. && p.x > 1. && p.x < 90.) {
        float fringe = texture(gardens,(p+vec2(240.,256.))/vec2(512.,614.4)).r;
        vec2 rough = texture(weather,p*.21).rb-.5;
        fringe *= clamp(.96+.65*rough.x+.41*rough.y,.49,1.);
        ALBEDO = mix(ALBEDO,texture(meadow,p*.5).rgb*vec3(.43,.48,.54),fringe);
    }
}
"""
    for param in fields.shader.get_shader_uniform_list():
        var value = fields.get_shader_parameter(param.name)
        if value != null:
            bank.set_shader_parameter(param.name,value)
    bank.set_shader_parameter("gardens",mask)
    for i in ground.mesh.get_surface_count():
        if ground.mesh.surface_get_material(i).resource_name in ["M_Hof","M_Weg"]:
            changes.append([ground,i,ground.get_surface_override_material(i),garden])
    # За срезом города последние 51 м входят в общую сеть дальних дорог.
    var ways := ground.get_node_or_null("../SM_Wege") as MeshInstance3D
    if ways and ways.material_override is StandardMaterial3D:
        var remote := garden.duplicate() as ShaderMaterial
        remote.shader = Shader.new()
        remote.shader.code = SOIL.left(SOIL.find("void fragment()"))+DECL+TRACK+"""
uniform vec4 road_color : source_color;
void fragment() {
    vec2 p = (INV_VIEW_MATRIX * vec4(VERTEX,1.)).xz;
    ALBEDO = boxberg(p,road_color.rgb);
    ROUGHNESS = 1.;
}
"""
        for key in ["earth","tint","weather","meadow","gardens"]:
            remote.set_shader_parameter(key,garden.get_shader_parameter(key))
        remote.set_shader_parameter("road_color",ways.material_override.albedo_color)
        changes.append([ways,-1,ways.material_override,remote])
    var roots: Dictionary = ground.get_tree().current_scene.city.roots
    for id: String in roots:
        if id.begins_with("east_") or id.begins_with("northwest_") or id.begins_with("wach_"):
            finish(id,roots[id])
        if id.begins_with("west_"):
            finish(id,roots[id])
    if roots.has("wach_grove"):
        valley(ground.get_tree().current_scene.forest,roots.wach_grove)
    if roots.has("obere_muehle"):
        for mesh: MeshInstance3D in roots.obere_muehle.find_children("SM_*","MeshInstance3D",true,false):
            for i in mesh.mesh.get_surface_count():
                if mesh.mesh.surface_get_material(i).resource_name=="MAT_Earth":
                    changes.append([mesh,i,mesh.get_active_material(i),garden])
    for id in ["muehlwehr","ochsen_west","ochsengasse","burgstrasse","markt_ost","marktplatz",
            "rammelgasse","funkengasse","hadergasse","kapuziner","leder_ufer","hafner","burggraben"]:
        if not roots.has(id):
            continue
        for mesh: MeshInstance3D in roots[id].find_children("SM_*","MeshInstance3D",true,false):
            for i in mesh.mesh.get_surface_count():
                var material := mesh.mesh.surface_get_material(i).resource_name
                if material != "MAT_Earth" and not (id=="burggraben" and material=="MAT_Grass"):
                    continue
                var source := mesh.get_active_material(i) as ShaderMaterial
                var road: bool = id in ["marktplatz","markt_ost","burgstrasse","hafner","hadergasse","ochsengasse","ochsen_west"]
                var surface := variant(source,meadow,mask,road,id)
                if road:
                    surface.set_shader_parameter("common_soil",fields.get_shader_parameter("earth"))
                    surface.set_shader_parameter("common_tint",fields.get_shader_parameter("tint"))
                changes.append([mesh,i,source,surface])
    # У насыпей есть собственная поверхность над уровнем двора. В scatter
    # для Kirchhof уже сделана локальная копия меша на каждый уровень.
    if roots.has("kirchhof"):
        for group in roots["kirchhof"].get_children():
            if not group is MultiMeshInstance3D or group.get_meta("level")!=0:
                continue
            var plots: Mesh = group.multimesh.mesh
            for i in plots.get_surface_count():
                var mat := plots.surface_get_material(i) as ShaderMaterial
                if mat and mat.resource_name in ["MAT_Grass","MAT_Earth"]:
                    changes.append([plots,i,mat,variant(mat,meadow,mask)])
    for i in ground.mesh.get_surface_count():
        if ground.mesh.surface_get_material(i).resource_name == "M_Boden":
            changes.append([ground,i,fields,bank])
    for item in changes:
        set_surface(item,3)
    if roots.has("tauber_grove"):
        north(ground,mask,roots)
    return changes


static func set_surface(item: Array, index: int) -> void:
    if item[1]==-1:
        item[0].material_override = item[index]
    elif item[0] is Mesh:
        item[0].surface_set_material(item[1],item[index])
    else:
        item[0].set_surface_override_material(item[1],item[index])


# У древесных крон используются только ячейки 0 и 1. Вдали обходимся одним
# отсечением без покрытия по отсчётам MSAA. Край не выходит за рамки ячейки.
const CROWN := """shader_type spatial;
render_mode cull_disabled, specular_disabled;
uniform sampler2D foliage : source_color, filter_linear_mipmap, repeat_disable;
void fragment() {
    vec2 cell = floor(UV*4.)*.25;
    vec2 pos = clamp(UV,cell+.016,cell+.234);
    vec4 leaf = texture(foliage,pos);
    if (leaf.a < .45) discard;
    if (!FRONT_FACING) NORMAL = -NORMAL;
    float dry = clamp(-3.-UV2.y,0.,1.);
    float grey = dot(leaf.rgb,vec3(.213,.715,.072));
    ALBEDO = mix(leaf.rgb,vec3(grey),.31+.35*dry) * UV2.x
             * mix(vec3(.39,.50,.37),vec3(.65,.53,.35),dry);
    BACKLIGHT = ALBEDO*.18;
    ROUGHNESS = .93;
}
"""


static func distant(mesh: Mesh) -> void:
    for i in mesh.get_surface_count():
        var source := mesh.surface_get_material(i) as ShaderMaterial
        if not source or source.resource_name!="MAT_Foliage": continue
        var mat := ShaderMaterial.new()
        mat.shader = Shader.new()
        mat.shader.code = CROWN
        mat.set_shader_parameter("foliage",source.get_shader_parameter("foliage"))
        mesh.surface_set_material(i,mat)


# Лежачие стебли и розетки берём из нижней строки атласа. У мелких
# затоптанных листьев больше пыли, чем у тех, что стоят на обочине.
const FLAT_LEAVES := """shader_type spatial;
render_mode cull_disabled, specular_disabled;
uniform sampler2D foliage : source_color, filter_linear_mipmap, repeat_disable;
varying float dust;
void vertex() {
    dust = 1.-smoothstep(.19,.81,length(MODEL_MATRIX[1].xyz));
}
void fragment() {
    vec2 cell = floor(UV*4.)*.25;
    vec4 leaf = texture(foliage,clamp(UV,cell+.016,cell+.234));
    if (leaf.a < .45) discard;
    float light = dot(leaf.rgb,vec3(.213,.715,.072));
    if (cell.x < .5)
        ALBEDO = vec3(.16,.104,.038)*(.54+light*1.52);
    else
        ALBEDO = mix(vec3(.063,.075,.016),vec3(.106,.092,.047),dust)*(.72+light*2.7);
    NORMAL = VIEW_MATRIX[1].xyz;
    ROUGHNESS = 1.;
}
"""


static func flatten(group: MultiMeshInstance3D, straw: bool) -> void:
    group.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
    var batch := group.multimesh
    for j in batch.instance_count:
        var pose := batch.get_instance_transform(j)
        var size := pose.basis.z.length()
        if straw:
            pose.basis.y = size*.22*Vector3.UP
            pose.basis.x = pose.basis.x.normalized()*size*1.32
            batch.set_instance_transform(j,pose)
        elif pose.origin.z > -84. and pose.origin.z < 0. and size<.56:
            pose.basis.y = size*.38*Vector3.UP
            batch.set_instance_transform(j,pose)
    for i in batch.mesh.get_surface_count():
        var source := batch.mesh.surface_get_material(i) as ShaderMaterial
        if not source or source.resource_name!="MAT_Foliage": continue
        if not straw:
            batch.mesh = batch.mesh.duplicate() as Mesh
        var mat := ShaderMaterial.new()
        mat.shader = Shader.new()
        mat.shader.code = FLAT_LEAVES
        mat.set_shader_parameter("foliage",source.get_shader_parameter("foliage"))
        batch.mesh.surface_set_material(i,mat)


# Вблизи остаются тени крон. У самой гряды сохраняем и тонкую тень от кольев.
static func finish(id: String, beds: Node) -> void:
    if id in ["wach_willowa","wach_willowb","wach_alder","wach_grove","wach_sedge","wach_verge"]:
        riverside(id,beds)
        return
    id = id.replace("wach_","northwest_")
    if id in ["northwest_straw","east_plantain"]:
        for group in beds.get_children():
            if not group is MultiMeshInstance3D: continue
            group.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
            if id=="northwest_straw":
                flatten(group,true)
            else:
                # На улице тонкие цветоносы в полный рост нужны только у порога.
                if group.multimesh.custom_aabb.position.z > -84. and group.multimesh.custom_aabb.end.z < 0.:
                    flatten(group,false)
                var close: bool = group.get_meta("level")==0
                group.visibility_range_begin = 0. if close else 3.
                group.visibility_range_end = 3. if close else 12.
        return
    id = id.replace("east_","west_").replace("northwest_","west_")
    if id=="west_midden":
        var darkened := {}
        for pile in beds.get_children():
            if not pile is MultiMeshInstance3D: continue
            var heap: Mesh = pile.multimesh.mesh
            if darkened.has(heap): continue
            darkened[heap]=true
            for i in heap.get_surface_count():
                var earth := heap.surface_get_material(i) as ShaderMaterial
                if earth and earth.resource_name=="MAT_Earth":
                    var damp := earth.duplicate() as ShaderMaterial
                    damp.set_shader_parameter("tint",Vector3(.32,.23,.15))
                    heap.surface_set_material(i,damp)
    if id == "west_herbs":
        petals(beds)
    var tree := id in ["west_pippin","west_russet","west_pear","west_plum","west_walnut","west_linden"]
    var small := id in ["west_hay","west_burdock","west_plantain","west_nettle","west_dandelion","west_orache"]
    for group in beds.get_children():
        if not group is MultiMeshInstance3D: continue
        var level: int = group.get_meta("level",0)
        if tree:
            # Дальнюю крону сохраняем до 136 м. За ближайшими крышами достаточно средней сетки.
            if level>0:
                distant(group.multimesh.mesh)
            group.visibility_range_begin = [0.,22.,60.][level]
            group.visibility_range_end = [22.,60.,136.][level]
        elif id in ["west_bed","west_onion","west_herbs","west_pulse"]:
            # После тридцати метров отдельные гряды за крышами уже не различить.
            group.visibility_range_begin = [0.,8.,19.][level]
            group.visibility_range_end = [8.,19.,32.][level]
        elif small and id!="west_hay":
            # На среднем плане остаётся злак. Низкие розетки прячутся в нём.
            if level==0:
                group.visibility_range_end = 10.
            else:
                group.visible = false
        if small or level>0:
            group.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


# Только экземпляры общей палитры у лепестков. Ни одна крыша или вещь не меняет цвет.
static func petals(beds: Node) -> void:
    var colors := {"MAT_Tile":Vector3(3.8,.24,.14),"MAT_Horn":Vector3(3.1,1.04,.065),
                   "MAT_Straw":Vector3(1.63,1.57,.46)}
    var dressed := {}
    for group in beds.get_children():
        if not group is MultiMeshInstance3D: continue
        var mesh: Mesh = group.multimesh.mesh
        if dressed.has(mesh): continue
        dressed[mesh] = true
        for i in mesh.get_surface_count():
            var mat := mesh.surface_get_material(i) as ShaderMaterial
            if mat and colors.has(mat.resource_name):
                var local := mat.duplicate() as ShaderMaterial
                local.set_shader_parameter("tint",colors[mat.resource_name])
                mesh.surface_set_material(i,local)


# Ивы с головой под прут уже есть в Gruen. Ольха использует высокий
# широколиственный вариант из West, с более узкой и тёмной кроной.
# У ив и травы нет запечённого затемнения садовых крон в UV2.
const BANK_LEAVES := """shader_type spatial;
render_mode cull_disabled, unshaded;
uniform sampler2D foliage : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 hue;
void fragment() {
    vec2 cell = floor(UV*4.)*.25;
    vec4 leaf = texture(foliage,clamp(UV,cell+.016,cell+.234));
    if (leaf.a<.45) discard;
    float light = dot(leaf.rgb,vec3(.213,.715,.072));
    ALBEDO = hue*(.23+clamp(light*1.56,0.,1.));
}
"""


# В ячейке атласа целый побег. На большом дальнем веере сохраняем
# силуэт, внутри раскладываем мелкие побеги с разным наклоном ряда.
const SPRAYS := """shader_type spatial;
render_mode cull_disabled, unshaded;
uniform sampler2D foliage : source_color, filter_linear_mipmap, repeat_disable;
uniform vec3 hue;
uniform float sprays;
uniform bool inner;
varying float scale;
varying float light;
void vertex() {
    if (inner) {
        VERTEX.xz = mat2(vec2(.90,.23),vec2(-.23,.90))*VERTEX.xz;
        VERTEX.y -= .27;
    }
    scale = max(1.,sprays*length(MODEL_MATRIX[0].xyz));
    light = clamp(.64+.06*VERTEX.y+.06*length(VERTEX.xz)+.12*NORMAL.y,.49,1.26);
}
void fragment() {
    vec2 cell = floor(UV*4.)*.25;
    vec2 st = (UV-cell)*4.;
    vec2 q = (st-.5)*scale+.5;
    q.x += .23*(q.y-.5);
    vec2 uv = cell+clamp(fract(q)*.25,vec2(.01),vec2(.24));
    vec4 leaf = textureGrad(foliage,uv,dFdx(q)*.25,dFdy(q)*.25);
    float edge = length((st-vec2(.5,.52))*vec2(1.68,1.64));
    if (leaf.a < .36+smoothstep(.76,1.,edge)*.65) discard;
    float grey = dot(leaf.rgb,vec3(.213,.715,.072));
    ALBEDO = hue*(.22+clamp(grey*1.63,0.,1.))*light;
}
"""


static func riverside(id: String, plants: Node, northern_bank := false) -> void:
    var low := id in ["wach_sedge","wach_verge"]
    var limits := [0.,4.,22.] if low else [0.,22.,78.]
    if northern_bank and id in ["wach_willowa","wach_willowb"]: limits = [0.,15.,46.]
    var visited := {}
    for batch in plants.get_children():
        if not batch is MultiMeshInstance3D: continue
        batch.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
        var level: int = batch.get_meta("level")
        batch.visibility_range_begin = limits[level]
        if level<2 and not (low and level==1):
            batch.visibility_range_end = limits[level+1]
        if low and level==1: batch.visibility_range_end = 22.
        batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        var mm: MultiMesh = batch.multimesh
        if id=="wach_alder" or id=="wach_sedge":
            for j in mm.instance_count:
                var pose := mm.get_instance_transform(j)
                var scale_y := 1.65 if low else 1.18
                pose.basis.y = Vector3.UP*pose.basis.x.length()*scale_y
                mm.set_instance_transform(j,pose)
        if visited.has(mm.mesh): continue
        visited[mm.mesh]=true
        for i in mm.mesh.get_surface_count():
            var source := mm.mesh.surface_get_material(i) as ShaderMaterial
            if source and source.resource_name=="MAT_Bark" and id=="wach_alder":
                var bark := source.duplicate() as ShaderMaterial
                bark.set_shader_parameter("tint",Vector3(.48,.39,.33))
                mm.mesh.surface_set_material(i,bark)
            if not source or source.resource_name!="MAT_Foliage": continue
            var mat := ShaderMaterial.new()
            mat.shader = Shader.new()
            mat.shader.code = BANK_LEAVES if low else SPRAYS
            if not low:
                var count := [1.,2.,4.8]
                if id=="wach_alder": count = [1.82,4.5,8.6]
                elif id=="wach_grove": count = [1.11,2.52,5.3]
                mat.set_shader_parameter("sprays",count[level])
            var hue := Vector3(.112,.148,.073)
            if id=="wach_alder": hue = Vector3(.064,.102,.039)
            if low: hue = Vector3(.14,.155,.05)
            mat.set_shader_parameter("hue",hue)
            mat.set_shader_parameter("foliage",source.get_shader_parameter("foliage"))
            # За наружным веером ольхи, у развилок, более тёмные побеги.
            if id=="wach_alder" and level<2:
                var inside := mat.duplicate() as ShaderMaterial
                inside.set_shader_parameter("inner",true)
                inside.set_shader_parameter("hue",hue*.79)
                mat.next_pass = inside
            mm.mesh.surface_set_material(i,mat)


# Ячейки леса по 384 м. В ближней полосе место старого экземпляра занял
# wach_grove, вдали используем его LOD2 целыми ячейками без новых коллизий.
static func valley(forest: Node3D, grove: Node3D, tauber := false) -> Array:
    var swaps := []
    var sites := {}
    var crown: Mesh
    for group in grove.get_children():
        if not group is MultiMeshInstance3D or group.get_meta("level")!=2: continue
        var mm: MultiMesh = group.multimesh
        crown = mm.mesh
        for i in mm.instance_count:
            var p := mm.get_instance_transform(i).origin
            sites[Vector2i(roundi(p.x*10.),roundi(p.z*10.))] = true
    if not crown: return swaps
    var swapped := 0
    var distant_count := 0
    for tile in forest.get_children():
        if not tile is MultiMeshInstance3D or tile.visibility_range_begin>0.: continue
        if tauber:
            if tile.position.z>0. or tile.position.z < -1200. or absf(tile.position.x)>980.: continue
        elif tile.position.x>0. or tile.position.x < -960. or absf(tile.position.z)>576.: continue
        var old: MultiMesh = tile.multimesh
        var kept := PackedFloat32Array()
        var data := old.buffer
        var poses: Array[Transform3D] = []
        for i in old.instance_count:
            var pose := old.get_instance_transform(i)
            var p: Vector3 = tile.position+pose.origin
            if sites.has(Vector2i(roundi(p.x*10.),roundi(p.z*10.))):
                swapped += 1
            elif (p.x > -340. and p.x < 715. and p.z < -258. and p.z > -1005. if tauber
                    else p.x < -235. and p.x > -910. and p.z > -350. and p.z < 490.):
                pose.basis = pose.basis.scaled_local(Vector3(1.16,1.71,1.16))
                poses.append(pose)
            else:
                kept.append_array(data.slice(16*i,16*i+16))
        if kept.size()==data.size(): continue
        var rest := old.duplicate() as MultiMesh
        rest.instance_count = kept.size()/16
        if not kept.is_empty(): rest.buffer = kept
        tile.multimesh = rest
        var leaves := MultiMeshInstance3D.new()
        var trees := MultiMesh.new()
        trees.transform_format = MultiMesh.TRANSFORM_3D
        trees.mesh = crown
        trees.instance_count = poses.size()
        for i in poses.size(): trees.set_instance_transform(i,poses[i])
        distant_count += poses.size()
        trees.custom_aabb = old.custom_aabb
        leaves.multimesh = trees
        leaves.visibility_range_end = tile.visibility_range_end
        leaves.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        tile.add_child(leaves)
        swaps.append([tile,old,rest,leaves])
    print("Tauber " if tauber else "Wachbach ",swapped," + ",distant_count)
    return swaps


# Межи на местности совпадают с site() в tauber.py. За ближними кольями
# рисунок рядов продолжается на земле вплоть до верхнего края участка.
const NORTH := """
uniform sampler2D north_map : filter_linear, repeat_disable;
vec3 north_soil(vec2 p,vec3 base,vec2 eye) {
    if (p.y > -246. || p.x < -480. || p.x > 735.) return base;
    if (p.y < -675. && p.y > -910.) {
        vec2 d = p-vec2(180.,-685.);
        vec2 plot = vec2(dot(d,vec2(3.,1.)),dot(d,vec2(1.,-3.)))*.31622777;
        float outside = smoothstep(46.,75.,abs(plot.x));
        float bottom = mix(5.,29.+8.*sin(p.x*.047),outside);
        float extent = smoothstep(bottom-1.,bottom+1.,plot.y)*(1.-smoothstep(762.,780.,-p.y));
        if (extent > .0) {
            vec2 grain = texture(weather,p*.28).rb-.5;
            float mottling = texture(weather,p*.065).r;
            vec3 soil = tint.rgb*texture(earth,p*vec2(.45,-.45)).rgb*(.84+.34*grain.x);
            float across = plot.x-.56+outside*plot.y*.09*sign(plot.x);
            float margin = abs(fract((plot.y-1.)/18.)-.5)*18.;
            float terrace = smoothstep(7.5,8.6,margin);
            float track = abs(plot.x-3.2*sin(plot.y*.096)+.14*plot.y);
            float f = abs(fract(across/1.77+.5)-.5);
            float leaves = 1.-smoothstep(.13,.41,f+.19*grain.x);
            leaves = mix(leaves,.48,smoothstep(.32,1.35,fwidth(across)));
            float far_rows = smoothstep(56.,80.,distance(eye,p));
            float distance_fade = max(max(outside,far_rows),smoothstep(56.,69.,plot.y));
            vec3 row = mix(vec3(.029,.053,.012),vec3(.11,.135,.033),mottling+.65*grain.y);
            float cover = mix(.23,1.,distance_fade)*leaves*(1.-terrace);
            vec3 field = mix(soil*(1.-.39*leaves*(1.-distance_fade)),row,cover);
            field *= .86+.31*mottling;
            field = mix(field,vec3(.113,.091,.063)*(.9+.75*grain.y),terrace*.66);
            base = mix(base,field,extent*smoothstep(.72,1.58,track));
        }
    }
    vec2 st = vec2((-p.y-236.)*8.,(p.x-24.)*4.);
    if (st.x<=0. || st.y<=0. || st.y>1023. || st.x>5119.) return base;
    vec3 rut = texture(north_map,(st+vec2(0.,5120.))/vec2(5120.,6144.)).rgb;
    if (rut.b < .004) return base;
    vec2 grain = texture(weather,p*.37).rb-.5;
    float worn = rut.g*2.-1.+grain.y*.16;
    vec3 soil = tint.rgb*texture(earth,p*vec2(.45,-.45)).rgb;
    soil *= (.96+.40*grain.x+.16*grain.y)*(1.+.69*worn);
    vec3 turf = texture(meadow,p*.5+.07*grain).rgb*mix(vec3(.39,.50,.48),vec3(.76,.67,.57),.48+grain.x);
    float cover = rut.r+rut.r*(1.-rut.r)*(grain.y*2.+turf.g-.12);
    return mix(base,mix(soil,turf,cover),rut.b);
}
"""


static func northern(source: ShaderMaterial,mask: Texture2D) -> ShaderMaterial:
    var mat := source.duplicate() as ShaderMaterial
    mat.shader = Shader.new()
    var code := source.shader.code
    mat.shader.code = code.left(code.rfind("}")).replace("void fragment()",NORTH+"void fragment()")+"""
    ALBEDO = north_soil((INV_VIEW_MATRIX * vec4(VERTEX,1.)).xz,ALBEDO,INV_VIEW_MATRIX[3].xz);
}
"""
    for param in source.shader.get_shader_uniform_list():
        var value = source.get_shader_parameter(param.name)
        if value!=null: mat.set_shader_parameter(param.name,value)
    mat.set_shader_parameter("north_map",mask)
    return mat


# Возвращаем обе версии и подменённые ячейки леса для сравнения на стенде.
static func north(ground: MeshInstance3D,mask: Texture2D,roots: Dictionary) -> Array:
    var changes := []
    for i in ground.mesh.get_surface_count():
        var label := ground.mesh.surface_get_material(i).resource_name
        if label not in ["M_Weg","M_Boden","M_Hof"]: continue
        var mat := ground.get_surface_override_material(i) as ShaderMaterial
        changes.append([ground,i,mat,northern(mat,mask)])
    var road: ShaderMaterial
    for item in changes:
        if ground.mesh.surface_get_material(item[1]).resource_name=="M_Weg": road = item[3]
    for id in ["herrensteg","mill_yard"]:
        if not roots.has(id): continue
        for mesh: MeshInstance3D in roots[id].find_children("SM_*","MeshInstance3D",true,false):
            for i in mesh.mesh.get_surface_count():
                if mesh.mesh.surface_get_material(i).resource_name=="MAT_Earth":
                    changes.append([mesh,i,mesh.get_surface_override_material(i),road])
    # У макетного русла материал земли. Тонируем только открытый урез в
    # северной долине, под собственной водой мельницы и мостка.
    for i in ground.mesh.get_surface_count():
        if ground.mesh.surface_get_material(i).resource_name!="M_Wasser": continue
        var old := ground.get_surface_override_material(i)
        var river := old.duplicate() as StandardMaterial3D
        var skin := ShaderMaterial.new()
        skin.shader = Shader.new()
        skin.shader.code = """shader_type spatial;
uniform sampler2D grain : repeat_enable, filter_linear_mipmap;
void fragment() {
    vec2 p = (INV_VIEW_MATRIX*vec4(VERTEX,1.)).xz;
    if (p.y > -485. || p.x < -68. || p.x > 367.) discard;
    vec2 wave = texture(grain,p*vec2(.13,.67)).rg-.5;
    ALBEDO = vec3(.035,.075,.069)*(.95+.6*wave.x);
    NORMAL = normalize(NORMAL+mat3(VIEW_MATRIX)*vec3(.07*wave.x,0.,.12*wave.y));
    ROUGHNESS = .44;
    SPECULAR = .27;
}
"""
        skin.set_shader_parameter("grain",road.get_shader_parameter("weather"))
        river.next_pass = skin
        changes.append([ground,i,old,river])
    var ways := ground.get_node("../SM_Wege") as MeshInstance3D
    var source := ways.material_override as ShaderMaterial
    changes.append([ways,-1,source,northern(source,mask)])
    # Накладки макета не несут коллизию. В долине видна почва под ними.
    for id in ["SM_Weinberge","SM_Wiesen"]:
        var node := ground.get_node("../"+id) as MeshInstance3D
        var old := node.material_override as StandardMaterial3D
        var cut := ShaderMaterial.new()
        cut.shader = Shader.new()
        cut.shader.code = """shader_type spatial;
uniform vec4 tint : source_color;
void fragment() {
    vec2 p = (INV_VIEW_MATRIX*vec4(VERTEX,1.)).xz;
    if (p.x > -460. && p.x < 730. && p.y < -242. && p.y > -853.) discard;
    ALBEDO = tint.rgb;
    ROUGHNESS = 1.;
}
"""
        cut.set_shader_parameter("tint",old.albedo_color)
        changes.append([node,-1,old,cut])
    for item in changes: set_surface(item,3)
    for id: String in roots:
        if id in ["tauber_willowa","tauber_willowb","tauber_grove","tauber_sedge"]:
            riverside(id.replace("tauber_","wach_"),roots[id],true)
        elif id=="tauber_grass":
            riverside("wach_verge",roots[id])
        elif id in ["tauber_vine","tauber_wall","tauber_elder"]:
            vineyard(id,roots[id])
    var swaps := valley(ground.get_tree().current_scene.forest,roots.tauber_grove,true)
    return [changes,swaps]


const VINE_LEAF := """shader_type spatial;
render_mode cull_disabled, unshaded;
uniform sampler2D foliage : source_color, filter_linear_mipmap, repeat_disable;
varying float shade;
varying float sun;
void vertex() {
    vec2 root = MODEL_MATRIX[3].xz;
    sun = .5+.5*sin(dot(root,vec2(4.271,3.98)));
    shade = .47+.42*smoothstep(.24,1.77,VERTEX.y)+.11*NORMAL.y;
}
void fragment() {
    vec2 cell = floor(UV*4.)*.25;
    vec4 leaf = texture(foliage,clamp(UV,cell+.009,cell+.241));
    if (leaf.a < .46) discard;
    vec3 hue = mix(vec3(.092,.149,.055),vec3(.166,.174,.046),sun);
    float luma = dot(leaf.rgb,vec3(.213,.715,.072));
    ALBEDO = hue*shade*(.31+clamp(luma*1.9,0.,1.));
}
"""


static func vineyard(id: String, plants: Node3D) -> void:
    var vine := id=="tauber_vine"
    var visited := {}
    for batch in plants.get_children():
        if not batch is MultiMeshInstance3D: continue
        var level: int = batch.get_meta("level")
        batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        if id=="tauber_elder": continue
        var ranges := [0.,9.,24.,84.] if vine else [0.,14.,33.,107.]
        batch.visibility_range_begin = ranges[level]
        batch.visibility_range_end = ranges[level+1]
        var mesh: Mesh = batch.multimesh.mesh
        if not vine or visited.has(mesh): continue
        visited[mesh]=true
        for i in mesh.get_surface_count():
            var source := mesh.surface_get_material(i) as ShaderMaterial
            if not source or source.resource_name!="MAT_Foliage": continue
            var mat := ShaderMaterial.new()
            mat.shader = Shader.new()
            mat.shader.code = VINE_LEAF
            mat.set_shader_parameter("foliage",source.get_shader_parameter("foliage"))
            mesh.surface_set_material(i,mat)
