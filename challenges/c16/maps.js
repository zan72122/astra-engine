// Periodic value noise. Use the same field on both sides of every comparison.
function dockMaps() {
    let seed=72122;
    const values=new Float32Array(256*256);
    for(let i=0;i<values.length;i++) {
        seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;
        values[i]=(seed>>>8)/16777216;
    }
    const at=(x,y)=>values[(x&255)+((y&255)<<8)];
    const smooth=x=>x*x*(3-2*x);
    function noise(x,y,n=256){
        const i=Math.floor(x),j=Math.floor(y),u=smooth(x-i),v=smooth(y-j);
        const a=i&(n-1),b=(i+1)&(n-1),c=j&(n-1),d=(j+1)&(n-1);
        return (1-v)*(at(a,c)*(1-u)+at(b,c)*u)+v*(at(a,d)*(1-u)+at(b,d)*u);
    }
    const clamp=x=>Math.max(0,Math.min(x,1));
    const mask=new Uint8ClampedArray(960*178*4),cloud=new Uint8Array(256*256*4);
    for(let y=0;y<178;y++) for(let x=0;x<960;x++){
        const i=(x+y*960)*4, scale=200/(y+48);
        const u=(x-480)*scale/150+11,v=930/(y+48);
        const grain=at(x,y);
        const h=.52*noise(u,v)+.24*noise(2.3*u,2.3*v)+.14*noise(6*u,6*v)
            +.06*noise(u*23,v*23)+.04*grain;
        mask[i]=255*smooth(clamp((h-.26)*6)); // film
        mask[i+1]=255*smooth(clamp((h-.54)*16)); // deep enough to pool
        mask[i+2]=255*grain;
        mask[i+3]=255*(.38*grain+.62*noise(x*.17,y*.79));
    }
    for(let y=0;y<256;y++) for(let x=0;x<256;x++){
        const i=(x+y*256)*4;
        for(let k=0;k<2;k++){
            let sum=0;
            for(let n=4;n<=128;n*=2) sum+=2/n*noise(n*(x/256+k*.41),n*y/256,n);
            cloud[i+k]=255*sum;
        }
    }
    return {mask,cloud};
}
