// Cool orbital limb behind the warm jet. q follows the stage, including its
// aspect ratio, so a resize never stretches the horizon or the stars.
vec3 space(vec2 q) {
    vec2 cell = floor(q*33.);
    vec3 r = fract(cell.xyx * vec3(.1031,.1030,.0973));
    r += dot(r, r.yzx + 33.33);
    float star = fract((r.x+r.y)*r.z);
    vec2 pos = fract(q*33.) - (.14+.72*fract(star*vec2(47.9,27.3)));
    float d = dot(pos,pos);
    float field = step(.47,star) * (.14+.59*pow(star,8.));
    float light = exp2(-d*720.) + .06*exp2(-d*34.);
    vec3 sky = vec3(.012,.022,.061) + vec3(.51,.73,1.) * light * field;
    sky += vec3(.06,.046,.092)*exp2(-3.*abs(q.y-.27*q.x+.05));

    float h = length(q-vec2(1.28,-2.11))-2.076;
    float sun = exp2(-10.*abs(q.x-.67));
    vec3 dusk = mix(vec3(.09,.29,.67),vec3(.48,.82,1.1),sun);
    vec3 night = vec3(.017,.032,.082) + vec3(.025,.098,.18)*exp2(20.*min(h,0.));
    vec3 color = mix(night,sky,smoothstep(-.002,.003,h));
    color += dusk * (.56*exp2(-145.*abs(h)) + .25*exp2(-22.*abs(h)));
    return color + sun*vec3(.085,.13,.2)*exp2(-6.*abs(h));
}
