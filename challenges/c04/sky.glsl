// Static backdrop. Bake once at 960 × 540, with y increasing upwards.
out vec4 color;

float hash(vec2 p) {
    vec3 q = fract(p.xyx * vec3(.1031,.1030,.0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

float noise2(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f*f*(3. - 2.*f);
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y);
}

float clouds(vec2 p) {
    float v = 0., a = .49;
    for (int i = 0; i < 7; ++i) {
        v += a * noise2(p);
        p = mat2(1.76,1.04,-1.04,1.76) * p + 11.;
        a *= .52;
    }
    return v;
}

float ridge(float x) {
    float v = 0., a = .069;
    for (int i = 0; i < 7; ++i) {
        v += a * mix(hash(vec2(floor(x),3)), hash(vec2(floor(x)+1.,3)), fract(x));
        x = x*2.07 + 5.7;
        a *= .54;
    }
    return v;
}

void main() {
    vec2 uv = gl_FragCoord.xy / vec2(960.,540.);
    vec2 p = uv * vec2(4.,5.) + vec2(.6,4.);
    float haze = clouds(p);
    float cloud = clouds(p*1.31 + haze*2.);
    float veil = smoothstep(.17,.53,uv.y+.76*haze-.36);
    float light = exp(-dot((uv-.5)*vec2(5.,1.5),uv-.5));
    float rim = smoothstep(.24,.52,cloud) * (1.-smoothstep(.51,.68,cloud));
    vec3 sky = vec3(.023,.028,.068) + light * vec3(.14,.20,.39)
             * mix(.94,.08 + rim*.7*(1.-haze),veil);
    sky += vec3(.29,.13,.28) * exp(-uv.y*6.) * light;
    sky += vec3(.31,.35,.60) * exp(-length((uv-vec2(.629,.95))*vec2(5.,8.))) * (.18+.82*rim);

    // Anchor the near ridge at the target (478,663) in top-left logical coordinates.
    float dx = uv.x - 478./1280.;
    float hill = .057 + ridge(uv.x*9.) + .39*dx*dx - .06*exp(-abs(dx)*24.);
    hill = min(hill, .066 + abs(dx)*1.4);
    vec3 farRock = vec3(.037,.040,.103) + vec3(.081,.091,.165)*light*exp(-5.*uv.y);
    sky = mix(sky,farRock,smoothstep(-.001,.001,hill-uv.y));
    float crest = (720.-663.)/720. + ridge(dx*14.) - ridge(0.) + .3*dx*dx;
    vec3 nearRock = vec3(.012,.015,.043) + vec3(.022,.028,.065)*light*uv.y*6.;
    sky = mix(sky,nearRock,smoothstep(-.001,.001,crest-uv.y));
    color = vec4(sky + (hash(gl_FragCoord.xy)-.5)*.009, 1.);
}
