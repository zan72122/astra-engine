// A fixed-time sample in the actual Studio. Do not encode until after readback.
({slot, p, legacy, hold, off, raw}) => {
  NagiFX.pause(true);
  NagiFX.select(slot,true);
  NagiFX.apply(p);
  const core = NagiFX.core, w = worlds[slot];
  if (hold) {
    core.pointer(840,300,1);
    core.advance(hold);
  }
  const g = $('gpu').getContext('webgl2'), box = $('stage').getBoundingClientRect();
  gl.begin();  // Apply any pending resize before allocating the readback buffer.
  const {width,height} = g.canvas;
  function read(n) {
    gl.begin();
    gl.paint(w,box,n);
    const b = new Uint8Array(width*height*4);
    g.readPixels(0,0,width,height,g.RGBA,g.UNSIGNED_BYTE,b);
    if (g.getError() !== g.NO_ERROR) throw Error('WebGL readback');
    return b;
  }
  const original = legacy || w.idx!==1 || !core.c2Render;
  const background = off ? read(0) : null;
  const n = original ? core.render(1) : core.c2Render(1,raw);
  const b = read(n);
  let clip=0, maxRun=0, bright=0, maxDelta=0, residual=0;
  for (let y=0; y<height; ++y) {
    let run=0;
    for (let x=0; x<width; ++x) {
      const i=(y*width+x)*4;
      if (Math.min(b[i],b[i+1],b[i+2])===255) {
        ++clip;
        maxRun=Math.max(maxRun,++run);
      } else run=0;
      if (Math.max(b[i],b[i+1],b[i+2])>=224) ++bright;
      if (off) {
        const d = Math.max(b[i]-background[i], b[i+1]-background[i+1], b[i+2]-background[i+2]);
        maxDelta=Math.max(maxDelta,d);
        if (d>=224) ++residual;
      }
    }
  }
  const stats = {ticks:core.ticks(), count:core.count(), seed:p.seed, sprites:n,
                 pixels:width*height, clip, maxRun, bright};
  if (off) Object.assign(stats,{residual,maxDelta});
  if (core.heading && w.idx===1 && !off) {
    const a = core.heading(1), s = viewScale(width,height);
    const x0=width/2+(core.nozzleX()-640)*s, y0=height/2+(core.nozzleY()-360)*s;
    const dx=-Math.cos(a)*s, dy=-Math.sin(a)*s;
    let reach=0, holes=0, run=0, gap=0;
    // Sweep cross sections along the exhaust axis at one logical pixel intervals.
    for (let k=1; k<=640; k++) {
      let peak=0;
      for (let j=-5; j<=5; ++j) {
        const x=Math.floor(x0+k*dx-j*dy), y=Math.floor(y0+k*dy+j*dx);
        if (x<0 || x>=width || y<0 || y>=height) throw Error('profile outside viewport');
        const i=((height-y-1)*width+x)*4;
        peak=Math.max(peak,b[i],b[i+1],b[i+2]);
      }
      if (peak>=224 && reach===k-1) reach=k;
      if (k<=80 && peak<224) {++holes;gap=Math.max(gap,++run);}
      else run=0;
    }
    Object.assign(stats,{reach,holes,gap});
  }
  return {...stats,image:g.canvas.toDataURL('image/webp',.94)};
}
