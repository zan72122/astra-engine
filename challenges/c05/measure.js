// Playwright evaluates this function against the compiled scene. Recompute the
// counters from the uploaded vertices and raw (unwrapped) poses, not the HUD.
({seed, models, middle}) => {
    const {fx} = NagiFX;
    NagiFX.pause(true);
    const {core} = fx, n = core.size(), span = 3*core.sections()*6;
    const pose = () => new Float32Array(core.memory.buffer,core.poses(),7*n);
    const degrees = 180/Math.PI, total = 1440;
    // F, G and H must differ only horizontally, down to each contact tick.
    const heights = new Float32Array(n*total), hits = new Uint16Array(n);
    let initial, mesh, records = {};
    for (let model=0;model<models;++model) {
        fx.reset(seed,model);
        const prev = pose().slice();
        const start = prev.slice();
        initial ??= start;
        mesh ??= fx.geometry().slice();
        if (!start.every((x,i)=>x===initial[i]) || !fx.geometry().every((x,i)=>x===mesh[i]))
            throw Error('initial state mismatch');
        let contacts=0, penetrations=0, below=0, maxDepth=0, hitDepth=0, worstTick=0;
        let jumps=0, tilt=0, roll=0, flips=0, air=0, reverse=0, landing=0, last=0, drift=0, maxFall=0;
        const samples=[];
        let highest=0, outside=0;
        for (let t=1;t<=total;t++) {
            fx.advance(1);
            const cur=pose(), points=fx.geometry();
            for (let i=0;i<n;i++) {
                const j=i*7, index=(t-1)*n+i;
                if (model===5) {
                    heights[index]=cur[j+1];
                    hits[i]=cur[j+6];
                } else if (model>5 && (heights[index]!==cur[j+1] ||
                           (hits[i]<=t ? hits[i] : 0)!==cur[j+6])) {
                    throw Error('crosswind changed vertical motion');
                }
                const da=Math.abs(cur[j+4]-prev[j+4])*degrees;
                const db=Math.abs(cur[j+5]-prev[j+5])*degrees;
                tilt=Math.max(tilt,da);
                roll=Math.max(roll,db);
                if (Math.max(da,db)>6) jumps++;
                if (!cur[j+6]) {
                    air++;
                    if (Math.cos(cur[j+5])<-.4) reverse++;
                    if (Math.cos(prev[j+5])*Math.cos(cur[j+5])<0) flips++;
                    maxFall=Math.max(maxFall,cur[j+3]);
                    if (t===360) {
                        samples.push([cur[j+2],cur[j+3]]);
                    }
                }
                let y=-Infinity;
                for (let k=i*span;k<(i+1)*span;k+=6) {
                    if (!Number.isFinite(points[k]+points[k+1])) throw Error('invalid mesh');
                    y=Math.max(y,points[k+1]);
                }
                const depth=y-636;
                if (depth>.001) below++;
                maxDepth=Math.max(maxDepth,depth);
                if (cur[j+6] && !prev[j+6]) {
                    if (cur[j+6]!==t) throw Error('contact time');
                    contacts++;
                    landing+=t;
                    last=t;
                    drift+=cur[j]-start[j];
                    if (cur[j]<0 || cur[j]>1280) outside++;
                    if (depth>.001) penetrations++;
                    if (depth>hitDepth) {hitDepth=depth; worstTick=t;}
                }
                if (cur[j+6] && model && Math.abs(depth)>.001) throw Error('lost support');
            }
            if (middle && model) {
                const half=fx.geometry(.5);
                for (let k=1;k<half.length;k+=6) highest=Math.max(highest,half[k]-636);
            }
            prev.set(cur);
        }
        const s=fx.stats(), maxAngle=Math.max(tilt,roll);
        if (contacts!==n || s.contacts!==contacts || s.penetrations!==penetrations ||
            !Number.isFinite(maxAngle) || Math.abs(maxAngle-s.maxAngle)>1e-4 ||
            (model && (below || highest>.001))) throw Error('geometry / counters disagree');
        // Compare 1,440 single steps with one advance and a fresh reset.
        fx.reset(seed,model);
        fx.advance(total);
        if (!pose().every((x,i)=>x===prev[i])) throw Error('non-repeatable');
        const rounded = x=>+x.toFixed(6);
        const range = axis => [Math.min(...samples.map(v=>v[axis])),Math.max(...samples.map(v=>v[axis]))].map(rounded);
        records['ABCDEFGH'[model]]={contacts,penetrations,hitDepth:rounded(hitDepth),worstTick,
            below,maxDepth:rounded(maxDepth),midDepth:middle && model ? rounded(highest) : null,
            intervals:total*n,jumps,maxAngle:rounded(maxAngle),tilt:rounded(tilt),roll:rounded(roll),
            flips,air,reverse,meanTime:rounded(landing/n/120),last,drift:rounded(drift/n),outside,
            maxFall:rounded(maxFall),air360:samples.length,vx360:range(0),vy360:range(1)};
    }
    return records;
}
