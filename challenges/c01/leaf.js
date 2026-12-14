// A fixed macro view. The local u axis runs up the midrib towards the stem.
const W = 960, H = 540, angle = -.325;
const along = [Math.cos(angle), Math.sin(angle)], across = [-along[1], along[0]];
const origin = [480, 281];
function point(u, v) {
    return origin.map((x,i) => x + u*along[i] + v*across[i]);
}

function leafTexture(seed, ruler) {
    function rand() {
        seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5;
        return (seed >>> 0)/4294967296;
    }
    const canvas = document.createElement('canvas');
    canvas.width = W; canvas.height = H;
    const c = canvas.getContext('2d', {willReadFrequently:true});
    function gradient(y, h, colors) {
        const g = c.createLinearGradient(0,y,0,y+h);
        colors.forEach((color,i) => g.addColorStop(i/(colors.length-1),color));
        return g;
    }
    function ellipse(x,y,w,h,angle,color,ctx=c) {
        ctx.fillStyle=color; ctx.beginPath();
        ctx.ellipse(x,y,w,h,angle,0,Math.PI*2); ctx.fill();
    }
    function stroke(path, width, color) {
        c.strokeStyle=color; c.lineWidth=width; c.stroke(path);
    }

    // Out-of-focus foliage, sunlit apertures, and the leaf behind the subject.
    c.fillStyle=gradient(0,H,['#143526','#557c38','#132e29']);
    c.fillRect(0,0,W,H);
    // Blur each layer once instead of applying a separate filter to every ellipse.
    const backdrop = document.createElement('canvas');
    backdrop.width=W+100; backdrop.height=H+100;
    const layer = backdrop.getContext('2d',{willReadFrequently:true});
    layer.translate(50,50);
    layer.fillStyle=c.fillStyle; layer.fillRect(-50,-50,W+100,H+100);
    const forest = ['#829d31','#042625','#37623a','#102f2d','#082f24','#9ab644','#82955e'];
    for(let i=0;i<120;i++)
        ellipse(rand()*W,rand()*H,30+rand()*145,12+rand()*75,rand()*4,forest[i%forest.length]+'a0',layer);
    c.filter='blur(19px)';
    c.drawImage(backdrop,-50,-50);
    layer.clearRect(-50,-50,W+100,H+100);
    c.filter='blur(5px)';
    for(let i=0;i<55;i++)
        ellipse(rand()*W,rand()*H,6+rand()*35,6+rand()*31,rand()*4,i%2?'#faffae20':'#ffffea32',layer);
    c.drawImage(backdrop,-50,-50);
    const lower = new Path2D('M 913 364 Q 501 283 317 653 Q 775 736 913 364');
    c.fillStyle = gradient(365,232,['#092a1e','#33582b','#659737']);
    c.fill(lower);
    stroke(new Path2D('M 924 361 Q 675 424 317 653'),5,'#aed05c59');
    c.filter='none';

    c.save();
    c.translate(...origin); c.rotate(angle);
    c.lineCap='round';
    const petiole = new Path2D('M 396 0 Q 470 -9 528 13 T 658 4');
    stroke(petiole,13,'#283d15'); stroke(petiole,9,'#709139');
    c.translate(0,-3); stroke(petiole,3,'#cee17d'); c.translate(0,3);

    const tip=-438, stem=426;
    function half(u, side) {
        const t = Math.max(0, Math.min(1, (u-tip)/(stem-tip)));
        return (side>0 ? 172 : 192) * Math.pow(Math.sin(Math.PI*t),.79)
             * (.86+.27*t+.025*Math.sin(u*.055+side)+.016*Math.cos(u*.094));
    }
    function rib(u) { return 5*Math.sin(u*.008); }
    const leaf = new Path2D();
    for (const sign of [-1,1]) {
        for(let n=0;n<=864;n+=2) {
            const u = sign<0 ? tip+n : stem-n;
            const edge = (n%12)/12*2.6+rand()*1.7;
            leaf.lineTo(u, rib(u)+sign*(half(u,sign)-edge));
        }
    }
    leaf.closePath();
    c.shadowColor='#061706af'; c.shadowOffsetY=17; c.shadowBlur=27;
    c.fillStyle='#354c1a'; c.fill(leaf);
    c.shadowColor='transparent'; c.shadowOffsetY=0; c.shadowBlur=0;
    stroke(leaf,2.8,'#b6c448');
    c.clip(leaf);
    c.fillStyle=gradient(-198,385,['#95c745','#55912d','#719e20','#346b24','#a6c531']);
    c.fillRect(-460,-220,920,440);
    for(let i=0;i<270;i++) {
        const u=rand()*850-425, v=rand()*385-193;
        const g=c.createRadialGradient(u,v,0,u,v,68);
        g.addColorStop(0,i%3?'#123d2c45':'#cbe73155'); g.addColorStop(1,'#59740000');
        c.fillStyle=g; c.fillRect(u-68,v-68,136,136);
    }
    // Side veins branch towards the tip. Vary the interval and arch of each pair.
    for (const sign of [-1,1]) {
        for(let root=-355; root<454; root+=62+rand()*43) {
            const length=half(root*.83,sign), bend=length*(.37+.29*rand());
            function branch(t) {
                const u=root-bend*(t*.63+t*t*.37);
                return [u,rib(u)+sign*t*length];
            }
            for(let t=.07;t<1.16;t+=.07+rand()*.1) {
                const [x,y]=branch(t);
                const line=new Path2D(); line.moveTo(x,y);
                const offset=sign*(rand()*45+12);
                line.bezierCurveTo(x-28,y+offset*.6,x-56,y+offset*.26,x-92,y+offset);
                stroke(line,2.6,'#234c1b26'); stroke(line,.85,'#d5ea6d61');
            }
            for(const [width,color] of [[5,'#163d1819'],[2.2,'#304a1640'],[1,'#b7d562cf'],[.43,'#e4ec9580']])
            for(let i=0;i<28;i++) {
                const vein=new Path2D();
                vein.moveTo(...branch(i/22)); vein.lineTo(...branch((i+1)/22));
                const w=2.35-i*.065;
                stroke(vein,w*width,color);
            }
        }
    }
    for(let i=0;i<15300;i++){
        const x=rand()*870-440,y=rand()*388-194;
        ellipse(x,y,rand()*2.3+.3,rand()*.85+.2,y<0?.75:-.75,i%3?'#def5571a':'#0b38162e');
    }
    // The central vein has a thin shadow and a lit ridge.
    for(const [dy,d,color] of [[.6,1.85,'#15341135'],[.24,1.25,'#445b1c'],
                                [0,1,'#a5b94e'],[-.18,.53,'#d1dc66'],[-.25,.17,'#ebee98']]) {
        for(let u=tip;u<=stem;u+=3) {
            const w=1.5+6.9*(u-tip)/(stem-tip);
            const line=new Path2D();
            line.moveTo(u,rib(u)+dy*w); line.lineTo(u+3,rib(u+3)+dy*w);
            stroke(line,w*d,color);
        }
    }
    c.restore();

    // Correlated fine mottling on the cuticle. Compute once, never in the frame loop.
    const noise = Float32Array.from({length:256*256},()=>rand()-.5);
    function value(x,y) {
        const i=Math.floor(x), j=Math.floor(y), f=x-i, g=y-j;
        const at=(a,b)=>noise[(a&255)+((b&255)<<8)];
        return (at(i,j)*(1-f)+at(i+1,j)*f)*(1-g)+(at(i,j+1)*(1-f)+at(i+1,j+1)*f)*g;
    }
    const pixels=c.getImageData(0,0,W,H);
    for(let y=0;y<H;y++) for(let x=0;x<W;x++) {
        const i=4*(y*W+x), dx=x-origin[0], dy=y-origin[1];
        const u=dx*along[0]+dy*along[1],v=dx*across[0]+dy*across[1];
        if(Math.abs(v-rib(u))>half(u,Math.sign(v))) continue;
        const grain=15*value(x/2,y/2)+19*value(x/6,y/5)+23*value(x/22,y/17)+13*(rand()-.5);
        const light=28*Math.sin(.005*x+.009*y)-.028*u;
        pixels.data[i]+=grain+light;
        pixels.data[i+1]+=grain*.89+light;
        pixels.data[i+2]+=grain*.57+light*.27;
    }
    c.putImageData(pixels,0,0);
    // Small pinned highlights outside the trajectory, part of the static background.
    for (let i=0;i<58;i++) {
        const u=rand()*736-368, side=i%3?1:-1;
        const space=half(u,side)-98;
        if(space<10) continue;
        const [x,y]=point(u,side*(82+rand()*space));
        const r=1.5+Math.pow(rand(),5)*9;
        ellipse(x+1,y+r*.32,r*1.05,r*.98,0,'#13380eb0');
        const g=gradient(y-r,r*2,['#badcda','#668e82','#274d2c','#547628','#bada5d']);
        c.globalAlpha=.79;
        ellipse(x,y,r,r,0,g);
        c.globalAlpha=1;
        ellipse(x-.34*r,y-.53*r,r*.23,r*.15,-.55,'#ffffffed');
    }
    if (ruler) {
        c.save(); c.translate(...origin); c.rotate(angle);
        c.fillStyle='#000'; c.fillRect(-420,-64,840,128);
        const line=new Path2D();
        for (let u=-420;u<=420;u+=3) line.lineTo(u,rib(u));
        stroke(line,3,'#fff');
        c.fillStyle='#fff';
        for (let u=-410;u<=410;u+=10) c.fillRect(u-.5,rib(u)-4,1,8);
        c.restore();
    }
    return canvas;
}
