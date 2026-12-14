function profile(s) {
    const scale = s.magnification();
    const t = s.progress(), neck = t*t*(3-2*t);
    const u = -s.distanceA()*scale, v = -s.distanceB()*scale;
    const half = .5*(v-u)*neck;
    const x = t===1 ? u : u+half, y = t===1 ? u : v-half;
    const r = scale*s.radiusA()*(t===1 ? 1 : 1+(Math.cbrt(2)-1)*neck*neck);
    return {x,y,r,neck};
}

function renderer(canvas, core) {
    const gl = canvas.getContext('webgl2', {alpha:false, antialias:false});
    if (!gl) throw Error('WebGL 2 が使えるブラウザで開いてください。');
    const program = gl.createProgram();
    function shader(type, source) {
        const obj = gl.createShader(type);
        gl.shaderSource(obj, source.trim());
        gl.compileShader(obj);
        if (!gl.getShaderParameter(obj,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(obj));
        gl.attachShader(program,obj);
    }
    shader(gl.VERTEX_SHADER,`#version 300 es
    void main() {
        gl_Position=vec4(gl_VertexID==1 ? 3. : -1.,gl_VertexID==2 ? 3. : -1.,0.,1.);
    }`);
    shader(gl.FRAGMENT_SHADER,`/*water.glsl*/`);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
    gl.useProgram(program);
    const loc = name => gl.getUniformLocation(program,name);
    const uniform = Object.fromEntries(['a','b','radius','neck','stretch','probe','lens'].map(k=>[k,loc(k)]));
    gl.uniform2f(loc('size'),W,H);
    gl.uniformMatrix2fv(loc('basis'),false,[...along,...across]);
    gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    const w = core.mapWidth(), h = core.mapHeight();
    gl.activeTexture(gl.TEXTURE1);
    gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.R8,w,h,0,gl.RED,gl.UNSIGNED_BYTE,null);
    gl.uniform1i(loc('moisture'),1);
    gl.uniform2f(loc('centre'),...point(0,-18));
    const enabled = loc('wet');
    const seed = 72122;
    const leaf = leafTexture(seed,false);
    let guide, hasRuler;
    return (s, {probe=0, ruler=false, lens=true, wet=true}={}) => {
        gl.uniform1i(enabled,wet);
        if (wet) {
            gl.activeTexture(gl.TEXTURE1);
            const mask = new Uint8Array(s.memory.buffer,s.wetMap(),w*h);
            gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,w,h,gl.RED,gl.UNSIGNED_BYTE,mask);
        }
        if (ruler !== hasRuler) {
            if (ruler && !guide) guide = leafTexture(seed,true);
            gl.activeTexture(gl.TEXTURE0);
            gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,ruler?guide:leaf);
            hasRuler = ruler;
        }
        const {x,y,r,neck} = profile(s);
        const age = s.joined() < 0 ? 0 : (s.ticks()-s.joined())/120;
        const stretch = 1+.115*Math.sin(age*30)*Math.exp(-age*6);
        gl.uniform2f(uniform.a,...point(x,-18));
        gl.uniform2f(uniform.b,...point(y,-18));
        gl.uniform1f(uniform.radius,r);
        gl.uniform1f(uniform.neck,neck);
        gl.uniform1f(uniform.stretch,stretch);
        gl.uniform1i(uniform.probe,probe);
        gl.uniform1i(uniform.lens,lens);
        gl.drawArrays(gl.TRIANGLES,0,3);
    };
}
