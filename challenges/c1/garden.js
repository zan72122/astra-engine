// Two static textures painted at load time. All dimensions below are scene px.
function garden(seed) {
  function random() {
    seed^=seed<<13; seed^=seed>>>17; seed^=seed<<5;
    return (seed>>>0)/4294967296;
  }
  const pick=a=>a[Math.floor(random()*a.length)];
  function layer(w=1600,h=900) {
    const c=document.createElement('canvas');
    c.width=w; c.height=h;
    const ctx=c.getContext('2d',{willReadFrequently:true});
    ctx.scale(w/1280,h/720);
    return ctx;
  }
  function ellipse(g,x,y,w,h,col,angle=0) {
    g.fillStyle=col; g.beginPath();
    g.ellipse(x,y,w,h,angle,0,Math.PI*2); g.fill();
  }
  // Draw the chipped edges once, then reuse the path for the bevel and face.
  function flag(x,y,w,h) {
    const p=new Path2D();
    function side(x,y,dx,dy) {
      const d=Math.hypot(dx,dy);
      for(let s=4;s<d-3;s+=2+random()*13){
        const notch=random()**5*4+random()*1.2;
        p.lineTo(x+(s*dx-notch*dy)/d,y+(s*dy+notch*dx)/d);
      }
    }
    p.moveTo(x+4,y+1);
    side(x,y,w,0);side(x+w,y,0,h);side(x+w,y+h,-w,0);side(x,y+h,0,-h);
    p.closePath(); return p;
  }

  const floor=layer();
  floor.fillStyle='#706956';floor.fillRect(0,0,1280,720);
  floor.save();floor.translate(640,365);floor.scale(1,.5625);floor.rotate(-.34);
  const grass=[];
  for(let j=-4;j<=4;j++) {
    const y=j*278-130;
    for(let i=-3;i<=2;i++){
      const x=i*416+(j%2?82:-126);
      const p=flag(x+1,y+1,414,276);
      floor.lineWidth=4.6;floor.strokeStyle='#b6a180';floor.stroke(p);
      floor.lineWidth=2.9;floor.strokeStyle='#fff1cc';
      floor.save();floor.translate(-1,-2);floor.stroke(p);floor.restore();
      const tone=pick(['#e3caa6','#e2c9a8','#e2c6a0','#ddc1a0','#e6d0ae','#dec4a6']);
      const grad=floor.createLinearGradient(x,y,x+120,y+285);
      grad.addColorStop(0,'#f1dcbc');grad.addColorStop(.08,tone);
      grad.addColorStop(.84,tone);grad.addColorStop(1,'#d4b998');
      floor.fillStyle=grad;floor.fill(p);
      floor.lineWidth=1.7;floor.strokeStyle='#8a62402b';floor.stroke(p);
      for(let k=0;k<37;k++){
        ellipse(floor,x+random()*416,y+random()*4,random()*7,random()*2,'#61473544');
      }
      if(random()<.64)grass.push([x+random()*345,y]);
    }
  }
  for(const [x,y] of grass) {
    for(let i=0;i<23;i++) {
      const px=x+random()*46,r=random()*12+3;
      ellipse(floor,px+2,y+4,r*.75,1,'#122c2566',.55);
      ellipse(floor,px,y-r*.4,1+random(),r,pick(['#547033','#929435','#6d812d','#b4b537']),random()*1.8-.9);
    }
  }
  floor.restore();
  // Multiscale pigment and isolated pits in the stone.
  floor.save();
  floor.globalCompositeOperation='overlay';
  for(const [w,amount] of [[52,.17],[185,.16],[520,.14],[1600,.14]]) {
    const noise=layer(w,Math.floor(w*.56));
    const pixels=noise.createImageData(noise.canvas.width,noise.canvas.height);
    for(let i=0;i<pixels.data.length;i+=4){
      pixels.data[i]=pixels.data[i+1]=pixels.data[i+2]=random()*255;
      pixels.data[i+3]=255;
    }
    noise.putImageData(pixels,0,0);
    floor.globalAlpha=amount;floor.drawImage(noise.canvas,0,0,1280,720);
  }
  floor.restore();
  for(let i=0;i<12600;i++){
    const x=random()*1280,y=random()*720,s=.35+2.1*random()**6;
    if(s>1.45)ellipse(floor,x+.4,y+.8,s,s*.58,'#fffae955');
    ellipse(floor,x,y,s,s*.52,pick(['#77422833','#956d4545','#51422e29','#fff9e677']));
  }

  function leaf(g,x,y,angle,len,shade,detail) {
    g.save();g.translate(x,y);g.rotate(angle);g.scale(len,len);
    g.fillStyle=shade;g.beginPath();g.moveTo(0,0);
    g.bezierCurveTo(.32,-.32,.64,-.25,1,0);
    g.bezierCurveTo(.65,.14,.46,.39,0,0);g.fill();
    if(detail){
      g.fillStyle='#fff69954';g.beginPath();g.moveTo(0,0);
      g.bezierCurveTo(.32,-.32,.64,-.25,1,0);g.quadraticCurveTo(.48,-.06,0,0);g.fill();
      g.strokeStyle='#fffbc5af';g.lineWidth=.017;
      g.beginPath();g.moveTo(-.12,.02);g.quadraticCurveTo(.34,-.045,.9,0);g.stroke();
    }
    g.restore();
  }
  const foliage=layer();
  function twig(x,y,a,len,depth){
    const endX=x+Math.cos(a)*len,endY=y+Math.sin(a)*len;
    foliage.strokeStyle='#172625';foliage.lineWidth=.065*len;
    foliage.beginPath();foliage.moveTo(x,y);foliage.lineTo(endX,endY);foliage.stroke();
    if(depth>0){
      for(let i=-1;i<=1;i++)twig(endX,endY,a+i*.68+random()*.53-.25,len*(.5+.27*random()),depth-1);
    }else{
      for(let i=-3;i<=3;i++)leaf(foliage,endX,endY,a+.53*i+random()*.35,24+random()*58,'#162931',false);
    }
  }
  twig(1390,54,2.94,184,3);
  twig(1100,-155,2.45,169,3);
  twig(1328,620,3.65,98,2);
  twig(-120,594,-.55,131,3);
  twig(54,828,-.96,136,3);
  function shade(g,blur,color,alpha,dx,dy) {
    const mask=layer();
    mask.drawImage(foliage.canvas,0,0,1280,720);
    mask.globalCompositeOperation='source-in';
    mask.fillStyle=color;mask.fillRect(0,0,1280,720);
    g.save();g.filter='blur('+blur+'px)';g.globalAlpha=alpha;
    g.drawImage(mask.canvas,-9+dx,-9+dy,1298,738);g.restore();
  }
  shade(floor,18,'#203b5b',.27,0,0);
  shade(floor,4,'#22385e',.25,1,4);
  // Fallen leaves, including short contact shadows.
  for(const [x,y,a,s,col] of [
    [1124,400,-.55,72,'#76872a'],[1137,415,.17,35,'#9b9539'],
    [988,169,-2.69,51,'#bea034'],[828,104,-1.02,31,'#a57a1d'],
    [154,486,2.85,66,'#b97816'],[137,479,3.75,32,'#cd9821'],
    [400,548,-.5,35,'#729032'],[981,559,-.52,44,'#cc7524'],
    [1197,515,-2.62,53,'#718639'],[614,146,2.89,18,'#ac842a'],
    [132,180,.65,42,'#839235'],[304,620,-.14,30,'#9ba73f']
  ]) {
    floor.save();floor.filter='blur(2px)';
    leaf(floor,x+3,y+5,a+.05,s,'#4b382986');floor.restore();
    leaf(floor,x,y,a,s,col,true);
  }
  // Sky map sampled through the animated surface normal.
  const sky=layer(1024,576);
  const grad=sky.createLinearGradient(0,0,0,720);
  grad.addColorStop(0,'#c9f0fb');grad.addColorStop(.42,'#6bc2ef');grad.addColorStop(1,'#2479ce');
  sky.fillStyle=grad;sky.fillRect(0,0,1280,720);
  for(const [x,y,s] of [[465,356,90],[1000,505,66],[840,173,105],[226,588,64]]){
    for(let i=0;i<75;i++){
      const u=random()*2-1;
      ellipse(sky,x+u*s*2.35,y+random()*s*(1-u*u),s*(.26+random()*.65),s*random()*.57,'#fffefb60');
    }
  }
  shade(sky,3,'#1b5f73',.88,-40,10);
  return [floor.canvas,sky.canvas];
}
