extends RefCounted

## One library per scene or city. One shader per name, textures shared by path.
const SURFACE := preload("surface.gdshader")

const SIGN := """shader_type spatial;
render_mode specular_disabled, alpha_to_coverage;
uniform sampler2D motif : source_color, filter_linear_mipmap, repeat_disable;
instance uniform float house_tone = 0.0;
instance uniform float floor_y = 0.0;
void fragment() {
    vec2 texel = UV*2048.0;
    float width = max(length(dFdx(texel)),length(dFdy(texel)));
    vec4 paint = textureLod(motif,UV,clamp(log2(max(width,1.0)),0.0,4.0));
    ALBEDO = paint.rgb*mix(vec3(1),vec3(0.75,0.77,0.79),COLOR.a)*(1.0-0.8*COLOR.g);
    ROUGHNESS = 0.83;
    ALPHA = paint.a;
    ALPHA_SCISSOR_THRESHOLD = 0.45;
    ALPHA_ANTIALIASING_EDGE = 0.28;
    ALPHA_TEXTURE_COORDINATE = texel;
}"""

const WATER := """shader_type spatial;
render_mode depth_draw_never;
uniform sampler2D scene_depth : hint_depth_texture, filter_nearest, repeat_disable;
uniform sampler2D scene_color : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D weather : repeat_enable, filter_linear_mipmap;
uniform vec3 tint;
instance uniform float house_tone = 0.0;
instance uniform float floor_y = 0.0;
instance uniform float flow_speed : instance_index(5) = 0.25;
instance uniform float puddle : instance_index(6) = 0.0;

// A short view-space ray for the shallow, still water of a wheel rut.
// Only return an opaque surface actually crossed. Blend misses into the hazy July sky.
vec3 reflected_wall(vec3 p, vec3 ray, vec3 sky, mat4 proj, mat4 inv_proj) {
    float t = .055;
    for (int i=0; i<17; i++) {
        t = t*1.25+.046;
        vec3 test = p + ray*t;
        vec4 projected = proj*vec4(test,1.);
        if (projected.w < .015) break;
        vec2 uv = projected.xy/projected.w*.5+.5;
        if (min(uv.x,uv.y)<.001 || max(uv.x,uv.y)>.999) break;
        float d = textureLod(scene_depth,uv,0.).x;
        vec4 solid = inv_proj*vec4(uv*2.-1.,d,1.);
        float gap = solid.z/max(.00001,solid.w)-test.z;
        if (gap>0.) {
            if (gap < .2+t*.23) {
                vec2 edge = min(uv,vec2(1.)-uv);
                float fade = smoothstep(.0,.08,min(edge.x,edge.y));
                return mix(sky,textureLod(scene_color,uv,0.).rgb,fade);
            }
            break;
        }
    }
    return sky;
}

void fragment() {
    // Forward+ depth is sampled before drawing transparent water.
    float z = textureLod(scene_depth, SCREEN_UV, 0.0).r;
    vec4 bed = INV_PROJECTION_MATRIX * vec4(SCREEN_UV*2.0-1.0, z, 1.0);
    float depth = max(VERTEX.z-bed.z/max(bed.w,0.00001),0.0);
    if (puddle > .5) {
        float cosine = clamp(dot(NORMAL,VIEW),0.,1.);
        float film = depth*cosine;
        float pool = smoothstep(.0008,.024,film);
        vec2 warp = texture(weather,UV*1.4,1.3).rb-.5;
        vec3 n = normalize(NORMAL+(TANGENT*warp.x+BINORMAL*warp.y)*.019);
        vec3 ray = reflect(-VIEW,n);
        float elevation = (INV_VIEW_MATRIX * vec4(ray,0.)).y;
        vec3 sky = mix(vec3(.67,.77,.90),vec3(.29,.44,.63),smoothstep(.04,.65,elevation));
        vec3 reflected = reflected_wall(VERTEX,ray,sky,PROJECTION_MATRIX,INV_PROJECTION_MATRIX);
        ALBEDO = vec3(.018,.010,.005);
        EMISSION = min(reflected,vec3(1.36))*(.045+.52*pow(1.-cosine,3.8));
        SPECULAR = .028;
        ROUGHNESS = .18;
        ALPHA = smoothstep(.0008,.010,film)*mix(.17,.70,pool);
    } else {
        float silt = 1.0-exp(-depth*3.1);
        vec2 p = UV - vec2(TIME*flow_speed,0.0);
        // Two drifting, warped wave fronts. U is in metres downstream.
        vec2 bend = texture(weather, p*vec2(0.13,0.27),2.5).br-0.5;
        vec2 curl = texture(weather, p*vec2(0.38,0.54),1.45).rb-0.5;
        vec2 choppy = texture(weather, p*vec2(0.7,0.28)+curl*0.026,1.15).rb-0.5;
        float far_fade = 1.0-smoothstep(0.012,0.09,max(fwidth(p.x),fwidth(p.y)));
        vec2 phase = vec2(dot(p,vec2(26.0,5.0)),dot(p,vec2(43.0,-9.0))) + curl*8.6 + bend*6.2;
        vec2 slope = (sin(phase)*(vec2(0.076,0.047)+bend*0.11)+choppy*0.33)*far_fade;
        NORMAL = normalize(NORMAL+TANGENT*(slope.x+slope.y)+BINORMAL*0.63*(slope.x-slope.y));
        float glancing = pow(1.0-clamp(dot(NORMAL,VIEW),0.0,1.0),3.0);
        ALBEDO = tint * (vec3(1.24,1.08,0.90)-silt*vec3(0.36,0.20,0.09))
                 * (1.0+0.38*bend.y+0.73*slope.x) + glancing*vec3(0.16,0.20,0.24);
        SPECULAR = 0.26;
        ROUGHNESS = 0.4+0.13*choppy.x;
        ALPHA = 0.08 + 0.88*silt;
    }
}"""

