// The browser and Node read the final (post-cap) field, never Grid::div,
// which is scratch space for the unprojected field and in different units.
const W = 96, H = 54, interior = (W-2)*(H-2);
function field(core) {
  return new Float32Array(core.memory.buffer, core.velocity(), 2*W*H);
}
function sampleGrid(u, heat) {
  let d2=0, curl2=0, capped=0, peak2=0, large=0, maxDiv=0;
  const k = .5 * W/1280;
  for (let y=1; y<H-1; ++y) for (let x=1; x<W-1; ++x) {
    const j = 2*(y*W+x);
    const d = k*(u[j+2]-u[j-2]+u[j+2*W+1]-u[j-2*W+1]);
    const curl = k*(u[j+3]-u[j-1]-u[j+2*W]+u[j-2*W]);
    const s2 = u[j]**2 + u[j+1]**2;
    d2 += d*d;
    curl2 += curl*curl;
    large += Math.abs(d) > 1;
    maxDiv = Math.max(maxDiv, Math.abs(d));
    peak2 = Math.max(peak2, s2);
    capped += s2 >= 819.999**2;
    if (heat) heat[j/2]=d;
  }
  if (!Number.isFinite(d2+curl2+peak2) || peak2 > 820.001**2) throw Error('invalid velocity');
  return {d2,curl2,capped,peak:Math.sqrt(peak2),large,maxDiv};
}
if (typeof module !== 'undefined') module.exports = {field, sampleGrid, interior};
