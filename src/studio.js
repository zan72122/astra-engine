const $=s=>document.getElementById(s);
const original='<!doctype html>\n'+document.documentElement.outerHTML;
const defaults=JSON.parse($('presetData').textContent);
const first=Number(document.documentElement.dataset.start);
const styles=['water','boost','stars'], accents=['#63dfed','#ff9969','#ed9aff'];
const labels=['WATER','BOOST','STARDUST'];
const hints=['ドラッグで水流を動かす','押して加速 ・ ドラッグで噴射口を動かす','ドラッグで星の軌跡を描く'];
const icons={
  grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  expand:'M4 9V4h5m6 0h5v5M4 15v5h5m6 0h5v-5',
  down:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  up:'M12 15V3m-5 5 5-5 5 5M4 15v5h16v-5',
  restart:'M3 10a9 9 0 1 1 2 8M3 4v6h6',
  play:'M6 4v16l13-8z',pause:'M8 5v14M16 5v14',step:'M5 5v14l10-7zM19 5v14',
  code:'m7 6-6 6 6 6m10-12 6 6-6 6M14 4l-4 16',
  sliders:'M3 6h3m4 0h11M3 18h11m4 0h3M3 12h10m4 0h4M6 4v4h4V4zM13 10v4h4v-4zM14 16v4h4v-4z',
  hand:'M7 14V5a2 2 0 0 1 4 0v6-3a1.7 1.7 0 0 1 3.4 0v3-2a1.7 1.7 0 0 1 3.4 0v3-1a1.65 1.65 0 0 1 3.3 0v4c0 9-10 9-13 5l-5-6c-1.7-2 .7-4 2.4-2z'
};
function icon(name){return '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+icons[name]+'"/></svg>'}
document.querySelectorAll('[data-icon]').forEach(e=>e.insertAdjacentHTML('afterbegin',icon(e.dataset.icon)));
let timer;
function notice(s,sticky=false){
  clearTimeout(timer);$('msg').textContent=s;$('msg').hidden=false;
  if(!sticky)timer=setTimeout(()=>$('msg').hidden=true,4100);
}
window.__engineReady=false;window.__fps=0;window.__particleCount=0;
function validate(p){
  const req=(b,k)=>{if(!b)throw Error('設定を確認してください　'+k)};
  function num(k,x,lo,hi){req(Number.isFinite(x)&&x>=lo&&x<=hi,k+'  ['+lo+' … '+hi+']')}
  function arr(k,a,n,lo,hi){req(Array.isArray(a)&&a.length===n,k);a.forEach(x=>num(k,x,lo,hi))}
  function list(k,v,min=0){req(Array.isArray(v)&&v.length>=min&&v.length<=8,k)}
  req(p&&styles.includes(p.style),'style');req(typeof p.name==='string'&&p.name.trim()&&p.name.length<=32,'name');
  num('seed',p.seed,1,2147483647);req(Number.isInteger(p.seed),'seed');
  num('rateOverTime',p.rateOverTime,0,10000);num('spread',p.spread,0,180);
  num('drag',p.drag,0,40);num('fluidCoupling',p.fluidCoupling,0,40);
  for(const [k,a,b] of [['startLifetime',.02,15],['startSpeed',0,2200],['startSize',.1,32]]){
    arr(k,p[k],2,a,b);req(p[k][1]>=p[k][0],k)
  }
  for(const k of ['gravity','wind'])arr(k,p[k],2,-5000,5000);
  arr('controls',p.controls,4,0,2);
  for(const k of ['sizeOverLifetime','colorOverLifetime']){
    list(k,p[k],2);let prev=-1;
    for(const row of p[k]){
      req(Array.isArray(row)&&row.length===(k==='sizeOverLifetime'?2:3),k);
      num(k,row[0],0,1);req(row[0]>prev,k+' の時間順');prev=row[0];
      if(row.length===2)num(k,row[1],0,5);
      else{req(typeof row[1]==='string'&&/^#[a-f0-9]{6}$/i.test(row[1]),k);num(k,row[2],0,1)}
    }
  }
  list('fields',p.fields);list('colliders',p.colliders);
  for(const f of p.fields){
    arr('center',f.center,2,-4000,4000);num('radius',f.radius,1,4000);
    for(const k of ['attraction','vortex'])num(k,f[k],-10000,10000);
  }
  for(const c of p.colliders){
    req(['floor','circle','box'].includes(c.type),'type');
    arr('center',c.center,2,-4000,4000);arr('halfSize',c.halfSize,2,0,4000);
    for(const k of ['friction','bounce'])num(k,c[k],0,1);
  }
  return p;
}
const json=p=>JSON.stringify(p,null,2);
const clone=p=>JSON.parse(JSON.stringify(p));
const worlds=[],tiles=[],drafts=['','',''];
let active=Math.max(0,first),solo=first>=0,editing=false,paused=false,pace=1;
let gl,mod,prev=0,acc=0,frames=0,span=0,fps=0,held=null;
function applyPreset(w,config,prewarm=true){
  const p=validate(clone(config)),c=w.core;
  w.p=p;w.idx=styles.indexOf(p.style);
  c.reset(w.idx,p.seed);
  c.emitter(p.rateOverTime,...p.startLifetime,...p.startSpeed,...p.startSize,p.spread,p.drag,...p.gravity,...p.wind,p.fluidCoupling);
  p.sizeOverLifetime.forEach(row=>c.sizeKey(...row));
  p.colorOverLifetime.forEach(([u,col,a])=>c.colorKey(u,parseInt(col.slice(1),16),a));
  for(const f of p.fields)c.field(...f.center,f.radius,f.attraction,f.vortex);
  for(const o of p.colliders)c.collider(['floor','circle','box'].indexOf(o.type),...o.center,...o.halfSize,o.bounce,o.friction);
  c.tune(...p.controls);
  if(prewarm)c.advance(360);
}
function init(i){
  if(!worlds[i]){
    const core=new WebAssembly.Instance(mod,{}).exports;core._initialize();
    worlds[i]={core};applyPreset(worlds[i],defaults[i]);
  }
  return worlds[i];
}
function isEditor(on){
  editing=on;
  $('json').setAttribute('aria-pressed',on);$('sliders').setAttribute('aria-pressed',!on);
  $('editor').hidden=!on;$('knobs').hidden=on;
  if(on)$('source').value=drafts[active]||json(worlds[active].p);
}
function fillForm(){
  const w=worlds[active],p=w.p;
  $('ranges').replaceChildren();$('colors').replaceChildren();
  const update=()=>{
    w.core.tune(...p.controls);
    $('rate').textContent=Math.round(p.rateOverTime*p.controls[0]).toLocaleString('en-US')+' / sec';
    $('ramp').style.background='linear-gradient(90deg,'+p.colorOverLifetime.map(([t,c])=>c+' '+(t*100)+'%').join(',')+')';
  };
  ['発生量','渦の強さ','発光','流体の影響'].forEach((label,i)=>{
    if(i===3&&!p.fluidCoupling)return;
    const box=document.createElement('label');box.className='parameter';
    box.innerHTML='<span class="row"><span>'+label+'</span><output></output></span><input type="range" min="0" max="2" step=".01">';
    const input=box.lastElementChild;input.value=p.controls[i];
    const paint=()=>{input.style.setProperty('--pct',input.value*50+'%');box.querySelector('output').textContent=Number(input.value).toFixed(2)+'×'};
    input.oninput=()=>{p.controls[i]=+input.value;paint();update();drafts[active]=''};
    paint();$('ranges').append(box);
  });
  p.colorOverLifetime.forEach((row,i)=>{
    const el=document.createElement('input');el.type='color';el.value=row[1];el.title='寿命 '+Math.round(row[0]*100)+'%';
    el.oninput=()=>{row[1]=el.value;update();drafts[active]='';w.core.editColor(i,parseInt(row[1].slice(1),16))};
    $('colors').append(el);
  });
  update();isEditor(editing);
}
function release(){if(held!==null){worlds[active].core.pointer(0,0,0);held=null}}
function select(i,single=solo){
  release();active=i;solo=single;
  const w=init(i);if(!solo)defaults.forEach((_,j)=>init(j));
  document.body.classList.toggle('solo',solo);
  document.documentElement.style.setProperty('--accent',accents[w.idx]);
  $('title').textContent=w.p.name;$('hint').textContent=hints[w.idx];
  $('badge').textContent='D'+(i+1)+'   /   '+labels[w.idx];
  document.title=w.p.name+' · NagiFX';
  tiles.forEach((el,j)=>{
    el.setAttribute('aria-pressed',j===i);el.querySelector('span.name').textContent=(worlds[j]?.p||defaults[j]).name;
    el.style.setProperty('--accent',accents[worlds[j]?.idx??j]);
  });
  fillForm();prev=span=frames=fps=acc=0;
}
function commit(p){
  applyPreset(worlds[active],p);drafts[active]='';select(active);notice('プリセットを適用しました');
}
function applyText(){try{commit(JSON.parse($('source').value));return true}catch(e){notice(e.message);return false}}
function download(name,text,type){
  const url=URL.createObjectURL(new Blob([text],{type}));const link=document.createElement('a');
  link.href=url;link.download=name;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),2500);
}
function standalone(){
  const payload=JSON.stringify(defaults.map((p,i)=>worlds[i]?.p||p)).replaceAll('<','\\u003c');
  const tag='<script id="presetData" type="application/json">';
  const pos=original.indexOf(tag)+tag.length;
  return (original.slice(0,pos)+payload+original.slice(original.indexOf('</scr'+'ipt>',pos))).replace(/data-start="-?\d+"/,'data-start="'+active+'"');
}
function pause(on){
  paused=on;$('play').innerHTML=icon(on?'play':'pause');$('play').title=on?'再生':'一時停止';
  prev=0;
}
function forVisible(fn){if(solo)fn(worlds[active],active);else worlds.forEach(fn)}
function draw(alpha){
  gl.begin();
  forVisible((w,i)=>{
    const n=w.core.render(alpha);
    if(i===active)gl.paint(w,$('stage').getBoundingClientRect(),n);
    if(!solo)gl.paint(w,tiles[i].firstElementChild.getBoundingClientRect(),n);
  });
  const count=worlds[active].core.count();
  window.__particleCount=count;window.__fps=fps;window.__engineReady=true;
  const num=count.toLocaleString('en-US'),rate=fps?fps.toFixed(1):'–';
  if($('count').textContent!==num)$('count').textContent=num;
  if($('fps').textContent!==rate)$('fps').textContent=rate;
}
function loop(now){
  const elapsed=prev?Math.max(0,(now-prev)/1000):0;prev=now;
  if(elapsed>0){span+=elapsed;frames++;if(span>=.5){fps=frames/span;frames=span=0}}
  if(!paused){
    acc=Math.min(.1,acc+elapsed*pace);
    const n=Math.floor(acc*120+1e-7);acc-=n/120;
    if(n)forVisible(w=>w.core.advance(n));
  }
  if(gl.lost())window.__engineReady=false;
  else draw(paused?1:Math.max(0,acc*120));
  requestAnimationFrame(loop);
}
function bind(){
  defaults.forEach((p,i)=>{
    const tile=document.createElement('button');tile.className='tile';
    tile.innerHTML='<span class="view"></span><span class="cap"><strong>D'+(i+1)+'</strong><span class="name"></span></span>';
    tile.onclick=()=>select(i);tiles.push(tile);$('tiles').append(tile);
  });
  $('step').onclick=()=>{pause(true);acc=0;forVisible(w=>w.core.advance(1))};
  $('restart').onclick=()=>{release();applyPreset(worlds[active],worlds[active].p,false);fillForm();pause(false);acc=0};
  $('speed').onclick=()=>{pace=pace===1?.5:pace===.5?.25:1;$('speed').textContent=pace+'×'};
  $('play').onclick=()=>pause(!paused);
  $('open').onclick=()=>select(active,false);$('expand').onclick=$('solo').onclick=()=>{select(active,true);window.scrollTo(0,0)};
  $('sliders').onclick=()=>{if(!drafts[active]||applyText())isEditor(false)};
  $('json').onclick=()=>isEditor(true);
  $('source').oninput=()=>drafts[active]=$('source').value;
  $('apply').onclick=applyText;
  $('load').onclick=()=>$('file').click();
  $('file').onchange=async()=>{
    const file=$('file').files[0];if(!file)return;
    try{if(file.size>65536)throw Error('JSON は64 KiB 以内にしてください');commit(JSON.parse(await file.text()))}
    catch(e){notice(e.message)}$('file').value='';
  };
  $('reset').onclick=()=>commit(defaults[active]);
  $('save').onclick=()=>{
    if(editing&&drafts[active]&&!applyText())return;
    download('NagiFX_D'+(active+1)+'.html',standalone(),'text/html;charset=utf-8');
  };
  $('export').onclick=()=>{
    if(editing&&drafts[active]&&!applyText())return;
    download('NagiFX_D'+(active+1)+'.json',json(worlds[active].p)+'\n','application/json');
  };
  document.addEventListener('keydown',e=>{
    if(e.target.tagName==='TEXTAREA'){if((e.metaKey||e.ctrlKey)&&e.key==='Enter')applyText();return}
    if(e.ctrlKey||e.altKey||e.metaKey||e.target.tagName==='INPUT')return;
    if(['1','2','3'].includes(e.key))select(+e.key-1);
    if(e.key==='Escape'&&solo)select(active,false);
    if(e.code==='Space'&&e.target.tagName!=='BUTTON'){e.preventDefault();pause(!paused)}
  });
  const stage=$('stage');
  function move(e){
    if(held!==e.pointerId)return;
    const box=stage.getBoundingClientRect(),s=viewScale(box.width,box.height);
    let x=640+(e.clientX-box.x-box.width/2)/s,y=360+(e.clientY-box.y-box.height/2)/s;
    worlds[active].core.pointer(Math.max(10,Math.min(1270,x)),Math.max(10,Math.min(710,y)),1);
  }
  stage.onpointerdown=e=>{
    if(e.target.closest('button')||held!==null||e.button!==0)return;
    held=e.pointerId;stage.setPointerCapture(held);move(e);
  };
  stage.onpointermove=move;
  stage.onpointerup=stage.onpointercancel=stage.onlostpointercapture=e=>{if(e.pointerId===held)release()};
  window.addEventListener('blur',release);
  document.addEventListener('visibilitychange',()=>{prev=acc=span=frames=0;release()});
  $('gpu').addEventListener('webglcontextlost',e=>{e.preventDefault();window.__engineReady=false;notice('描画の復帰を待っています',true)});
  $('gpu').addEventListener('webglcontextrestored',()=>{gl=createRenderer($('gpu'));$('msg').hidden=true});
}
async function start(){
  gl=createRenderer($('gpu'));
  mod=await WebAssembly.compile(Uint8Array.from(atob(binary),s=>s.charCodeAt(0)));
  bind();select(active);
  window.NagiFX={
    get preset(){return clone(worlds[active].p)},get core(){return worlds[active].core},
    get slot(){return active},get solo(){return solo},get paused(){return paused},
    select,apply:commit,pause,standalone,
    // Render the diagnostic on the same WebGL pipeline without advancing time.
    probe(baseline){
      const w=worlds[active],c=w.core,n=c.probe(+baseline);
      const buf=new Float32Array(c.memory.buffer,c.data(),n*12);
      const xs=Array.from({length:n},(_,i)=>buf[i*12]);
      gl.begin();gl.paint(w,{x:0,bottom:innerHeight,width:innerWidth,height:innerHeight},n,true);
      return {xs,image:$('gpu').toDataURL()};
    }
  };
  requestAnimationFrame(loop);
}
start().catch(e=>{console.error(e);notice('起動エラー　'+e.message,true)});
