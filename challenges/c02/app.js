const $ = s => document.querySelector(s);
const variants = {
  J0:[0,0], J4:[4,0], J8:[8,0], J16:[16,0], J32:[32,0],
  G2:[2,1], G4:[4,1], S2:[2,1.4], S4:[4,1.4], S8:[8,1.4]
};
for (const key of ['J8','S4','S8']) {
  for (const strength of [1.5,4.5,12]) variants[key+'v'+strength]=[...variants[key],strength];
}
function describe(id) {
  const [n,r,e=0]=variants[id];
  const method=r===0?'Jacobi':r===1?'GS':'SOR';
  return n ? method+' × '+n+(e?'　渦 '+e:'') : '圧力補正なし';
}

function resetScene(c,id) {
  const p=preset;
  c.reset(0,p.seed);
  const [n,r,e=0]=variants[id];
  c.configure(n,r,e);
  c.emitter(p.rateOverTime,...p.startLifetime,...p.startSpeed,...p.startSize,p.spread,p.drag,
            ...p.gravity,...p.wind,p.fluidCoupling);
  p.sizeOverLifetime.forEach(row=>c.sizeKey(...row));
  p.colorOverLifetime.forEach(([u,col,a])=>c.colorKey(u,parseInt(col.slice(1),16),a));
  for (const f of p.fields) c.field(...f.center,f.radius,f.attraction,f.vortex);
  for (const o of p.colliders) c.collider(['floor','circle','box'].indexOf(o.type),
    ...o.center,...o.halfSize,o.bounce,o.friction);
  c.tune(...p.controls);
}

function drawHeat(canvas,heat) {
  const ctx=canvas.getContext('2d');
  for (let i=0; i<heat.length; i++) {
    const v=heat[i], s=Math.min(1,Math.abs(v)/1.5);
    ctx.fillStyle=v<0 ? `rgb(${9+40*s},${21+186*s},${38+199*s})`
                      : `rgb(${9+246*s},${21+162*s},${38+42*s})`;
    ctx.fillRect(i%W*10,Math.floor(i/W)*10,10,10);
  }
}

function init() {
  const mod=new WebAssembly.Module(Uint8Array.from(atob(binary),c=>c.charCodeAt(0)));
  const gpu=document.createElement('canvas');
  gpu.width=960; gpu.height=540;
  const gl=createRenderer(gpu);
  const input=$('#input'), view=$('#view'), time=$('input');
  const slots=['J8','J16'].map((id,i)=>{
    const core=new WebAssembly.Instance(mod,{}).exports;
    core._initialize();
    const box=document.createElement('article');
    box.innerHTML=`<div class="settings"><strong>${i?'B':'A'}</strong>
       <select aria-label="条件 ${i?'B':'A'}"></select></div>
       <canvas width="960" height="540"></canvas>
       <div class="stats">${['発散 RMS /s','上限到達率','渦度 RMS /s'].map(x=>`<span>${x}<em></em></span>`).join('')}</div>`;
    $('main').append(box);
    const menu=box.querySelector('select');
    for (const key of Object.keys(variants)) menu.add(new Option(describe(key),key));
    menu.value=id;
    menu.onchange=()=>render();
    return {core,menu,canvas:box.querySelector('canvas'),labels:box.querySelectorAll('em'),tick:0};
  });
  function draw(slot) {
    const {core,menu,canvas,labels}=slot, t=+time.value;
    const path=menu.value+'/'+input.value+'/'+(view.value==='water');
    if (slot.path!==path || t<slot.tick) {
      slot.path=path; slot.tick=0;
      resetScene(core,menu.value);
    }
    if (view.value==='water') core.advance(2*(t-slot.tick));
    else core.gridSteps(+input.value,slot.tick,t-slot.tick);
    slot.tick=t;
    const u=field(core), heat=new Float32Array(W*H);
    const stats=sampleGrid(u,heat);
    labels[0].textContent=Math.sqrt(stats.d2/interior).toFixed(3);
    labels[1].textContent=(100*stats.capped/interior).toFixed(3)+'%';
    labels[2].textContent=Math.sqrt(stats.curl2/interior).toFixed(3);
    if (view.value==='water') {
      gl.paint({idx:0,core},{x:0,bottom:innerHeight,width:innerWidth,height:innerHeight},core.render(1));
      canvas.getContext('2d').drawImage(gpu,0,0);
    } else if (view.value==='lines') drawStreamlines(canvas,u);
    else drawHeat(canvas,heat);
  }
  function render() {
    if (+input.value && view.value==='water') view.value='lines';
    view.querySelector('[value="water"]').disabled=!!+input.value;
    $('#key').textContent={
      lines:'線の明るい側が下流。速い場所ほど長く明るく描きます。色は線を見分けるためのものです。',
      water:'D1 の飛沫と主帯に、選んだ格子の速度を反映します。',
      heat:'発散が正なら橙、負なら水色。0 は紺、絶対値 1.5 /s 以上で最も明るくなります。'
    }[view.value];
    $('output').textContent=(time.value/60).toFixed(2)+' / 6 s';
    slots.forEach(draw);
  }
  let playing=false, last=0, acc=0;
  function pause() {
    playing=false; $('#play').textContent='再生';
  }
  function loop(now) {
    if (!playing) return;
    acc+=Math.min(.1,(now-last)/1000)*60; last=now;
    if (acc>=1) {
      time.value=+time.value+Math.floor(acc);
      acc%=1;
      render();
      if (+time.value===+time.max) pause();
    }
    if (playing) requestAnimationFrame(loop);
  }
  $('#play').onclick=()=>{
    if (playing) return pause();
    if (+time.value===+time.max) time.value=0;
    playing=true; last=performance.now(); acc=0;
    $('#play').textContent='停止';
    requestAnimationFrame(loop);
  };
  $('#rewind').onclick=()=>{pause(); time.value=0; render()};
  $('#next').onclick=()=>{pause(); time.value=+time.value+1; render()};
  time.oninput=()=>{pause(); render()};
  input.onchange=view.onchange=render;
  window.NagiFX={slots,pause,frame(t,a,b,mode='lines',source=0) {
    pause(); time.value=t; input.value=source; view.value=mode;
    slots[0].menu.value=a; slots[1].menu.value=b; render();
  }};
  render();
  window.__engineReady=true;
}
try { init(); }
catch (err) { $('#error').textContent=err.message; throw err; }
