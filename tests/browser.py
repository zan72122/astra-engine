"""Optional QA only. Run from the project root with Python Playwright and Chromium."""
from pathlib import Path
import argparse, json, os, tempfile
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
files=sorted((root/'demos').glob('D[1-3]_*.html'))+[root/'studio.html']
args=argparse.ArgumentParser()
args.add_argument('--bench',action='store_true',help='time each demo and the whole studio')
args.add_argument('--capture',type=Path,help='save diagnostic data and image URIs to this path')
args=args.parse_args()
frames="""async () => {
 const raf=()=>new Promise(ok=>requestAnimationFrame(ok));
 const start=await raf();let now=start;
 while(now-start<2000)now=await raf();
 const base=now, ticks=NagiFX.core.ticks();let gaps=[],particles=[],samples=[];
 while(now-base<6000){
   const t=await raf();
   gaps.push(t-now);now=t;
   particles.push(__particleCount);samples.push(__fps);
   if(!__engineReady||!Number.isFinite(__fps)||!__particleCount)throw Error('telemetry');
 }
 gaps.sort((a,b)=>a-b);
 return {intervals:gaps.length,ms:now-base,fps:gaps.length*1000/(now-base),
   p95ms:gaps[Math.ceil(.95*gaps.length)-1],min:Math.min(...particles),max:Math.max(...particles),
   average:particles.reduce((a,b)=>a+b,0)/particles.length,simSeconds:(NagiFX.core.ticks()-ticks)/120,
   lastHook:samples.at(-1)}
}"""
# Render the two controlled stress tests at 1.25 device pixels per logical pixel.
probe="""slot=>{
 NagiFX.pause(true);NagiFX.select(slot,NagiFX.solo);NagiFX.apply(NagiFX.preset);
 const g=document.querySelector('#gpu').getContext('webgl2');
 const cases=[];
 for(let code of [1,0,3,2]){
  const {xs,image}=NagiFX.probe(code);
  const d=xs.slice(1).map((x,i)=>x-xs[i]);
  if(code<2){cases.push({bad:d.filter(x=>x>8).length,n:d.length,max:Math.max(...d),image});continue}
  const bytes=new Uint8Array(1600*4);
  g.readPixels(0,48,1600,1,g.RGBA,g.UNSIGNED_BYTE,bytes);
  const diff=(x,y)=>Math.max(...[0,1,2].map(i=>Math.abs(bytes[x*4+i]-bytes[y*4+i])));
  const v=Array.from({length:59},(_,i)=>{let x=220+20*i;return Math.max(diff(x,x-5),diff(x-1,x-5))});
  cases.push({bad:v.filter(x=>x>24).length,n:v.length,max:Math.max(...v),image});
 }
 return cases;
}"""
clip="""slot=>{
 NagiFX.pause(true);NagiFX.select(slot,true);NagiFX.apply(NagiFX.preset);
 const c=NagiFX.core,g=document.getElementById('gpu').getContext('webgl2');
 gl.begin();gl.paint(worlds[slot],document.getElementById('stage').getBoundingClientRect(),c.render(1));
 const b=new Uint8Array(960*540*4);g.readPixels(0,0,960,540,g.RGBA,g.UNSIGNED_BYTE,b);
 let k=0;for(let j=0;j<b.length;j+=4)k+=Math.min(b[j],b[j+1],b[j+2])===255;
 return {bad:k,n:b.length/4,ticks:c.ticks(),count:c.count(),image:g.canvas.toDataURL('image/webp',.9)}
}"""
def test(page,file,index):
    slots=[index] if index<3 else [0,1,2]
    out=[]
    for i in slots:
        page.set_viewport_size({'width':1600,'height':96})
        r=page.evaluate(probe,i)
        print(file.name,i,[(t['bad'],t['n'],t['max']) for t in r],flush=True)
        assert [t['bad'] for t in r]==[5,0,59,0]
        page.set_viewport_size({'width':960,'height':540})
        a=page.evaluate(clip,i)
        print(' clip / count',a['bad'],a['count'],flush=True)
        assert a['ticks']==360 and a['bad']<a['n']*.01 and a['count']>0
        out.append([*r,a])
        page.evaluate('i=>NagiFX.select(i,'+('true' if index<3 else 'false')+')',i)
        # Same module tested directly, no browser emulation of C++ math.
        result=page.evaluate("""()=>{
          const c=NagiFX.core;let worst=0;
          for(let i=1;i<=32;i++)for(let j=1;j<=32;j++){
           c.dropSet(0,0,0,0,0,i);c.dropSet(1,i+j+1,0,0,0,j);
           if(c.dropMerge())throw Error('early merge');
           c.dropSet(1,i+j,0,0,0,j);
           if(!c.dropMerge()||c.dropRadius(1)!==0||c.dropMerge())throw Error('merge');
           const v=i**3+j**3;worst=Math.max(worst,Math.abs(c.dropRadius(0)**3-v)/v);
          }
          c.dropSet(0,0,0,0,0,5);c.dropSet(1,8,0,0,0,5);
          if(c.dropRollX(85,500,120)!==0||!c.dropMerge())throw Error('pinning');
          const motion=c.dropRollX(85,500,120)-4;
          const p=NagiFX.preset;c.advance(120);const n=c.count();
          const f=c.render(1);const data=new Float32Array(c.memory.buffer,c.data(),f*12);
          if(!data.every(Number.isFinite))throw Error('nonfinite');
          const grid=c.maxGridSpeed();
          NagiFX.apply(p);for(let i=0;i<12;i++)c.advance(10);
          const f2=c.render(1);
          if(c.count()!==n||f!==f2||grid!==c.maxGridSpeed())throw Error('fixed dt');
          return [worst,motion,grid,n];
        }""")
        print(' WASM drops / grid / live',result,flush=True)
        assert result[0]<1e-6 and result[1]>0 and (result[2]>0)==(i==0)
        # Reproduce the earlier stale-slider failure in every slot.
        page.set_viewport_size({'width':1120,'height':720})
        page.evaluate("i=>{NagiFX.select(i,false);NagiFX.pause(false)}",i)
        page.locator('#restart').click()
        page.locator('#ranges input').first.fill('1.3')
        assert page.evaluate("NagiFX.preset.controls[0]===1.3 && +document.querySelector('#ranges input').value===1.3")
        page.locator('#reset').click()
        page.evaluate("i=>NagiFX.select(i,"+('true' if index<3 else 'false')+")",i)
    return out

