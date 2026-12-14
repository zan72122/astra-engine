// Run from challenges/c02 with node bench.js. Statistics and timing use separate passes.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const {performance} = require('node:perf_hooks');
const {field, sampleGrid, interior} = require('./measure');
const wasm = fs.readFileSync('work/lab.wasm');
const core = new WebAssembly.Instance(new WebAssembly.Module(wasm), {}).exports;
core._initialize();

const steps = 1800;
const trials = 5;
const suites = {
  1: [0,4,8,16,32].map(k => [k,0]),
  2: [[16,0],[2,1],[4,1],[2,1.4],[4,1.4],[8,1.4]],
  3: [[8,0],[4,1.4],[8,1.4]].flatMap(([n,r])=>[0,1.5,4.5,12].map(e=>[n,r,e]))
};
const cases = suites[process.argv[2] || 3];
function start(params) {
  core.reset(0,34705);
  core.configure(params[0],params[1],params[2] || 0);
}
function measure(params, input) {
  start(params);
  const u=field(core);
  let d2=0, curl2=0, capped=0, peak=0, large=0, maxDiv=0;
  for (let i=0; i<steps; i++) {
    core.gridSteps(input,i,1);
    const r=sampleGrid(u);
    d2+=r.d2; curl2+=r.curl2; capped+=r.capped; large+=r.large;
    peak=Math.max(peak,r.peak); maxDiv=Math.max(maxDiv,r.maxDiv);
  }
  const n=interior*steps;
  return {input, params, rms:Math.sqrt(d2/n), capped, percent:100*capped/n,
          curl:Math.sqrt(curl2/n), peak, large, maxDiv, times:[]};
}
function time(row) {
  start(row.params);
  const t=performance.now();
  core.gridSteps(row.input,0,steps);
  row.times.push((performance.now()-t)/steps);
}
// No wave after step 180. Check kinetic and small-scale changes as well as curl.
function release(params) {
  start(params);
  const u=field(core), snapshots=[];
  let first=0;
  for (const step of [180,240,360,780]) {
    core.gridSteps(2,first,step-first);
    first=step;
    const r=sampleGrid(u);
    let energy=0, diff=0;
    for (let y=1; y<53; ++y) for (let x=1; x<95; ++x) {
      const j=2*(y*96+x);
      for (const i of [j,j+1]) {
        energy+=u[i]**2;
        if (x<94) diff+=(u[i+2]-u[i])**2;
        if (y<52) diff+=(u[i+192]-u[i])**2;
      }
    }
    snapshots.push({step,curl:Math.sqrt(r.curl2/interior),speed:Math.sqrt(energy/interior),
                    delta:Math.sqrt(diff/(93*52+94*51)),peak:r.peak});
  }
  return {params,snapshots};
}
const decay = cases.map(release);
fs.writeFileSync('work/decay.json', JSON.stringify(decay,null,2));
const rows = [];
for (const input of [0,1]) for (const params of cases) rows.push(measure(params,input));
// Rotate order so a run's first slot isn't always the same solver.
for (let j=0; j<trials; j++) for (let i=0; i<rows.length; i++) time(rows[(i+j*3)%rows.length]);
for (const r of rows) {
  r.ms=[...r.times].sort((a,b)=>a-b)[trials>>1];
  assert(r.ms>0 && r.peak>0);
}
fs.writeFileSync('work/results.json', JSON.stringify({steps,trials,rows,decay},null,2));
for (const r of rows) console.log(r.input,r.params,...[r.rms,r.capped,r.percent,r.curl,r.peak,
  r.large,r.maxDiv,r.ms,Math.min(...r.times),Math.max(...r.times)].map(x=>Number(x.toFixed(6))));