const LEAF := """shader_type spatial;
render_mode cull_disabled, specular_disabled, alpha_to_coverage;
uniform sampler2D elder : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D foliage : source_color, filter_linear_mipmap, repeat_disable;
instance uniform float house_tone = 0.0;
instance uniform float floor_y = 0.0;
instance uniform float orchard_tone : instance_index(10) = 0.;
void fragment() {
    float size = float(textureSize(foliage,0).x);
    vec2 cell = clamp(floor(UV*4.0), vec2(0), vec2(3))*0.25;
    vec2 texel = UV*size;
    float footprint = max(length(dFdx(texel)),length(dFdy(texel)));
    float lod = clamp(log2(max(footprint,1.0)),0.0,log2(size/32.0));
    // Stay half a coarser texel inside this card, even during trilinear filtering.
    float border = 0.501*exp2(ceil(lod))/size;
    vec2 pos = clamp(UV,cell+border,cell+0.25-border);
    vec4 leaf = textureLod(foliage,pos,lod);
    // Cell 16 lives on its own page, immediately right of the apple row.
    if (UV.x > 1.25) {
        // Winkel vine uses the original cell 9 with a separate summer tint.
        leaf = textureLod(foliage,clamp(UV-vec2(1.,0.),vec2(.25,.5)+border,vec2(.5,.75)-border),lod);
        float light = dot(leaf.rgb,vec3(.213,.715,.072));
        leaf.rgb = mix(leaf.rgb,vec3(light),.44)*vec3(.43,.45,.20);
    } else if (UV.x > 1.) {
        vec2 twig = (UV-vec2(1.,0.))*4.;
        leaf = textureLod(elder,twig,lod);
        // July fruit is still green. Its cluster lies in the upper right of the card.
        float berries = 1.-smoothstep(.078,.132,length(twig-vec2(.73,.235)));
        float shade = 1.-.44*smoothstep(.22,.53,length(twig-.5));
        leaf.rgb += vec3(.021,.030,.007);
        leaf.rgb *= mix(vec3(1.09,.847,.371)*shade,vec3(2.25,1.99,.65),berries);
    }
    if (!FRONT_FACING) NORMAL = -NORMAL;
    // Tagged bank grass only. Faded meadow tops, greener foot and dark nettles.
    if (UV2.y <= -3.) {
        float dry = clamp(-3.-UV2.y,0.,1.);
        float id = 4.*floor(UV.y*4.)+floor(UV.x*4.);
        float light = dot(leaf.rgb,vec3(.213,.715,.072));
        vec3 summer = mix(leaf.rgb,vec3(light),.31+.35*dry);
        summer *= mix(vec3(.39,.50,.37),vec3(.65,.53,.35),dry);
        if (id == 13.) summer *= vec3(1.41,1.21,.97);
        if (id == 15. || id == 8.) summer = leaf.rgb*vec3(.22,.32,.28);
        leaf.rgb = summer*UV2.x;
    }
    if (orchard_tone != 0.) {
        float grey = dot(leaf.rgb,vec3(.213,.715,.072));
        leaf.rgb = mix(leaf.rgb,vec3(grey),.43)*vec3(.404,.452,.333);
        leaf.rgb *= (FRONT_FACING ? .88 : 1.13) + .21*orchard_tone;
    }
    ALBEDO = leaf.rgb;
    BACKLIGHT = leaf.rgb*0.18;
    ROUGHNESS = 0.93;
    ALPHA = leaf.a;
    ALPHA_SCISSOR_THRESHOLD = 0.45;
    ALPHA_ANTIALIASING_EDGE = 0.28;
    ALPHA_TEXTURE_COORDINATE = texel;
}"""

# Stable house finish names. Zero preserves the original timber.
const OAK_FINISH := {"natural": 0, "ochre": 1, "red_brown": 2, "black": 3, "silver_grey": 4}

var materials: Dictionary[String, ShaderMaterial] = {}


func leaves(path: String, mat: ShaderMaterial) -> bool:
    var stream := FileAccess.open(path,FileAccess.READ)
    if stream == null:
        push_error("Missing %s. Run art/materials/run.sh install and export foliage.bin." % path)
        return false
    var side := stream.get_32()
    if side not in [1024,2048] or (stream.get_length()-4)*3 != 4*(4*side*side-1):
        push_error("Invalid foliage mip chain: %s" % path)
        return false
    var bytes := stream.get_buffer(stream.get_length()-4)
    var im := Image.create_from_data(side,side,true,Image.FORMAT_RGBA8,bytes)
    mat.shader = Shader.new()
    mat.shader.code = LEAF
    var extra := FileAccess.get_file_as_bytes(path.get_base_dir()+"/elder.bin")
    if extra.size() != 256*256*4:
        push_error("Missing or invalid MAT_Foliage cell 16")
        return false
    var elder := Image.create_from_data(256,256,false,Image.FORMAT_RGBA8,extra)
    elder.fix_alpha_edges()
    elder.generate_mipmaps()
    mat.set_shader_parameter("elder",ImageTexture.create_from_image(elder))
    mat.set_shader_parameter("foliage", ImageTexture.create_from_image(im))
    return true


