// Fixed, hand-projected cargo walker. All vertices are in the 960 × 540 dock
// view. Downsample just this silhouette once, before upload to the scene array.
function paintLoader(ctx) {
    const art = document.createElement('canvas'), scale = 3;
    art.width = 270 * scale;
    art.height = 345 * scale;
    const c = art.getContext('2d');
    c.scale(scale, scale);
    c.translate(-315, -45);
    c.lineJoin = 'round';

    const black = '#090f19', iron = ['#343e4e','#0d1724','#182334'],
          navy = ['#586c80','#283a54','#102134'], steel = ['#9eafc1','#53677e','#27374d'],
          zinc = ['#edf5f6','#9dafc2','#536580'], gold = ['#ffcc70','#e27c29','#943b22'],
          rust = ['#bd6033','#70372d','#351e21'], ice = '#b3f5ff', sun = '#ffbd83';
    function trace(p) {
        c.beginPath();
        c.moveTo(p[0],p[1]);
        for (let i=2; i<p.length; i+=2) c.lineTo(p[i],p[i+1]);
    }
    function line(color, width, ...p) {
        trace(p); c.lineWidth=width; c.strokeStyle=color; c.stroke();
    }
    // Top lip catches skylight. Lower edges have a narrow occlusion seam.
    function panel(paint, ...p) {
        const x = p.filter((_,i) => !(i%2)), y = p.filter((_,i) => i%2);
        const x0=Math.min(...x), y0=Math.min(...y), h=Math.max(...y)-y0;
        if (Array.isArray(paint)) {
            const g=c.createLinearGradient(x0,y0,x0+h*.28,y0+h);
            paint.forEach((stop,i) => g.addColorStop(i/(paint.length-1),stop));
            paint=g;
        }
        trace(p); c.closePath();
        c.lineWidth=1.4; c.strokeStyle='#070c15cc'; c.stroke();
        c.fillStyle=paint; c.fill();
        c.save(); c.clip();
        c.translate(0, .48); c.lineWidth=.65; c.strokeStyle='#e3f8ff77';
        trace(p); c.closePath(); c.stroke(); c.restore();
    }
    function ram(x,y,u,v,w) {
        const k=w*.5/Math.hypot(u-x,v-y), a=(u-x)*k, b=(v-y)*k;
        const g=c.createLinearGradient(x-b,y+a,x+b,y-a);
        [black,'#8797a4','#243143','#a4b9c4',black].forEach((s,i) => g.addColorStop(i/4,s));
        line(g,w,x,y,u,v);
    }
    function pivot(x,y,r) {
        for (const [s,color] of [[1,black],[.85,'#495561'],[.74,black],[.46,'#6f8396'],[.34,'#212d3e']]) {
            c.fillStyle=color; c.beginPath(); c.arc(x,y,r*s,0,Math.PI*2); c.fill();
        }
        line('#adbdcc',.7,x-r*.27,y-r*.12,x+r*.27,y+r*.12);
    }
    function lamp(color, w, ...p) {
        line(black,w+2,...p);
        c.save();
        c.shadowBlur=6*scale; c.shadowColor=color;
        line(color,w,...p); line('#f9ffff',.48*w,...p);
        c.restore();
    }
    function label(text,x,y,s,angle) {
        c.save(); c.translate(x,y); c.rotate(angle);
        c.font='bold '+s+'px monospace'; c.fillStyle='#fff6d9dd';
        c.fillText(text,0,0); c.restore();
    }

    // Thread a flexible hose behind each shoulder and hip.
    for (const [x,y,u,v,a,b] of [[382,131,373,181,400,141], [389,132,373,193,399,139],
                                  [511,131,520,184,535,151], [447,208,421,260,414,251],
                                  [467,216,470,262,492,257], [457,224,479,252,480,237]]) {
        c.beginPath(); c.moveTo(x,y); c.quadraticCurveTo(u,v,a,b);
        c.lineWidth=3.3; c.strokeStyle=black; c.stroke();
        c.lineWidth=.65; c.strokeStyle='#738292'; c.stroke();
    }

    // Twin telescoping masts on the back. The two lifting eyes define the top.
    function mast(x,y,w) {
        c.save(); c.translate(x,y); c.transform(w,0,-.09,1,0,0);
        panel(iron, 1,8, 6,1, 24,1, 29,7, 29,64, 0,65);
        panel(steel, 0,7, 6,0, 11,0, 10,28, 7,34, 6,60, 0,60);
        panel(navy, 20,2, 26,3, 30,9, 29,58, 20,58);
        ram(14,10,14,60,6);
        panel(black, 11,13, 19,13, 19,27, 11,27);
        line(sun,1,29,8,29,47);
        line(ice,1,0,32,0,8,6,1);
        for (let j=0;j<3;j++) line(black,1.3,2,13+j*3,8,13+j*3);
        line('#ef933f',3,20,11,29,11);
        lamp('#ff7843',1.4,20,3,25,3);
        c.restore();
    }
    mast(483,58,.8); mast(389,46,1);
    panel(iron, 383,90, 407,84, 486,98, 510,121, 470,192, 409,184);

    // Articulated clamps. The arms hang at slightly different angles.
    function gripper(x,y,mirror) {
        c.save(); c.translate(x,y); c.scale(mirror,1);
        pivot(1,1,9);
        panel(iron, -10,2, -3,-4, 10,2, 9,12, -6,14);
        panel(steel, -10,6, -6,8, -8,20, -3,26, -7,26, -13,19);
        panel(navy, -4,11, 3,12, 2,23, 6,27, 1,27, -5,22);
        panel(navy, 8,3, 16,10, 16,18, 12,17, 10,13, 4,11);
        pivot(-6,10,3); pivot(9,8,2.5);
        line(sun,.9,-12,17,-8,6);
        c.restore();
    }
    gripper(565,227,-1);
    ram(519,130,548,172,23);
    ram(544,170,565,229,18);
    pivot(546,171,13);
    panel(navy, 515,136, 526,122, 540,131, 556,156, 551,170, 534,163);
    panel(steel, 531,126, 540,131, 556,156, 551,161, 545,153);
    panel(iron, 535,181, 547,163, 566,169, 580,208, 571,221, 552,215);
    panel(steel, 548,167, 558,161, 569,174, 579,204, 567,199);
    panel(gold, 558,161, 569,171, 583,205, 579,214, 575,199);
    lamp(ice,1.6,556,176,561,189);
    line(sun,1.4,540,132,556,154,558,161,568,170,583,205);

    // Far leg, with a broad toe pointing out into the lane.
    panel(black, 478,341, 518,338, 552,366, 560,381, 559,389.6, 478,389.6, 473,384);
    panel(navy, 478,351, 512,343, 540,363, 551,379, 479,381, 472,374);
    panel(steel, 504,352, 521,351, 546,365, 528,368, 518,361);
    panel(zinc, 529,368, 546,365, 558,378, 535,378);
    line('#536578',1,478,386,532,386,535,382,558,382);
    for (let j=0;j<4;j++) line(black,2,482+j*8,373,484+j*8,382);
    lamp(sun,1.3,539,379,551,379);
    ram(487,269,504,350,28);
    ram(503,268,519,336,9);
    pivot(495,344,14);
    panel(iron, 466,267, 503,251, 518,274, 524,318, 511,343, 482,339, 468,311);
    panel(navy, 481,270, 501,266, 516,310, 510,342, 484,334, 478,315);
    panel(steel, 500,269, 510,275, 521,300, 524,319, 512,315);
    panel(zinc, 490,315, 509,317, 522,341, 511,345, 495,336);
    panel(gold, 491,314, 509,316, 511,321, 494,319);
    line(sun,1.4,510,275,521,300,524,318);
    pivot(479,264,13);
    ram(462,210,494,267,37);
    panel(navy, 446,216, 465,188, 488,195, 514,239, 509,259, 483,271, 466,248);
    panel(steel, 475,202, 492,206, 513,236, 493,242, 484,233);
    panel(iron, 483,249, 508,237, 521,254, 519,271, 506,288, 489,279);
    panel(zinc, 489,248, 507,239, 519,258, 507,279, 499,273);
    line(sun,1.5,491,202,513,236,511,242,520,252);
    lamp(ice,1.35,493,221,500,229);
    for (let j=0;j<3;j++) line(black,1.2,487+j*4,303,489+j*4,309);

    // Near leg. The boot is square to the camera, with a loaded ankle joint.
    panel(black, 344,385, 354,355, 370,346, 396,349, 405,378, 400,389.6, 345,389.6);
    panel(navy, 355,351, 375,344, 393,347, 398,361, 389,381, 348,382);
    panel(steel, 358,361, 369,357, 385,361, 387,380, 352,380);
    panel(zinc, 355,371, 381,372, 384,380, 350,380);
    panel(iron, 393,354, 402,367, 404,379, 397,384, 389,381);
    line('#738498',1,345,386,381,386,388,383);
    lamp(ice,1.45,357,381,371,381);
    ram(372,354,396,268,28);
    ram(385,345,405,275,9);
    ram(364,343,378,284,7);
    pivot(378,348,14);
    panel(navy, 352,336, 363,297, 382,265, 414,274, 402,311, 390,333, 387,352, 361,358);
    panel(iron, 353,325, 365,292, 380,270, 385,291, 363,327, 354,351, 350,346);
    panel(steel, 372,315, 390,291, 404,291, 392,322, 385,350, 378,356, 357,350);
    panel(zinc, 373,316, 391,295, 390,308, 380,336, 371,348, 362,345);
    panel(gold, 372,316, 392,318, 390,325, 369,323);
    panel(navy, 363,346, 385,348, 388,359, 380,366, 365,364);
    line(ice,1.25,351,343,354,325,365,292);
    ram(417,199,393,269,45);
    pivot(399,267,21);
    panel(iron, 371,255, 386,210, 417,185, 450,204, 437,247, 407,282, 379,274);
    panel(steel, 375,245, 392,208, 408,204, 435,215, 421,244, 394,261);
    panel(zinc, 394,210, 408,205, 435,215, 426,232, 404,244, 388,233);
    panel(navy, 371,242, 386,212, 396,209, 389,229, 381,247);
    line(black,1.5,410,210,404,220,404,226);
    lamp(ice,1.75,406,237,418,231);
    pivot(378,266,14);
    panel(navy, 378,244, 392,239, 415,250, 411,275, 393,299, 368,288, 366,275);
    panel(zinc, 392,244, 413,252, 409,272, 392,284, 380,268);
    panel(steel, 381,268, 392,284, 393,296, 373,287);
    panel(gold, 367,272, 381,248, 386,249, 376,269, 374,281, 366,287);
    line(ice,1,365,283,368,268,379,244);
    label('16',391,262,8,.3);

    // Ram recesses on the legs and high-visibility trim.
    ram(422,243,405,253,6);
    ram(390,332,401,297,7);
    ram(495,284,501,312,6);
    line(black,2,422,239,406,249);
    line(sun,1.3,524,321,521,337,536,359);
    for (let i=0;i<4;i++) {
        line(black,1.8,481+i*1.5,292+i*4,488+i*1.5,295+i*4);
        line('#9cabbb',.65,481+i*1.5,293+i*4,488+i*1.5,296+i*4);
        line(black,1.7,369-i*1.8,294+i*4,375-i*1.8,297+i*4);
        line('#9cabbb',.65,369-i*1.8,295+i*4,375-i*1.8,298+i*4);
        line('#c3d7e5',.7,395+i*5,230+i*1.8,398+i*5,223+i*1.8);
    }
    panel(iron, 414,227, 425,221, 422,229, 412,234);
    panel(navy, 395,277, 407,268, 405,275, 394,287);
    pivot(399,304,3);
    pivot(486,233,4);
    line(black,1,389,343,382,353,384,361);
    line(black,1,529,371,547,368,551,373);
    line(black,1,391,254,386,263,388,269);

    // Centre frame and overlapping pelvic fairings.
    panel(iron, 418,153, 487,143, 497,180, 475,211, 431,203);
    ram(419,149,440,202,13);
    ram(487,150,470,202,10);
    for (let i=0;i<4;i++) {
        const y=159+8*i;
        panel(navy, 437,y, 470,y+3, 466,y+11, 443,y+10);
    }
    pivot(422,195,14);
    panel(iron, 403,178, 467,187, 491,178, 500,201, 466,229, 425,211, 401,213);
    panel(steel, 473,190, 492,181, 514,209, 507,222, 489,215);
    panel(iron, 432,187, 471,192, 484,206, 463,234, 449,234, 430,215);
    panel(navy, 442,186, 471,191, 478,201, 463,220, 456,219);
    panel(zinc, 450,189, 470,192, 473,198, 463,214, 458,213);
    panel(steel, 394,188, 412,175, 445,190, 431,210, 422,211, 407,201, 385,215);
    panel(navy, 397,189, 412,178, 425,184, 407,197, 389,211);
    line(ice,1.2,386,212,394,188,412,175);
    for (let j=0;j<3;j++) line(black,1.4,414+j*5,190,410+j*5,196);

    // Far shoulder and front armour around the cab.
    pivot(505,122,25);
    panel(iron, 488,106, 514,94, 541,104, 548,129, 532,152, 513,148);
    panel(steel, 491,103, 515,92, 539,98, 547,124, 530,138, 508,135);
    panel(gold, 499,99, 515,91, 539,97, 528,108, 515,106);
    panel(zinc, 528,108, 539,97, 549,124, 531,141, 526,131);
    line('#ffe5b5',2,515,91,539,97,549,124,542,131);
    lamp(ice,2.3,523,135,534,128);
    panel(iron, 401,121, 433,108, 487,110, 515,124, 506,150, 484,168, 465,173, 423,160);
    panel(steel, 430,111, 487,112, 508,120, 496,139, 467,145, 431,134);
    panel(navy, 426,113, 471,116, 482,127, 468,145, 439,141);
    panel(black, 439,121, 463,122, 475,128, 462,138, 445,136);
    for (let j=0;j<5;j++) line('#547285',1,446+4*j,124,449+4*j,134);
    panel(navy, 439,142, 466,148, 487,144, 493,151, 470,169, 450,165);
    panel(steel, 439,142, 468,146, 485,141, 491,145, 471,155, 449,151);
    lamp(ice,1.6,463,150,471,151,479,147);
    panel(gold, 486,112, 498,114, 505,122, 495,138, 484,140, 490,124);
    panel(steel, 414,107, 429,104, 440,118, 432,145, 422,146);
    line(sun,1,505,122,495,138,484,140);

    // Recessed optical bar and a short radio aerial.
    line(black,1.8,441,103,434,75);
    line(ice,.6,440,102,433,75);
    panel(iron, 441,90, 454,80, 472,84, 479,100, 472,114, 463,119, 446,112);
    pivot(444,103,7);
    panel(steel, 440,91, 452,79, 471,82, 478,91, 468,97, 449,95);
    panel(zinc, 450,83, 456,79, 470,82, 475,88, 464,89);
    panel(gold, 444,89, 452,84, 464,90, 463,97, 452,94);
    panel(navy, 456,105, 469,109, 476,105, 470,116, 464,118);
    line(sun,1.2,471,83,478,91,479,99);
    lamp('#38e6ff',3,455,99,468,103,475,99);
    lamp('#ff975c',1.5,439,100,440,104);

    // Near shoulder overhang, elbow hydraulics and second clamp.
    gripper(333,228,1);
    ram(382,124,345,173,24);
    ram(392,139,358,181,8);
    ram(337,175,332,230,18);
    panel(iron, 364,119, 393,137, 375,165, 353,181, 334,171);
    panel(steel, 359,128, 380,139, 359,170, 339,165);
    panel(navy, 349,142, 360,130, 370,135, 356,158, 340,164);
    pivot(350,174,14);
    panel(iron, 339,159, 361,174, 351,208, 341,225, 319,222, 317,193);
    panel(steel, 339,157, 352,164, 342,184, 336,209, 317,219, 317,190);
    panel(zinc, 325,179, 339,159, 346,162, 336,182, 331,201, 321,205);
    panel(gold, 324,177, 339,157, 344,160, 328,186, 319,201, 318,191);
    panel(navy, 345,182, 356,178, 348,209, 338,220, 333,213);
    lamp(ice,1.8,338,179,333,192);
    line(ice,1.3,317,216,317,190,324,177,339,157);
    pivot(341,215,4);
    pivot(389,122,25);
    panel(iron, 347,96, 368,77, 412,88, 428,116, 407,153, 382,150, 376,139, 349,127);
    panel(steel, 345,98, 361,80, 400,85, 421,100, 418,121, 402,141, 375,132, 346,115);
    panel(zinc, 347,96, 362,80, 399,85, 411,94, 386,99, 365,94);
    panel(gold, 345,97, 364,93, 387,99, 404,117, 384,121, 370,117, 349,108);
    panel(rust, 345,97, 349,108, 370,117, 376,132, 358,124, 346,114);
    panel(navy, 376,107, 399,109, 417,120, 402,142, 384,134);
    panel(steel, 388,99, 411,94, 426,109, 419,123, 401,115);
    lamp(ice,2.6,373,119,386,125);
    lamp('#ff874a',1.6,353,91,360,84);
    line(ice,1.6,346,113,345,97,362,80,385,83);
    label('16',392,131,10,.28);
    for (let j=0;j<3;j++) line(black,1.2,359+j*4,101,356+j*4,106);
    for (const [x,y] of [[365,89],[383,106],[414,111],[392,135],[423,195],[391,251],
                         [404,268],[480,198],[506,251],[500,269],[375,340],[535,111]]) {
        pivot(x,y,1.25);
    }
    panel(iron, 361,149, 379,138, 376,149, 360,165, 356,160);
    ram(364,158,377,141,5);
    ram(530,144,543,159,7);
    panel(navy, 463,178, 486,166, 484,176, 470,184);
    panel(iron, 428,166, 437,168, 444,178, 435,175);
    panel(navy, 325,211, 334,204, 350,208, 343,220, 327,217);
    line('#ffab5a',1.5,323,216,330,220,340,221);
    line('#ffab5a',1.5,553,216,571,220);
    line(ice,1.1,405,104,421,108);
    line(black,1.1,366,87,397,92,404,90);
    line('#c0d6e3',.65,366,88,397,93,404,91);
    line(black,.8,478,122,482,128,478,135);
    line(black,.9,501,110,518,111,525,117);
    line(sun,1.3,532,114,540,103,547,123);
    line('#ffc185',1,437,161,448,166);
    line('#d1ebff',.8,438,112,478,114);
    line(black,1.1,399,87,418,92,425,104);
    for (let j=0;j<4;j++) {
        line(black,1.2,510+j*3,119,508+j*3,126);
        line('#bbccd8',.65,511+j*3,119,509+j*3,126);
        line('#102132',1,354+j*2,111+j*.38,355+j*2,114+j*.38);
    }
    for (const [x,y] of [[329,210],[347,210],[402,102],[525,101],[468,194],
                         [362,334],[420,209],[380,356],[482,157],[565,196]]) {
        line('#f3f6e4aa',1,x,y,x+4,y);
        line('#f3f6e488',.55,x,y+1.6,x+2,y+1.6);
    }

    // A small tile of low-contrast grain, clipped to the existing silhouette.
    const tile=document.createElement('canvas');
    tile.width=tile.height=128;
    const grain=tile.getContext('2d'), pixels=grain.createImageData(128,128);
    let seed=72122;
    for (let i=0;i<pixels.data.length;i+=4) {
        seed^=seed<<13; seed^=seed>>>17; seed^=seed<<5;
        const shade=seed<0?0:255;
        pixels.data.set([shade,shade,shade,seed&15],i);
    }
    grain.putImageData(pixels,0,0);
    c.globalCompositeOperation='source-atop';
    c.fillStyle=c.createPattern(tile,'repeat');
    c.fillRect(315,45,270,345);
    ctx.save();
    ctx.imageSmoothingEnabled=true;
    ctx.imageSmoothingQuality='high';
    ctx.drawImage(art,315,45,270,345);
    ctx.restore();
}
