// Run the same WASM as the browser, without RAF throttling, for 30 sim seconds.
const fs=require('node:fs'),assert=require('node:assert/strict');
const code=fs.readFileSync(__dirname+'/work/rain.wasm');
const w=new WebAssembly.Instance(new WebAssembly.Module(code),{}).exports;
w._initialize();
function test(rate) {
    w.rainReset(rate);
    let first=0,full=0,high=0;
    for(let t=1;t<=3600;++t) {
        w.rainAdvance(1);
        if(w.rainRejected() && !first) first=t;
        high=Math.max(high,w.count());
        if(w.count()===12000) full++;
    }
    const asked=w.rainRequested(),lost=w.rainRejected();
    assert.ok(Math.abs(asked-rate*30)<=1 && high<=12000);
    assert.ok(!lost || high===12000);
    console.log([rate,high,full,first||'—',lost,asked,(100*lost/asked).toFixed(3)].join(' | '));
    return lost;
}
for(const rate of [1200,4800,10000,13000,13100,13200,13300,13400,13500,13600,14000,16000,24000]){
    const lost=test(rate);
    if(rate<=10000) assert.equal(lost,0);
    if(rate>=16000) assert.ok(lost>0);
}
// No monotonicity assumption. Scan every integer around the observed transition.
if(process.argv.includes('--fine')){
    console.log('Fine sweep');
    for(let rate=13301;rate<13400;rate++) test(rate);
}
