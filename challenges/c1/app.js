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
  let line=[];
  function draw(trace=true,gain=.58,ribbon=true) {
    renderFloor(pose,trace,gain);
    const g=$("spray").getContext("2d",{willReadFrequently:true});
    g.setTransform(g.canvas.width/1280,0,0,g.canvas.height/720,0,0);
    g.clearRect(0,0,1280,720);
    pail(g,pose,core.ticks()/120);
    line=spray(g,core,pose,ribbon);
    window.__particleCount=core.count();
  }
  function frame(k,{flow=true,trace=true,gain=.58,ribbon=true}={}) {
    core.reset(seed,flow?1:0);core.advance(k);
    draw(trace,gain,ribbon);return stats();
  }
  function resize(){
    const rect=$('floor').getBoundingClientRect();
    const w=Math.max(1,Math.round(Math.min(1920,rect.width*devicePixelRatio)));
    for(const id of ['floor','spray']){
      $(id).width=w;$(id).height=Math.round(w*9/16);
    }
  }
  resize();frame(480);
  window.NagiFX={core,frame,stats,get line(){return line}};
  window.__engineReady=true;
}
start().catch(err=>{$('error').textContent=String(err);console.error(err)});
