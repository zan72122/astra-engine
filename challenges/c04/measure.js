// Measure the actual uploaded centre lines, without relying on generator anchors.
function inspect(segments) {
    const lines = new Map();
    let branches = 0, gaps = 0, worst = 0, bends = 0, turns = 0;
    for (let i=0; i<segments.length; i+=8) {
        const x = segments[i], y = segments[i+1], u = segments[i+2], v = segments[i+3];
        const id = segments[i+6], parent = segments[i+7];
        let line = lines.get(id);
        const dx = u-x, dy = v-y;
        if (!Number.isFinite(x+y+u+v) || dx*dx+dy*dy === 0) throw Error('invalid segment');
        if (!line) {
            line = [];
            lines.set(id,line);
            if (parent !== -1) {
                const path = lines.get(parent);
                if (!path) throw Error('visible child without parent');
                let d2 = Infinity;
                for (const a of path) {
                    const ax = x-a.x, ay = y-a.y;
                    const f = Math.max(0,Math.min(1,(ax*a.dx+ay*a.dy)/(a.dx*a.dx+a.dy*a.dy)));
                    d2 = Math.min(d2,(ax-f*a.dx)**2+(ay-f*a.dy)**2);
                }
                ++branches;
                if (d2 > 1) ++gaps;
                worst = Math.max(worst,Math.sqrt(d2));
            }
        } else {
            const prev = line.at(-1);
            if (prev.u!==x || prev.v!==y) throw Error('broken polyline');
            if (id === 0) {
                const dot = prev.dx*dx+prev.dy*dy, cross = prev.dx*dy-prev.dy*dx;
                if (Math.abs(cross) >= dot) ++bends; // change of heading >= 45 degrees
                ++turns;
            }
        }
        line.push({x,y,u,v,dx,dy});
    }
    const tips = Array.from(lines.values(),path=>path.at(-1)).slice(1);
    let crowded = 0;
    for (const a of tips) {
        if (tips.some(b=>a!==b && (a.u-b.u)**2+(a.v-b.v)**2 < 16**2)) ++crowded;
    }
    return {branches,gaps,worst,bends,turns,crowded,segments:segments.length/8};
}
