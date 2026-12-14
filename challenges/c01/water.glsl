#version 300 es
precision highp float;
uniform sampler2D background, moisture;
uniform vec2 centre;
uniform vec2 size, a, b;
uniform float radius, neck, stretch;
uniform mat2 basis;
uniform int probe;
uniform bool lens, wet;
out vec4 frag;

// A polynomial smooth minimum joins the two lobes. Once the centres coincide
// it becomes a single circle again. Return the gradient as well as the distance.
vec3 field(vec2 p) {
    mat2 warp = basis * mat2(1./stretch,0.,0.,stretch) * transpose(basis);
    vec2 left = warp*(p-a), right = warp*(p-b);
    float dl = length(left), dr = length(right);
    float k = max(.001, radius*3.5*neck*(1.-neck));
    float h = clamp(.5+.5*(dr-dl)/k,0.,1.);
    float d = mix(dr,dl,h)-k*h*(1.-h)-radius;
    vec2 n = mix(right/max(dr,.001),left/max(dl,.001),h);
    return vec3(warp*n, d);
}
float glint(vec2 p, vec2 centre, vec2 radii) {
    vec2 d = p-centre;
    d = mat2(.82,.57,-.57,.82)*d/radii;
    return exp(-dot(d,d));
}
vec3 surface(vec2 p) {
    vec3 base = texture(background,p/size).rgb;
    vec2 uv = transpose(basis)*(p-centre);
    vec2 st = .5 + .5*uv/vec2(textureSize(moisture,0));
    if (!wet || any(greaterThan(abs(st-.5),vec2(.5)))) return base;
    float film = texture(moisture,st).r;
    // A thin film deepens the green without hiding the vein.
    float edge = smoothstep(14.,36.,abs(uv.y)+5.*(base.g-.48));
    return mix(base,base*vec3(.48,.65,.84)+vec3(.0,.018,.033),film*(1.-edge));
}
void main() {
    vec2 p = vec2(gl_FragCoord.x, size.y-gl_FragCoord.y);
    vec3 shape = field(p);
    float coverage = 1.-smoothstep(-.85,.85,shape.z);
    if (probe == 1) {
        frag = vec4(vec3(coverage),1.);
        return;
    }
    vec3 leaf = surface(p);
    float d = field(p-vec2(4.,9.)).z;
    float shade = 1.-.48*(1.-smoothstep(-8.,12.,d));
    shade *= 1.-.2*(1.-smoothstep(0.,5.,shape.z));
    if (coverage == 0.) {
        frag = vec4(leaf*shade,1.);
        return;
    }
    float r = clamp(1.+shape.z/radius,0.,1.);
    vec2 q = shape.xy*r;
    float z = sqrt(max(0.,1.-dot(q,q)));
    // Trace an orthographic ray across the air/water boundary to the leaf.
    // The spherical cap stands on a short base to approximate its contact angle.
    vec3 ray = refract(vec3(0.,0.,-1.), normalize(vec3(q,z)), 1./1.333);
    vec2 hit = p + ray.xy*(radius*(z+.42)/(-ray.z));
    vec3 water = lens ? surface(hit) : leaf;
    if (probe == 2) {
        frag = vec4(water,1.);
        return;
    }
    // The upper hemisphere reflects a bright opening in the canopy.
    vec3 sky = mix(vec3(.21,.38,.34),vec3(.85,.98,1.),smoothstep(.15,.83,-q.y));
    float windowMask = smoothstep(.06,.42,-q.y-.28*q.x*q.x);
    water *= .66 + .32*q.y;
    water = mix(water,sky,.85*windowMask);
    water *= 1.-.63*smoothstep(.87,1.,r);
    float bow = exp(-pow(abs((r-.78)/.165),2.))*smoothstep(.1,.72,q.y+.18*q.x);
    water += vec3(.41,.53,.17)*bow;
    water = mix(water,vec3(.71,.89,.91),.47*pow(1.-z,3.));
    float sun = glint(q,vec2(-.38,-.54),vec2(.141,.097));
    float fleck = glint(q,vec2(-.62,-.36),vec2(.055,.042));
    water += vec3(.61,.63,.64)*(sun+fleck+.32*glint(q,vec2(-.39,-.52),vec2(.32,.22)));
    frag = vec4(mix(leaf*shade,water,coverage),1.);
}
