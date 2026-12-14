// Use real RGBA8 mirror and surface path. A fresh calibration source per
// depth avoids overlap. R carries reflected light, G/B are the local masks.
() => {
    const {renderer:{gl:g,draw,upload}}=NagiFX;
    NagiFX.pause(true);
    const art=Array.from({length:5},()=>{
        const c=document.createElement('canvas');
        c.width=960;c.height=540;
        return c;
    });
    const data=new Uint8Array(960*178*4);
    const index=(x,y)=>4*((539-y)*960+x);
    const results=[];
    try {
        for(const period of [51,53]) for(const [i,foot] of [362,374,390,406].entries()){
            const ctx=art[i+1].getContext('2d',{willReadFrequently:true});
            const spots=[];
            ctx.fillStyle='white';
            for(let x=10;x<960;x+=20){
                const k=(x-10)/20*17, y=424+k%period;
                if(period===53 && k%51===k%53) continue; // union, no repeats
                // 5 × 5 px, integer indices refer to pixel centers.
                ctx.fillRect(x-2,2*foot-1-y-2,5,5);
                spots.push({x,y});
            }
            upload(art);
            for(const wave of [0,1]) for(const aligned of [false,true]){
                draw({seconds:3,aligned,wave,layers:0,probe:1});
                g.readPixels(0,0,960,178,g.RGBA,g.UNSIGNED_BYTE,data);
                if(g.getError()) throw Error('reflection readback');
                for(const {x,y} of spots){
                    const k=index(x,y);
                    if(data[k+1]<230 || (data[k+2]>25 && data[k+2]<230)) continue;
                    const material=data[k+2]>25?'pool':'film';
                    let mx=0,my=0,w=0;
                    for(let j=362;j<540;j++) for(let u=x-9;u<=x+9;u++){
                        const a=data[index(u,j)];
                        mx+=u*a;my+=j*a;w+=a;
                    }
                    results.push({wave,aligned,material,foot,x,y,
                        error:w?Math.hypot(mx/w-x,my/w-y):null});
                }
            }
            ctx.clearRect(0,0,960,540);
        }
    } finally { upload(); }
    return results;
}
