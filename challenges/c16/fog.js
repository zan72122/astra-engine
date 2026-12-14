// Compare the same transmission function on a wedge and in the actual dock.
() => {
    NagiFX.pause(true);
    const {gl:g,draw,upload}=NagiFX.renderer;
    function render(layers,probe=0){
        draw({layers,probe,seconds:3,aligned:true,wave:1});
        const b=new Uint8Array(960*540*4);
        g.readPixels(0,0,960,540,g.RGBA,g.UNSIGNED_BYTE,b);
        if(g.getError()) throw Error('fog readback');
        return b;
    }
    const ref=render(-1);
    function diff(a,b){
        let bad=0,max=0;
        for(let i=0;i<a.length;i+=4){
            const e=Math.max(Math.abs(a[i]-b[i]),Math.abs(a[i+1]-b[i+1]),Math.abs(a[i+2]-b[i+2]));
            bad+=e>8;max=Math.max(max,e);
        }
        return {bad,max};
    }
    const levels=[0,1,2,4,8,16,32,64,128,256];
    const results=levels.map(n=>{
        const bytes=render(n,2);
        const t=Array.from({length:256},(_,i)=>bytes[4*Math.floor((i+.5)*960/256)]);
        const errors=t.map((v,i)=>Math.abs(v-Math.round(255*Math.exp(-1.65*(i+1)/256))));
        const inversions=t.slice(1).filter((v,i)=>v>t[i]).length;
        return {n,distinct:new Set(t).size,bad:errors.filter(e=>e>8).length,
            max:Math.max(...errors),inversions,scene:diff(render(n),ref)};
    });
    // Real material path: change black to white behind an opaque central strip.
    // Outside the strip a visible difference is mandatory as a positive control.
    const images=Array.from({length:5},()=>{
        const c=document.createElement('canvas');
        c.width=960;c.height=540;
        return c;
    });
    const fill=(i,value,x=0,w=960)=>{
        const c=images[i].getContext('2d');
        c.fillStyle=value;c.fillRect(x,0,w,300);
    };
    const occlusion=[];
    try {
        for(let i=1;i<=4;i++){
            const frames=[];
            for(const value of ['black','white']){
                fill(i-1,value);fill(i,'#324355',320,320);
                upload(images);
                frames.push(render(64).slice(4*960*240));
            }
            const extract=(a,x)=>a.filter((_,k)=>Math.floor(k/4)%960>=x && Math.floor(k/4)%960<x+320);
            const hidden=diff(...frames.map(a=>extract(a,320)));
            const open=diff(...frames.map(a=>extract(a,0)));
            occlusion.push({hidden,open});
            for(const c of images) c.getContext('2d').clearRect(0,0,960,540);
        }
    } finally { upload(); }
    return {results,occlusion};
}