func _init(include_outdoors := true) -> void:
    var folder := (get_script() as Script).resource_path.get_base_dir()
    if not folder.ends_with("/"):
        folder += "/"
    var palette: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(folder + "palette.json"))
    # Compile tile-only weathering out of the other city surfaces.
    var standard := Shader.new()
    standard.code = "#define NON_TILE\n" + SURFACE.code
    for name: String in palette.materials:
        var data: Array = palette.materials[name]
        var key: String = data[0]
        if not include_outdoors and key in ["bark", "water", "foliage", "sign"]:
            continue
        var mat := ShaderMaterial.new()
        mat.resource_name = name
        if name == "MAT_Lime_Rubble":
            mat.shader = load(folder+"peel.gdshader")
            for slot in ["rubble_color","rubble_normal","lime_color","lime_normal","wear"]:
                mat.set_shader_parameter(slot,load(folder+"maps/"+slot+".png"))
            mat.set_shader_parameter("stone_height",load(folder+"maps/rubble_height.png"))
            materials[name] = mat
            continue
        if key == "sign":
            mat.shader = Shader.new()
            mat.shader.code = SIGN
            mat.set_shader_parameter("motif",load(folder + "maps/sign.png"))
            materials[name] = mat
            continue
        if key == "foliage":
            if leaves(folder + "maps/foliage.bin", mat):
                materials[name] = mat
            continue
        if key == "water":
            mat.shader = Shader.new()
            mat.shader.code = WATER
            mat.set_shader_parameter("weather", load(folder + "maps/wear.png"))
            mat.set_shader_parameter("tint", Vector3(data[1][0], data[1][1], data[1][2]))
            materials[name] = mat
            continue
        var spec: Array = palette.maps[key]
        if key == "earth":
            mat.shader = Shader.new()
            mat.shader.code = "#define EARTH\n" + SURFACE.code
        else:
            mat.shader = SURFACE if key == "tile" else standard
        mat.set_shader_parameter("period", Vector2(spec[2], spec[3]))
        mat.set_shader_parameter("pigment", load(folder + "maps/%s_color.png" % key))
        mat.set_shader_parameter("relief", load(folder + "maps/%s_normal.png" % key))
        mat.set_shader_parameter("weather", load(folder + "maps/wear.png"))
        mat.set_shader_parameter("tint", Vector3(data[1][0], data[1][1], data[1][2]))
        mat.set_shader_parameter("metal", float(data[2]))
        mat.set_shader_parameter("vary", float(data[3]))
        mat.set_shader_parameter("lime", 1.0 if key == "lime" else 0.0)
        mat.set_shader_parameter("silver",1.0 if key == "silver" else 0.0)
        if key == "lime":
            mat.set_shader_parameter("bare_clay", load(folder + "maps/clay_color.png"))
            mat.set_shader_parameter("clay_relief", load(folder + "maps/clay_normal.png"))
        if key == "tile":
            mat.set_shader_parameter("tile", 1.0)
        if key == "sackcloth":
            mat.set_shader_parameter("kind", 9)
        elif key == "splitwood":
            mat.set_shader_parameter("kind", 10)
        elif key == "ashlar":
            mat.set_shader_parameter("kind", 8)
            mat.set_shader_parameter("alternate", load(folder + "maps/limestone_color.png"))
            mat.set_shader_parameter("alternate_normal", load(folder + "maps/limestone_normal.png"))
        elif key in ["limestone", "rubble"]:
            mat.set_shader_parameter("kind", 7)
        if name == "MAT_Shingle":
            mat.set_shader_parameter("kind", 5)
        elif key in ["oak","silver","board"]:
            mat.set_shader_parameter("kind",1)
            mat.set_shader_parameter("oak", key != "board")
            mat.set_shader_parameter("crosscut",load(folder + "maps/sign.png"))
        elif key in ["lime", "clay"]:
            mat.set_shader_parameter("kind", 4)
            mat.set_shader_parameter("alternate", load(folder + "maps/%s_fine_color.png" % key))
            mat.set_shader_parameter("alternate_normal", load(folder + "maps/%s_fine_normal.png" % key))
        elif key == "glass":
            mat.set_shader_parameter("kind",3)
        elif key == "iron":
            mat.set_shader_parameter("kind",6)
        materials[name] = mat


# Connected islands of one surface: a parent table for leader().
func islands(arrays: Array) -> PackedInt32Array:
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var parent := PackedInt32Array()
    var first := {}
    # Reconnect corners duplicated at UV, normal and Wear seams.
    for i in vertices.size():
        parent.append(first.get_or_add(vertices[i], i))
    var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
    for i in range(0, vertices.size() if idx.is_empty() else idx.size(), 3):
        var a := leader(parent, i if idx.is_empty() else idx[i])
        for j in [i+1, i+2]:
            parent[leader(parent, j if idx.is_empty() else idx[j])] = a
    return parent


# A ring or pull: round, hand sized and open in the middle. Plates are not.
func is_loop(box: AABB, vertices: PackedVector3Array, corners: Array) -> bool:
    var thin := box.size.min_axis_index()
    var u := (thin+1)%3
    var v := (thin+2)%3
    var wide := maxf(box.size[u], box.size[v])
    if wide > .25 or minf(box.size[u], box.size[v]) < maxf(.06, .75*wide):
        return false
    var middle := Vector2(box.get_center()[u], box.get_center()[v])
    for i in range(0, corners.size(), 3):
        var a := Vector2(vertices[corners[i]][u], vertices[corners[i]][v])
        var b := Vector2(vertices[corners[i+1]][u], vertices[corners[i+1]][v])
        var c := Vector2(vertices[corners[i+2]][u], vertices[corners[i+2]][v])
        if absf((b-a).cross(c-a)) > 1e-6 and Geometry2D.point_is_inside_triangle(middle,a,b,c):
            return false
    return true


# Iron keeps one shared material. Each mesh appends two bytes per vertex to one
# table: height above the lower edge (255 for nails) and a rubbed ring.
var iron_starts := {}
var iron_table := PackedByteArray()


func iron_start(mesh: Mesh, surface: int) -> int:
    var key := [mesh.get_instance_id(), surface]
    if iron_starts.has(key):
        return iron_starts[key]
    var arrays := mesh.surface_get_arrays(surface)
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var colors: PackedColorArray = arrays[Mesh.ARRAY_COLOR]
    var parent := islands(arrays)
    var boxes := {}
    var corners := {}
    var painted := false
    for i in vertices.size():
        var root := leader(parent, i)
        boxes[root] = (boxes[root] as AABB).expand(vertices[i]) if boxes.has(root) else AABB(vertices[i], Vector3.ZERO)
        corners[root] = []
        # All zero means nobody painted Wear, not a rubbed piece.
        painted = painted or colors[i].a > .1
    var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
    for i in vertices.size() if idx.is_empty() else idx.size():
        var at := i if idx.is_empty() else idx[i]
        corners[leader(parent, at)].append(at)
    var loops := {}
    for root: int in boxes:
        loops[root] = painted and is_loop(boxes[root], vertices, corners[root])
    var start := iron_table.size()/2
    iron_table.resize(iron_table.size() + vertices.size()*2)
    for i in vertices.size():
        var root := leader(parent, i)
        var size := (boxes[root] as AABB).size
        var nail := maxf(size.x, maxf(size.y, size.z)) < .045
        var height := vertices[i].y - (boxes[root] as AABB).position.y
        iron_table[(start+i)*2] = 255 if nail else clampi(roundi(height*500.), 0, 254)
        iron_table[(start+i)*2+1] = 255 if loops[root] else 0
    iron_starts[key] = start
    var rows := ceili(iron_table.size()/512.0)
    var data := iron_table.duplicate()
    data.resize(rows*512)
    var image := Image.create_from_data(256, rows, false, Image.FORMAT_RG8, data)
    materials["MAT_Iron"].set_shader_parameter("islands", ImageTexture.create_from_image(image))
    return start


# One stable seed per connected island, indexed by VERTEX_ID. The GLB stays shared.
var panel_materials := {}


