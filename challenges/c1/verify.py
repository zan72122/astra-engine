"""Scripted captures of the actual embedded C1 module. No server is needed."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SDK = Path('/workspace/.nagifx-sdk/qa/bin/chromium')
CHROME = os.environ.get('CHROMIUM', str(SDK) if SDK.is_file() else None)
FLAGS = ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader',
         '--ignore-gpu-blocklist', '--disable-dev-shm-usage']


def open_demo(browser, errors):
    page = browser.new_page(viewport={'width': 960, 'height': 540},
                            device_scale_factor=1, has_touch=True)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: errors.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
    page.goto((HERE/'C1.html').as_uri())
    page.wait_for_function('window.__engineReady', timeout=20000)
    return page


# Read immediately after render because the WebGL buffer is not preserved.
SNAP = """([k,options])=>{
    const stats=NagiFX.frame(k,options);
    const frame=document.createElement('canvas');
    const ground=document.getElementById('floor');
    frame.width=ground.width; frame.height=ground.height;
    const c=frame.getContext('2d',{willReadFrequently:true});
    c.drawImage(ground,0,0);
    c.drawImage(document.getElementById('spray'),0,0);
    const rgba=c.getImageData(0,0,frame.width,frame.height).data;
    let clip=0,changed=0,worst=0;
    const prev=window.previous || rgba;
    for(let i=0;i<rgba.length;i+=4){
      const d=Math.max(Math.abs(prev[i]-rgba[i]),Math.abs(prev[i+1]-rgba[i+1]),Math.abs(prev[i+2]-rgba[i+2]));
      if(d>24)changed++;
      worst=Math.max(worst,d);
      if(Math.min(rgba[i],rgba[i+1],rgba[i+2])===255)clip++;
    }
    window.previous=rgba;
    return {stats,clip,changed,worst,n:rgba.length/4,image:frame.toDataURL('image/webp',.87)};
}"""


GAPS = """([k,ribbon])=>{
    NagiFX.frame(k,{ribbon});
    const canvas=document.getElementById('spray');
    const g=canvas.getContext('2d');
    const w=canvas.width,h=canvas.height,buf=g.getImageData(0,0,w,h).data;
    const l=NagiFX.line;
    let n=0,bad=0,max=0,run=0;
    for(let j=1;j<l.length;j++){
      const a=l[j-1],b=l[j];
      const count=Math.ceil(Math.hypot(a.x-b.x,a.y-b.y)*w/1280);
      for(let i=0;i<count;i++){
        const x=Math.floor((a.x+(b.x-a.x)*i/count)*w/1280);
        const y=Math.floor((a.y+(b.y-a.y)*i/count)*h/720);
        n++;
        if(buf[(y*w+x)*4+3]<128){bad++;max=Math.max(max,++run)}
        else run=0;
      }
    }
    return {k,ribbon,n,bad,max};
}"""


def inspect(page):
    def snap(t, **options):
        v = page.evaluate(SNAP, [round(t*120), options])
        print(t, options, {k: x for k, x in v.items() if k!='image'}, flush=True)
        assert v['n'] == 960*540
        s = v['stats']
        assert not s['bad'] and not s['edge']
        assert abs(s['input']-s['air']-s['water']-s['soil']) <= max(s['input'], 1)*1e-5
        return v

    base = snap(4, flow=False)
    spread = snap(4)
    assert spread['stats']['area'] > base['stats']['area']
    bright = snap(3, gain=1)
    three = snap(3)
    assert spread['stats']['area'] > three['stats']['area']
    assert three['clip'] < .01*three['n']
    snap(12, trace=False)
    plain = snap(12, trace=False)
    mark = snap(12)
    stable = snap(10)
    assert plain['changed'] == 0 and mark['changed'] > .1*mark['n']
    assert mark['stats']['water'] == 0 and mark['stats']['mark'] > 0
    assert stable['worst'] == 0
    single = snap(1.6, ribbon=False)
    stream = snap(1.6)
    for k in (150, 168, 192, 216, 240, 264, 288):
        a, b = [page.evaluate(GAPS, [k, ribbon]) for ribbon in (False, True)]
        print(a, b, flush=True)
        assert a['n'] == b['n'] > 0 and a['bad'] > b['bad'] == 0
    return [(base, spread), (plain, mark), (bright, three), (single, stream)]


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME, args=FLAGS)
        errors=[]
        print('Chromium', browser.version)
        page = open_demo(browser, errors)
        inspect(page)
        browser.close()
        assert not errors, errors
        print('PASS')


if __name__ == '__main__':
    main()
