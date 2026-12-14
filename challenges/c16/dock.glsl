// Canvas art, mask and mirror all use the top-left origin, in physical pixels.
// The offscreen pass writes top to row 0; only the display pass flips Y.
uniform highp sampler2DArray art;
uniform sampler2D mirrorMap, surface, mist;
uniform int layers, probe;
uniform float time, wave;
uniform bool aligned, reflecting;
out vec4 color;
const vec2 size=vec2(960.,540.);
const float foot[5]=float[5](362.,362.,374.,390.,406.);
const float depth[5]=float[5](1.,.86,.61,.23,.07);

// Transmittance through the occupied slabs. A single front sheet is the control.
// Negative layer count gives the continuous-depth reference.
float transmission(float z,float density) {
    if(layers==0) return 1.;
    float n=float(layers);
    float distance=layers<0 ? z : ceil(n*z)/n;
    return exp(-density*distance);
}

vec3 floorLight(vec2 p,vec4 mat) {
    float wet=mat.r, pool=mat.g, grain=mat.b-.5;
    float d=p.y-362., scale=(d+28.)/200.;
    vec2 q=vec2((p.x-480.)/scale,19000./(d+28.));
    vec2 line=abs(fract(q/vec2(176.,54.)+.5)-.5)*vec2(176.,54.)*scale;
    float seam=1.-smoothstep(0.,1.25,min(line.x,line.y));
    float paint=1.-smoothstep(2.,5.,abs(abs(q.x)-328.)*scale);
    paint+=step(0.,sin(q.y*.13))*(1.-smoothstep(1.,3.,abs(q.x)*scale));
    vec3 base=mix(vec3(.26,.30,.35),vec3(.10,.14,.18),wet);
    base+=vec3(.55,.32,.08)*paint*(.72+grain)-seam*.074+grain*.085;
    // Different roughness on a water film and in a puddle.
    vec2 offset=vec2(grain,mat.a-.5)*mix(vec2(4.,14.),vec2(.6,1.1),pool);
    vec2 ripple=texture(mist,p/vec2(168.,52.)+vec2(time*.13,-time*.23)).rg-.5;
    vec2 uv=(p+wave*(offset+ripple*vec2(1.4,3.2)))/size;
    vec2 radius=vec2(.48,2.4)*(1.-pool)*wave/size;
    vec3 shine=texture(mirrorMap,uv).rgb*.5+
        (texture(mirrorMap,uv-radius).rgb+texture(mirrorMap,uv+radius).rgb)*.25;
    float strength=wet*mix(.46,.9,pool);
    if(probe==1) return vec3(shine.r*strength,wet,pool);
    return mix(base,shine,strength)+vec3(.04,.056,.074)*wet;
}

void main(){
    vec2 p=gl_FragCoord.xy;
    if(!reflecting) p.y=size.y-p.y;
    if(probe==2){
        float z=(floor(p.x*256./size.x)+1.)/256.;
        color=vec4(vec3(transmission(z,1.65)),1.);
        return;
    }
    vec4 mat=texture(surface,(p-vec2(0,362))/vec2(960,178));
    if(probe==3 && !reflecting){
        color=vec4(p.y<362.?vec3(.035):vec3(mat.g,mat.r,.28*mat.r),1.);
        return;
    }
    bool deck=!reflecting && p.y>=362.;
    if(deck && probe==1){color=vec4(floorLight(p,mat),1.);return;}
    vec2 air=p;
    if(reflecting) air.y=724.-p.y;
    vec2 noise=texture(mist,air/vec2(660,255)-vec2(.022,.008)*time).rg;
    float bank=exp(-abs(air.y-338.+noise.r*31.)*.022);
    float density=.74+.68*noise.g+bank*(.72+noise.r);
    vec3 fog=mix(vec3(.52,.65,.75),vec3(1.,.72,.51),
                 exp(-abs(p.x-670.)*.008)*(.45+bank*.6));
    vec3 dest=deck ? floorLight(p,mat) : vec3(0.);
    if(deck) {
        // Two contact shadows and the light reflected through the dock opening.
        vec2 footfall=vec2(min(abs(p.x-373.),abs(p.x-519.)),p.y-390.)/vec2(49.,7.);
        dest*=1.-.68*exp(-dot(footfall,footfall));
        dest+=vec3(.27,.135,.046)*exp(-abs(p.x+mat.b*33.-687.)*.018)*mat.r;
        if(layers!=0) dest=mix(fog,dest,exp(-.77*exp(-(p.y-362.)*.037)));
    }
    for(int i=0;i<5;i++) {
        float y=p.y;
        if(reflecting) y=2.*(aligned ? foot[i] : 390.)-p.y;
        if((deck && i==0) || (i>0 && y>=foot[i])) continue;
        vec4 sampleColor=texture(art,vec3(vec2(p.x,y)/size,float(i)));
        float t=transmission(depth[i],density);
        vec3 lit=mix(fog,sampleColor.rgb,t);
        if(i==3 || i==4) lit+=.12*max(vec3(0.),sampleColor.rgb-.55);
        dest=mix(dest,lit,sampleColor.a);
    }
    color=vec4(dest,1.);
}
