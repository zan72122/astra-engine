async function start() {
    const bytes = Uint8Array.from(atob('__WASM__'), c => c.charCodeAt(0));
    const {instance} = await WebAssembly.instantiate(bytes);
    const core = instance.exports;
    const canvas = document.querySelector('#scene');
    const draw = renderer(canvas, core);
    const play = document.querySelector('#play'), seek = document.querySelector('#seek');
    const end = Number(seek.max);
    let playing = true, last = 0, remainder = 0;
    function show() {
        draw(core);
        seek.value = core.ticks();
        play.textContent = playing ? 'とめる' : 'うごかす';
    }
    function go(t, run) {
        if (t < core.ticks()) core.reset(1);
        core.advance(t-core.ticks());
        playing=run; remainder=0; last=0;
        show();
    }
    play.onclick = () => go(core.ticks()===end ? 0 : core.ticks(),!playing);
    seek.oninput = () => go(+seek.value,false);
    document.querySelector('#again').onclick = () => go(0,true);
    function loop(ms) {
        if (playing && last) {
            remainder += Math.min(100,ms-last)*.12;
            const n = Math.floor(remainder);
            remainder -= n;
            core.advance(Math.min(n,end-core.ticks()));
            if (core.ticks()===end) playing=false;
            show();
        }
        last=ms;
        requestAnimationFrame(loop);
    }
    function frame(t, options={}) {
        playing=false;
        core.reset(options.bridge===false ? 0 : 1);
        core.advance(t); draw(core,options);
    }
    window.NagiFX={core,frame};
    core.reset(1); show();
    window.__engineReady=true;
    requestAnimationFrame(loop);
}
start().catch(e=>{ document.querySelector('main').textContent=e.message; throw e; });
