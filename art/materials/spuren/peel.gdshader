shader_type spatial;
render_mode specular_disabled;
uniform sampler2D rubble_color : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D rubble_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D lime_color : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D lime_normal : hint_normal, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D wear : repeat_enable, filter_linear_mipmap;
uniform sampler2D stone_height : repeat_enable, filter_linear_mipmap;
instance uniform vec4 building_age : instance_index(7) = vec4(0.);
instance uniform float lime_age : instance_index(9) = 0.;

const vec2 rock_scale = vec2(.762/4.,.762/2.);
varying vec3 local_u;
varying vec3 local_v;
varying vec3 local_n;
varying vec4 edge_data;
varying vec3 sample_data;

// Preserve the large tongues, soften isolated flakes at the grain scale.
float coat(vec2 m, float mask, float lod) {
    vec2 uv = m*rock_scale;
    float h = textureLod(stone_height,uv,max(1.04,lod+.9)).r;
    vec2 grain = textureLod(wear,m*.86,max(1.33,lod+1.17)).rb;
    return mask-.5+.38*(.62-h)+dot(grain-.5,vec2(.17,.115));
}

void fragment() {
    vec2 m = UV-vec2(0.,1.);
    float mask = clamp((-1.-UV2.y)/.98,0.,1.);
    vec3 grain = texture(wear,m/3.73).rgb;
    float thickness = .005+.010*smoothstep(.22,.78,grain.r);
    vec2 eye = vec2(dot(VIEW,TANGENT),dot(VIEW,BINORMAL))/max(.3,dot(VIEW,NORMAL));
    vec2 top = m+eye*thickness;
    float lod = log2(max(.01,390.*max(length(dFdx(m)),length(dFdy(m)))));
    float edge = coat(top,mask,lod);
    float base = coat(m,mask,lod);
    float aa = max(.012,.65*fwidth(edge));
    float cover = smoothstep(-aa,aa,edge);
    float lip = smoothstep(-aa,aa,base)*(1.-cover);
    float wet = clamp(1.08*COLOR.b+.34*(grain.b-.5)+.28*smoothstep(-.19,.04,edge)*grain.r,0.,1.);
    vec3 rock = texture(rubble_color,m*rock_scale).rgb*vec3(.71,.70,.68);
    rock *= 1.-.60*wet;
    vec3 wash = texture(lime_color,top/1.4).rgb*vec3(.84,.80,.74);
    vec3 aged = mix(vec3(1.23,1.26,1.31),vec3(.75,.72,.69),smoothstep(.20,.60,lime_age));
    wash *= mix(vec3(1.),aged,building_age.w)*(.94+.27*(grain.r-.5)-.28*COLOR.b);
    vec3 side = wash*vec3(.72,.65,.56);
    ALBEDO = mix(mix(rock,side,lip),wash,cover);
    NORMAL_MAP = mix(texture(rubble_normal,m*rock_scale).rgb,texture(lime_normal,top/1.4).rgb,cover);
    NORMAL_MAP_DEPTH = .85;
    ROUGHNESS = .92-.16*wet*(1.-cover);
    local_u = TANGENT;
    local_v = BINORMAL;
    local_n = NORMAL;
    edge_data = vec4(m,mask,lod);
    sample_data = vec3(thickness,aa,(1.-cover)*(1.-smoothstep(-aa,aa,base)));
}

void light() {
    float face = dot(local_n,LIGHT);
    float shade = 0.;
    if (LIGHT_IS_DIRECTIONAL && face > 0. && sample_data.z > .001) {
        // Only exposed stone whose ray to the sun meets the raised coat is shaded.
        vec2 shift = sample_data.x*vec2(dot(local_u,LIGHT),dot(local_v,LIGHT))/max(.22,face);
        float hit = coat(edge_data.xy+shift,edge_data.z,edge_data.w);
        shade = smoothstep(.0,sample_data.y*1.6,hit)*sample_data.z*smoothstep(.0,.2,face);
    }
    DIFFUSE_LIGHT += max(dot(NORMAL,LIGHT),0.)*LIGHT_COLOR*ATTENUATION*(1.-.85*shade)/PI;
}
