async function start() {
    const bytes = Uint8Array.from(atob('__WASM__'), c => c.charCodeAt(0));
    const {instance} = await WebAssembly.instantiate(bytes);
    const core = instance.exports;
    const find = id => document.getElementById(id);
    const canvas = find('scene');
    const draw = renderer(canvas, core);
    const play = find('play'), seek = find('seek'), slow = find('slow');
    const end = Number(seek.max);
    let playing = !matchMedia('(prefers-reduced-motion: reduce)').matches;
    let last = 0, remainder = 0, speed = 1, drag = null;
    // Map a finger on the leaf to the recorded path. Scrubbing replays the
    // same physical history, including the contact and drying times.
    core.reset(1);
    const track = [];
    for (let i=0;i<=end;i++) {
        track.push(profile(core).x);
        if (i>0 && core.joined()>=0 && track[i]===track[i-1]) break;
        core.advance(1);
    }
    const replayFrom = core.contact()-25;
    function show(options) {
        draw(core, options);
        const t = core.ticks(), time = (t/120).toFixed(2)+' 秒';
        seek.value = t;
        seek.setAttribute('aria-valuetext',time);
        seek.style.setProperty('--progress',100*t/end+'%');
        find('clock').textContent = time;
        play.dataset.playing = playing;
        play.setAttribute('aria-label',playing ? 'とめる' : 'うごかす');
        play.title = play.getAttribute('aria-label');
    }
    let bridge=true;
    function seekTo(t, withBridge) {
        if (t < core.ticks() || bridge !== withBridge) core.reset(+withBridge);
        bridge = withBridge;
        core.advance(t-core.ticks());
    }
    function go(t, run) {
        seekTo(t,true);
        playing=run && t<end;
        remainder=0; last=0;
        show();
    }
    function setSlow(on) {
        speed = on ? .25 : 1;
        slow.setAttribute('aria-pressed',String(on));
        slow.title=on ? 'もとの速さに戻す' : '速さを4分の1にする';
    }
    play.onclick = () => go(core.ticks()===end ? 0 : core.ticks(),!playing);
    seek.oninput = () => go(+seek.value,false);
    slow.onclick = () => setSlow(speed===1);
    find('step').onclick = () => go(Math.min(core.ticks()+1,end),false);
    find('again').onclick = () => go(0,true);
    find('join').onclick = () => { setSlow(true); go(replayFrom,true); };

    function scrub(e) {
        if (e.pointerId!==drag) return;
        const box=canvas.getBoundingClientRect();
        const dx=(e.clientX-box.left)*W/box.width-origin[0];
        const dy=(e.clientY-box.top)*H/box.height-origin[1];
        const u=dx*along[0]+dy*along[1];
        let t=track.findIndex(x=>x<=u);
        if (t===-1) t=track.length-1;
        go(t,false);
    }
    canvas.onpointerdown = e => {
        if (!e.isPrimary || e.button!==0) return;
        canvas.setPointerCapture(e.pointerId);
        drag=e.pointerId; scrub(e);
    };
    canvas.onpointermove = scrub;
    canvas.onlostpointercapture = () => { drag=null; };

    function loop(ms) {
        if (playing && last) {
            remainder += Math.min(100,ms-last)*.12*speed;
            const n = Math.floor(remainder);
            remainder -= n;
            core.advance(Math.min(n,end-core.ticks()));
            if (core.ticks()===end) playing=false;
            if (n) show();
        }
        last=ms;
        requestAnimationFrame(loop);
    }
    function frame(t, options={}) {
        playing=false;
        if (!Number.isInteger(t) || t<0 || t>end) throw RangeError('tick');
        seekTo(t,options.bridge!==false);
        show(options);
    }
    window.NagiFX={core,frame,get paused(){return !playing;},get speed(){return speed;}};
    go(0,playing);
    window.__engineReady=true;
    requestAnimationFrame(loop);
}
start().catch(e=>{ document.querySelector('main').textContent=e.message; throw e; });
