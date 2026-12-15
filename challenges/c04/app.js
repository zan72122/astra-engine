function start() {
    const $ = id=>document.getElementById(id);
    const module = new WebAssembly.Module(Uint8Array.from(atob(binary),c=>c.charCodeAt(0)));
    const core = new WebAssembly.Instance(module,{}).exports;
    core._initialize();
    const renderer = createRenderer(document.querySelector('canvas'));
    function frame(tick, {seed=72122,method=1}={}) {
        const count = core.generate(seed,method);
        const data = new Float32Array(core.memory.buffer,core.data(),count*8);
        renderer.draw(data,1);
        document.querySelector('output').textContent = count+' 線分';
        return data;
    }
    function render() {frame(360,{seed:+$('seed').value,method:$('method').selectedIndex});}
    $('method').onchange = $('seed').onchange = render;
    window.NagiFX = {core,renderer,frame};
    render();
    window.__engineReady = true;
}
try { start(); } catch (error) {
    document.querySelector('output').textContent = error.message;
    throw error;
}