func leader(parent: PackedInt32Array, i: int) -> int:
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


# The facade faces local +Z, the threshold is at zero. Detect a genuine
# step between two plaster planes, not a window surround or a lone patch.
func plaster_shelter(vertices: PackedVector3Array, normals: PackedVector3Array,
        parent: PackedInt32Array) -> Vector4:
    var fields := {}
    var upper := INF
    var lower := -INF
    var depth := 0.
    var apex := 0.
    var half_width := 0.
    var front := PackedVector3Array()
    for i in vertices.size():
        var v := vertices[i]
        if normals[i].z < .85 or v.z < -.06 or v.z > .40:
            continue
        # A continuous masonry coat or a torn reveal cannot locate a timber gable.
        var root := leader(parent,i)
        var point := Vector2(v.x,v.y)
        var box := (fields.get(root,Rect2(point,Vector2.ZERO)) as Rect2).expand(point)
        fields[root] = box
        if box.get_area() > 16.:
            return Vector4.ZERO
        front.append(v)
        apex = maxf(apex,v.y)
        half_width = maxf(half_width,absf(v.x))
        if v.z > .06 and v.y > 2.45 and v.y < 4.5:
            upper = minf(upper,v.y)
            depth = maxf(depth,v.z)
    if fields.size() < 6 or half_width < 1. or apex < 4.:
        return Vector4.ZERO
    var pitch := INF
    for v in front:
        if v.z < .05 and v.y < upper-.08:
            lower = maxf(lower,v.y)
        if absf(v.x) > .5*half_width:
            pitch = minf(pitch,(apex-v.y)/absf(v.x))
    if lower < 1.9 or upper-lower > 1.:
        lower = 0.
        depth = 0.
    if pitch > 2.4:
        apex = 0.
        pitch = 0.
    return Vector4(lower,depth,apex,pitch)


# Rank connected front fields by their existing stable seed. Skip narrow
# strips and merged walls. A shared hash would mark several islands at once.
func repair_ids(vertices: PackedVector3Array, bounds: Dictionary, normals: PackedVector3Array) -> Vector3:
    var counts := {}
    for root: int in bounds:
        var seed := hash(vertices[root]) & 65535
        counts[seed] = counts.get(seed,0)+1
    var candidates: Array[int] = []
    for root: int in bounds:
        var box: Rect2 = bounds[root]
        var seed := hash(vertices[root]) & 65535
        if normals[root].z < .8 or vertices[root].z < -.05 or box.size.x < .32 or box.size.y < .28:
            continue
        if counts[seed] == 1 and box.get_area() < 3.2:
            candidates.append(seed)
    candidates.sort()
    var ids := Vector3(-1.,-1.,-1.)
    for i in mini(3,candidates.size()):
        ids[i] = candidates[i]
    return ids


func panel_material(mesh: Mesh, surface: int, base: ShaderMaterial) -> ShaderMaterial:
    var key := [mesh.get_instance_id(), surface, base.resource_name]
    if panel_materials.has(key):
        return panel_materials[key]
    var arrays := mesh.surface_get_arrays(surface)
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var parent := islands(arrays)
    var rows := ceili(vertices.size()/256.0)
    var data := PackedByteArray()
    # RG are the original seed. BA locate the corner within its field, so
    # a repair can follow the timber instead of repeating at each UV seam.
    var bounds := {}
    for i in vertices.size():
        var root := leader(parent, i)
        var v := vertices[i]
        var point := Vector2(v.x-v.z, v.y)
        bounds[root] = (bounds.get(root, Rect2(point, Vector2.ZERO)) as Rect2).expand(point)
    data.resize(256*rows*4)
    for i in vertices.size():
        var root := leader(parent, i)
        var box: Rect2 = bounds[root]
        var v := vertices[i]
        var uv := (Vector2(v.x-v.z, v.y)-box.position)/box.size.max(Vector2(.001,.001))
        data.encode_u16(i*4, hash(vertices[root]) & 65535)
        data[i*4+2] = clampi(roundi(255.*uv.x),0,255)
        data[i*4+3] = clampi(roundi(255.*uv.y),0,255)
    var ids := Image.create_from_data(256, rows, false, Image.FORMAT_RGBA8, data)
    var mat := base.duplicate() as ShaderMaterial
    mat.resource_name = base.resource_name
    mat.set_shader_parameter("islands", ImageTexture.create_from_image(ids))
    mat.set_shader_parameter("has_islands", true)
    if base.get_shader_parameter("lime") > .5:
        mat.set_shader_parameter("repair_ids",repair_ids(vertices,bounds,arrays[Mesh.ARRAY_NORMAL]))
        mat.set_shader_parameter("shelter",plaster_shelter(vertices,arrays[Mesh.ARRAY_NORMAL],parent))
    panel_materials[key] = mat
    return mat


# The main slope usually consists of two large triangles. Ignore the ridge,
# dormers and individually modelled tile ends when locating its lower edge.
var eaves := {}


func roof_profile(mesh: Mesh, surface: int) -> Vector3:
    var key := [mesh.get_instance_id(), surface]
    if eaves.has(key):
        return eaves[key]
    var arrays := mesh.surface_get_arrays(surface)
    var v: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var ix: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
    var largest := 0.0
    var ridge := -1000.0
    var bottom := -1000.0
    var rows := {}
    for i in range(0, v.size() if ix.is_empty() else ix.size(), 3):
        var a := v[i if ix.is_empty() else ix[i]]
        var b := v[i+1 if ix.is_empty() else ix[i+1]]
        var c := v[i+2 if ix.is_empty() else ix[i+2]]
        var n := (c-a).cross(b-a)
        # Rows modelled as long narrow ledges sometimes have a different
        # pitch from the image. Detect a regular series by its upper edges.
        var height := maxf(a.y, maxf(b.y, c.y))
        ridge = maxf(ridge, height)
        var rise := height - minf(a.y, minf(b.y, c.y))
        if n.y > 0.0 and rise > .06 and rise < .24 and n.length_squared() > .36:
            rows[roundi(height*1000.)] = true
        if n.length_squared() <= largest or n.y <= 0.0 or n.y > .95*n.length():
            continue
        largest = n.length_squared()
        bottom = minf(a.y, minf(b.y, c.y))
    var profile := Vector3(bottom, ridge, 0.)
    var edges := rows.keys()
    edges.sort()
    var heights: Array[int] = []
    for edge: int in edges:
        # The two sides can differ in height by a few millimetres.
        if heights.is_empty() or edge-heights.back() > 15:
            heights.append(edge)
    if heights.size() >= 10:
        var step := float(heights.back()-heights.front())/(heights.size()-1)
        if step >= 80. and step <= 220.:
            profile.y = heights.back()*.001
            profile.z = 1000./step
            for i in heights.size():
                if absf(heights[i]-heights.front()-step*i) > 3.:
                    profile.z = 0.
                    break
    eaves[key] = profile
    return profile


