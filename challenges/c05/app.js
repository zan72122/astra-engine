async function start() {
    const $ = id => document.getElementById(id);
    const fx = await createScene($('scene'));
    const models = [...document.querySelectorAll('[data-model]')];
    const requested = Number(new URLSearchParams(location.search).get('model') ?? 6);
    let model = models[requested] ? requested : 6;
    let seed = Number($('seed').value);
    const duration = Number($('scrub').max);
    let paused = true, frame, last, startTime, frames, fraction, interpolating;

    function render(alpha = 1) {
        fx.draw(alpha);
        const tick = fx.ticks();
        const {count, contacts, penetrations, maxAngle} = fx.stats();
        window.__particleCount = count;
        $('scrub').value = tick;
        $('stamp').textContent = tick + ' tick';
        $('seconds').textContent = (tick / 120).toFixed(3) + ' s';
        $('fps').textContent = paused || !window.__fps ? '—' : window.__fps.toFixed(1);
        $('air').textContent = count - contacts;
        $('contacts').textContent = contacts;
        $('penetrations').textContent = penetrations;
        $('penetrations').classList.toggle('warn', penetrations > 0);
        $('angle').textContent = maxAngle.toFixed(2) + '°';
    }

    function animate(time) {
        if (last) {
            fraction += Math.min(100, time-last) * .12 * Number($('speed').value);
            const n = Math.floor(fraction);
            fraction -= n;
            if (n) interpolating = true;
            const next = fx.ticks() + n;
            if (next > duration) {
                fx.reset(seed, model);
                fx.advance(next - duration);
            } else {
                fx.advance(n);
            }
            frames++;
        } else {
            startTime = time;
        }
        last = time;
        if (time-startTime >= 500) {
            window.__fps = frames * 1000 / (time-startTime);
            frames = 0;
            startTime = time;
        }
        // The paused frame is already at the current tick. Do not rewind on resume.
        render(interpolating ? fraction : 1);
        frame = requestAnimationFrame(animate);
    }

    function pause(on) {
        cancelAnimationFrame(frame);
        paused = on;
        interpolating = false;
        last = fraction = frames = window.__fps = 0;
        $('play').classList.toggle('paused', paused);
        $('play').title = paused ? '再生' : '一時停止';
        $('play').setAttribute('aria-label', $('play').title);
        render();
        if (!paused) frame = requestAnimationFrame(animate);
    }

    function seek(tick) {
        if (!Number.isInteger(tick) || tick < 0 || tick > duration) throw RangeError('tick');
        if (tick < fx.ticks()) fx.reset(seed, model);
        fx.advance(tick - fx.ticks());
        pause(true);
    }

    function resetModel() {
        $('seed').value = seed;
        models.forEach((button, i) => button.setAttribute('aria-pressed', i === model));
        fx.reset(seed, model);
    }

    function select(index, nextSeed = seed) {
        if (!Number.isInteger(index) || !models[index]) throw RangeError('model');
        if (!Number.isInteger(nextSeed) || nextSeed < 1 || nextSeed > 2147483647) throw RangeError('seed');
        const tick = fx.ticks();
        model = index;
        seed = nextSeed;
        resetModel();
        seek(tick);
    }

    for (const button of models) button.onclick = () => select(Number(button.dataset.model));
    $('play').onclick = () => pause(!paused);
    $('restart').onclick = () => {
        fx.reset(seed, model);
        pause(paused);
    };
    $('step').onclick = () => seek(fx.ticks() === duration ? 0 : fx.ticks() + 1);
    $('scrub').oninput = () => seek(Number($('scrub').value));
    $('seed').oninput = () => pause(true);
    $('seed').onchange = () => {
        if ($('seed').checkValidity()) select(model, Number($('seed').value));
        else $('seed').value = seed;
    };

    window.NagiFX = {fx, pause, seek, select};
    resetModel();
    fx.advance(360);
    pause(matchMedia('(prefers-reduced-motion: reduce)').matches);
    window.__engineReady = true;
}
start().catch(error => {
    document.getElementById('message').textContent = '描画を開始できません。' + error.message;
    throw error;
});
