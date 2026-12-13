// Orthographic projection of a tapered enamel pail. +y in this local frame
// goes from the opening to the base. The stream starts at the C++ lip.
function pail(g,pose,t) {
  const [,,ax,ay,mx,my,,,d,,,rate]=pose;
  const m=Math.hypot(ax,ay),L=186*m;
  g.save();g.transform(-ay/m,ax/m,-ax/m,-ay/m,mx,my);
  function paint(x,y,w,h,...colors) {
    const grad=g.createLinearGradient(x,y,w,h);
    colors.forEach((c,i)=>grad.addColorStop(i/(colors.length-1),c));
    return grad;
  }
  function ellipse(x,y,w,h,c) {
    g.beginPath();g.ellipse(x,y,w,h,0,0,2*Math.PI);g.fillStyle=c;g.fill();
  }
  const metal=paint(-102,0,102,0,'#586170','#f5f4dc','#93b0c2','#fdfdf3','#8494a1','#222e3c','#d8d7c9','#525568');
  const enamel=paint(-94,0,94,0,'#952917','#ff6530','#ff8d46','#ff6328','#f24a19','#df3713','#b12a17','#831e10','#b3321c');
  const ivory=paint(-98,0,98,0,'#ffdc9a','#fff9db','#ffefc8','#eac295','#b4744b');
  function radius(y){return 96-21*y/L;}
  function arc(y,rev=false) {
    const r=radius(y);
    g.ellipse(0,y,r,d*r,0,rev?0:Math.PI,rev?Math.PI:0,!rev);
  }
  function strip(y,dy,c) {
    g.beginPath();arc(y);arc(y+dy,true);g.closePath();g.fillStyle=c;g.fill();
  }
  function trim(y,c,w) {
    g.beginPath();arc(y);g.strokeStyle=c;g.lineWidth=w;g.stroke();
  }
  // A rolled bottom and two thin painted rings around the curved body.
  ellipse(0,L,76,d*76+4,'#7d271b');strip(0,L,enamel);
  trim(L-1,'#6d1d0e',6);trim(L-3,metal,5);trim(L-6,'#ff9750',1.7);
  strip(L*.76,L*.069,ivory);strip(L*.86,L*.018,ivory);
  strip(0,L*.083,'#76180655');trim(L*.11,'#ffb564',1.6);
  trim(L*.17,'#9c3117',3.6);trim(L*.184,'#ff9d4a',2);
  // Long enamel reflections.
  g.save();g.beginPath();arc(0);arc(L,true);g.closePath();g.clip();
  g.fillStyle=paint(-70,0,-33,0,'#ffc98d00','#ffdf9761','#ffc98d00');
  g.fillRect(-70,0,37,L+60);
  g.strokeStyle='#ffe3b0ae';g.lineWidth=2;
  g.beginPath();g.moveTo(-76,0);g.lineTo(-57,L+52);g.stroke();
  g.restore();

  // A small screen-printed drop with a wave cut out of it.
  g.save();g.translate(-9,L*.48+d*83);g.scale(1,m);
  g.fillStyle='#fff3cf';g.beginPath();g.moveTo(0,-32);
  g.bezierCurveTo(3,-21,24,-7,24,5);
  g.bezierCurveTo(24,26,-2,38,-19,18);
  g.bezierCurveTo(-34,-1,-5,-19,0,-32);g.fill();
  g.beginPath();g.moveTo(-24,4);g.bezierCurveTo(-10,-10,9,16,25,1);
  g.strokeStyle='#e9471d';g.lineWidth=4.5;g.stroke();g.restore();

  // Rolled rim, dark interior and receding water level.
  ellipse(0,4,100,d*100+5,'#75231b');
  ellipse(0,0,101,d*101+5,metal);
  ellipse(0,-2,99,d*99+2.5,'#fff2cf');
  ellipse(0,-1,96,d*96+1,metal);
  ellipse(0,0,92,d*92,paint(0,-d*94,0,d*92,'#491820','#692117','#b63210','#fe6324'));
  g.save();g.clip();
  ellipse(0,79*m,82,82*d,'#711f14');
  ellipse(-3,80*m,76,76*d,'#892412');
  if(t<2.69){
    const tilt=Math.min(1.38,pose[9]*.89);
    const level=8+Math.max(0,t-1.52)*53+Math.max(0,t-2.53)*350;
    const fill=paint(0,-45,0,52,'#155e83','#199dc4','#68e4ed','#bdfaf5');
    g.save();g.rotate(-tilt);g.beginPath();g.moveTo(-112,level);
    g.bezierCurveTo(-40,level-1.5*d*84,20,level-1.15*d*86,122,level-5);
    g.lineTo(120,115);g.lineTo(-120,115);g.closePath();
    g.fillStyle=fill;g.fill();g.strokeStyle='#ecffff';g.lineWidth=2;g.stroke();
    for(let i=0;i<16;i++){
      const a=i*7.1+t*.4;
      ellipse(72*Math.cos(a),level+d*47*Math.sin(a),2.5+Math.cos(i),1,'#e3ffffc9');
    }
    g.restore();
    // Continue the wetted interior to the pouring point as the level falls.
    if(t>2.52&&rate>0){
      const x=pose[6]-mx,y=pose[7]-my;
      g.beginPath();g.lineCap='round';g.lineWidth=4+34*Math.sqrt(rate);
      g.moveTo(63,3);g.lineTo((-ay*x+ax*y)/m,(-ax*x-ay*y)/m);
      g.strokeStyle='#85e7f3';g.stroke();
    }
  }
  g.restore();
  // Hinged bail on the front lug, with a warm wooden grip.
  const swing=.3*Math.sin(t*5)*Math.max(0,1-t/3.5);
  const px=59,py=L*.24+d*68;
  const reach=142+12*swing;
  function wire(color,w,offset) {
    g.beginPath();g.moveTo(px,py+offset);
    g.bezierCurveTo(109,py+offset+13,reach,20+offset,reach,-8+offset);
    g.bezierCurveTo(reach,-32+offset,116,-48+offset,91,-d*41+offset);
    g.lineCap='round';g.strokeStyle=color;g.lineWidth=w;g.stroke();
  }
  wire('#431f23a1',7,2);wire('#3c3941',6,0);wire('#e3e7d7',3,-.8);
  for(const [w,c] of [[15,'#673617'],[12,'#ba6829'],[6,'#ea9d4a']]){
    g.lineWidth=w;g.strokeStyle=c;
    g.beginPath();g.moveTo(reach-7,25);g.quadraticCurveTo(reach+7,-6,reach-8,-28);g.stroke();
  }
  ellipse(px,py,12,14,'#8b2817');ellipse(px,py-2,10,12,'#ed6738');
  ellipse(px,py-3,6,7,'#3f4348');ellipse(px-1,py-4,4,5,'#dbe1d3');
  g.restore();
}