# D45. Fictional last tiling years by asset, only for roofs without a passport.
# No dates for frames or plaster are inferred from these.
const TILE_YEAR := {
    "Johannes": 1458, "Chor": 1469, "TurmAnna": 1465, "Dominikaner": 1461,
    "Spital": 1458, "Friedhofskapelle": 1456, "Wolfgang": 1510,
    "SchlossReturn0": 1471, "SchlossSoutheast": 1466, "SchlossWalk": 1480,
    "Pfaffenmuehle": 1481, "Thorhaeuslein": 1472, "Marktbrunnen": 1485,
    "Hadertor": 1469, "OberesTor": 1454, "Burggassentor": 1468, "Muehlwehrtor": 1463,
    "Keeper": 1485, "WestWache": 1477, "Tower01": 1467, "Tower02": 1457,
    "Tower03": 1462, "Tower04": 1471, "Tower05": 1463, "Tower06": 1469,
    "Tower07": 1466, "Tower08": 1457, "Tower09": 1465, "Tower10": 1454,
    "Tower11": 1472, "Tower12": 1468, "Tower13": 1460, "Tower14": 1459,
    "Tower15": 1470, "Tower16": 1466, "Tower17": 1469, "Tower18": 1461, "Tower19": 1471,
    "CurtainWest": 1466, "AueRain": 1475, "BurgGraben": 1479, "BurgHof": 1462,
    "BurgSued": 1469, "GerberRain": 1468, "GrabenRain": 1465, "HofRain": 1471,
    "CurtainEast": 1460, "OberOst": 1463, "OberWest": 1473, "SanzenNord": 1469,
    "SanzenSued": 1462, "SchottenNord": 1477, "SchottenSued": 1470, "TauberRain": 1468,
    "WestNord": 1476, "WestSued": 1466, "CurtainTower": 1462,
    "GardenArch": 1470, "YardWall": 1466, "WinkelA17": 1469, "WinkelW02": 1483,
    "WinkelW04": 1463, "WinkelW09": 1469, "WinkelW10": 1491, "WinkelW12": 1468,
    "WinkelW13": 1455, "WinkelW22": 1474, "WinkelW39": 1481, "WinkelW65": 1465,
}
var tile_materials := {}


# Share the main profile for individual lips and small pieces. A separate
# pitched roof has its own summit even if exported in the same surface.
func tile_material(inst: MeshInstance3D, slot: int, base: ShaderMaterial) -> ShaderMaterial:
    var asset := String(inst.name).trim_prefix("SM_").get_slice("_",0)
    var year := int(TILE_YEAR.get(asset,0))
    var key := [inst.mesh.get_instance_id(),slot,year]
    if tile_materials.has(key):
        return tile_materials[key]
    var arrays := inst.mesh.surface_get_arrays(slot)
    var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
    var parent := islands(arrays)
    var bounds := {}
    for i in vertices.size():
        var root := leader(parent,i)
        var v := vertices[i]
        bounds[root] = (bounds.get(root,AABB(v,Vector3.ZERO)) as AABB).expand(v)
    var peak := roof_profile(inst.mesh,slot).y
    var extra := {}
    for id: int in bounds:
        var box: AABB = bounds[id]
        if box.size.y > .45 and maxf(box.size.x,box.size.z) > .9 and box.end.y < peak-.08:
            extra[id] = box.end.y
    if extra.is_empty() and not year:
        tile_materials[key] = base
        return base
    var mat := base.duplicate() as ShaderMaterial
    mat.resource_name = base.resource_name
    if year:
        mat.set_shader_parameter("tile_age",clampf((1513.-year)/55.,0.,1.))
        if asset == "Spital":
            mat.set_shader_parameter("tile_from_wear",true)
    if not extra.is_empty():
        var table := Image.create(256,ceili(vertices.size()/256.),false,Image.FORMAT_RF)
        for i in vertices.size():
            table.set_pixel(i%256,i/256,Color(extra.get(leader(parent,i),peak),0,0))
        mat.set_shader_parameter("islands",ImageTexture.create_from_image(table))
        mat.set_shader_parameter("has_islands",true)
    tile_materials[key] = mat
    return mat


# A broad door leaf or counter may be a single quad even in the oak slot.
# Keep beams, narrow staves, end grain and non-rectangular faces intact.
var plank_cache := {}


