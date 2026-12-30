shader_type spatial;
#ifdef EARTH
// Grazing sunlight hides the ruts under a broad highlight. Puddles and
// streams have their own water shader. Keep the diffuse and sky response.
render_mode diffuse_burley, specular_disabled;
#else
render_mode diffuse_burley;
#endif

uniform sampler2D pigment : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D relief : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D weather : repeat_enable, filter_linear_mipmap;
uniform sampler2D crosscut : source_color, repeat_disable, filter_linear_mipmap;
uniform sampler2D alternate : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D alternate_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D islands : filter_nearest, repeat_disable;
uniform sampler2D planks : filter_nearest, repeat_disable;
uniform bool has_planks = false;
uniform bool has_islands = false;
varying flat vec4 panel;
// Earth often covers most of the view. Compile out house-only calculations.
#ifdef EARTH
const int kind = 2;
const float tile = 0.;
const bool oak = false;
#else
uniform int kind = 0;
#ifdef NON_TILE
const float tile = 0.;
#else
uniform float tile;
#endif
uniform bool oak = false;
#endif
uniform vec2 period;
uniform vec3 tint;
uniform float metal;
uniform float vary;
uniform float lime;
// Lower render edge below a jetty, projection, gable apex and pitch (local metres).
// Up to three entire lime fields, selected once when dressing the facade.
uniform vec3 repair_ids = vec3(-1.);
varying flat float renewed;
uniform vec4 shelter = vec4(0.);
varying vec2 shelter_gap;
uniform float silver;
uniform int patches = 0;
instance uniform float house_tone = 0.0;
instance uniform float floor_y = 0.0;
instance uniform vec3 roof_profile = vec3(-1000.,0.,0.);
// Start of this mesh in the shared iron table. Without it the metal stays dark.
instance uniform int iron_base = -1;
instance uniform int oak_finish = 0;
// Slots 5 and 6 belong to water. Strength zero keeps the published look.
instance uniform vec4 building_age : instance_index(7) = vec4(0.);
instance uniform float lime_age : instance_index(9) = 0.;
instance uniform vec3 render_finish : instance_index(8) = vec3(0.);
uniform sampler2D bare_clay : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D clay_relief : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
varying vec2 field;
varying flat float rear;
varying vec3 site;
varying vec2 surface_plane;
varying float north;
varying vec3 piece;
// Живая кромка (tools/kanten.py): расстояние по поясу обмазки от дерева (0) в глубину поля (1)
// и метры вдоль кромки. У неразмеченных домов joint = 1, и кайма их не трогает.
varying float joint;
varying float along;
uniform float joint_stain = 1.0;
uniform float joint_gap = 1.0;

uniform float tile_age = -1.;
uniform bool tile_from_wear = false;
// One kiln colour per piece. The texture is eight tiles by twelve courses.
// Hash integer coordinates before wrapping the UVs, including negative rows.
float firing(vec2 cell) {
    vec3 p = fract(cell.xyx * vec3(.1031,.1030,.0973));
    p += dot(p,p.yzx+33.33);
    return fract((p.x+p.y)*p.z);
}

void vertex() {
    shelter_gap = vec2(2.);
    if (lime > .5 && NORMAL.z > .85 && VERTEX.z > -.06) {
        if (VERTEX.z < .05) shelter_gap.x = shelter.x - VERTEX.y;
        shelter_gap.y = shelter.z - abs(VERTEX.x)*shelter.w - VERTEX.y;
    }
    renewed = 0.;
    field = vec2(.5);
    rear = step(.8,-NORMAL.z); // Local +Z faces the street.
    panel = vec4(0.,0.,1.,0.);
    if (oak && oak_finish != 0) {
        // Chamfers face partly out of the wall, partly along it.
        vec3 axis = abs(NORMAL);
        float face = max(axis.x,axis.z);
        panel.x = smoothstep(.16,.42,face)*(1.-smoothstep(.82,.98,face));
    }
    if (oak && has_islands) panel.y = texelFetch(islands,ivec2(VERTEX_ID%256,VERTEX_ID/256),0).r;
    if (kind == 1 && has_planks) {
        vec4 cut = texelFetch(planks,ivec2(VERTEX_ID%256,VERTEX_ID/256),0);
        panel.zw = cut.xy;
        field = cut.zw;
    }
    if (kind == 4) {
        vec2 seed = vec2(.37,.54);
        if (has_islands) {
            vec4 entry = texelFetch(islands,ivec2(VERTEX_ID%256,VERTEX_ID/256),0);
            seed = entry.rg;
            field = entry.ba;
            float id = dot(round(seed*255.),vec2(1.,256.));
            if (id == repair_ids.x || id == repair_ids.y) renewed = 1.;
            if (id == repair_ids.z && lime_age >= .5) renewed = 1.;
        }
        float angle = dot(seed,vec2(23.37,16.91));
        panel = vec4(seed,cos(angle),sin(angle));
    }
    if (tile > .5 || kind == 5) {
        panel = vec4(MODEL_MATRIX[3].xz, 0., 0.);
        if (tile > .5) {
            vec2 house = round(panel.xy*4.);
            panel.z = firing(house+vec2(16.,71.));
            panel.w = firing(house+vec2(95.,11.))-.5;
            float peak = roof_profile.y;
            if (has_islands) peak = texelFetch(islands,ivec2(VERTEX_ID%256,VERTEX_ID/256),0).r;
            field.x = peak-VERTEX.y;
        }
    }
    float iron_height = 1.;
    if (kind == 6 && iron_base >= 0) {
        int id = iron_base + VERTEX_ID;
        panel = vec4(texelFetch(islands,ivec2(id%256,id/256),0).rg,0.,0.);
        iron_height = panel.x*.51;
        panel.x = step(.999,panel.x);
    }
    vec3 world = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
    site = vec3(world.x, -world.z, world.y - floor_y);
    // House axes stay aligned with the two principal walls even after placement.
    // Keep height independent of wall length so rain falls vertically on the side.
    surface_plane = vec2(VERTEX.x - VERTEX.z, -site.z) + MODEL_MATRIX[3].xz;
    if (tile > .5 || kind == 5) {
        surface_plane = vec2(VERTEX.y - roof_profile.x, (roof_profile.y-VERTEX.y)*roof_profile.z);
    }
    if (kind == 6) surface_plane.x = iron_height;
    north = max(0.0, -(MODEL_NORMAL_MATRIX * NORMAL).z);
    // Piece is optional. Blender V2=2+s on a length, 4+s across the grain.
    joint = UV2.x < -.5 ? -UV2.x-1.0 : 1.0;
    along = UV2.x < -.5 ? UV2.y : 0.0;
    float v = 1.0-UV2.y;
    // Exposed oak: a second pair of Piece bands, same grain seed and end cuts.
    if (oak && oak_finish == 0 && ((v >= 6. && v < 7.) || (v >= 8. && v < 9.))) {
        panel.x = -1.;
        v -= 4.;
    }
    bool cut = v >= 4.0 && v < 5.0;
    bool tagged = ((v >= 2.0 && v < 3.0) || cut) && UV2.x >= 0.5 && UV2.x <= 1.5;
    piece = tagged ? vec3(UV2.x,fract(v),cut ? 1.0 : 0.0) : vec3(1.,0.,0.);
}