// Sample the stream in order of launch, even after the swap-removal of drops.
// Each section uses the mean of three ticks and the local number of parcels.
function spray(g,core,pose,ribbon){
  const k=core.ticks(),t=k/120,n=core.count();
  const p=new Float32Array(core.memory.buffer,core.particles(),n*9);
  const bins=[],beads=[];
  for(let i=0;i<p.length;i+=9){
    const x=p[i],y=p[i+1]-.8267973*p[i+4];
    const age=k-p[i+8],second=p[i+7]<4;
    if(!second){
      const j=Math.floor(age/3);
      const b=bins[j]??={x:0,y:0,n:0};
      b.x+=x;b.y+=y;b.n++;
    }
    const vx=p[i+2],vy=p[i+3]-.8267973*p[i+5];
    beads.push({x,y,r:p[i+6],vx,vy,age,second});
  }
  const line=[];
  for(let j=0;j<bins.length;j++){
    const b=bins[j];if(!b)continue;
    let x=b.x/b.n,y=b.y/b.n;
    // Smooth the sampled centre without moving the start of the jet.
    for(const q of [bins[j-1],bins[j+1]])if(q){
      x+=.27*(q.x/q.n-b.x/b.n);y+=.27*(q.y/q.n-b.y/b.n);
    }
    if(!j){
      line.push({x:pose[6]-23,y:pose[7]-14,r:3*Math.sqrt(pose[11])});
      line.push({x:pose[6]-14,y:pose[7]-9,r:18*Math.sqrt(pose[11])});
      line.push({x:pose[6],y:pose[7],r:31*Math.sqrt(pose[11])});
    }
    line.push({x,y,r:4+Math.min(1,Math.sqrt(b.n/32))*23});
  }
  if(ribbon&&line.length>=3){
    // Each strand follows the same cross-sections. Use quadratic joins to
    // avoid overlap seams, and taper by the observed density of the jet.
    const start=line[0],end=line.at(-1);
    const along=g.createLinearGradient(start.x,start.y,end.x,end.y);
    along.addColorStop(0,'#7ee6f5');along.addColorStop(.33,'#2db3d9');
    along.addColorStop(.8,'#68d3ed');along.addColorStop(1,'#d8ffff');
    function strand(u,phase) {
      return line.map((v,i)=>{
        const a=line[i-1]||v,b=line[i+1]||v;
        const angle=Math.atan2(b.y-a.y,b.x-a.x);
        const s=u+.116*Math.sin(i*.79-t*10+phase)+.081*Math.cos(i*1.8-t*17-phase);
        return [v.x-v.r*s*Math.sin(angle),v.y+v.r*s*Math.cos(angle)];
      });
    }
    function through(path){
      for(let i=1;i<path.length-1;i++){
        let [x,y]=path[i],[a,b]=path[i+1];
        g.quadraticCurveTo(x,y,(x+a)*.5,(y+b)*.5);
      }
      g.lineTo(...path.at(-1));
    }
    function sheet(lo,hi,phase,c){
      const a=strand(lo,phase),b=strand(hi,phase+.52).reverse();
      g.fillStyle=c;g.beginPath();g.moveTo(...a[0]);through(a);g.lineTo(...b[0]);
      through(b);g.closePath();g.fill();
    }
    g.save();g.globalAlpha=.92;
    sheet(-1,1,0,along);sheet(.56,1.03,.4,'#0272b397');
    sheet(-.26,.14,1.32,'#9ef8f792');sheet(-.98,-.76,2,'#e0ffffbb');
    for(let i=0;i<14;i++){
      const a=strand((i-6.5)/6.75,i*4.29).slice(i%3);
      g.beginPath();g.moveTo(...a[0]);through(a);
      g.strokeStyle=i%3===0?'#faffff':'#d4fcffac';
      g.lineWidth=i%3===0?2.55:1.16;g.lineCap='round';
      g.setLineDash([19+i%4*16,35+i*2]);g.lineDashOffset=-t*516+i*24;
      g.stroke();
    }
    g.restore();
  }
  for(const b of beads){
    const {x,y,vx,vy,age,second}=b;
    if(!second&&ribbon&&Math.abs(Math.sin(b.r*87))<.97)continue;
    const r=second?b.r:b.r*.37;
    const a=Math.atan2(vy,vx);
    const len=r+Math.hypot(vx,vy)*(second?.007:.005);
    if(second&&age<10&&age>1){
      // Short curved crown streaks attached to fresh rebounds.
      g.beginPath();g.moveTo(x,y);
      g.quadraticCurveTo(x-vx*age/240,y-vy*age/240,x-vx*age/120,y-vy*age/120+.827*990*(age/120)**2);
      g.lineCap='round';g.lineWidth=r*1.2;g.strokeStyle='#dfffffcd';g.stroke();
    }
    g.fillStyle=second?'#319dc9e8':'#50ccedc4';
    g.beginPath();g.ellipse(x,y,len,r,a,0,Math.PI*2);g.fill();
    g.fillStyle='#f4ffff';
    g.beginPath();g.ellipse(x-.41*r,y-.37*r,len*.72,r*.48,a,0,Math.PI*2);g.fill();
  }
  return line;
}