func plank_material(mesh: Mesh, slot: int, source: ShaderMaterial) -> ShaderMaterial:
    var key := [mesh.get_instance_id(),slot,source.resource_name]
    if plank_cache.has(key):
        return plank_cache[key]
    plank_cache[key] = source
    var a := mesh.surface_get_arrays(slot)
    if a[Mesh.ARRAY_TEX_UV] == null or a[Mesh.ARRAY_INDEX] == null:
        return source
    var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
    var pos: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
    var idx: PackedInt32Array = a[Mesh.ARRAY_INDEX]
    var quads := {}
    var rails := {}
    var thin := {}
    for i in range(0,idx.size(),3):
        var x := idx[i]
        var y := idx[i+1]
        var z := idx[i+2]
        var lo := uv[x].min(uv[y]).min(uv[z])
        var hi := uv[x].max(uv[y]).max(uv[z])
        var span := hi-lo
        if span.x < .38:
            continue
        if span.y >= .04 and span.y <= .22:
            # Index transverse strips by their plane, once per rectangle.
            var rail := AABB(pos[x],Vector3.ZERO).expand(pos[y]).expand(pos[z])
            var normal := rail.size.min_axis_index()
            if rail.size[normal] < .005:
                var bin := Vector2i(normal,floori(rail.position[normal]*4.))
                rails.get_or_add(bin,{})[rail] = true
        # A long side face of a real plank is 18–80 mm deep. Match its edge
        # by position across split normals. An oak post has no such side.
        if span.y < .15:
            if span.y >= .018 and span.y <= .08:
                if is_equal_approx(uv[x].y,uv[y].y):
                    thin[pos[x]+pos[y]] = true
                elif is_equal_approx(uv[x].y,uv[z].y):
                    thin[pos[x]+pos[z]] = true
                elif is_equal_approx(uv[y].y,uv[z].y):
                    thin[pos[y]+pos[z]] = true
            continue
        var mid := (lo+hi)*.5
        var diagonal := (uv[x]-mid).abs()
        if not (diagonal.is_equal_approx((uv[y]-mid).abs()) and diagonal.is_equal_approx((uv[z]-mid).abs())):
            continue
        # Both triangles must share the same diagonal, in metres on the mesh.
        if (uv[x]-uv[y]).abs().is_equal_approx(span):
            var swap := y
            y = z
            z = swap
        elif (uv[y]-uv[z]).abs().is_equal_approx(span):
            var swap := x
            x = y
            y = swap
        if absf(pos[x].distance_to(pos[z])-span.length()) > .008:
            continue
        var edge := Vector2i(mini(x,z),maxi(x,z))
        if not quads.has(edge):
            quads[edge] = [x,y,z]
        else:
            quads[edge].append(y)
    var table: Image
    for ids: Array in quads.values():
        if ids.size()!=4:
            continue
        var x: int = ids[0]
        var z: int = ids[2]
        var u: int = ids[1] if is_equal_approx(uv[ids[1]].y,uv[x].y) else ids[3]
        var width := absf(uv[z].y-uv[x].y)
        if width < .60 and source.resource_name != "MAT_Board" and not thin.has(pos[x]+pos[u]):
            # A beam is never split into boards. Negative width marks UV end
            # coordinates so that existing checks concentrate near sawn ends.
            if source.resource_name == "MAT_Oak_Old":
                if not table:
                    table = Image.create(256,ceili(uv.size()/256.),false,Image.FORMAT_RGBAF)
                for id: int in ids:
                    table.set_pixel(id%256,id/256,Color(0.,-1.,uv[x].x,uv[z].x))
            continue
        var along := (pos[u]-pos[x]).normalized()
        var axis := along.abs().max_axis_index()
        var ends := Vector2(-100.,-100.)
        var bounds := AABB(pos[x],Vector3.ZERO).expand(pos[z])
        # Nail only where a transverse member meets this face near its end.
        if absf(along[axis]) > .999:
            var across := bounds.size.max_axis_index()
            if across == axis:
                var other := bounds.size
                other[axis] = 0.
                across = other.max_axis_index()
            var contact := bounds.grow(.082)
            var normal := 3-axis-across
            for b in range(floori(contact.position[normal]*4.),floori(contact.end[normal]*4.)+1):
                for rail: AABB in rails.get(Vector2i(normal,b),{}):
                    if rail.size[axis] < .04 or rail.size[axis] > .22 or rail.size[across] < bounds.size[across]*.85:
                        continue
                    if not rail.intersects(contact) or absf(rail.get_center()[across]-bounds.get_center()[across]) > (rail.size[across]-bounds.size[across])*.5+.09:
                        continue
                    var at := uv[x].x + (rail.get_center()-pos[x]).dot(along)*signf(uv[u].x-uv[x].x)
                    if at >= minf(uv[x].x,uv[z].x)+.02 and at <= maxf(uv[x].x,uv[z].x)-.02:
                        if ends.x < -90. or at < ends.x: ends.x = at
                        if at > ends.y: ends.y = at
        if not table:
            table = Image.create(256,ceili(uv.size()/256.),false,Image.FORMAT_RGBAF)
        var record := Color(minf(uv[x].y,uv[z].y),width,ends.x,ends.y)
        for id: int in ids:
            table.set_pixel(id%256,id/256,record)
    if table:
        var mat := source.duplicate() as ShaderMaterial
        mat.resource_name = source.resource_name
        mat.set_shader_parameter("planks",ImageTexture.create_from_image(table))
        mat.set_shader_parameter("has_planks",true)
        plank_cache[key] = mat
    return plank_cache[key]


func dress(root: Node, tone: float, floor_height: float, flow_speed := 0.25, oak_finish := "natural") -> int:
    if not OAK_FINISH.has(oak_finish):
        push_error("Unknown oak finish: %s" % oak_finish)
        return -1
    var total := 0
    if root is MeshInstance3D:
        var inst := root as MeshInstance3D
        for i in inst.mesh.get_surface_count():
            var slot := inst.mesh.surface_get_material(i)
            if slot == null or not materials.has(slot.resource_name):
                push_error("Unknown material: %s surface %s" % [inst.name, i])
                return -1
            if (inst.mesh.surface_get_format(i) & Mesh.ARRAY_FORMAT_COLOR) == 0:
                push_error("Missing Wear: %s" % inst.name)
                return -1
            var mat := materials[slot.resource_name]
            if slot.resource_name in ["MAT_Lime", "MAT_Clay"]:
                mat = panel_material(inst.mesh, i, mat)
            if slot.resource_name in ["MAT_Oak_Old","MAT_Oak_Fresh","MAT_Board"]:
                mat = plank_material(inst.mesh,i,mat)
            if slot.resource_name == "MAT_Tile":
                mat = tile_material(inst,i,mat)
            inst.set_surface_override_material(i, mat)
            if slot.resource_name in ["MAT_Tile", "MAT_Shingle"]:
                inst.set_instance_shader_parameter("roof_profile", roof_profile(inst.mesh, i))
            if slot.resource_name in ["MAT_Oak_Old", "MAT_Oak_Fresh"]:
                inst.set_instance_shader_parameter("oak_finish", OAK_FINISH[oak_finish])
            if slot.resource_name == "MAT_Iron":
                inst.set_instance_shader_parameter("iron_base", iron_start(inst.mesh, i))
            if slot.resource_name == "MAT_Water":
                inst.set_instance_shader_parameter("flow_speed", flow_speed)
            total += 1
        inst.set_instance_shader_parameter("house_tone", clampf(tone, -1.0, 1.0))
        inst.set_instance_shader_parameter("floor_y", floor_height)
    for child in root.get_children():
        var count := dress(child, tone, floor_height, flow_speed, oak_finish)
        if count < 0:
            return -1
        total += count
    return total