// Shared, repeatable offsets at the three vertices of a triangular lattice.
// Translate the two maps together so that relief stays on its coloured stone.
vec2 phase(vec2 cell, bool bedded) {
    vec2 h = mod(cell, 257.0);
    h = mod(vec2(53.0*h.x + 113.0*h.y, 37.0*h.x - 71.0*h.y), 257.0);
    vec2 shift = fract((h*h + h.yx*13.0) / 257.0);
    // Keep bed joints at the same height when changing to the next patch.
    return vec2(shift.x, bedded ? 0.0 : shift.y);
}

void cover(vec2 uv, out vec4 paint, out vec3 relief_sample) {
    vec2 dx = dFdx(uv);
    vec2 dy = dFdy(uv);
    if (patches == 0) {
        paint = textureGrad(pigment, uv, dx, dy);
        relief_sample = textureGrad(relief, uv, dx, dy).rgb;
        return;
    }
    bool bedded = patches == 2;
    vec2 plane = uv * (bedded ? vec2(1.7,1.35) : vec2(1.55));
    plane.x += 0.48 * plane.y;
    vec2 cell = floor(plane);
    vec2 f = fract(plane);
    float side = step(1.0, f.x + f.y);
    vec3 w = vec3(abs(1.0-f.x-f.y),abs(f.x-side),abs(f.y-side));
    w *= w;
    w *= w;
    if (bedded) w *= w;
    w /= dot(w,vec3(1.0));
    vec2 a = uv + phase(cell + side, bedded);
    vec2 b = uv + phase(cell + vec2(1,0) + vec2(-side,side), bedded);
    vec2 c = uv + phase(cell + vec2(0,1) + vec2(side,-side), bedded);
    paint = w.x * textureGrad(pigment,a,dx,dy) + w.y * textureGrad(pigment,b,dx,dy)
          + w.z * textureGrad(pigment,c,dx,dy);
    relief_sample = w.x * textureGrad(relief,a,dx,dy).rgb + w.y * textureGrad(relief,b,dx,dy).rgb
                  + w.z * textureGrad(relief,c,dx,dy).rgb;
    // Broad variations in weathering remain visible when the courses reach mip levels.
    vec2 stain = textureLod(weather,uv*period*0.011 + vec2(0.17,0.68),5.0).rb - 0.5;
    paint.rgb *= 1.0 + dot(stain, vec2(0.58, 0.76));
}

// Average neighbouring strips at their shared edge. Coarser groups retain
// changes of timber stock once individual shingle ends are subpixel.
float timber_band(float y, float width, float seed) {
    float bed = y-.5;
    float blend = clamp((fract(bed)-.5)/clamp(width,.01,1.)+.5,0.,1.);
    float a = firing(vec2(floor(bed),seed));
    float b = firing(vec2(floor(bed)+1.,seed));
    return (mix(a,b,blend)-.5)*(1.-smoothstep(.65,1.25,width));
}

// Where the painted joints of each of the twelve courses of tile_color.png stand,
// in tile widths. Measure again after replacing that map.
const float JOINTS[12] = float[12](.516,.039,.508,.016,.508,.023,.523,.023,.539,-.008,.547,.031);

float tile_u(float x, float row, bool wood) {
    return wood ? x + .5*mod(row,2.) : x - JOINTS[int(mod(row,12.))];
}

// Плавный шум с шагом в одну клетку: текстура износа для участков в дециметры слишком мелкая.
float patchy(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    f = f*f*(3.0-2.0*f);
    return mix(mix(firing(i), firing(i+vec2(1.0,0.0)), f.x), mix(firing(i+vec2(0.0,1.0)), firing(i+vec2(1.0,1.0)), f.x), f.y);
}

