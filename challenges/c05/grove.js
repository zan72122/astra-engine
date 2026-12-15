// One static, repeatable backdrop. Keep the scenery RNG independent of the simulation.
function makeGrove() {
    const canvas = document.createElement('canvas');
    canvas.width = 1920;
    canvas.height = 1080;
    const ctx = canvas.getContext('2d', {alpha: false});
    ctx.scale(1.5, 1.5);
    const W = 1280, H = 720, floor = 636;
    let seed = 72122;
    const rand = () => (seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296;
    const pick = a => a[Math.floor(rand() * a.length)];
    function wash(top, bottom, ...colors) {
        const g = ctx.createLinearGradient(0, top, 0, bottom);
        colors.forEach((color, i) => g.addColorStop(i / (colors.length - 1), color));
        ctx.fillStyle = g;
        ctx.fillRect(0, top, W, bottom - top);
    }
    function glow(x, y, r, color) {
        const g = ctx.createRadialGradient(x, y, 0, x, y, r);
        g.addColorStop(0, color);
        g.addColorStop(1, color.slice(0, 7) + '00');
        ctx.fillStyle = g;
        ctx.fillRect(x - r, y - r, 2 * r, 2 * r);
    }
    function oval(x, y, rx, ry, a, color) {
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.ellipse(x, y, rx, ry, a, 0, 2 * Math.PI);
        ctx.fill();
    }

    wash(0, H, '#2d515a', '#789491', '#e8b885', '#c99174');
    glow(808, 234, 410, '#ffbd7794');
    glow(808, 234, 130, '#ffde9e86');
    oval(808, 234, 54, 54, 0, '#ffe4b1');
    for (let i = 0; i < 140; i++) {
        oval(rand() * W, 115 + 240 * rand(), 20 + 170 * rand(), rand() * 3, -.024, '#ffe7ba10');
    }

    // Alternating slopes open onto the valley under the sunset.
    function ridge(level, slope, color, size) {
        const phase = rand() * 10;
        let drift = 0;
        ctx.beginPath();
        ctx.moveTo(-20, H);
        const step = Math.max(2, size * .17);
        for (let x = -20; x <= W + 20; x += step) {
            drift = .96 * drift + (rand() - .5) * 4;
            const y = level + slope * (x - 700) + drift +
                26 * Math.sin(.009 * x + phase) + 7 * Math.cos(.025 * x + phase);
            const h = size * (.2 + rand());
            ctx.lineTo(x, y);
            if (size > 12) {
                ctx.lineTo(x + step * .28, y - h * .45);
                ctx.lineTo(x + step * .15, y - h * .40);
                ctx.lineTo(x + step * .38, y - h * .68);
                ctx.lineTo(x + step * .28, y - h * .65);
            }
            ctx.lineTo(x + step * (.5 + .25 * Math.sin(x)), y - h);
            if (size > 12) {
                ctx.lineTo(x + step * .8, y - h * .48);
                ctx.lineTo(x + step * .67, y - h * .5);
            }
            ctx.lineTo(x + step, y + 5);
        }
        ctx.lineTo(W + 20, H);
        ctx.fillStyle = color;
        ctx.fill();
    }
    ridge(310, -.11, '#978a78', 4);
    ridge(372, .17, '#677879', 9);
    ridge(420, -.16, '#476467', 18);
    wash(310, floor, '#e8c18d00', '#e8c18d41', '#e8c18d00');
    ridge(482, .19, '#2f5157', 34);
    ridge(532, -.12, '#214249', 54);
    wash(400, 636, '#9aafa600', '#9aafa649', '#9aafa602');
    glow(820, 360, 330, '#ffbe6a49');

    // Narrow tapered limbs split at irregular intervals. Dust the tips with foliage.
    function limb(x, y, angle, length, width, depth, near) {
        const endX = x + Math.cos(angle) * length * .67;
        const endY = y + Math.sin(angle) * length - (depth < 5 ? 12 : 0);
        const dx = -Math.sin(angle) * width, dy = Math.cos(angle) * width;
        ctx.beginPath();
        ctx.moveTo(x - dx, y - dy);
        ctx.lineTo(endX - dx * .69, endY - dy * .69);
        ctx.lineTo(endX + dx * .69, endY + dy * .69);
        ctx.lineTo(x + dx, y + dy);
        ctx.fillStyle = near ? '#122a30' : '#1c373e';
        ctx.fill();
        oval(endX, endY, width * .69, width * .69, 0, ctx.fillStyle);
        if (depth > 0) {
            limb(endX, endY, angle + (rand() - .5) * .61, length * .84, width * .71, depth - 1, near);
            limb(endX, endY, angle + pick([-1, 1]) * (.36 + rand() * .74),
                length * (.49 + .27 * rand()), width * .45, depth - 1, near);
        } else {
            const color = pick(['#253739', '#543f32', '#77452c', '#9d5732', '#ad633b']);
            for (let i = 0; i < 32; i++) {
                const r = 45 * rand(), a = 6.28 * rand();
                oval(endX + r * Math.cos(a), endY + r * .65 * Math.sin(a),
                    3 + rand() * 6, 1 + rand() * 2.5, a + r * .08, rand() < .74 ? color : '#182e31');
            }
        }
    }
    limb(150, 658, -1.68, 158, 19, 6, false);
    limb(1172, 660, -1.49, 171, 21, 6, false);
    glow(550, 575, 630, '#6fa2a043');
    limb(7, 667, -1.45, 187, 48, 7, true);
    limb(1272, 667, -1.63, 178, 43, 7, true);

    // Backlit haze and airborne pollen near the glade.
    for (let i = 0; i < 18; i++) {
        const x = 755 + rand() * 160, w = rand() * 54;
        const light = ctx.createLinearGradient(x, 230, x - 260, 610);
        light.addColorStop(0, '#ffd89a00');
        light.addColorStop(.34, '#ffd89a09');
        light.addColorStop(1, '#ffd89a00');
        ctx.fillStyle = light;
        ctx.beginPath();
        ctx.moveTo(x, 230);
        ctx.lineTo(x + w, 230);
        ctx.lineTo(x + w * 2 - 200, 640);
        ctx.lineTo(x - 300, 640);
        ctx.fill();
    }
    for (let i = 0; i < 140; i++) {
        const x = rand() * W, y = 360 + rand() * 270, r = rand() * 1.6;
        glow(x, y, 9 * r, '#ffd18125');
        oval(x, y, r, r, 0, '#ffdf9f90');
    }
    for (let i = 0; i < 500; i++) {
        const x = rand() * W;
        const h = (3 + 50 * Math.pow(Math.abs(x / W - .5) * 2, 4)) * rand();
        oval(x, floor, 1 + rand() * 2, h + 4, rand() - .5, '#162e32');
    }
    wash(floor, H, '#483e33', '#332f2b', '#1c2728');
    for (let i = 0; i < 750; i++) {
        oval(rand() * W, floor + 2 + 82 * rand(), rand() * 20, .2 + rand(), 0,
            pick(['#eed29817', '#101c2040', '#9f603721']));
    }
    ctx.fillStyle = '#d5a460';
    ctx.fillRect(0, floor, W, 1.35);

    // Fine paper texture, generated once at the logical resolution.
    const paper = document.createElement('canvas');
    paper.width = W;
    paper.height = H;
    const ink = paper.getContext('2d');
    const pixels = ink.createImageData(W, H);
    for (let i = 0; i < pixels.data.length; i += 4) {
        pixels.data[i] = pixels.data[i + 1] = pixels.data[i + 2] = rand() * 255;
        pixels.data[i + 3] = 15;
    }
    ink.putImageData(pixels, 0, 0);
    ctx.drawImage(paper, 0, 0);
    return canvas;
}
