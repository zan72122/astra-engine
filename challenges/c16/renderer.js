function dockRenderer(canvas) {
    const gl=canvas.getContext('webgl2',{alpha:false,antialias:false,depth:false});
    if(!gl) throw Error('WebGL 2 が必要です');
    function program(vert,frag) {
        const p=gl.createProgram();
        for(const [type,src] of [[gl.VERTEX_SHADER,vert],[gl.FRAGMENT_SHADER,frag]]){
            const s=gl.createShader(type);
            gl.shaderSource(s,'#version 300 es\nprecision highp float;\n'+src);
            gl.compileShader(s);
            if(!gl.getShaderParameter(s,gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
            gl.attachShader(p,s);gl.deleteShader(s);
        }
        gl.linkProgram(p);
        if(!gl.getProgramParameter(p,gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p));
        return p;
    }
    const dock=program(`void main(){
        vec2 corner=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
        gl_Position=vec4(corner*2.-1.,0.,1.);
    }`,`/*dock.glsl*/`);
    const loc=name=>gl.getUniformLocation(dock,name);
    gl.useProgram(dock);
    const tex=gl.TEXTURE_2D, stack=gl.TEXTURE_2D_ARRAY;
    function texture(unit,target,name,repeat=false){
        gl.activeTexture(gl.TEXTURE0+unit);
        const id=gl.createTexture();
        gl.bindTexture(target,id);
        for(const key of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])
            gl.texParameteri(target,key,gl.LINEAR);
        for(const key of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])
            gl.texParameteri(target,key,repeat?gl.REPEAT:gl.CLAMP_TO_EDGE);
        gl.uniform1i(loc(name),unit);
        return id;
    }
    texture(0,stack,'art');
    gl.texStorage3D(stack,1,gl.RGBA8,960,540,5);
    const sheets=Array.from({length:5},(_,i)=>{
        const c=document.createElement('canvas');
        c.width=960;c.height=540;
        const ctx=c.getContext('2d',{willReadFrequently:true});
        if(i===3) paintLoader(ctx); else paintDock(ctx,i);
        return c;
    });
    function upload(images=sheets){
        gl.activeTexture(gl.TEXTURE0);
        images.forEach((c,i)=>gl.texSubImage3D(stack,0,0,0,i,960,540,1,gl.RGBA,gl.UNSIGNED_BYTE,c));
    }
    upload();
    const mirror=texture(1,tex,'mirrorMap');
    gl.texStorage2D(tex,1,gl.RGBA8,960,540);
    const fbo=gl.createFramebuffer();
    gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,tex,mirror,0);
    if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)
        throw Error('反射先を作成できません');
    const {mask,cloud}=dockMaps();
    texture(2,tex,'surface');
    gl.texImage2D(tex,0,gl.RGBA8,960,178,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(mask.buffer));
    texture(3,tex,'mist',true);
    gl.texImage2D(tex,0,gl.RGBA8,256,256,0,gl.RGBA,gl.UNSIGNED_BYTE,cloud);
    function draw({seconds,layers,aligned,wave,probe=0}){
        gl.useProgram(dock);
        gl.disable(gl.BLEND);
        gl.uniform1i(loc('aligned'),aligned);
        gl.uniform1i(loc('layers'),layers);
        gl.uniform1f(loc('time'),seconds);
        gl.uniform1f(loc('wave'),wave);
        gl.uniform1i(loc('probe'),probe);
        gl.activeTexture(gl.TEXTURE1);
        gl.bindTexture(tex,null); // a sampled texture must never alias the current target
        gl.bindFramebuffer(gl.FRAMEBUFFER,fbo);
        gl.enable(gl.SCISSOR_TEST);
        gl.scissor(0,350,960,190);
        gl.uniform1i(loc('reflecting'),1);
        gl.drawArrays(gl.TRIANGLES,0,3);
        gl.disable(gl.SCISSOR_TEST);
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);
        gl.bindTexture(tex,mirror);
        gl.uniform1i(loc('reflecting'),0);
        gl.drawArrays(gl.TRIANGLES,0,3);
    }
    return {gl,draw,upload,program};
}
