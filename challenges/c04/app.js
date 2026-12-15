function start() {
    const $ = id=>document.getElementById(id);
    const module = new WebAssembly.Module(Uint8Array.from(atob(binary),c=>c.charCodeAt(0)));
    const core = new WebAssembly.Instance(module,{}).exports;
    core._initialize();
    const renderer = createRenderer(document.querySelector('canvas'));
    const options = ()=>({
        seed:$('seed').checkValidity() ? +$('seed').value : 72122,method:$('method').selectedIndex,
        motion:$('motion').selectedIndex,growth:$('growth').selectedIndex
    });
    let ticks = 360, last = 0, fraction = 0, startTime = 0, frames = 0;
    let paused = matchMedia('(prefers-reduced-motion: reduce)').matches;
    window.__fps = 0;

    function draw(tick, {seed=72122,method=3,motion=0,growth=0}={}) {
        const count = core.generate(seed,method,tick,motion,growth);
        const data = new Float32Array(core.memory.buffer,core.data(),count*8);
        const flash = motion ? .94 + .11*Math.cos(.29*tick) + .045*Math.sin(.73*tick) : 1;
        renderer.draw(data,flash);
        return data;
    }
    function render() {
        const tick = ticks%432;
        const s = inspect(draw(tick,options()));
        $('stamp').textContent = tick+' tick';
        $('scrub').value = tick;
        $('play').textContent = paused?'再生':'停止';
        $('fps').textContent = paused || !__fps ? '—' : __fps.toFixed(1);
        $('gaps').textContent = s.branches ? s.gaps+' / '+s.branches : '— / 0';
        $('gaps').classList.toggle('warn',s.gaps>0);
        $('worst').textContent = s.branches ? s.worst.toFixed(2) : '—';
        $('segments').textContent = s.segments;
    }
    function pause(on) {
        paused = on;
        last = fraction = startTime = frames = window.__fps = 0;
    }
    function seek(tick) {
        pause(true);
        ticks = tick;
        render();
    }
    function animate(t) {
        requestAnimationFrame(animate);
        if (paused) return;
        if (!startTime) startTime = t;
        if (last) {
            fraction += Math.min(12,(t-last)*.12*Number($('speed').value));
            const n = Math.floor(fraction);
            ticks += n;
            fraction -= n;
            frames++;
        }
        last = t;
        if (t-startTime>=500) {
            window.__fps = 1000*frames/(t-startTime);
            startTime = t;
            frames = 0;
        }
        render();
    }
    const pairs = [
        [360,[0,0,0],[1,0,0],'右上の枝を左にたどり、主幹との隙間を確認。'],
        [360,[2,0,0],[3,0,0],'右下に集まる細い枝の先端を比較。'],
        [24,[3,2,1],[3,2,2],'主幹より下に浮いている枝を確認。'],
        [35,[3,1,0],[3,2,0],'1 tick 進め、主幹の折れ目が動く幅を比較。']
    ];
    function highlight(side) {
        $('before').setAttribute('aria-pressed',side===1);
        $('after').setAttribute('aria-pressed',side===2);
        $('hint').textContent = pairs[$('pair').selectedIndex][3];
    }
    function compare(side) {
        const pair = pairs[$('pair').selectedIndex];
        [$('method').selectedIndex,$('motion').selectedIndex,$('growth').selectedIndex] = pair[side];
        highlight(side);
        seek(pair[0]);
    }
    $('pair').onchange = ()=>compare(2);
    $('before').onclick = ()=>compare(1);
    $('after').onclick = ()=>compare(2);
    $('play').onclick = ()=>{highlight(0);pause(!paused);render();};
    $('step').onclick = ()=>{highlight(0);seek(ticks+1);};
    $('scrub').oninput = ()=>{highlight(0);seek(+$('scrub').value);};
    for (const id of ['method','motion','growth']) $(id).onchange = ()=>{highlight(0);render();};
    $('seed').oninput = ()=>{pause(true);render();};
    $('seed').onchange = ()=>{
        if (!$('seed').checkValidity()) $('seed').value = 72122;
        render();
    };
    window.NagiFX = {core,renderer,draw,ticks:()=>ticks,pause,options};
    highlight(0);
    render();
    window.__engineReady = true;
    requestAnimationFrame(animate);
}
try { start(); } catch (error) {
    document.querySelector('footer').textContent = error.message;
    throw error;
}
