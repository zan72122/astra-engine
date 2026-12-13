// The same 1:1 preset objects are also available through Studio's JSON panel.
const throttle = document.createElement('div');
throttle.id = 'throttle';
throttle.className = 'group';
throttle.setAttribute('role','group');
throttle.setAttribute('aria-label','C2 噴射プリセット');
$('open').before(throttle);
for (const [i,label] of ['弱<span>Cruise</span>', '強<span>Boost</span>'].entries()) {
  const button = document.createElement('button');
  button.innerHTML = label;
  button.onclick = () => { select(1); commit(modes[i]); };
  throttle.append(button);
}

function placeCraft(view, core, alpha) {
  let body = view.querySelector('.craft');
  if (!core) {
    if (body) body.remove();
    return;
  }
  if (!body) {
    body = document.createElement('div');
    body.className = 'craft';
    body.setAttribute('aria-hidden','true');
    view.prepend(body);
  }
  const box = view.getBoundingClientRect();
  const s = viewScale(box.width,box.height);
  const dx = (core.nozzleX()-640)*s, dy = (core.nozzleY()-360)*s;
  body.style.transform = `translate(${dx}px,${dy}px) rotate(${core.heading(alpha)}rad) scale(${s})`;
}

let selected;
$('knobs').addEventListener('input',()=>{ selected=null; });
function c2Frame(w, i, alpha) {
  const boost = w.idx===1 ? w.core : null;
  if (i===active) {
    if (selected!==w.p) {
      selected=w.p;
      modes.forEach((p,j)=>throttle.children[j].setAttribute('aria-pressed',json(w.p)===json(p)));
    }
    if (boost && !$('badge').textContent.startsWith('C2')) {
      $('badge').textContent='C2   /   ROCKET BOOST';
    }
    placeCraft($('stage'),boost,alpha);
  }
  if (!solo) placeCraft(tiles[i].firstElementChild,boost,alpha);
  return boost ? boost.c2Render(alpha,0) : w.core.render(alpha);
}
