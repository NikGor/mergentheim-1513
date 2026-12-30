// Только измерение. Высота получена из общей нормали, UV остались в метрах.
uniform sampler2D layer_height : repeat_enable, filter_linear_mipmap;
uniform float thickness;
vec2 relief_uv(vec2 uv, vec3 eye, vec3 along, vec3 across, vec3 n, float meters) {
    vec2 dx = dFdx(uv);
    vec2 dy = dFdy(uv);
    float weight = 1.0 - smoothstep(6.0, 10.0, meters);
    if (weight <= 0.0) return uv;
    float facing = max(0.25, dot(n,eye));
    vec2 slope = vec2(dot(along,eye),dot(across,eye)) * (weight*thickness/facing) / period;
    vec2 step_uv = slope/12.0;
    vec2 p = uv + 0.5*slope;
    float previous = 1.0;
    for (int i=0; i<12; i++) {
        float gap = 1.0 - float(i)/12.0 - textureGrad(layer_height,p,dx,dy).r;
        if (gap <= 0.0) {
            return p + step_uv*clamp((-gap)/max(0.0001,previous-gap),0.0,1.0);
        }
        previous = gap;
        p -= step_uv;
    }
    return p;
}
