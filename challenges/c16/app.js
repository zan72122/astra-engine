function runDock(){
    const $=q=>document.querySelector(q);
    const mod=new WebAssembly.Module(Uint8Array.from(atob(binary),c=>c.charCodeAt(0)));
    const core=new WebAssembly.Instance(mod,{}).exports;
    core._initialize();
    const renderer=dockRenderer($('canvas')),rain=rainBatch(renderer,core);
    let paused=false,last=0,fraction=0,start=0,frames=0;
    window.__fps=0;
    const options=()=>({
        rate:+$('#rate').value, layers:+$('#layers').value,
        aligned:$('#aligned').checked, wave:+$('#wave').checked,
        bounded:$('#bounded').checked,probe:$('#mask').checked?3:0
    });
    function draw(opt=options(),alpha=1){
        renderer.draw({...opt,seconds:(core.ticks()+alpha-1)/120});
        if(!opt.probe) rain(alpha,opt.bounded);
        window.__particleCount=core.count();
        $('output').textContent=(core.ticks()/120).toFixed(2)+' 秒　生存 '+core.count()+
            '　棄却 '+core.rainRejected()+'　'+(paused?'停止中':__fps.toFixed(1)+' FPS');
    }
    function pause(value){
        paused=value;
        last=start=frames=fraction=0;
        $('#play').textContent=paused?'再生':'停止';
    }
    function seek(ticks,opt=options()){
        last=fraction=0;
        core.rainReset(opt.rate);
        core.rainAdvance(ticks);
        draw(opt);
    }
    function frame(ticks,opt={}){
        pause(true);
        seek(ticks,{...options(),...opt});
    }
    function animate(t){
        requestAnimationFrame(animate);
        if(paused) return;
        if(!start) start=t;
        if(last) {
            fraction+=Math.min(12,(t-last)*.12);
            const n=Math.floor(fraction);
            core.rainAdvance(n);
            fraction-=n;
            frames++;
        }
        last=t;
        if(t-start>=500) {
            window.__fps=1000*frames/(t-start);
            start=t;frames=0;
        }
        draw(options(),fraction);
    }
    $('#play').onclick=()=>{pause(!paused);draw();};
    $('#reset').onclick=()=>seek(360);
    $('#step').onclick=()=>{pause(true);core.rainAdvance(1);draw();};
    $('section').onchange=e=>e.target.id==='rate'?seek(360):draw();
    window.NagiFX={core,renderer,frame,pause};
    seek(360);
    window.__engineReady=true;
    requestAnimationFrame(animate);
}
try { runDock(); } catch (error) {
    document.querySelector('#error').textContent=error.message;
    throw error;
}
