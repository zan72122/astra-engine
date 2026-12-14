// Light contributes to coverage as well as RGB. Soft-compress only strong
// highlights, preserving hue. coverage=0 is the original additive control.
uniform float coverage;
vec4 lightLayer(vec3 light, float film) {
    float peak = max(light.r, max(light.g, light.b));
    float excess = max(0., peak - .66);
    light *= 1. / (1. + coverage * excess * .68);
    float a = min(.86, .56 * peak) * coverage;
    return vec4(light, film + (1. - film) * a);
}
