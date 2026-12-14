  // Scene::sky emits the first 420 sprites. Keep these on the C2 backdrop.
  const SKY = 420;
  const canIntegrate = !!(g.getExtension('EXT_color_buffer_float') ||
                          g.getExtension('EXT_color_buffer_half_float'));
  selector.disabled = !canIntegrate;
  if (!canIntegrate) {
    method = selector.value = 'add';
    selector.options[0].text = '加算（浮動小数点描画非対応）';
  }
  const resolve = program(`
    out vec2 uv;
    void main() {
      uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
      gl_Position=vec4(uv*2.-1.,0.,1.);
    }`, `/*resolve*/`);
  const stepUV = g.getUniformLocation(resolve,'stepUV');
  const field = g.getUniformLocation(resolve,'field');
  // Separate allocations for the main view and the smaller Studio tiles.
  const targets = new Map();
  function target(width, height, key) {
    let t = targets.get(key);
    if (t && t.width===width && t.height===height) {
      g.bindFramebuffer(g.FRAMEBUFFER,t.fb);
      return t;
    }
    if (t) {
      g.deleteFramebuffer(t.fb);
      g.deleteTexture(t.tex);
    }
    t = {width,height,fb:g.createFramebuffer(),tex:g.createTexture()};
    g.activeTexture(g.TEXTURE1);
    g.bindTexture(g.TEXTURE_2D,t.tex);
    g.texStorage2D(g.TEXTURE_2D,1,g.RGBA16F,width,height);
    for (const p of [g.TEXTURE_MIN_FILTER,g.TEXTURE_MAG_FILTER])
      g.texParameteri(g.TEXTURE_2D,p,g.LINEAR);
    for (const p of [g.TEXTURE_WRAP_S,g.TEXTURE_WRAP_T])
      g.texParameteri(g.TEXTURE_2D,p,g.CLAMP_TO_EDGE);
    g.bindTexture(g.TEXTURE_2D,null);
    g.activeTexture(g.TEXTURE0);
    g.bindFramebuffer(g.FRAMEBUFFER,t.fb);
    g.framebufferTexture2D(g.FRAMEBUFFER,g.COLOR_ATTACHMENT0,g.TEXTURE_2D,t.tex,0);
    if (g.checkFramebufferStatus(g.FRAMEBUFFER)!==g.FRAMEBUFFER_COMPLETE)
      throw Error('C03 RGBA16F framebuffer');
    targets.set(key,t);
    return t;
  }

  function integrate(w, n, args, scale, alpha) {
    const [,,width,height] = args;
    g.drawElements(g.TRIANGLES,SKY*6,g.UNSIGNED_INT,0);
    const t = target(width,height,width < canvas.width/2 ? 'tile' : 'main');
    g.viewport(0,0,width,height);
    g.scissor(0,0,width,height);
    g.clearColor(0,0,0,0);
    g.clear(g.COLOR_BUFFER_BIT);
    // ONE,ONE sums (colour * density, density) before the 8-bit conversion.
    g.drawElements(g.TRIANGLES,(n-SKY)*6,g.UNSIGNED_INT,SKY*6*4);
    g.bindFramebuffer(g.FRAMEBUFFER,null);
    g.viewport(...args);
    g.scissor(...args);
    g.useProgram(resolve);
    g.activeTexture(g.TEXTURE1);
    g.bindTexture(g.TEXTURE_2D,t.tex);
    g.uniform1i(field,1);
    const a = w.core.heading(alpha);
    const step = method==='axis' ? 2*scale : 0;
    g.uniform2f(stepUV,step*Math.cos(a)/width,-step*Math.sin(a)/height);
    g.drawArrays(g.TRIANGLES,0,3);
    g.bindTexture(g.TEXTURE_2D,null);
    g.activeTexture(g.TEXTURE0);
  }