## Opt in for long ground strips and large walls. Unchanged UV scale, no new textures.
func break_repeats(enabled := true) -> void:
    for key in ["MAT_Earth", "MAT_Grass", "MAT_Rubble","MAT_Cobble"]:
        var mode := 2 if key == "MAT_Rubble" else 1
        materials[key].set_shader_parameter("patches", mode if enabled else 0)


## Optional after dress(). One passport per building, shared by all LODs.
## A zero strength clears the trial without touching Wear or the chosen oak finish.
func house_age(root: Node, plot: Dictionary, strength: float) -> void:
    var years: Dictionary = plot.years
    var poor: bool = plot.means == 0
    var bare: bool = poor and plot.trade in ["brooms", "timber"]
    var offset := (float(int(plot.get("seed", 0)) % 101) - 50.0) * 0.0006
    var ages := Vector4(
        clampf((1513.0 - years.frame) / 60.0, 0, 1),
        clampf((1513.0 - years.roof) / 55.0, 0, 1),
        clampf((1513.0 - years.alteration) / 24.0, 0, 1),
        clampf(strength, 0, 1))
    # Whitewashing need not coincide with replacing the doors or shutters.
    var wash := clampf((1513.0-years.get("lime",years.alteration))/24.0,0.,1.)
    # Доля открытой глины на тыльной стороне. Затёртая обмазка приглушает борозды.
    var rear_daub := clampf(float(plot.get("rear_daub", float(poor))), 0., 1.)
    var finish := Vector3(float(bare), rear_daub, offset)
    for part in root.find_children("*", "MeshInstance3D", true, false):
        part.set_instance_shader_parameter("building_age", ages)
        part.set_instance_shader_parameter("lime_age",wash)
        part.set_instance_shader_parameter("render_finish", finish)
        if plot.get("mixed_joinery", false):
            mark_joinery(part)


## Some merged shells put the door, shutters and structural timber in a single
## oak surface. Identify upright planks by their thin section, even when swung.
var joinery_materials := {}


func mark_joinery(part: MeshInstance3D) -> void:
    var mesh := part.mesh
    var slot := -1
    for i in mesh.get_surface_count():
        if mesh.surface_get_material(i).resource_name == "MAT_Oak_Old":
            slot = i
    if slot < 0:
        return
    var key := [mesh.get_instance_id(), slot]
    if not joinery_materials.has(key):
        var arrays := mesh.surface_get_arrays(slot)
        var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
        var parent := islands(arrays)
        var groups := {}
        for i in vertices.size():
            var root := leader(parent,i)
            if not groups.has(root):
                groups[root] = PackedInt32Array()
            groups[root].append(i)
        var data := PackedByteArray()
        var rows := ceili(vertices.size()/256.)
        data.resize(256*rows)
        for group: PackedInt32Array in groups.values():
            var low := vertices[group[0]]
            var high := low
            var points := PackedVector2Array()
            for i in group:
                var v := vertices[i]
                low = low.min(v)
                high = high.max(v)
                points.append(Vector2(v.x,v.z))
            if high.y-low.y < .45 or high.z-low.z > .45 or high.x-low.x > 1.3:
                continue
            var hull := Geometry2D.convex_hull(points)
            var thickness := INF
            for i in range(1,hull.size()):
                var axis := (hull[i]-hull[i-1]).orthogonal().normalized()
                var start := INF
                var end := -INF
                for p in hull:
                    start = minf(start,axis.dot(p))
                    end = maxf(end,axis.dot(p))
                thickness = minf(thickness,end-start)
            if thickness >= .025 and thickness <= .056:
                for i in group:
                    data[i] = 255
        var mat := plank_material(mesh,slot,materials["MAT_Oak_Old"]).duplicate() as ShaderMaterial
        var image := Image.create_from_data(256, rows, false, Image.FORMAT_R8, data)
        mat.set_shader_parameter("islands", ImageTexture.create_from_image(image))
        mat.set_shader_parameter("has_islands", true)
        joinery_materials[key] = mat
    part.set_surface_override_material(slot,joinery_materials[key])


# Only the base soil is split by the ditch mask. Preserve all road and courtyard slots.
func fields(ground: MeshInstance3D) -> void:
    var earth := ground.material_override as StandardMaterial3D
    if not earth or not earth.albedo_texture:
        return
    var folder := (get_script() as Script).resource_path.get_base_dir()
    var mat := ShaderMaterial.new()
    mat.shader = Shader.new()
    mat.shader.code = """shader_type spatial;
uniform bool ditch;
uniform sampler2D plots : repeat_disable, filter_linear_mipmap;
uniform sampler2D earth : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D meadow : source_color, repeat_enable, filter_linear_mipmap;
uniform sampler2D weather : repeat_enable, filter_linear_mipmap;
uniform vec4 tint : source_color;
varying vec3 plan;
varying vec3 weight;
void vertex() {
    plan = (MODEL_MATRIX*vec4(VERTEX,1.)).xyz;
    weight = abs(MODEL_NORMAL_MATRIX*NORMAL);
    weight /= dot(weight,vec3(1.));
}
void fragment() {
    vec2 p = plan.xz;
    vec4 patch = texture(plots,(p+vec2(500.,780.))/1200.,-1.3);
    vec3 soil = vec3(0.);
    if (ditch || patch.a < 1.) {
        vec3 q = plan*vec3(.45,-.45,.45);
        soil = tint.rgb*(texture(earth,q.xy).rgb*weight.z + texture(earth,q.xz).rgb*weight.y
            + texture(earth,q.zy*vec2(-1.,1.)).rgb*weight.x);
    }
    if (ditch || patch.a > .67) {
        vec2 wet = texture(weather,p/49.).rb-.5;
        vec2 detail = texture(weather,p/7.).br-.5;
        vec3 grass = texture(meadow,p*.5+.09*detail).rgb;
        vec3 hue = vec3(.51,.68,.94)+wet.x*vec3(.31,.18,.12);
        hue = mix(hue,vec3(2.38,1.51,1.30),patch.r);
        hue = mix(hue,vec3(.84,.47,1.12),patch.g);
        hue = mix(hue,vec3(.17,.39,.61),patch.b);
        vec3 field = grass*hue*(.86+.44*wet.y+.33*detail.x);
        if (ditch) {
            float side = abs(patch.a-.5)*2.;
            float margin = side+.22*detail.x+.19*wet.y;
            vec3 rush = grass*mix(vec3(.20,.45,.58),vec3(.51,.68,.94),smoothstep(.36,1.,side));
            soil = mix(soil*vec3(.60,.62,.56),rush*(.86+.44*wet.y+.33*detail.x),smoothstep(.16,.42,margin));
        } else {
            soil = mix(soil,field,smoothstep(.67,.97,patch.a));
        }
    }
    ALBEDO = soil;
    ROUGHNESS = 1.;
}"""
    mat.set_shader_parameter("earth",earth.albedo_texture)
    mat.set_shader_parameter("tint",earth.albedo_color)
    for pair in [["plots","fields"],["weather","wear"],["meadow","grass_color"]]:
        mat.set_shader_parameter(pair[0],load(folder+"/maps/"+pair[1]+".png"))
    var bank := mat.duplicate() as ShaderMaterial
    bank.set_shader_parameter("ditch",true)
    var cover := {"M_Boden":mat,"M_Graben":bank}
    for i in ground.mesh.get_surface_count():
        var base := ground.mesh.surface_get_material(i)
        ground.set_surface_override_material(i,cover.get(base.resource_name,earth))
    ground.material_override = null


