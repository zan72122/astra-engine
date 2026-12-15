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
    return {totals};
}
