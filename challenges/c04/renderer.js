// A1's indexed quad batch. Two RGBA32F texels per centre-line segment.
function createRenderer(canvas) {
    const gl = canvas.getContext('webgl2', {alpha:false, antialias:false, depth:false});
    if (!gl) throw Error('WebGL 2 が必要です');
    const w = canvas.width, h = canvas.height;
    function program(vertex, fragment) {
        const p = gl.createProgram();
        for (const [type, source] of [[gl.VERTEX_SHADER,vertex],[gl.FRAGMENT_SHADER,fragment]]) {
            const s = gl.createShader(type);
            gl.shaderSource(s, '#version 300 es\nprecision highp float;\n' + source);
            gl.compileShader(s);
            if (!gl.getShaderParameter(s,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
            gl.attachShader(p,s);
            gl.deleteShader(s);
        }
        gl.linkProgram(p);
        if (!gl.getProgramParameter(p,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p));
        return p;
    }
    const screen = `
        void main() {
            vec2 p = vec2((gl_VertexID<<1)&2,gl_VertexID&2);
            gl_Position = vec4(2.*p-1.,0.,1.);
        }`;
    const clouds = program(screen,`/*sky.glsl*/`);
    const bolt = program(`
        uniform highp sampler2D lines;
        flat out vec4 ab;
        flat out vec2 style;
        void main() {
            int i = gl_VertexID >> 2;
            ivec2 texel = ivec2((i&255)*2,i>>8);
            ab = texelFetch(lines,texel,0);
            style = texelFetch(lines,texel+ivec2(1,0),0).xy;
            float pad = 60.*exp2(-style.x) + 4.;
            vec2 corner = vec2(gl_VertexID&1,(gl_VertexID>>1)&1);
            vec2 p = mix(min(ab.xy,ab.zw)-pad,max(ab.xy,ab.zw)+pad,corner);
            gl_Position = vec4(p*vec2(1./640.,-1./360.)+vec2(-1.,1.),0.,1.);
        }`,`
        flat in vec4 ab;
        flat in vec2 style;
        out vec4 color;
        void main() {
            vec2 p = vec2(gl_FragCoord.x,540.-gl_FragCoord.y)*(4./3.) - ab.xy;
            vec2 v = ab.zw - ab.xy;
            float t = clamp(dot(p,v)/max(.000001,dot(v,v)),0.,1.);
            float dist = length(p-t*v);
            float power = exp2(-.64*style.x);
            if (style.x > .5) power *= (1.-.54*style.y);
            float core = 1.-smoothstep(max(0.,1.7*power-.93),1.7*power+.93,dist);
            float halo = exp2(-dist/(5.6*power))*.65 + .35*exp2(-dist/(13.*power));
            color = vec4(core*sqrt(power),power*halo,power*exp2(-dist/(1.9*power)),1.);
        }`);
    const composite = program(screen,`
        uniform sampler2D sky, light;
        uniform float flash;
        out vec4 color;
        void main() {
            ivec2 pos = ivec2(gl_FragCoord.xy);
            vec3 bg = texelFetch(sky,pos,0).rgb;
            vec3 k = texelFetch(light,pos,0).rgb;
            vec3 radiance = vec3(.89,.91,1.)*k.r + vec3(.17,.13,.65)*k.g
                          + vec3(.16,.49,.62)*k.b;
            color = vec4(bg*(.55+.45*flash) + radiance*flash,1.);
        }`);
    function texture(unit, format, width, height) {
        const tex = gl.createTexture();
        gl.activeTexture(gl.TEXTURE0+unit);
        gl.bindTexture(gl.TEXTURE_2D,tex);
        gl.texStorage2D(gl.TEXTURE_2D,1,format,width,height);
        for (const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])
            gl.texParameteri(gl.TEXTURE_2D,k,gl.NEAREST);
        return tex;
    }
    const fbo = gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);
    function target(unit) {
        gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,
                               texture(unit,gl.RGBA8,w,h),0);
        if (gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)
            throw Error('描画バッファを作成できません');
    }
    target(1);
    gl.useProgram(clouds);
    gl.drawArrays(gl.TRIANGLES,0,3);
    target(2);
    gl.useProgram(composite);
    gl.uniform1i(gl.getUniformLocation(composite,'sky'),1);
    gl.uniform1i(gl.getUniformLocation(composite,'light'),2);
    const pulse = gl.getUniformLocation(composite,'flash');
    const capacity = 4096;
    texture(0,gl.RGBA32F,512,capacity/256);
    const indices = new Uint16Array(capacity*6);
    for (let j=0;j<capacity;++j) {
        const i = j*4;
        indices.set([i,i+1,i+2,i+2,i+1,i+3],6*j);
    }
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);
    // Overlapping round caps cover corners. Take the maximum in each channel
    // so subdivision alone never makes the joints whiter.
    gl.blendEquation(gl.MAX);
    function draw(segments, flash) {
        const n = segments.length/8;
        if (n > capacity) throw Error('線分数が上限を超えました');
        gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);
        gl.clear(gl.COLOR_BUFFER_BIT);
        gl.useProgram(bolt);
        gl.enable(gl.BLEND);
        if (n) {
            const rows = Math.ceil(n/256);
            const pixels = new Float32Array(segments.buffer,segments.byteOffset,rows*256*8);
            gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,512,rows,gl.RGBA,gl.FLOAT,pixels);
            gl.drawElements(gl.TRIANGLES,n*6,gl.UNSIGNED_SHORT,0);
        }
        gl.disable(gl.BLEND);
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);
        gl.useProgram(composite);
        gl.uniform1f(pulse,flash);
        gl.drawArrays(gl.TRIANGLES,0,3);
    }
    return {gl,draw};
}