def interactions(page):
    page.set_viewport_size({'width':1200,'height':780})
    page.evaluate("()=>{NagiFX.select(0,false);NagiFX.pause(false)}")
    page.locator('.tile').nth(1).click()
    page.locator('#play').click()
    t=page.evaluate('NagiFX.core.ticks()')
    assert page.evaluate('NagiFX.paused && NagiFX.slot===1')
    page.locator('#step').click()
    assert page.evaluate('NagiFX.core.ticks()')==t+1
    page.locator('#play').click()
    page.locator('#speed').click()
    assert page.locator('#speed').inner_text()=='0.5×'
    page.locator('#restart').click()
    page.locator('#ranges input').first.fill('1.3')
    assert page.evaluate('NagiFX.preset.controls[0]')==1.3
    page.locator('#json').click()
    prev=page.evaluate('NagiFX.preset')
    page.locator('#source').fill('{"name":"bad"}')
    page.locator('#apply').click()
    assert page.evaluate('NagiFX.preset')==prev
    prev['name']='試作 <空> ＆ "</script>"';prev['rateOverTime']=1101
    page.locator('#source').fill(json.dumps(prev,ensure_ascii=False))
    page.locator('#source').press('Control+Enter')
    assert page.evaluate('NagiFX.preset')==prev
    page.locator('#sliders').click()
    with tempfile.TemporaryDirectory() as folder:
        f=Path(folder)
        for key,ext in [('export','json'),('save','html')]:
            with page.expect_download() as dl:page.locator('#'+key).click()
            dl.value.save_as(f/('try.'+ext))
        assert json.loads((f/'try.json').read_text())==prev
        page.locator('#reset').click()
        page.locator('#file').set_input_files(f/'try.json')
        page.wait_for_function('NagiFX.preset.rateOverTime===1101')
        assert page.evaluate('NagiFX.preset')==prev
        page.goto((f/'try.html').as_uri());page.wait_for_function('window.__engineReady')
        assert page.evaluate('NagiFX.solo&&NagiFX.slot===1&&NagiFX.preset')==prev
        page.locator('#open').click()
        assert page.locator('.tile').count()==3
        page.locator('#solo').click()
        page.evaluate("""()=>{
          window.trace=[];const s=document.getElementById('stage');
          for(let t of ['pointerdown','pointermove','pointerup'])
            s.addEventListener(t,e=>trace.push(t+':'+e.pointerType))
        }""")
        page.mouse.move(333,260);page.mouse.down();page.mouse.move(505,390,steps=3)
        page.wait_for_function('held!==null');page.mouse.up()
        page.touchscreen.tap(370,330)
        page.wait_for_function('held===null')
        trace=page.evaluate('trace')
        assert all(t in trace for t in ['pointerdown:mouse','pointerup:mouse','pointerdown:touch','pointerup:touch'])
        page.set_viewport_size({'width':390,'height':844})
        page.locator('#open').tap()
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        page.locator('.tile').nth(2).tap()
        assert page.evaluate('NagiFX.slot===2')
        print(' UI / offline HTML / import / invalid JSON / pointer / touch / mobile passed',flush=True)

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM'),args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-dev-shm-usage'])
    print('Chromium',browser.version,flush=True)
    errors=[];all_runs=[]
    for i,file in enumerate(files):
        page=browser.new_page(viewport={'width':960,'height':540},device_scale_factor=1,has_touch=True)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:errors.append(r.url) if r.url.startswith(('http:','https:')) else None)
        page.goto(file.as_uri());page.wait_for_function('window.__engineReady',timeout=20000)
        assert page.evaluate('[NagiFX.solo,NagiFX.slot]')==[i<3,i%3]
        if args.bench:
            data=page.evaluate(frames);print(file.name,data,flush=True);all_runs.append(data)
        else:
            all_runs.append(test(page,file,i))
            if i==3:interactions(page)
        page.close()
    browser.close()
    assert not errors,errors
    if args.capture:args.capture.write_text(json.dumps(all_runs))
    print('PASS',flush=True)
