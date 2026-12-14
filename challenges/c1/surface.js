// WebGL 2, one full-screen triangle. Map coordinates are top-down on both sides.
function surface(canvas,core,seed) {
  const gl=canvas.getContext('webgl2',{antialias:false,alpha:false,depth:false,stencil:false});
  if(!gl)throw Error('WebGL 2 を有効にしてください');
  const program=gl.createProgram();
  function shader(type,src) {
    const s=gl.createShader(type);
    gl.shaderSource(s,'#version 300 es\nprecision highp float;\n'+src);gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(program,s);gl.deleteShader(s);
  }
  shader(gl.VERTEX_SHADER,`
    out vec2 uv;
    void main(){
      vec2 v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
      gl_Position=vec4(v*2.-1.,0.,1.);uv=vec2(v.x,1.-v.y);
    }`);
  shader(gl.FRAGMENT_SHADER,`
    in vec2 uv;
    out vec4 result;
    uniform sampler2D stone, sky, field;
    uniform vec4 grid;
    uniform vec3 bucket,rings[6];
    uniform float time,history,shine;
    const vec2 size=vec2(1280.,720.);
    float sat(float v){return clamp(v,0.,1.);}
    float column(vec2 p){return texture(field,p).r;}
    void main(){
      vec2 px=uv*size;
      vec3 base=texture(stone,uv).rgb;
      // The same stone grain breaks up the edge of the thin film and the stain.
      float grain=base.g-texture(stone,uv+vec2(4.,1.)/size).g;
      vec2 p=(px-vec2(0.,grid.z))/vec2(1280.,grid.w);
      vec4 cell=texture(field,p);
      float soil=cell.g+grain*.18;
      float wet=smoothstep(.055,.30,soil)*(.58+.42*smoothstep(.18,.98,soil))*history;
      vec3 col=base*mix(vec3(1.),vec3(.575,.556,.55),wet);
      if(cell.r>.02){
        float h=cell.r+grain*.13;
        vec2 e=vec2(grid.x,0.),f=vec2(0.,grid.y);
        vec2 slope=vec2(column(p+e)-column(p-e),column(p+f)-column(p-f));
        vec2 current=cell.ba-.5;
        vec2 n=slope*1.32+current*1.23;
        for(int i=0;i<6;i++){
          float age=time-rings[i].z;
          if(age<3.){
            vec2 q=(px-rings[i].xy)*vec2(1.,1.778);
            float r=length(q);
            float phase=r-age*168.+3.*sin(q.x*.029+time);
            float wave=exp2(-phase*phase*.0013)*sin(phase*.163);
            n+=q/max(1.,r)*wave*.255*(1.-smoothstep(.4,3.,age));
          }
        }
        vec2 caustic=vec2(sin(px.x*.076+time*2.+sin(px.y*.24)),
                          cos(px.y*.23+time*3.+cos(px.x*.034)));
        n+=caustic*.027;
        vec3 under=texture(stone,uv+n*vec2(.009,-.008)).rgb;
        vec3 reflection=texture(sky,uv+n*vec2(.15,.21)+caustic*.008).rgb;
        float depth=smoothstep(.08,.85,h);
        vec3 water=under*vec3(.46,.85,.94);
        water=mix(water,vec3(.035,.66,.77),depth*.56);
        water=mix(water,reflection,.36+.24*depth);
        float light=dot(n,vec2(-.38,-.93));
        float highlight=smoothstep(.15,.38,light);
        water+=vec3(.55,.47,.35)*highlight*shine;
        water+=vec3(.36,.39,.37)*shine*smoothstep(.18,.34,-light)*smoothstep(.0,.89,caustic.y);
        // A dark contact line under a narrow, directional white meniscus.
        float line=1.-smoothstep(.117,.155,h);
        water*=1.-.42*line;
        float edge=smoothstep(.119,.146,h)*(1.-smoothstep(.146,.188,h));
        water+=edge*sat(.44+light*3.+sin(px.x*.15)*.22)*vec3(.86,.87,.82);
        col=mix(col,water,smoothstep(.075,.11,h));
      }
      vec2 v=px-bucket.xy;
      vec2 d=vec2(dot(v,vec2(.926,.378)),dot(v,vec2(-.378,.926)));
      float shadow=length(d/vec2(157.,70.));
      float raised=smoothstep(94.,242.,bucket.z);
      col*=1.-(1.-smoothstep(.48-raised*.42,1.08+raised*.38,shadow))
              *vec3(.51,.47,.39)*(1.-raised*.43);
      result=vec4(col,1.);
    }`);
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(program));
  gl.useProgram(program);
  const loc=name=>gl.getUniformLocation(program,name);
  const shine=loc('shine'),rings=loc('rings'),bucket=loc('bucket'),time=loc('time'),history=loc('history');
  const w=core.width(),h=core.height();
  gl.uniform4f(loc('grid'),1/w,1/h,core.top(),core.span());
  const sources=garden(seed);
  ['stone','sky','field'].forEach((name,i)=>{
    gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
    gl.uniform1i(loc(name),i);
    for(const f of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,f,gl.LINEAR);
    for(const f of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,f,gl.CLAMP_TO_EDGE);
    if(i<2)gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,sources[i]);
    else gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA8,w,h);
  });
  return (pose,trace,gain)=>{
    gl.viewport(0,0,canvas.width,canvas.height);
    const lift=pose[10];
    gl.uniform3f(bucket,pose[0]+.39*lift,pose[1]+1.1*lift,lift);
    gl.uniform3fv(rings,new Float32Array(core.memory.buffer,core.rings(),18));
    gl.uniform1f(time,core.ticks()/120);
    gl.uniform1f(shine,gain);
    gl.uniform1f(history,trace?1:0);
    const map=new Uint8Array(core.memory.buffer,core.texture(),w*h*4);
    gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,map);
    gl.drawArrays(gl.TRIANGLES,0,3);
  };
}