void fragment() {
    // Undo glTF's flip about V=0.5 *before* converting metres to repeats.
    vec2 st = vec2(UV.x, UV.y - 1.0) / period;
    float seam = 0.;
    float board_tone = 1.;
    if (kind == 1) {
        st *= vec2(1.28,2.14);
        st += vec2(piece.y,fract(piece.y*17.0));
        if (panel.w >= .15 && piece.z < .5) {
            float count = panel.w < .36 ? 1. : max(2.,round(panel.w/.248));
            float width = panel.w/count;
            float v = clamp((UV.y-panel.z)/width,.0,count-.0001);
            float id = floor(v);
            float seed = firing(vec2(id+1.,floor(97.*piece.y)));
            st += vec2(.64,.83)*seed;
            board_tone = .82+.36*seed;
            float px = max(.0004,fwidth(UV.y));
            float edge = min(fract(v),1.-fract(v))*width;
            seam = .83*(1.-smoothstep(.001,.0035+px*.55,edge))*min(1.,.005/px);
            float rail = min(abs(field.x-UV.x),abs(field.y-UV.x));
            float pin = length(vec2(rail,(fract(v)-.46-.18*(seed-.5))*width));
            float aa = max(.0004,fwidth(UV.x)+px);
            seam = max(seam,.9*(1.-smoothstep(.004,.006+aa*.35,pin))*min(1.,.009/aa));
        }
    }
    if (tile > 0.5) st.x += floor(piece.y*8.0)/8.0;
    vec4 paint;
    vec3 relief_sample;

    vec2 wall = vec2(site.x + 0.63*site.y, -site.z - 0.86*site.y);
    vec3 grain;
    vec2 weather_zone = vec2(0.);
    float strength = building_age.w;
    float roof_years = building_age.y;
    if (tile > .5 && strength == 0. && tile_age >= 0.) {
        roof_years = tile_from_wear ? min(tile_age,COLOR.a) : tile_age;
        strength = 1.;
    }

    float replaced = 0.;
    float moss = 0.;
    float fresh = 0.;
    if (tile > .5 || kind == 5) {
        bool wood = kind == 5;
        vec2 course = wood ? (UV-vec2(0.,1.))/vec2(.145,.26) : st*vec2(8.,12.);
        if (roof_profile.z > 0.) {
            course.y = surface_plane.y+.13;
            st.y = course.y/12.;
        }
        vec2 footprint = fwidth(course);
        float visible = 1.-smoothstep(.15,.55,max(footprint.x,footprint.y));
        // Fired pieces stay distinct while a tile still covers about two pixels.
        float piecewise = 1.-smoothstep(.35,.7,max(footprint.x,footprint.y));
        float row = floor(course.y+.08);
        float u = tile_u(course.x,row,wood);
        // Follow the curved lower lip instead of cutting through the tile.
        if (!wood && course.y > row+.92-.24*pow(abs(fract(u)-.5)*2.,3.)) {
            row += 1.;
            u = tile_u(course.x,row,wood);
        }
        vec2 cell = vec2(floor(u),row);
        float kiln = firing(cell+floor(panel.xy*3.))-.5;
        // Half of the houses have no repairs. A broken run stays in one
        // course. Average the rare replacements once tiles become subpixel.
        if (!wood && strength > 0. && panel.z >= .5) {
            vec2 id = cell+floor(panel.xy*3.);
            float spot = firing(id+vec2(17.,91.));
            float run = firing(vec2(floor(id.x*.25),id.y));
            float repair = max(step(.991,spot),step(.978,run)*step(.38,spot));
            replaced = mix(.022,repair,piecewise);
        }
        if (wood) {
            vec2 uv = (UV.yx-vec2(1.,0.))/period;
            vec2 off = vec2(kiln,fract(7.7*kiln));
            paint = textureGrad(pigment,uv+off,dFdx(uv),dFdy(uv));
            relief_sample = textureGrad(relief,uv+off,dFdx(uv),dFdy(uv)).yxz;
            vec2 edge = min(fract(vec2(u,course.y+.08)),1.-fract(vec2(u,course.y+.08)));
            vec2 seam = smoothstep(vec2(0.),vec2(.036,.073)+.4*footprint,edge);
            paint.rgb *= .48+.52*seam.x*seam.y;
        } else {
            // Derivatives must not contain jumps between adjacent pieces. Shift
            // along the course only: joints of another course would not meet.
            vec2 offset = vec2(floor(8.*fract(5.3*kiln))/8.,0.);
            paint = textureGrad(pigment,st+offset,dFdx(st),dFdy(st));
            relief_sample = textureGrad(relief,st+offset,dFdx(st),dFdy(st)).rgb;
        }
        if (wood) {
            paint.rgb *= 1.+kiln*vec3(.46,.34,.26);
            // Filter overlap shadows across the slope independently of the
            // much narrower vertical board joints. Preserve mean coverage.
            float y = course.y+.08;
            float width = max(.001,length(vec2(dFdx(y),dFdy(y))));
            vec2 bounds = y+vec2(-.5,.5)*width;
            vec2 integral = floor(bounds)*.24+min(fract(bounds),vec2(.24));
            float lip = ((integral.y-integral.x)/width-.24)*(1.-smoothstep(.42,.66,width));
            float stock = timber_band(y,width,panel.x)*.35
                        + timber_band(y/3.,width/3.,panel.y)*.55
                        + timber_band(y/5.,width/5.,panel.x+17.)*.45;
            vec3 fibre = textureLod(pigment,vec2(.5),11.).rgb;
            paint.rgb = mix(fibre*.91,paint.rgb,visible);
            paint.rgb *= 1.+stock*(.66+.6*smoothstep(.22,.62,width))-.68*lip*(1.-visible);
        } else {
            paint.rgb *= 1.+kiln*vec3(.84,.72,.61)*piecewise;
            // Shadow under the lower lip of each course, box filtered over the
            // pixel. Mip levels lose the painted line; this one keeps the mean
            // tone and fades only when a course is finer than two pixels.
            float near = 1.-smoothstep(.08,.24,footprint.x);
            float lip = mix(.86,.92-.24*pow(abs(fract(u)-.5)*2.,3.),near);
            float x = course.y-lip;
            // True length, not fwidth: that sum fades oblique slopes too early.
            float width = max(length(vec2(dFdx(course.y),dFdy(course.y))),.001);
            vec2 ends = vec2(x-.5*width,x+.5*width);
            vec2 dark = floor(ends)*.3+min(fract(ends),vec2(.3));
            float cover = mix((dark.y-dark.x)/width,.3,smoothstep(.55,.85,width));
            float depth = mix(.48,.74,smoothstep(.06,.22,width));
            paint.rgb *= 1.-depth*(cover-.3);
            // Courses come from different firings. Box filtered between two
            // neighbours, this still reads where single lips are too fine.
            float bed = course.y+.08-.5;
            float blend = clamp((fract(bed)-.5)/min(width,1.)+.5,0.,1.);
            float batch = mix(firing(vec2(floor(bed),panel.x)),firing(vec2(floor(bed)+1.,panel.x)),blend);
            paint.rgb *= 1.+(batch-.5)*.24*smoothstep(.06,.22,width)*(1.-smoothstep(.8,1.3,width));
        }
        relief_sample.xy = mix(vec2(.5),relief_sample.xy,visible);
        // Keep weather attached to the site, even when the mesh changes.
        vec2 plane = site.xy;
        mat2 turn = mat2(vec2(.8,.6),vec2(-.6,.8));
        vec3 zone = textureLod(weather,plane*.087,5.).rgb;
        grain = mix(texture(weather,turn*plane*.263+.24*zone.rb).rgb,zone,.59);
        float drip = 1.-smoothstep(.05,1.08,abs(surface_plane.x));
        float moisture = .34*north+.44*drip+.82*COLOR.b+.19*COLOR.g;
        if (wood) {
            float ridge = 1.-smoothstep(.05,.84,roof_profile.y-roof_profile.x-surface_plane.x);
            moss = smoothstep(.52,.87,grain.g+.43*moisture+.16*(zone.r-.5)+.19*ridge)*COLOR.a;
        } else {
            // Rise in metres from the drip edge. Age raises the damp front,
            // never the density of colonies. B marks valleys, G chimney runoff.
            float years = mix(COLOR.a,roof_years,strength);
            float runoff = clamp(COLOR.b+.86*COLOR.g,0.,1.);
            float sun = smoothstep(.08,.72,dot((INV_VIEW_MATRIX*vec4(NORMAL,0.)).xyz,
                                               vec3(.452,.0,.892)));
            float rise = (.18+1.57*years)*(.52+.92*north)*(1.-.94*sun);
            rise *= .62+.84*zone.g;
            float height = abs(surface_plane.x);
            float damp = 1.-smoothstep(.42*rise,rise+.06,height);
            damp = max(damp*(1.-sun),smoothstep(.20,.77,runoff));
            float ridge = field.x;
            damp *= smoothstep(.17,.65,ridge);
            // A few adjacent lips share a bed. Break it on individual tiles.
            float bed = firing(floor((cell+floor(panel.xy*3.))/vec2(3.,2.)));
            float fleck = .51*bed+.32*(kiln+.5)+.17*grain.r;
            float pad = smoothstep(.535,.735,fleck);
            float lip = smoothstep(.08,.72,fract(course.y+.08));
            float spots = mix(.16,pad*(.64+.36*lip),visible);
            moss = damp*spots*(1.-replaced);
        }
        fresh = (1.-smoothstep(.06,.32,COLOR.a))*(1.-moisture*.5);
        paint.rgb *= 1.+.38*(zone.b-.5);
    } else if (kind == 4) {
        wall = surface_plane;
        mat2 turn = mat2(panel.zw,vec2(-panel.w,panel.z));
        vec2 a = turn*st + panel.xy;
        // A legacy island can cover several storeys. Bend the sampling axes
        // continuously across it so adjacent bays have different local angles.
        vec2 bend = textureLod(weather,a*.213,6.).rb-.5;
        a += .19*bend;
        // A second, oblique frequency also breaks up a single unpartitioned wall.
        mat2 skew = mat2(vec2(.8,.6),vec2(-.6,.8));
        vec2 b = skew*a*.877 + panel.yx;
        // Combine unrelated swaths before thresholding. A single projected
        // mask otherwise leaves the same outline twice along an 11 m wall.
        vec2 primary = textureLod(weather,wall/vec2(5.83,4.27),5.).rb;
        vec2 secondary = textureLod(weather,skew*wall/vec2(3.21,5.19),5.).br;
        weather_zone = mix(primary,secondary,.55);
        vec2 broad = weather_zone-.5;
        float blend = clamp(.24+.54*panel.x+.81*broad.y,.12,.88);
        paint = mix(texture(pigment,a),texture(alternate,b),blend);
        // LOD meshes merge islands. Keep broad wall colour and damage fixed
        // while individual trowel marks fade before the first mesh switch.
        float detail = 1.-smoothstep(27.,41.,length(VERTEX));
        vec3 mean_pigment = textureLod(pigment,vec2(.5),10.).rgb;
        paint.rgb = mix(mean_pigment,paint.rgb,detail);
        // Age strengthens broad lime mottling without changing the mean tint or fine grain.
        float mottling = 1.+.25*lime*strength*smoothstep(.33,.42,lime_age);
        paint.rgb *= 1.+mottling*dot(broad,vec2(.48,.33))+.085*(panel.y-.5)*detail;
        // Return each tangent-space slope to the original UV basis.
        vec2 n = texture(relief,a).xy-.5;
        vec2 m = (texture(alternate_normal,b).xy-.5)*skew;
        relief_sample = vec3(.5+mix(n,m,blend)*turn*detail,1.);
        // Wall space, independent of panel UV seams, orientation and LOD.
        // Two incommensurate scales, with a slow displacement across the wall.
        vec2 worn = wall + .43*broad;
        grain = mix(texture(weather,worn*.557).rgb,
                    texture(weather,skew*worn*.413).rgb,.42);
    } else {
        if (kind == 7 || kind == 8) {
            // Masonry can turn within one mesh (round towers). Blend in world
            // metres, so a cap or a curved base never samples a single column.
            vec3 face = (INV_VIEW_MATRIX * vec4(NORMAL,0.)).xyz;
            vec3 weight = face*face;
            vec3 p = site*.5;
            grain = weight.x*texture(weather,p.yz).rgb
                  + weight.y*texture(weather,p.xy).rgb
                  + weight.z*texture(weather,p.xz).rgb;
            // G is painted in long rain streaks. Damp joints and paving
            // instead follow broad pores and flecks without a preferred axis.
            grain.g = .34*grain.r+.66*grain.b;
        } else {
            grain = texture(weather,wall*.5).rgb;
        }
        cover(st,paint,relief_sample);
        if (kind == 8) {
            // The ashlar scan carries chisel strokes. Keep them on the faces,
            // soften them with fine stone grain on the exposed upper bed.
            float worn_top = smoothstep(.72,.93,(INV_VIEW_MATRIX * vec4(NORMAL,0.)).y);
            vec4 flecks = texture(alternate, st);
            flecks.rgb *= vec3(1.15,1.09,1.);
            paint = mix(paint,flecks,.86*worn_top);
            relief_sample = mix(relief_sample,texture(alternate_normal,st).rgb,.86*worn_top);
        }
    }
    float low = clamp(1.0 - site.z*1.35, 0.0, 1.0);
    float dirt = clamp(COLOR.r * (0.25 + 1.45*grain.r) * (0.64 + 0.72*low), 0.0, 1.0);
    float soot = clamp(COLOR.g * (0.935 + 0.13*grain.b), 0.0, 1.0);
    float wet = clamp(COLOR.b * (0.21 + 1.48*grain.g) * (1.0 + 0.42*north), 0.0, 1.0);
    float age = clamp(COLOR.a * (0.65 + 0.70*grain.b), 0.0, 1.0);
    if (strength > 0. && tile > .5) {
        // D45. Warm before twenty years, red-brown after forty. Repairs
        // have already weathered a little, even on a newly patched slope.
        float old = smoothstep(20./55.,40./55.,roof_years);
        float wear = old*(1.-.64*replaced);
        age = mix(age,roof_years*(1.-.58*replaced),strength);
        fresh = mix(fresh,1.-wear,strength);
        moss *= wear;
        vec3 fired = mix(vec3(1.16,1.04,.89),vec3(.59,.685,.705),wear);
        fired *= (1.-.17*north*age)*(1.+wear*panel.w*vec3(.32,.23,.17));
        paint.rgb *= mix(vec3(1.),fired,strength);
    }
    float chip = 0.;
    float damp_lime = 0.;

    float wash = lime * clamp(1.0 - 3.1*age, 0.0, 1.0);
    float veil = tile * clamp(.57*age+.56*moss-.13*fresh,0.,1.);
    veil *= 1.-.76*strength;
    vec3 hue = vec3(1.0) + vec3(0.21, 0.10, -0.07)*house_tone*vary;
    // Reduce contrast in the bleached fibre without losing the deep checks.
    vec3 base = mix(paint.rgb, vec3(.092,.070,.055), .312*silver);
    vec3 col = base * tint * hue * piece.x;
    // Unbleached flax and split oak. Retain warm fresh end grain.
    if (kind == 9 || kind == 10) {
        float grey = dot(col,vec3(.213,.715,.072));
        float fade = kind == 9 ? .66 : (.34-.19*piece.z)+.49*age;
        col = mix(col,vec3(grey),fade);
        if (kind == 10) col *= 1.-.29*age;
    }
    float rough = paint.a;
    float streak = grain.g-0.48;
    // Porous fired clay hardly mirrors the sky. At .5 the grazing reflection
    // turned lit slopes pink and shaded ones lilac.
    SPECULAR = tile > .5 ? .18 : .5;
    if (kind == 1) {
        SPECULAR = .21;
        vec3 exterior = (INV_VIEW_MATRIX * vec4(NORMAL,0.)).xyz;
        float shade = 1.-smoothstep(-.2,.38,dot(exterior,vec3(.24475,.84061,.48319)));
        vec3 mean = oak ? mix(vec3(.194,.109,.053),vec3(.088,.066,.052),silver) : vec3(.498,.361,.24);
        float contrast = (oak ? mix(.7,.46,silver) : .61)-.13*shade;
        col = mix(mean*tint*hue*piece.x,col,contrast);
        col *= 1.+.18*streak;
        relief_sample.xy = .5+(relief_sample.xy-.5)*(.68-.21*shade);
        if (piece.z > .5) {
            vec2 cut = vec2(.125,.875) + clamp(vec2(UV.x,UV.y-1.0)*.49,vec2(-.105),vec2(.105));
            vec3 rings = texture(crosscut,cut).rgb;
            col = mix(col,rings*piece.x*hue,.89);
            relief_sample = mix(relief_sample,vec3(.5,.5,1.0),.74);
        }
        if (oak && oak_finish != 0) {
            // Keep grain, piece tone and end rings under the thin pigment.
            float fibre = dot(col,vec3(.3,.55,.15));
            // Pigments mixed 25% toward their linear Rec.709 luminance.
            vec3 stain = oak_finish == 1 ? vec3(3.178274,1.858274,.808274) :
                         oak_finish == 2 ? vec3(1.631273,.468773,.318773) :
                         oak_finish == 3 ? vec3(.14,.125,.11) : vec3(1.79,1.75,1.63);
            float rub = .61*panel.x + .55*piece.z + .79*low + .24*COLOR.r;
            if (oak_finish == 1 || oak_finish == 2) {
                float splash = 1.-smoothstep(.05,1.04,site.z);
                rub += .32*panel.x + .36*splash;
            }
            float coat = .94-.78*smoothstep(.15,.92,rub+.54*streak+.17*age);
            col = mix(col, fibre*stain, oak_finish == 4 ? .93 : coat);
        }
    } else if (kind == 5) {
        // Warm heartwood under the silvered fibres. Avoid reflecting blue sky.
        col *= vec3(1.50,1.48,1.36);
        SPECULAR = .15;
        rough = max(rough,.83);
    } else if (kind == 2) {
        // Dark, fine-grained bank of a rut. Keep the same metre UV as the road.
        float damp = smoothstep(.18,.78,COLOR.b+.18*(grain.b-.5));
        wet = max(wet,damp);
        col *= mix(vec3(1.),vec3(.53,.46,.39),damp);
        SPECULAR = mix(.29,.11,damp);
        rough = max(rough,.76);
    } else if (kind == 3) {
        relief_sample.xy += (grain.rb-.5)*.064;
        SPECULAR = .47;
    }
    float iron = kind == 6 ? 1. : 0.;
    float worn = 0.;
    float rust = 0.;
    if (kind == 6) {
        // Forge scale is an oxide: nearly dielectric and matte.
        col *= .86 + .35*grain.b;
        rough = clamp(rough + .22 + .12*(grain.b-.5),.6,.86);
        // Rust gathers only on nail heads and along the lower edge.
        vec3 bloom = texture(weather,st*.83+.31).rgb;
        float rim = 1.-smoothstep(.001,.008,surface_plane.x);
        rust = max(panel.x,.68*rim)*smoothstep(.43,.75,.62*bloom.g+.38*bloom.r+.16*panel.x+.1*COLOR.b);
        // Only a ring or pull, and only where its builder lowered Wear.A.
        worn = panel.y*(1.-smoothstep(.045,.09,COLOR.a));
    }
    if (lime > .5) {
        // Gravity is independent of the UV seams of adjacent plaster panels.
        // Wear.B marks damp plaster. Dry fields retain mottling, not vertical tracks.
        damp_lime = smoothstep(.055,.32,COLOR.b);
        float washout = .17*(grain.b-.5)+.095*(weather_zone.x-.5);
        col *= vec3(.993) - vec3(.95,1.,1.09)*washout;
        // Old lime can be intact. Anchor spalling to Wear and splash height.
        vec2 patch = weather_zone;
        float exposure = smoothstep(.395,.66,.63*patch.y+.37*patch.x);
        float splash = 1.-smoothstep(.17,.95+.33*patch.x,site.z);
        float stress = (.58+.40*exposure)*COLOR.r+.32*COLOR.b;
        stress += (.23+.17*exposure)*splash+.12*COLOR.a;
        stress += (.12+.15*damp_lime)*exposure + .19*(grain.r-.5)+.12*(grain.b-.5);
        chip = smoothstep(.39,.73,stress)*smoothstep(.025,.20,max(COLOR.r,COLOR.b));
        float reach = clamp((.51-site.z)*2.1,0.,1.);
        float spray = smoothstep(.64,.86,grain.r+.19*reach+.12*grain.b);
        dirt = dirt*(.48+.42*low) + .36*reach*spray;
    }
    col *= 1.+tile*(.29*(grain.b-.5)+.26*fresh);
    vec3 crust = col*vec3(.52,.72,.47)+vec3(.008,.015,.006);
    crust = mix(crust,col*vec3(.24,.54,.42)+vec3(.025,.034,.022)*(.33+grain.b),tile);
    col = mix(col,crust,moss);
    // Base ageing before the house-specific finish.
    col *= mix(vec3(1.0), mix(vec3(0.46, 0.53, 0.63),vec3(.66,.60,.57),tile), age*(1.-iron));
    col = mix(col, vec3(0.79, 0.72, 0.54), wash*0.52);
    col = mix(col, col*vec3(0.66, 0.82, 0.80) + vec3(0.010, 0.010, 0.005), veil);
    if (strength > 0. && lime > .5) {
        float elapsed = lime_age;
        float close_up = 1.-smoothstep(25.,41.,length(VERTEX));
        float repair = renewed*close_up;
        // A damp mark can feed one soft trail per 84 cm, jittered by at most 13 cm.
        // Keep the axis in wall metres so two narrow panels cannot double the density.
        float lane = wall.x/0.84;
        float seed = firing(vec2(floor(lane),17.));
        float axis = abs(fract(lane)-.5-.31*(seed-.5)+.029*(grain.b-.5));
        float width = .045+.086*fract(7.31*seed+panel.y);
        float tip = .28+.46*fract(5.71*seed+panel.x);
        float length_mask = smoothstep(tip-.09,tip+.14,field.y+.09*(grain.r-.5));
        float streaks = (1.-smoothstep(.0,width*(.55+.45*length_mask),axis))*length_mask;
        float old_wash = smoothstep(.21,.46,elapsed);
        float runoff = damp_lime*(.24+.24*old_wash)*streaks*close_up;
        float damage = smoothstep(.09,.36,max(COLOR.r,COLOR.b));
        float peeling = damage*(1.-smoothstep(.015,.092,field.y+.18*(grain.r-.5)+.12*(grain.b-.5)));
        chip = mix(chip,max(.42*chip,peeling*(.49+.44*old_wash)*close_up),strength);
        // Renewed white, then sand, then warm grey with traces of ochre.
        vec3 coat = mix(vec3(1.28,1.31,1.37),vec3(1.01,.78,.49),smoothstep(.24,.33,elapsed));
        float ochre = smoothstep(.59,.77,.6*grain.r+.4*grain.b);
        vec3 faded = vec3(.575,.538,.506)+ochre*vec3(.068,-.011,-.078);
        coat = mix(coat,faded,smoothstep(.36,.42,elapsed));
        vec3 plaster = col*mix(coat,vec3(1.08,1.04,.96),.28*repair);
        plaster *= 1.-runoff*(1.-.6*repair);
        float bare = max(render_finish.x,rear*render_finish.y)*smoothstep(.52,.98,strength);
        col = mix(col,plaster,strength);
        if (bare > 0.) {
            // Straw and grit from the existing daub. Trowelled repairs flatten the relief.
            float near = 1.-smoothstep(24.,41.,length(VERTEX));
            vec2 uv = wall/1.5 + panel.xy*near;
            vec3 clay = texture(bare_clay,uv).rgb;
            float value = dot(clay,vec3(.3,.55,.15));
            float patch = smoothstep(.52,.63,.64*grain.r+.36*grain.b);
            vec2 edge = min(field,1.-field);
            float rim = 1.-smoothstep(.015,.13,min(edge.x,edge.y)+.08*(grain.g-.5));
            float shade = .64+.39*smoothstep(.0,.48,field.y)+.34*rim;
            float tone = 1.+near*(shade-1.+.46*(panel.x-.5))+.74*(grain.g-.5);
            vec3 loam = mix(clay,vec3(value),.74)*vec3(.99,1.,.84);
            loam = mix(loam,vec3(.34,.296,.214),patch*.79);
            col = mix(col,loam*tone,bare);
            vec3 relief_clay = texture(clay_relief,uv).rgb;
            relief_sample = mix(relief_sample,relief_clay,bare*near*(1.-.76*patch));
        }
        // Sky visibility falls off over the last half metre below the projecting beams.
        float ledge = (1.-smoothstep(.0,.56,abs(shelter_gap.x)))*smoothstep(.05,.18,shelter.y);
        float eave = (1.-smoothstep(.0,.58,abs(shelter_gap.y)))*step(1.,shelter.z);
        col *= 1.-strength*max(.39*ledge,.27*eave);
        col *= 1.+strength*render_finish.z;
        chip *= 1.-max(bare,repair*strength);
    }
    if (kind == 1 && oak && panel.x < 0.) {
        // Wear.a records cumulative exposure, including the shelter of the eaves.
        float bleach = smoothstep(.04,.93,age+.12*streak);
        float fibre = dot(col,vec3(.3,.55,.15));
        vec3 heart = mix(vec3(2.55,1.86,1.29),vec3(2.69,2.01,1.57),silver);
        vec3 grey = vec3(3.21,3.21,3.12);
        col = fibre * mix(heart,grey,bleach);
        SPECULAR = .12;
        rough = max(rough,.85);
    } else if (strength > 0. && kind == 1) {
        float value = dot(col,vec3(.3,.55,.15));
        if (!oak || panel.y > .5) {
            // Joinery renewed at the last alteration. Keep the existing grain and end cuts.
            vec3 board = mix(vec3(2.32,1.96,1.55),vec3(1.38,1.31,1.17),smoothstep(.19,.62,building_age.z));
            if (oak) board *= vec3(1.25,1.31,1.4);
            col = mix(col,value*board,strength);
        } else if (oak_finish == 0 || oak_finish == 4) {
            float old = smoothstep(.2,.82,building_age.x);
            vec3 grey = value*vec3(1.15,1.08,1.025);
            vec3 timber = mix(col*vec3(2.45,1.93,1.34),grey,old);
            // July, 11:00. Warm sky fill only on old oak facing away from the sun.
            // Keep the undersides of projecting beams dark.
            vec3 exterior = (INV_VIEW_MATRIX * vec4(NORMAL,0.)).xyz;
            float facing = dot(exterior,vec3(.24475,.84061,.48319));
            float shade = 1.-smoothstep(-.26,.0,facing);
            float sky = smoothstep(-.83,.24,exterior.y);
            timber *= 1.+vec3(1.05,.91,.76)*shade*sky*old;
            col = mix(col,timber,strength);
            SPECULAR *= 1.-.27*old*strength;
        }
    }
    col *= mix(vec3(1.0), vec3(0.72, 0.51, 0.31), chip);
    col = mix(col, vec3(0.094, 0.054, 0.026), dirt*0.78);
    col *= mix(vec3(1.0), vec3(0.38, 0.47, 0.41), wet);
    float joint_aa = max(fwidth(joint),.001);
    if (lime > .5 && joint < .99) {
        // Шум идёт по самой кромке, поэтому раскос рвётся так же, как стойка.
        float depth = clamp(joint,0.,1.);
        float fine = patchy(vec2(along*4.0+17.,depth*1.3));
        float spot = patchy(vec2(along*9.0+43.,depth*2.6));
        // Пятно и щель занимают участки кромки в несколько дециметров, между ними чисто.
        float reach = smoothstep(.38,.68,patchy(vec2(along*1.7,depth*.5))+.35*(fine-.5));
        float width = mix(.6,1.35,smoothstep(.3,.7,.5*fine+.5*spot));
        // Середина поля (joint=1) всегда чистая, как бы широко ни лёг шум.
        float stain = .85*(1.-smoothstep(width*.1,width,depth+.3*(spot-.5)))*(1.-smoothstep(.8,.97,depth))*reach*joint_stain;
        col *= mix(vec3(1.),vec3(.44,.37,.28),stain);
        // Отставшая известь: тонкая тёмная щель местами.
        float edge = mix(.14,.48,smoothstep(.45,.75,spot));
        float soft = max(joint_aa,.07);
        float gap = (1.-smoothstep(edge-soft,edge+soft,depth))*smoothstep(.42,.64,fine*.6+spot*.4)*mix(.25,1.,reach)*joint_gap;
        col = mix(col,vec3(.055,.038,.025),gap*.85);
    }
    float metallic = metal;
    float gloss = rough + 0.09*age + 0.07*soot - 0.29*wet - 0.07*dirt;
    if (kind == 6) {
        col = mix(col,vec3(.072,.030,.014)*(.7+.6*grain.r),.8*rust);
        gloss = mix(gloss,.9,rust);
        metallic *= 1.-rust;
        SPECULAR = .2*(1.-.5*rust);
        // Bare iron where hands polish it.
        col = mix(col,vec3(.081,.078,.073)*(.65+.7*grain.b),.8*worn);
        gloss = mix(gloss,.48,worn);
        metallic = mix(metallic,.51,worn);
        SPECULAR = mix(SPECULAR,.35,worn);
    }
    if (kind == 1 || kind == 7 || kind == 8) {
        vec3 world_n = (INV_VIEW_MATRIX * vec4(NORMAL,0.)).xyz;
        float shade = 1.-smoothstep(-.25,.45,dot(world_n,vec3(.24475,.84061,.48319)));
        if (kind == 1) {
            if (oak && oak_finish == 0) {
                float grey = dot(col,vec3(.3,.55,.15));
                col = mix(col,vec3(grey),.28*shade*silver);
            }
            if (!oak || oak_finish == 0) col *= mix(vec3(1.02,1.,.985),vec3(1.19,1.10,1.),shade);
            col *= board_tone*(1.-seam);
            // Reuse the alpha of sign cell 9, rotated along the grain. Its
            // 2–3 px core covers 1–3 mm, with no relief or bright rim.
            if (silver > .5 && oak && piece.z < .5 && panel.w < 0. && length(VERTEX) < 6.) {
                vec2 scale = vec2(1.11,.116);
                vec2 p = UV/scale + vec2(piece.y,13.*piece.y);
                vec2 cell = floor(p);
                float seed = firing(cell+vec2(.73,.19));
                float size = .16+.82*firing(cell+vec2(4.,8.));
                float offset = (.5-size*.5)*(.1+1.8*seed);
                vec2 local = vec2(.5+(fract(p.y)-.5)*.37+.08*(seed-.5),
                                  clamp((fract(p.x)-offset)/size,.018,.982));
                if (seed < .5) local.y = 1.-local.y;
                float to_end = min(abs(UV.x-field.x),abs(UV.x-field.y));
                float limit = .21+.27*(1.-shade)+.42*(1.-smoothstep(.06,.36,to_end));
                float footprint = max(fwidth(UV.y)*.37/scale.y,fwidth(UV.x)/(scale.x*size));
                float checks = textureLod(crosscut,(vec2(1.,2.)+local)*.25,max(.0,log2(max(.01,512.*footprint)))).a;
                float fade = 1.-smoothstep(2.4,6.,length(VERTEX));
                col *= 1.-.94*checks*step(seed,limit)*fade;
            }
        } else {
            SPECULAR *= 1.-.41*shade;
            col *= mix(vec3(1.),vec3(1.24,1.055,.83),shade);
        }
    }
    if (tile > .5 && strength > 0.) {
        float grey = dot(col,vec3(.213,.715,.072));
        vec3 aged = mix(col,grey*vec3(1.13,1.,.86),.31)*.91;
        float lichen = smoothstep(.60,.78,grain.g+.13*north+.12*COLOR.b);
        aged = mix(aged,vec3(.058,.059,.038),.45*lichen);
        col = mix(col,aged,(1.-fresh)*strength);
        float mortar = 1.-smoothstep(.018,.056,abs(field.x));
        col = mix(col,vec3(.36,.29,.21),strength*mortar*(.52+.32*grain.r));
    }
    // A small diffuse floor keeps fired clay legible in deep shade.
    EMISSION = tile*col*.064*(1.-soot);
    ALBEDO = col * (1.0 - 0.90*soot);
    METALLIC = metallic;
    ROUGHNESS = clamp(gloss, 0.09, 0.98);
    NORMAL_MAP = relief_sample;
    NORMAL_MAP_DEPTH = (0.82 + 0.18*age + 0.3*chip)*(1.0-.47*silver);
}
