const $=id=>document.getElementById(id);
const seed=72122, end=1440;
window.__engineReady=false;
window.__fps=window.__particleCount=0;
async function start() {
  const {instance}=await WebAssembly.instantiate(Uint8Array.from(atob('__WASM__'),s=>s.charCodeAt(0)),{});
  const core=instance.exports;
  core._initialize();
  const memory=core.memory.buffer;
  const pose=new Float32Array(memory,core.pose(),12);
  const renderFloor=surface($('floor'),core,seed);
  function stats(){
    const ptr=core.report();
    const [input,air,water,soil]=new Float64Array(memory,ptr,4);
    const [area,mark,bad,edge]=new Int32Array(memory,ptr+32,4);
    return {ticks:core.ticks(),count:core.count(),born:core.born(),landed:core.landed(),
            input,air,water,soil,area,mark,bad,edge};
  }
  const g=$('spray').getContext('2d',{willReadFrequently:true});
  const nav=document.querySelector('nav'),clock=$('time').firstElementChild;
  const stages=[...nav.querySelectorAll('button')];
  const checkpoints=[];
  const state=new Uint8Array(memory,core.state(),core.bytes());
  const speeds=[1,.5,.25];
  let still=false,phase;
  let line=[],paused=true,speed=0,acc=0,last=0,frames=0,span=0;
  for(const b of stages){
    b.style.setProperty('--x',100*b.dataset.k/end+'%');
    b.onclick=()=>{seek(+b.dataset.k);pause(false)};
  }
  function label(id,text) {
    if($(id).textContent!==text)$(id).textContent=text;
  }
  function hud(){
    const s=stats(),k=s.ticks;
    const percent=s.input?Math.floor(100*s.soil/s.input+.00001):0;
    label('absorbed',percent+'%');
    label('count',String(s.count));
    label('fps',paused||!window.__fps?'–':window.__fps.toFixed(1));
    clock.textContent=(k/120).toFixed(2);
    $('seek').value=k;
    $('seek').setAttribute('aria-valuetext',clock.textContent+' 秒');
    nav.style.setProperty('--pos',100*k/end+'%');
    const current=stages.filter(b=>+b.dataset.k<=k).at(-1);
    if(current!==phase){
      phase?.removeAttribute('aria-current');
      phase=current;phase.setAttribute('aria-current','step');
    }
  }
  function draw(trace=true,gain=.58,ribbon=true) {
    renderFloor(pose,trace,gain);
    const settled=core.ticks()>=420 && !core.count();
    if(!settled||!still){
      g.setTransform(g.canvas.width/1280,0,0,g.canvas.height/720,0,0);
      g.clearRect(0,0,1280,720);
      pail(g,pose,core.ticks()/120);
      line=spray(g,core,pose,ribbon);
    }
    still=settled;
    window.__particleCount=core.count();hud();
  }
  function frame(k,{flow=true,trace=true,gain=.58,ribbon=true}={}) {
    core.reset(seed,flow?1:0);core.advance(Math.max(0,Math.min(end,k)));
    pause(true);
    diagnostic=!flow;
    draw(trace,gain,ribbon);return stats();
  }
  function resize(){
    still=false;
    const rect=$('floor').getBoundingClientRect();
    const w=Math.max(2,Math.round(Math.min(1920,rect.width*devicePixelRatio)));
    for(const id of ['floor','spray']){
      $(id).width=w;$(id).height=Math.round(w*9/16);
    }
  }
  // Cache a second at a time. Dragging backwards restores the closest
  // earlier checkpoint, then runs the same 120 Hz updates as playback.
  let diagnostic=false;
  function moveTo(k){
    k=Math.min(end,Math.max(0,Math.round(k)));
    let i=Math.floor(k/120);
    while(!checkpoints[i]&&i>0)i--;
    if(diagnostic||k<core.ticks()||i*120>core.ticks()){
      state.set(checkpoints[i]);diagnostic=false;
    }
    while(k>core.ticks()){
      const delta=Math.min(k-core.ticks(),120-core.ticks()%120);
      core.advance(delta);
      const tick=core.ticks();
      if(tick%120===0)checkpoints[tick/120]??=state.slice();
    }
  }
  function seek(k){
    last=acc=0;
    moveTo(k);draw();
  }
  function pause(stop){
    if(!stop&&core.ticks()===end)seek(0);
    if(!stop&&diagnostic)seek(core.ticks());
    paused=stop;last=acc=span=frames=0;
    window.__fps=0;
    $('play').querySelector('path').setAttribute('d',paused?'M7 4v16l13-8z':'M7 5h3v14H7zM15 5h3v14h-3z');
    const label=paused?(core.ticks()===end?'もう一度再生':'再生'):'一時停止';
    $('play').setAttribute('aria-label',label);
    $('play').title=label+'（Space）';hud();
  }
  function tick(time){
    if(!paused&&!document.hidden){
      if(last){
        const elapsed=(time-last)*.001;
        span+=elapsed;frames++;
        if(span>=.5){window.__fps=frames/span;frames=span=0}
        acc+=Math.min(.1,elapsed)*120*speeds[speed];
        const n=Math.min(12,Math.floor(acc));acc-=n;
        moveTo(core.ticks()+n);
        if(core.ticks()===end)pause(true);
        draw();
      }
      last=paused?0:time;
    }
    requestAnimationFrame(tick);
  }
  function step(n){seek(core.ticks()+n);pause(true)}
  $('play').onclick=()=>pause(!paused);
  document.querySelector('main').onclick=$('play').onclick;
  $('restart').onclick=()=>{seek(0);pause(false)};
  $('step').onclick=()=>step(1);
  $('speed').onclick=()=>{
    speed=(speed+1)%speeds.length;$('speed').textContent=speeds[speed]+'×';
  };
  $('seek').oninput=()=>{seek(+$('seek').value);pause(true)};
  document.addEventListener('keydown',e=>{
    if(e.ctrlKey||e.metaKey||e.altKey)return;
    if(e.key===' '&&e.target.tagName!=='BUTTON')pause(!paused);
    else if(e.key==='ArrowRight'&&e.target!==$('seek'))step(1);
    else if(e.key==='ArrowLeft'&&e.target!==$('seek'))step(-1);
    else if(e.key.toLowerCase()==='r')$('restart').click();
    else return;
    e.preventDefault();
  });
  document.addEventListener('visibilitychange',()=>{last=span=frames=0});
  window.addEventListener('resize',()=>{resize();draw()});
  core.reset(seed,1);checkpoints[0]=state.slice();
  resize();draw();
  window.NagiFX={core,frame,stats,seek,pause,get paused(){return paused},get line(){return line}};
  $('loading').hidden=true;
  window.__engineReady=true;
  pause(matchMedia('(prefers-reduced-motion: reduce)').matches);
  requestAnimationFrame(tick);
}
start().catch(err=>{$('error').textContent=String(err);console.error(err)});
