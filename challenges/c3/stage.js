const $ = id => document.getElementById(id);
const canvas = $('gpu');
let renderer, core, paused = false, pace = 1, held = null, emitting = true;
let acc = 0, last = 0, frames = 0, span = 0, additive = false;
window.__fps = window.__particleCount = 0;
window.__engineReady = false;

function camera() {
  const w = canvas.width, h = canvas.height;
  const x = Math.min(w / 1280, h / 580);
  const y = Math.min(h / 720, w / 555);
  return {x, y, unit:Math.sqrt(x * y)};
}
function emission(on) {
  emitting = !!on;
  core.emission(emitting);
  $('emit').setAttribute('aria-pressed', emitting);
  $('emit').textContent = emitting ? '発生中' : '発生オフ';
}
function resetScene(ticks = 0, flags = 0) {
  const p = preset;
  additive = !!(flags & 4);
  core.c3Reset(p.seed, p.bubblesPerSecond, flags);
  emission(true);
  core.emitter(p.rateOverTime, 0, 0, 0, 0, 0, 0, 0, p.drag, ...p.gravity, 0, 0, 0);
  for (const key of p.sizeOverLifetime) core.sizeKey(...key);
  for (const [u, hex, a] of p.colorOverLifetime) core.colorKey(u, parseInt(hex.slice(1), 16), a);
  core.c3Advance(ticks);
  last = acc = 0;
  held = null;
}
function draw(alpha = 1, test = null) {
  const n = test === null ? core.c3Render(alpha) : core.probe(test);
  renderer.begin();
  const cam = camera();
  core.pointerScale(cam.x / cam.unit, cam.y / cam.unit);
  renderer.paint({idx:3, core, additive, camera:test === null ? cam : null},
                 canvas.getBoundingClientRect(), n, test !== null);
  window.__particleCount = core.c3Count();
  window.__engineReady = true;
  if (paused || !frames) {
    $('particles').textContent = '空中 ' + __particleCount.toLocaleString('en-US');
    $('settled').textContent = '堆積 ' + core.deposits().toLocaleString('en-US');
  }
  return n;
}
function loop(now) {
  const dt = last ? (now - last) / 1000 : 0;
  last = now;
  if (!paused) {
    acc += Math.min(dt, .1) * 120 * pace;
    const steps = Math.floor(acc);
    core.c3Advance(steps);
    acc -= steps;
  }
  draw(paused ? 1 : acc);
  if (dt > 0) { span += dt; ++frames; }
  if (span >= .5) {
    window.__fps = frames / span;
    $('fps').textContent = __fps.toFixed(1) + ' FPS';
    span = frames = 0;
  }
  requestAnimationFrame(loop);
}
function pause(on) {
  paused = !!on;
  last = acc = 0;
  const label = paused ? '再生' : '一時停止';
  $('play').setAttribute('aria-label', label);
  $('play').title = label + ' (Space)';
  $('play').querySelector('path').setAttribute('d',
    paused ? 'M6 3v18l15-9z' : 'M6 4h4v16H6zM14 4h4v16h-4z');
  $('step').disabled = !paused;
}
function bind() {
  $('play').onclick = () => pause(!paused);
  $('step').onclick = () => { if (paused) core.c3Advance(1); };
  $('restart').onclick = () => resetScene();
  $('emit').onclick = () => emission(!emitting);
  $('speed').onclick = () => {
    pace = pace === 1 ? .5 : pace === .5 ? .25 : 1;
    $('speed').textContent = pace + '×';
  };
  if (!document.fullscreenEnabled) $('full').hidden = true;
  $('full').onclick = () => document.fullscreenElement
    ? document.exitFullscreen() : document.documentElement.requestFullscreen();
  addEventListener('keydown', event => {
    if (event.repeat || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.code === 'Space' && event.target.tagName !== 'BUTTON') {
      event.preventDefault();
      pause(!paused);
    }
    if (event.code === 'KeyR') resetScene();
  });
  function coords(e) {
    const cam = camera();
    return [640 + (e.clientX / innerWidth - .5) * canvas.width / cam.x,
            360 + (e.clientY / innerHeight - .5) * canvas.height / cam.y];
  }
  canvas.onpointerdown = e => {
    if (!e.isPrimary || e.button !== 0) return;
    held = e.pointerId;
    canvas.setPointerCapture(held);
    core.tap(...coords(e));
    core.pointer(...coords(e), 1);
  };
  canvas.onpointermove = e => {
    if (e.pointerId === held) core.pointer(...coords(e), 1);
  };
  canvas.onpointerup = canvas.onpointercancel = canvas.onlostpointercapture = e => {
    if (e.pointerId !== held) return;
    core.pointer(0, 0, 0);
    held = null;
  };
}
async function start() {
  renderer = createRenderer(canvas);
  const {instance} = await WebAssembly.instantiate(Uint8Array.from(atob(binary), ch => ch.charCodeAt(0)), {});
  const wasm = instance.exports;
  wasm._initialize();
  core = {...wasm, count:wasm.c3Count, render:wasm.c3Render, advance:wasm.c3Advance};
  resetScene(720);
  bind();
  window.NagiFX = {core, pause, draw, emission, reset:resetScene, get paused() {return paused;}};
  requestAnimationFrame(loop);
}
start().catch(error => {
  $('error').hidden = false;
  $('error').textContent = '起動できませんでした\n' + error.message;
  console.error(error);
});
