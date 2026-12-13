// Keep A1's D1 and D3 intact. Both modes are normal, editable boost presets.
const throttle = document.createElement('div');
throttle.className = 'group';
throttle.id = 'throttle';
$('open').before(throttle);
for (const [i,label] of ['弱　Cruise', '強　Boost'].entries()) {
  const button = document.createElement('button');
  button.className = 'outline';
  button.textContent = label;
  button.onclick = () => { select(1); commit(modes[i]); };
  throttle.append(button);
}
function c2Frame(w, i, alpha) {
  return w.idx===1 ? w.core.c2Render(alpha) : w.core.render(alpha);
}
