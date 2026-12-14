// Switching a pass never resets a preset, advances the clock or rebuilds sprites.
const selector = document.createElement('select');
selector.id = 'method';
selector.setAttribute('aria-label', '噴射の合成方式');
for (const [value, label] of [['add','A　粒子加算'], ['density','B　密度積分'],
                              ['axis','C　前後を積分']]) {
  selector.add(new Option(label, value));
}
document.getElementById('stage').append(selector);
let method = 'axis';
selector.value = method;
selector.onchange = () => { method = selector.value; };
selector.onpointerdown = event => event.stopPropagation();
selector.onkeydown = event => event.stopPropagation();
