// Run all timed draws in one task. No animation frame can interleave with them.
({p, hold, samples}) => {
  NagiFX.pause(true);
  NagiFX.apply(p);
  const w = worlds[1], c = w.core;
  c.pointer(840,300,1);
  c.advance(hold);
  const n = c.c2Render(1,0);
  const g = $('gpu').getContext('webgl2');
  const debug = g.getExtension('WEBGL_debug_renderer_info');
  const timer = g.getExtension('EXT_disjoint_timer_query_webgl2');
  const bits = timer && g.getQuery(timer.TIME_ELAPSED_EXT, timer.QUERY_COUNTER_BITS_EXT);
  const box = $('stage').getBoundingClientRect();
  const pixel = new Uint8Array(4);
  const methods = Array.from(selector.options, o => o.value);
  if (selector.disabled) throw Error('no floating point attachment');
  const pending = [];
  const runs = Object.fromEntries(methods.map(key => [key, {wall:[],query:[]}]));
  const disjoint = () => timer && g.getParameter(timer.GPU_DISJOINT_EXT);
  disjoint(); // clear any indication from setup
  for (let i=-3; i<samples; ++i) {
    // Rotate the starting mode. One readback drains each submission.
    for (let j=0; j<methods.length; ++j) {
      method = methods[(j+i+3)%methods.length];
      const q = i>=0 && bits ? g.createQuery() : null;
      const t = performance.now();
      if (q) g.beginQuery(timer.TIME_ELAPSED_EXT,q);
      gl.begin();
      gl.paint(w,box,n);
      if (q) g.endQuery(timer.TIME_ELAPSED_EXT);
      g.readPixels(480,270,1,1,g.RGBA,g.UNSIGNED_BYTE,pixel);
      const elapsed = performance.now()-t;
      if (g.getError()) throw Error('timer/readback failure');
      if (i>=0) runs[method].wall.push(elapsed);
      if (q) pending.push([method,q]);
    }
  }
  if (c.ticks()!==360+hold) throw Error('state changed');
  const result = {hold,particles:c.count(),sprites:n,bits,runs,
                  renderer:debug && g.getParameter(debug.UNMASKED_RENDERER_WEBGL)};
  // WebGL exposes results only on a subsequent event loop turn.
  return new Promise((resolve, reject) => {
    const until = performance.now()+5000;
    function poll() {
      if (disjoint()) result.invalid='GPU_DISJOINT';
      if (!pending.every(([,q])=>g.getQueryParameter(q,g.QUERY_RESULT_AVAILABLE))) {
        if (performance.now()<until) return setTimeout(poll,10);
        result.invalid='query timeout';
      }
      for (const [key,q] of pending) {
        if (!result.invalid) runs[key].query.push(g.getQueryParameter(q,g.QUERY_RESULT)/1e6);
        g.deleteQuery(q);
      }
      if (g.getError()) reject(Error('query result'));
      else resolve(result);
    }
    setTimeout(poll,0);
  });
}
