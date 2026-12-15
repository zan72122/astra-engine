() => {
    const {core} = NagiFX;
    const require = (ok, message)=>{ if (!ok) throw Error(message); };
    function sample(seed,method,tick=360,motion=0,growth=0) {
        const count = core.generate(seed,method,tick,motion,growth);
        return new Float32Array(core.memory.buffer,core.data(),8*count).slice();
    }
    function paths(data) {
        const lines = [];
        for (let i=0;i<data.length;i+=8) {
            const id = data[i+6];
            if (!lines[id]) lines[id] = [];
            lines[id].push(...data.subarray(i,i+6));
        }
        return lines;
    }
    const same = (a,b)=>a.length===b.length && a.every((v,i)=>v===b[i]);
    // Exercise the threshold, projection onto the interior and clamping
    // beyond an endpoint. Nearby unrelated paths cannot substitute for parent 0.
    const testRoot = (x,y)=>inspect(new Float32Array([
        0,0,10,0,0,0,0,-1, 5,0,5,10,1,0,1,0, x,y,x+1,y+1,1,0,2,0
    ]));
    require(testRoot(5,1).gaps===0 && testRoot(5,1.01).gaps===1 &&
            testRoot(13,4).worst===5,'distance threshold');
    const totals = [];
    for (const method of [0,1,2,3]) {
        const row = {method,gaps:0,branches:0,worst:0,crowded:0,min:Infinity,max:0};
        for (let seed=72122;seed<72154;++seed) {
            const data = sample(seed,method);
            const stats = inspect(data);
            const lines = paths(data);
            const trunk = lines[0];
            require(same(trunk.slice(0,2),[805,34]) && same(trunk.slice(-4,-2),[478,663]),
                    'endpoint changed');
            const base = paths(sample(seed,1));
            require(same(trunk,base[0]),'trunk changed');
            if (method===0) {
                for (let j=1;j<lines.length;++j)
                    require(same(lines[j].slice(-4,-2),base[j].slice(-4,-2)),'tip changed');
            } else {
                require(stats.worst===0,'detached branch');
                require(base.every(path=>lines.some(line=>same(line,path))),'primary changed');
            }
            if (method===3) {
                const full = paths(sample(seed,2));
                require(lines.every(path=>full.some(line=>same(line,path))),'subtree moved');
            }
            row.min = Math.min(row.min,stats.branches);
            row.max = Math.max(row.max,stats.branches);
            row.worst = Math.max(row.worst,stats.worst);
            for (const k of ['gaps','branches','crowded']) row[k] += stats[k];
        }
        totals.push(row);
    }
    // Count one visible root per tick. Use full paths to evaluate the
    // displacement so the growth front does not contaminate the comparison.
    const growthRows = [], motionRows = [];
    for (const growth of [1,2]) {
        for (const seed of [72122,34705,73123,91827]) {
            const row = {seed,growth,gaps:0,branches:0,worst:0,badTicks:0,full:0};
            let last = 0;
            for (let tick=0;tick<144;++tick) {
                const data = sample(seed,3,tick,2,growth);
                const stats = inspect(data);
                row.gaps += stats.gaps;
                row.branches += stats.branches;
                row.worst = Math.max(row.worst,stats.worst);
                if (stats.gaps) ++row.badTicks;
                require(stats.branches>=last && (tick!==0 || !data.length),'growth reversed');
                last = stats.branches;
                if (tick>=72) {
                    require(same(data,sample(seed,3,tick,2,0)),'incomplete after 72 ticks');
                    row.full = last;
                }
            }
            require(growth===1 ? row.gaps>0 : row.worst===0,'extension control');
            require(row.full>10,'missing children');
            growthRows.push(row);
        }
    }
    for (const motion of [0,1,2]) {
        const row = {motion,big:0,points:0,max:0,minBends:127,maxBends:0};
        let prev;
        for (let tick=0;tick<=144;++tick) {
            const data = sample(72122,3,tick,motion);
            const stats = inspect(data);
            require(stats.worst===0 && stats.branches===growthRows[0].full,'moving root');
            require(same(data.slice(0,2),[805,34]) && same(data.slice(127*8+2,127*8+4),[478,663]),
                    'endpoint drift');
            row.minBends = Math.min(row.minBends,stats.bends);
            row.maxBends = Math.max(row.maxBends,stats.bends);
            if (prev) {
                for (let i=8;i<128*8;i+=8) {
                    const step = Math.hypot(data[i]-prev[i],data[i+1]-prev[i+1]);
                    if (step>8) ++row.big;
                    row.max = Math.max(row.max,step);
                    ++row.points;
                }
            }
            if (motion===2 && tick%9===0)
                require(same(data,sample(72122,3,tick,1)),'different noise keys');
            prev = data;
        }
        motionRows.push(row);
    }
    require(!motionRows[0].max && motionRows[1].big>0 &&
            motionRows[2].max>0 && !motionRows[2].big, 'temporal jitter');
    return {totals,growthRows,motionRows};
}
