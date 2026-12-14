// Same 1..640 nearest-neighbour profile as C2/metrics.js, retaining the tail.
({slot, p, hold, capture}) => {
  NagiFX.pause(true);
  NagiFX.select(slot,true);
  NagiFX.apply(p);
  const w = worlds[slot], c = w.core;
  if (hold) {
    c.pointer(840,300,1);
    c.advance(hold);
  }
  const n = c.c2Render(1,0);
  const batch = new Uint8Array(c.memory.buffer,c.data(),n*12*4);
  const original = batch.slice();
  const g = $('gpu').getContext('webgl2');
  const box = $('stage').getBoundingClientRect();
  gl.begin();
  const {width,height} = g.canvas;
  if (width!==960 || height!==540 || selector.disabled) throw Error('invalid test setup');
  function read(count) {
    gl.begin();
    gl.paint(w,box,count);
    const bytes = new Uint8Array(width*height*4);
    g.readPixels(0,0,width,height,g.RGBA,g.UNSIGNED_BYTE,bytes);
    if (g.getError()) throw Error('WebGL readback');
    return bytes;
  }
  function profile(bytes) {
    const a = c.heading(1), s = viewScale(width,height);
    const x0=width/2+(c.nozzleX()-640)*s, y0=height/2+(c.nozzleY()-360)*s;
    const dx=-Math.cos(a)*s, dy=-Math.sin(a)*s;
    let bits = '';
    for (let k=1; k<=640; ++k) {
      let peak=0;
      for (let j=-5; j<=5; ++j) {
        const x=Math.floor(x0+k*dx-j*dy), y=Math.floor(y0+k*dy+j*dx);
        if (x<0 || x>=width || y<0 || y>=height) throw Error('profile outside viewport');
        const i=((height-y-1)*width+x)*4;
        peak=Math.max(peak,bytes[i],bytes[i+1],bytes[i+2]);
      }
      bits += peak>=224 ? '1' : '0';
    }
    return bits;
  }
  function stats(bytes) {
    let clip=0, maxRun=0, near=0, bright=0;
    for (let y=0; y<height; ++y) {
      let run=0;
      for (let x=0; x<width; ++x) {
        const i=(y*width+x)*4;
        const lo=Math.min(bytes[i],bytes[i+1],bytes[i+2]);
        if (lo===255) { ++clip; maxRun=Math.max(maxRun,++run); }
        else run=0;
        if (lo>=245) ++near;
        if (Math.max(bytes[i],bytes[i+1],bytes[i+2])>=224) ++bright;
      }
    }
    return {clip,maxRun,near,bright};
  }
  const checkAxis = w.idx===1 && p.rateOverTime>0;
  const sky = checkAxis ? profile(read(420)) : null;
  const modes = {};
  let baseline;
  for (const option of selector.options) {
    method = option.value;
    const bytes = read(n);
    if (method==='add') baseline=bytes;
    const row = stats(bytes);
    if (checkAxis) row.bits=profile(bytes);
    else if (!bytes.every((x,i)=>x===baseline[i])) throw Error('control scene changed');
    if (capture) row.image=g.canvas.toDataURL('image/webp',.96);
    if (!batch.every((x,i)=>x===original[i]) || c.ticks()!==360+hold)
      throw Error('batch or time changed');
    modes[method] = row;
  }
  return {seed:p.seed,ticks:c.ticks(),count:c.count(),sprites:n,
          skyHits:sky && sky.split('1').length-1, modes};
}