# Scatter rows cannot claim placeholders. Remove only the matching garden slots.
func orchards(town: Node3D, roots: Dictionary) -> void:
    for j in 3:
        var key: String = "orchard_" + ["a","b","c"][j]
        if not roots.has(key):
            continue
        var root: Node3D = roots[key]
        var groups := root.find_children("*","MultiMeshInstance3D",true,false)
        if groups.is_empty():
            continue
        for group: MultiMeshInstance3D in groups:
            group.set_instance_shader_parameter("orchard_tone",.37 if j==1 else -.55)
        for garden in [0,1,2,3]:
            # Старые ведомости ещё не содержат северного сада.
            if garden==2 and not groups.any(func(g): return g.multimesh.get_instance_transform(0).origin.z < -290.):
                continue
            for stem in ["Krone","Stamm"]:
                retire_orchard_part(town,"SM_%s_%d_%d"%[stem,garden,j])
    for garden in 4:
        var key := "orchard_fence_%d"%garden
        if roots.has(key) and roots[key].get_child_count()>0:
            retire_orchard_part(town,"SM_Garten_%d"%garden)
    for id: String in roots:
        if id.begins_with("orchard_"):
            orchard_ranges(id,roots[id])
    # The existing apple trees in the neighbouring plot share the view from
    # Burggassentor. Keep the batches inside the walls unchanged.
    for id in ["gruen_applea","gruen_appleb","gruen_applec"]:
        if roots.has(id):
            for batch: MultiMeshInstance3D in roots[id].find_children("*","MultiMeshInstance3D",true,false):
                var point := batch.multimesh.get_instance_transform(0).origin
                if point.x > 260. and point.z > 85.:
                    batch.set_instance_shader_parameter("orchard_tone",.37 if id=="gruen_appleb" else -.55)


func retire_orchard_part(town: Node3D, id: String) -> void:
    var part := town.get_node_or_null(id) as MeshInstance3D
    if part:
        part.hide()
        var body := part.get_node_or_null("Solid") as StaticBody3D
        if body:
            body.collision_layer = 0
            body.collision_mask = 0


const FIELD_LEAF := """shader_type spatial;
render_mode cull_disabled, unshaded;
uniform sampler2D foliage : source_color, filter_linear_mipmap, repeat_disable;
uniform bool tuft;
void fragment() {
    vec2 cell = floor(UV*4.)*.25;
    vec4 leaf = texture(foliage,clamp(UV,cell+.016,cell+.234));
    if (leaf.a < .46) discard;
    float grey = dot(leaf.rgb,vec3(.213,.715,.072));
    vec3 hue = tuft ? mix(vec3(.43,.45,.28),vec3(.76,.55,.31),clamp(-3.-UV2.y,0.,1.)) : vec3(.34,.38,.27);
    float light = tuft ? UV2.x : (.89+.29*NORMAL.y);
    ALBEDO = mix(leaf.rgb,vec3(grey),.52)*hue*light + vec3(.015,.018,.012);
}
"""


# У дальнего плетня читаются прутья и колья, торцы и перевязи остаются в ближнем меше.
const FIELD_WOOD := """shader_type spatial;
render_mode unshaded;
void fragment() {
    float light = (.8+.34*NORMAL.y)*UV2.x;
    ALBEDO = vec3(.138,.097,.063)*light;
}
"""


func orchard_ranges(id: String, node: Node3D) -> void:
    var hedge := id=="orchard_fence_1"
    var tuft := id=="orchard_meadow"
    var tree := id in ["orchard_a","orchard_b","orchard_c"]
    var limits := [0.,6.,14.] if tuft else [0.,12.,30.]
    var visited := {}
    var wood := ShaderMaterial.new()
    wood.shader = Shader.new()
    wood.shader.code = FIELD_WOOD
    for batch: MultiMeshInstance3D in node.find_children("*","MultiMeshInstance3D",true,false):
        # Оставить прежнюю дальность у уже принятых яблонь в трёх других садах.
        if tree and batch.multimesh.get_instance_transform(0).origin.z > -290.: continue
        var level: int = batch.get_meta("level")
        batch.visibility_range_begin = limits[level]
        if level<2:
            batch.visibility_range_end = limits[level+1]
        if tuft or level==2:
            batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
        if not (tree or tuft or hedge) and level==2 and id!="orchard_windrow":
            batch.material_override = wood
        var mesh := batch.multimesh.mesh
        if visited.has(mesh) or not (tuft or ((tree or hedge) and level==2)): continue
        visited[mesh]=true
        if tree:
            # scatter делит один Mesh между садами одного сорта на каждом уровне.
            mesh = mesh.duplicate() as Mesh
            batch.multimesh.mesh = mesh
        for i in mesh.get_surface_count():
            var src := mesh.surface_get_material(i) as ShaderMaterial
            if not src or src.resource_name!="MAT_Foliage": continue
            var mat := ShaderMaterial.new()
            mat.shader = Shader.new()
            mat.shader.code = FIELD_LEAF
            mat.set_shader_parameter("foliage",src.get_shader_parameter("foliage"))
            mat.set_shader_parameter("tuft",tuft)
            mesh.surface_set_material(i,mat)
