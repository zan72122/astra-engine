// A1 indexed quad batch. Interpolate in the same pixel space as the mirror.
function rainBatch({gl,program},core){
    const p=program(`
    uniform highp sampler2D stream;
    out vec2 uv;
    flat out vec4 tint;
    flat out float distanceZ;
    flat out int material;
    void main(){
        int i=gl_VertexID>>2;
        ivec2 base=ivec2(3*(i&255),i>>8);
        vec4 pose=texelFetch(stream,base,0);
        vec4 shape=texelFetch(stream,base+ivec2(1,0),0);
        tint=texelFetch(stream,base+ivec2(2,0),0);
        material=int(shape.y);
        distanceZ=shape.z;
        uv=vec2(gl_VertexID&1,(gl_VertexID>>1)&1)*2.-1.;
        vec2 normal=vec2(-pose.w,pose.z)/max(length(pose.zw),.0001);
        vec2 pos=pose.xy+uv.x*pose.zw+uv.y*shape.x*normal;
        gl_Position=vec4((pos-vec2(480.,270.))/vec2(480.,-270.),0.,1.);
    }`,`
    in vec2 uv;
    flat in vec4 tint;
    flat in float distanceZ;
    flat in int material;
    uniform highp sampler2DArray art;
    out vec4 color;
    void main(){
        vec2 pos=vec2(gl_FragCoord.x,540.-gl_FragCoord.y)/vec2(960.,540.);
        float a=material==3 ? exp2(-uv.y*uv.y*5.)*(1.-uv.x*uv.x)
                            : exp2(-45.*pow(abs(length(uv)-.8),2.));
        if(distanceZ<.5) a*=1.-texture(art,vec3(pos,4)).a;
        if(distanceZ<.39) a*=1.-texture(art,vec3(pos,3)).a;
        if(distanceZ<.24) a*=1.-texture(art,vec3(pos,2)).a;
        color=vec4(tint.rgb,a*tint.a);
    }`);
    gl.useProgram(p);
    gl.uniform1i(gl.getUniformLocation(p,'stream'),4);
    gl.uniform1i(gl.getUniformLocation(p,'art'),0);
    gl.activeTexture(gl.TEXTURE4);
    gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
    gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA32F,768,47);
    for(const f of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])
        gl.texParameteri(gl.TEXTURE_2D,f,gl.NEAREST);
    const indices=new Uint16Array(12000*6);
    for(let j=0;j<12000;j++){
        const i=j*4;
        indices.set([i,i+1,i+2,i+2,i+1,i+3],j*6);
    }
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,gl.createBuffer());
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,indices,gl.STATIC_DRAW);
    return function paint(alpha,bounded){
        const n=core.rainFrame(alpha);
        if(!n) return;
        const rows=Math.ceil(n/256);
        gl.useProgram(p);
        gl.activeTexture(gl.TEXTURE4);
        gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,768,rows,gl.RGBA,gl.FLOAT,
            new Float32Array(core.memory.buffer,core.data(),rows*768*4));
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA,bounded?gl.ONE_MINUS_SRC_ALPHA:gl.ONE);
        gl.drawElements(gl.TRIANGLES,6*n,gl.UNSIGNED_SHORT,0);
        gl.disable(gl.BLEND);
    };
}
