// Static colour plates. All positions are in top-left, 960 × 540 screen pixels.
// Each non-sky plate stops exactly at its own reflection plane.
function paintDock(ctx, layer) {
  let seed = 72122;
  function random() {
    seed ^= seed << 13;
    seed ^= seed >>> 17;
    seed ^= seed << 5;
    return (seed >>> 0) / 4294967296;
  }
  const box = (color, x, y, w, h) => {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
  };
  function path(color, width, x, y, ...points) {
    ctx.beginPath();
    ctx.moveTo(x, y);
    for (let i = 0; i < points.length; i += 2) ctx.lineTo(points[i], points[i + 1]);
    if (width) {
      ctx.lineWidth = width;
      ctx.strokeStyle = color;
      ctx.stroke();
    } else {
      ctx.fillStyle = color;
      ctx.fill();
    }
  }
  function wire(color, width, x, y, endX, endY, slack) {
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.quadraticCurveTo((x + endX) / 2, (y + endY) / 2 + slack, endX, endY);
    ctx.lineWidth = width;
    ctx.strokeStyle = color;
    ctx.stroke();
  }
  function ramp(x, y, dx, dy, ...colors) {
    const g = ctx.createLinearGradient(x, y, x + dx, y + dy);
    colors.forEach((c, i) => g.addColorStop(i / (colors.length - 1), c));
    return g;
  }
  function halo(x, y, size, color) {
    const g = ctx.createRadialGradient(x, y, 0, x, y, size);
    g.addColorStop(0, color + 'a8');
    g.addColorStop(.26, color + '4c');
    g.addColorStop(1, color + '00');
    box(g, x - size, y - size, 2 * size, 2 * size);
  }
  function lamp(x, y, w, h, radius, tint = '#ff9945') {
    halo(x, y, radius, tint);
    halo(x, y, radius * .37, tint);
    box(tint === '#97e6ff' ? '#e2fbff' : '#fff5de', x - w / 2, y - h / 2, w, h);
  }

  // A tile of random values supplies the octaves for the broken cloud ceiling.
  function sky() {
    const grid = Float32Array.from({length: 256 * 256}, random);
    function noise(x, y) {
      const index = (Math.floor(y) * 256 + Math.floor(x)) & 65535;
      let u = x - Math.floor(x), v = y - Math.floor(y);
      u *= u * (3 - 2 * u);
      v *= v * (3 - 2 * v);
      const top = grid[index] * (1 - u) + grid[(index + 1) & 65535] * u;
      const bottom = grid[(index + 256) & 65535] * (1 - u) + grid[(index + 257) & 65535] * u;
      return top * (1 - v) + bottom * v;
    }
    const img = ctx.createImageData(960, 362);
    for (let y = 0; y < img.height; y++) {
      for (let x = 0; x < img.width; x++) {
        const u = x / 143, v = y / 49;
        let cloud = 0;
        for (let i = 1; i <= 32; i *= 2) cloud += (noise(u * i, v * i) - .5) / i;
        const t = y / 362;
        const light = Math.exp(-(((x - 664) / 235) ** 2 + ((y - 255) / 147) ** 2));
        const glow = light * Math.min(1.5, 1 - cloud);
        const tone = 25 + 86 * t + 26 * Math.sin(t * Math.PI) + random() * 5 - cloud * 85;
        const p = (y * 960 + x) * 4;
        img.data[p] = tone + glow * 174;
        img.data[p + 1] = tone + 20 + glow * 79;
        img.data[p + 2] = tone + 38 + glow * 18;
        img.data[p + 3] = 255;
      }
    }
    ctx.putImageData(img, 0, 0);
    box('#8393a5', 0, 362, 960, 178);
  }

  // Local space is centred on the crane pivot. The hanging cable stays vertical.
  function crane(x, y, size, color) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(size, Math.abs(size));
    path(color, 6, -41, 200, -14, 78, -6, 0, 6, 0, 14, 78, 40, 200);
    path(color, 3, -13, 78, 13, 78, -22, 120, 24, 120, -32, 161, 34, 161);
    for (let i = 0; i < 6; i++) {
      const w = 7 + i;
      path(color, 1.5, -w, i * 13, w, i * 13 + 13, -w, i * 13 + 13);
    }
    box(color, -28, -7, 58, 15);
    path(color, 4, -19, 0, 0, -63, 20, 0);
    path(color, 1.5, -72, -6, 0, -63, 175, -96, 0, -57, -72, -2);
    path(color, 3.2, -74, -8, 21, -8, 174, -100, 177, -93, 24, 3, -74, 3);
    for (let i = 0; i < 15; i++)
      path(color, 2, 22 + i * 10, -8 - i * 6, 34 + i * 10, -3 - i * 6, 32 + i * 10, -14 - i * 6);
    box(color, -76, -6, 25, 21);
    box(color, -12, -64, 23, 8);
    for (const dx of [0, 4]) path(color, 1, 168 + dx, -92, 168 + dx, -1);
    box(color, 166, -1, 9, 6);
    box('#ffd692', 7, -5, 9, 3);
    lamp(0, -66, 3, 3, 14, '#ff563a');
    lamp(176, -100, 3, 3, 14, '#ff563a');
    ctx.restore();
  }

  function harbor() {
    for (let x = -5; x < 960;) {
      const w = 10 + random() * 34, y = 262 + random() * 59;
      box('#455565', x, y, w, 362 - y);
      box('#364656', x, y - 5, .4 * w, 5);
      for (let i = x + 4; i < x + w - 3; i += 5)
        if (random() > .4) box('#ffd595', i, y + 4, 2, 1.4);
      if (random() > .62) {
        const tip = y - 15 - random() * 55;
        box('#394759', x, tip, 4, y - tip);
        lamp(x + 2, tip, 1.5, 1.5, 7, '#ff563a');
      }
      x += w;
    }
    crane(278, 218, -.77, '#334051');
    crane(771, 155, -.87, '#303b4c');
    crane(585, 254, .61, '#495264');
    for (let i = 0; i < 3; i++) wire('#293947', 1, 279, 194 + i * 3, 771, 146 + i * 4, 97);
  }

  function terminal() {
    for (let x = -32; x < 960; x += 121) {
      const y = Math.round(280 + random() * 50);
      box('#273749', x + 8, y - 14, 32, 14);
      box(ramp(x, y, 0, 58, '#101d2e', '#425063'), x, y, 121, 374 - y);
      box('#576479', x, y - 2, 121, 2);
      for (let i = 0; i < 120; i += 5) box('#141f2d70', x + i, y, 1, 374 - y);
      for (let i = 5; i < 119; i += 15) {
        box(random() < .68 ? '#0e1826' : '#ffc581', x + i, y + 10, 10, 6);
        box('#2b3749', x + i + 5, y + 10, 1, 6);
      }
      box('#152231', x + 31, y + 25, 51, 374 - y);
      for (let j = y + 27; j < 370; j += 4) box('#293748', x + 32, j, 48, 1);
      lamp(x + 56, y + 23, 11, 1.8, 25);
    }
    box('#1d2a38', 0, 357, 960, 17);
    for (let x = 2; x < 960; x += 24) box('#1c2b38', x, 345, 1.7, 15);
    for (const y of [345, 351]) box('#162536', 0, y, 960, 1.3);
    for (const x of [300, 662]) {
      box('#212937', x, 248, 3, 112);
      box('#212937', x - 11, 242, 25, 10);
      const beam = x < 400 ? '#86e9ff' : '#ff943c';
      path(ramp(x, 249, 0, 117, beam + '66', beam + '00'), 0,
        x - 9, 249, x + 9, 249, x + 48, 366, x - 48, 366);
      lamp(x + 1, 248, 20, 5, 82, x < 400 ? '#97e6ff' : '#ff9945');
      lamp(x, 357, 16, 4, 38);
    }
  }

  const shadow = '#08111e', steel = '#273748', edge = '#637689';
  function pipe(x, y, w, h) {
    const metal = ramp(x, y, w, 0, shadow, steel, '#79848b', '#233649', shadow);
    box(metal, x, y, w, h);
    for (let j = y + 14; j < y + h; j += 56) {
      box(shadow, x - 1, j, w + 2, 6);
      box(edge, x, j, w, 1);
    }
  }
  function walkway(x, y, width, slope) {
    ctx.save();
    ctx.translate(x, y);
    ctx.transform(1, slope, 0, 1, 0, 0);
    for (let i = 9; i < width; i += 36) {
      path(shadow, 6, i - 13, 7, i + 3, 35);
      path('#334253', 1, i - 15, 7, i + 1, 35);
      box('#a96626', i, -27, 2, 27);
      box('#f5a648', i, -27, .6, 26);
    }
    box(shadow, 0, 0, width, 11);
    box(ramp(0, 0, width, 0, steel, '#4b5965', '#293e52'), 0, 0, width, 6);
    for (const j of [-27, -13]) {
      box('#91511d', 0, j, width, 2.6);
      box('#e99a43', 0, j, width, 1);
    }
    for (let i = 25; i < width; i += 36) lamp(i, 11, 18, 3, 29);
    ctx.restore();
  }
  function crates(x, y, w, h) {
    box(ramp(x, y, w, 0, '#536476', steel, '#152131'), x, y, w, h);
    box(shadow, x + 4, y + 4, w - 8, h - 7);
    for (let i = 6; i < w - 8; i += 5) box(steel, x + i, y + 6, 3, h - 11);
    box('#77808b', x, y, w, 1);
    box('#172332', x + w - 20, y, 19, h);
    lamp(x + w - 10, y + 6, 11, 2, 14, '#97e6ff');
    lamp(x + w - 10, y + 13, 5, 2, 8);
  }
  function hangar() {
    box(ramp(0, 0, 196, 0, '#131e2c', '#2a3948', '#111d2b'), 0, 0, 180, 406);
    // Receding side, crossed braces and plumbing.
    path('#131e2b', 0, 180, 0, 262, 52, 262, 133, 180, 158);
    box(shadow, 196, 0, 14, 383);
    path(steel, 9, 202, 308, 254, 248, 254, 0);
    path(shadow, 12, 202, 216, 254, 141, 202, 97);
    pipe(190, -15, 11, 382);
    pipe(178, -9, 13, 415);
    pipe(164, -20, 16, 425);
    for (let i = 3; i <= 159; i += 26) {
      box('#0b121e', i, 0, 2, 395);
      for (let j = 4; j < 388; j += 36) box('#546170', i + 4, j, 1.5, 1.5);
    }
    box(ramp(0, 0, 161, 0, '#232831', '#374252', '#192538'), 0, 0, 164, 38);
    for (let i = 9; i < 160; i += 42) box('#141d29', i, 0, 1, 38);
    box('#455469', 0, 12, 164, 1);
    box('#121c27', 0, 13, 164, 6);
    for (let i = 0; i < 120; i++) {
      const x = random() * 162;
      box('#a3c7fa10', x, 0, .8, random() * 240);
    }
    box('#0a1621', 0, 38, 164, 7);
    for (let x = 12; x < 152; x += 30) lamp(x, 51, 22, 2, 12);
    box('#0a1320', 3, 284, 144, 113);
    for (let x = 0; x < 136; x += 5) box('#1f2b37', x, 284, 2, 113);
    for (let j = 45; j < 386; j += 11) box('#536276', 14, j, 14, 1.4);
    for (const x of [12, 28]) pipe(x, 42, 4, 344);
    // Stencil cutouts keep the bay number independent of system fonts.
    const stencil = '#cdc7b4';
    path(stencil, 10, 57, 173, 70, 164, 70, 228);
    path(stencil, 10, 120, 175, 120, 169, 114, 163, 97, 163, 91, 169, 91, 218,
      97, 224, 114, 224, 120, 218, 120, 199, 114, 193, 91, 193);
    box('#222e39', 53, 183, 74, 2);
    for (let i = 0; i < 4; i++) wire(shadow, 1, 25, 118, 201, 115, 25 + i * 4);
    for (const y of [103, 268]) {
      walkway(-2, y, 180, -.025);
      walkway(178, y - 4.5, 88, y === 103 ? .47 : .22);
    }
    for (const x of [23, 59, 95, 131])
      path(ramp(x, 113, 0, 67, '#ff994539', '#ff994500'), 0,
        x - 10, 113, x + 10, 113, x + 29, 180, x - 29, 180);
    box(shadow, 130, 70, 39, 23);
    for (let x = 137; x < 169; x += 12)
      for (const y of [76, 86]) lamp(x, y, 10, 7, 22);
    halo(150, 80, 71, '#ff9031');
    crates(27, 360, 94, 46);
    crates(125, 376, 57, 30);
    crates(59, 329, 56, 31);
    for (let i = 0; i < 4; i++) wire(shadow, 3, 202, 305, 169, 387, 60 + i * 3);
    lamp(110, 369, 13, 5, 29);
    lamp(167, 391, 8, 4, 21);
  }

  function gantry() {
    for (let i = 0; i < 6; i++) wire(shadow, 3, 656, 18, 973, 55 + i * 2, 118 + i * 7);
    for (const x of [818, 943]) {
      box(shadow, x, 0, 47, 406);
      box(ramp(x, 0, 29, 0, '#3a4d61', '#172434', shadow), x + 3, 0, 28, 406);
      box('#566779', x, 0, 1.2, 403);
    }
    path(shadow, 21, 953, 389, 849, 251, 959, 80);
    path(steel, 5, 948, 393, 843, 251, 954, 78);
    path('#0e1c2b', 23, 856, 394, 958, 251, 855, 86);
    pipe(879, -10, 13, 417);
    pipe(892, -15, 7, 420);
    for (let j = 5; j < 381; j += 12) box(edge, 907, j, 23, 2);
    for (const x of [903, 930]) pipe(x, 0, 5, 395);
    path(shadow, 28, 656, 25, 828, 131);
    path(steel, 16, 656, 25, 828, 131);
    box(shadow, 627, 0, 333, 35);
    box('#1f3446', 633, 1, 327, 21);
    box(edge, 633, 21, 327, 2);
    for (let x = 661; x < 960; x += 16) box('#121c27', x, 3, 12, 16);
    box('#536273', 630, 31, 330, 1);
    for (let x = 642; x < 840; x += 48) {
      box('#a86227', x, 4, 8, 15);
      box('#feaf46', x + 1, 5, 1, 12);
    }
    for (const x of [646, 651, 668, 673]) box('#131f2d', x, 28, 1.6, 76);
    path('#18212d', 6, 660, 123, 660, 132, 654, 137, 654, 143, 660, 147, 666, 144, 669, 139);
    box('#ed9829', 641, 102, 37, 23);
    for (let x = 641; x < 674; x += 13)
      path('#222b38', 0, x, 124, x + 7, 102, x + 14, 102, x + 7, 124);
    box('#fcd699', 641, 102, 37, 1);
    lamp(643, 122, 4, 3, 15);
    walkway(781, 236, 97, -.48);
    walkway(878, 190, 84, 0);
    box(shadow, 836, 185, 39, 26);
    for (const x of [845, 864])
      for (const y of [192, 204]) lamp(x, y, 15, 9, 33, '#97e6ff');
    crates(785, 352, 68, 54);
    bumper();
    lamp(839, 363, 14, 4, 32, '#97e6ff');
  }
  function bumper() {
    box('#142231', 859, 342, 101, 64);
    box('#354456', 859, 342, 101, 6);
    for (let x = 862; x < 960; x += 23)
      path('#c88b2e', 0, x, 390, x + 11, 356, x + 22, 356, x + 11, 390);
    for (let i = 0; i < 3; i++) wire('#0d1722', 4, 838, 377 + i * 4, 963, 385 + i * 5, 37);
  }
  if (layer === 0) return sky();
  ctx.save();
  ctx.beginPath();
  ctx.rect(0, 0, 960, [0, 362, 374, 390, 406][layer]);
  ctx.clip();
  if (layer === 1) harbor();
  if (layer === 2) terminal();
  if (layer === 4) {
    hangar();
    gantry();
  }
  ctx.restore();
}
