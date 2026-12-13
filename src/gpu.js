// WebGL2. One context, one float texture and one indexed batch per view.
function createRenderer(canvas) {
  const g=canvas.getContext('webgl2',{alpha:false,depth:false,stencil:false,antialias:false,powerPreference:'high-performance'});
  if(!g)throw Error('WebGL 2 を有効にして開いてください');
  function program(vert,frag) {
    const p=g.createProgram();
    for(const [type,source] of [[g.VERTEX_SHADER,vert],[g.FRAGMENT_SHADER,frag]]){
      const s=g.createShader(type);g.shaderSource(s,'#version 300 es\nprecision highp float;\n'+source);
      g.compileShader(s);
      if(!g.getShaderParameter(s,g.COMPILE_STATUS))throw Error(g.getShaderInfoLog(s));
      g.attachShader(p,s);g.deleteShader(s);
    }
    g.linkProgram(p);if(!g.getProgramParameter(p,g.LINK_STATUS))throw Error(g.getProgramInfoLog(p));
    return p;
  }
  const bg=program(`
    out vec2 uv;
    void main(){
      uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
      gl_Position=vec4(2.*uv-1.,0.,1.);
    }`,`
    in vec2 uv;uniform int mood;out vec4 outColor;
    void main(){
      vec2 q=uv-vec2(.5,.51);
      float a=max(0.,1.-length(q*vec2(1.29,1.72)));
      float b=max(0.,1.-length((q-vec2(.22,.18))*vec2(1.85,2.45)));
      float noise=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.00584))));
      vec3 col=vec3(.012,.026,.065)+vec3(.004,.065,.116)*a+vec3(.0,.055,.055)*b;
      if(mood==1)col=vec3(.041,.019,.036)+vec3(.147,.029,.018)*a+vec3(.099,.032,.006)*b;
      if(mood==2)col=vec3(.032,.019,.096)+vec3(.08,.055,.16)*a+vec3(.089,.0,.071)*b;
      outColor=vec4(col+(noise-.5)*.009,1.);
    }`);
  const fx=program(`
    uniform highp sampler2D stream;
    out vec2 uv;flat out int id;flat out vec4 c;uniform vec2 ratio;
    void main(){
      int i=gl_VertexID>>2;
      ivec2 base=ivec2((i&255)*3,i>>8);
      vec4 axes=texelFetch(stream,base,0);
      vec4 params=texelFetch(stream,base+ivec2(1,0),0);
      vec2 shape=params.xy,tail=params.zw;
      vec4 tint=texelFetch(stream,base+ivec2(2,0),0);
      vec2 corner=vec2(gl_VertexID&1,(gl_VertexID>>1)&1)*2.-1.;
      vec2 ax=axes.zw;
      vec2 ny=vec2(-ax.y,ax.x)*(shape.x/max(length(ax),.00001));
      vec2 point=axes.xy+ax*corner.x+ny*corner.y;
      id=int(shape.y);
      if(any(notEqual(tail,vec2(0.)))){
        point=corner.x<0.?axes.xy+shape*corner.y:axes.zw+tail*corner.y;
        id=4;
      }
      gl_Position=vec4((point-vec2(640.,360.))*ratio,0.,1.);
      uv=corner;c=tint;
    }`,`
    in vec2 uv;flat in int id;flat in vec4 c;out vec4 outColor;
    void main(){
      vec2 q=abs(uv);float r=dot(q,q);
      float a=0.;vec3 col=c.rgb;
      if(id==0){a=exp2(-r*7.)+.33*exp2(-r*26.);}
      else if(id==1){a=max(0.,exp2(-r*6.)-.016);}
      else if(id==2){
        float k=pow(max(0.,1.-sqrt(q.x)-sqrt(q.y)),.52);
        float spark=exp2(-22.*q.x*q.y-2.*r)*max(0.,1.-r);
        a=.34*spark+k+1.3*exp2(-r*60.);
        col+=vec3(.35)*k;
      }else if(id==3){a=exp2(-q.y*q.y*5.)*max(0.,1.-q.x*q.x);}
      else if(id==4){a=exp2(-q.y*q.y*5.7);}
      else if(id==5){
        float d=sqrt(r);
        a=.62*exp2(-550.*(d-.84)*(d-.84))+.11*max(0.,1.-r);
        vec2 h=uv+vec2(.36,.52);
        a+=1.2*exp2(-dot(h,h)*38.);
      }else{
        float angle=atan(uv.x,-uv.y);
        float rr=.49+.31*cos(5.*angle);
        a=1.-smoothstep(rr-.09,rr+.01,sqrt(r));
        col+=vec3(.32)*a;
      }
      outColor=vec4(col*c.a*a,1.);
    }`);
  const vao=g.createVertexArray();
  const mood=g.getUniformLocation(bg,'mood'),ratio=g.getUniformLocation(fx,'ratio');
  // 256 sprites / row. Use indexed triangles so software rasterizers can
  // batch the whole stream instead of submitting one tiny strip per sprite.
  const indices=new Uint32Array(31000*6);
  for(let j=0;j<31000;j++){let i=j*4;indices.set([i,i+1,i+2,i+2,i+1,i+3],j*6)}
  g.bindVertexArray(vao);
  g.bindBuffer(g.ELEMENT_ARRAY_BUFFER,g.createBuffer());
  g.bufferData(g.ELEMENT_ARRAY_BUFFER,indices,g.STATIC_DRAW);
  g.bindTexture(g.TEXTURE_2D,g.createTexture());
  g.texStorage2D(g.TEXTURE_2D,1,g.RGBA32F,768,122);
  for(const k of [g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER])g.texParameteri(g.TEXTURE_2D,k,g.NEAREST);
  g.blendFunc(g.ONE,g.ONE);
  function begin(){
    const dpr=Math.min(window.devicePixelRatio||1,1.75,Math.sqrt(2250000/(innerWidth*innerHeight)));
    const w=Math.round(innerWidth*dpr),h=Math.round(innerHeight*dpr);
    if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
    g.disable(g.SCISSOR_TEST);g.clearColor(.041,.046,.065,1);g.clear(g.COLOR_BUFFER_BIT);
    g.enable(g.SCISSOR_TEST);
  }
  function paint(w,box,n,test=false){
    let sx=canvas.width/innerWidth,sy=canvas.height/innerHeight;
    let width=Math.round(box.width*sx),height=Math.round(box.height*sy);
    if(!width||!height)return;
    const args=[Math.round(box.x*sx),Math.round((innerHeight-box.bottom)*sy),width,height];
    g.viewport(...args);g.scissor(...args);
    g.bindVertexArray(null);g.disable(g.BLEND);g.useProgram(bg);g.uniform1i(mood,w.idx);
    g.drawArrays(g.TRIANGLES,0,3);
    g.bindVertexArray(vao);g.useProgram(fx);g.enable(g.BLEND);
    let s=test?width/1280:viewScale(width,height);
    g.uniform2f(ratio,2*s/width,-2*s/height);
    const rows=Math.ceil(n/256);
    const pixels=new Float32Array(w.core.memory.buffer,w.core.data(),rows*768*4);
    g.texSubImage2D(g.TEXTURE_2D,0,0,0,768,rows,g.RGBA,g.FLOAT,pixels);
    g.drawElements(g.TRIANGLES,n*6,g.UNSIGNED_INT,0);
  }
  return {begin,paint,lost:()=>g.isContextLost()};
}
function viewScale(w,h){return Math.min(w/1200,h/685);}
