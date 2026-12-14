in vec2 uv;
uniform highp sampler2D field;
out vec4 outColor;

void main() {
    vec4 sum = texture(field, uv);
    float d = sum.a;
    // Linear in the sparse region, continuous slope into a soft shoulder.
    float light = min(d, .8) + .75 * (1. - exp(-max(0., d-.8)/.75));
    outColor = vec4(sum.rgb * (light / max(d, .00001)), 1.);
}
