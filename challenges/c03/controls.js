// The selector only changes the render pass. The sample buttons explicitly
// replay the current preset from its seed, stopping on the requested frame.
const compare = document.createElement('div');
compare.id = 'compare';
const selector = document.createElement('select');
selector.id = 'method';
selector.setAttribute('aria-label', '噴射の合成方式');
for (const [value, label] of [['add','A　粒子加算'], ['density','B　密度積分'],
                              ['axis','C　前後各 6 点'], ['local','D　局所積分']]) {
  selector.add(new Option(label, value));
}
compare.append(selector);
let method = document.documentElement.dataset.method;
selector.value = method;
selector.onchange = () => { method = selector.value; };
selector.onkeydown = event => event.stopPropagation();
for (const hold of [0,36,120]) {
  const button = document.createElement('button');
  button.textContent = hold ? (hold/120)+' 秒' : '無入力';
  button.title = '3 秒時点から '+hold+' tick 押して停止';
  button.onclick = () => {
    release();
    pause(true);
    acc = 0;
    const w = worlds[active];
    applyPreset(w,w.p);
    if (hold) {
      w.core.pointer(840,300,1);
      w.core.advance(hold);
      w.core.pointer(0,0,0);
    }
    draw(1);
  };
  compare.append(button);
}
compare.onpointerdown = event => event.stopPropagation();
document.getElementById('stage').append(compare);
