// The whole scene runs from one file:// URL, with no runtime asset requests.
async function createScene(canvas) {
    const bytes = Uint8Array.from(atob('__WASM__'), c => c.charCodeAt(0));
    const {instance} = await WebAssembly.instantiate(bytes, {});
    const core = instance.exports;
    core._initialize();
    const count = core.size(), rows = core.sections();
    const stride = 6, perLeaf = 3*rows*stride;
    const gl = canvas.getContext('webgl2', {alpha:false, antialias:true});
    if (!gl) throw Error('WebGL 2 が必要です');
    const program = gl.createProgram();
    function shader(type, source) {
        const obj = gl.createShader(type);
        gl.shaderSource(obj, '#version 300 es\n'+source);
        gl.compileShader(obj);
        if (!gl.getShaderParameter(obj,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(obj));
        gl.attachShader(program,obj);
    }
    shader(gl.VERTEX_SHADER, `
        layout(location=0) in vec2 pos;
        layout(location=1) in vec4 attr;
        out vec4 v;
        void main() {
            gl_Position = vec4(pos/vec2(640.,-360.) + vec2(-1.,1.), 0.,1.);
            v = attr;
        }`);
    shader(gl.FRAGMENT_SHADER, `
        precision highp float;
        uniform sampler2D backdrop;
        in vec4 v;
        out vec4 frag;
        void main() {
            if (v.z < -1.5) { frag = texture(backdrop, v.xy); return; }
            if (v.z < 0.) {
                frag = vec4(.055,.034,.046, v.w*exp(-3.8*dot(v.xy,v.xy)));
                return;
            }
            // Midrib, curved secondary veins and a translucent, lighter reverse.
            float u = v.x, w = abs(v.y);
            float rib = 1.-smoothstep(0., max(.028, fwidth(v.y)), w);
            float branch = (u-.34*w-.39*w*w)*7.;
            float vein = (1.-smoothstep(.02,.15,abs(fract(branch)-.5)))
                         *(1.-smoothstep(.12,.62,fwidth(branch)));
            float edge = smoothstep(.28,.48,w)+smoothstep(.72,1.,u);
            vec3 red = vec3(.96,.18,.07), orange = vec3(1.,.51,.06);
            vec3 gold = vec3(1.,.84,.22);
            vec3 color = mix(mix(red,orange,smoothstep(.05,.58,v.z)),gold,smoothstep(.55,.94,v.z));
            color *= (.74+.24*u+.13*abs(v.w)+.12*sign(v.y));
            color = mix(color,vec3(1.,.84,.52),.38*(1.-smoothstep(-.65,.04,v.w)));
            color += vec3(.21,.18,.075)*(edge+rib+.43*vein);
            if (u<0.) color = vec3(.64,.33,.12);
            frag = vec4(color,1.);
        }`);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,makeGrove());
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    for (const axis of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T])
        gl.texParameteri(gl.TEXTURE_2D,axis,gl.CLAMP_TO_EDGE);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA);

    // One indexed batch, scenery then contact shadows then the folded blades.
    const offset = (count+1)*4*stride;
    const batch = new Float32Array(offset+perLeaf*count);
    const indices = [];
    function quad(a,b,c,d) { indices.push(a,b,c,c,b,d); }
    for (let k=0;k<=4*count;k+=4) quad(k,k+1,k+2,k+3);
    for (let i=0;i<count;i++) {
        const first = offset/stride+i*rows*3;
        for (let k=first;k<first+3*(rows-1);k+=3) {
            quad(k,k+1,k+3,k+4);
            quad(k+1,k+2,k+4,k+5);
        }
    }
    for (let i=0;i<4;i++) {
        const x=i%2, y=i>>1;
        batch.set([1280*x,720*y,x,y,-2,1],i*stride);
    }
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(indices),gl.STATIC_DRAW);
    gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER,batch.byteLength,gl.DYNAMIC_DRAW);
    for (let i=0;i<2;i++) {
        gl.enableVertexAttribArray(i);
        gl.vertexAttribPointer(i,i ? 4 : 2,gl.FLOAT,false,stride*4,8*i);
    }
    function geometry(alpha=1) {
        return new Float32Array(core.memory.buffer,core.frame(alpha),count*perLeaf);
    }
    function draw(alpha=1) {
        const data=geometry(alpha);
        for (let i=0;i<count;i++) {
            const center=i*perLeaf+(12*3+1)*stride;
            const x=data[center], height=Math.max(0,636-data[center+1]);
            for (let j=0;j<4;j++) {
                const u=j%2*2-1, v=(j>>1)*2-1;
                batch.set([x+u*(54+.18*height),639+v*6,u,v,-1,.74*Math.exp(-height/60)],
                          ((i+1)*4+j)*stride);
            }
        }
        batch.set(data,offset);
        gl.bufferSubData(gl.ARRAY_BUFFER,0,batch);
        gl.drawElements(gl.TRIANGLES,indices.length,gl.UNSIGNED_SHORT,0);
    }
    function stats() {
        return {count, contacts:core.landed(), penetrations:core.failed(), maxAngle:core.worst()};
    }
    return {gl,core,draw,stats,geometry,reset:core.reset,advance:core.advance,ticks:core.ticks};
}
