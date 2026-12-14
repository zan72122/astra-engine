in vec2 uv;
uniform highp sampler2D field;
uniform vec2 stepUV;
uniform int taps;
uniform vec4 envelope;
out vec4 outColor;

// Average along the jet on either side. The weaker side limits extra density,
// so isolated sparks cannot cast a full-strength copy further down the axis.
vec4 bridge(vec2 stepSize) {
    vec4 l = vec4(0.), r = vec4(0.);
    for (int i=1; i<=taps; ++i) {
        vec2 offset = stepSize * float(i);
        l += texture(field, uv-offset);
        r += texture(field, uv+offset);
    }
    float support = min(l.a,r.a);
    return (l+r) * (support / (float(taps) * max(.00001, l.a+r.a)));
}

void main() {
    vec4 sum = texture(field, uv);
    vec2 radius = (uv-envelope.xy) * envelope.zw;
    float fade = taps==2 ? 1.-smoothstep(.18,.60,dot(radius,radius)) : 1.;
    if (taps != 0 && sum.a < 1.25 && fade>0.) {
        sum += bridge(stepUV) * fade * (1. - smoothstep(.48, 1.25, sum.a));
    }
    float d = sum.a;
    // Linear in the sparse region, continuous slope into a soft shoulder.
    float light = min(d, .8) + .75 * (1. - exp(-max(0., d-.8)/.75));
    outColor = vec4(sum.rgb * (light / max(d, .00001)), 1.);
}
