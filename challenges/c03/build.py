"""Make an offline C03 from the unmodified C2 build, entirely under c03/work."""
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
WORK = HERE / 'work'
C2 = HERE.parent / 'c2'


def build():
    c2 = runpy.run_path(str(C2 / 'build.py'))
    c2['build'].__globals__['OUT'] = WORK
    c2['build']()
    html = (WORK / 'C2.html').read_text()
    insert = c2['insert']
    # Require exactly one matching hook, so an upstream change fails the build.
    html = insert(html, '<html lang="ja"', '<html lang="ja" data-method="local"')
    html = insert(html, 'return (original.slice(0,pos)', 'const saved = (original.slice(0,pos)')
    html = insert(html, '}\nfunction pause(on){',
                  '''  return saved.replace(/data-method="[a-z]+"/, 'data-method="'+method+'"');
}
function pause(on){''')
    html = insert(html, 'const defaults=JSON.parse', (HERE / 'controls.js').read_text()
                  + '\nconst defaults=JSON.parse')
    html = insert(html, '</style>', (HERE / 'controls.css').read_text() + '\n</style>')
    html = insert(html, 'C2   /   ROCKET BOOST', 'C03   /   ROCKET BOOST')
    html = insert(html, "startsWith('C2')", "startsWith('C03')")
    html = insert(html, 'placeCraft($(\'stage\'),boost,alpha);',
                  "compare.hidden=!boost; placeCraft($('stage'),boost,alpha);")
    # RGB is the original pre-multiplied emissive term. Store its weight in A.
    html = insert(html, 'outColor=vec4(col*c.a*a,1.);', 'outColor=vec4(col*c.a*a,c.a*a);')
    html = insert(html, 'paint(w,box,n,test=false)', 'paint(w,box,n,test=false,alpha=1)')
    for view in ("$('stage')", 'tiles[i].firstElementChild'):
        call = f'gl.paint(w,{view}.getBoundingClientRect(),n'
        html = insert(html, call+');', call+',false,alpha);')
    renderer = insert((HERE / 'density.js').read_text(), '/*resolve*/',
                      (HERE / 'resolve.glsl').read_text())
    html = insert(html, '  function begin(){', renderer + '\n  function begin(){')
    html = insert(html, '    g.drawElements(g.TRIANGLES,n*6,g.UNSIGNED_INT,0);',
                  '''    if (!test && w.idx===1 && method!=='add' && n>SKY && canIntegrate)
      integrate(w, n, args, s, alpha, pixels);
    else g.drawElements(g.TRIANGLES,n*6,g.UNSIGNED_INT,0);''')
    output = WORK / 'C03.html'
    output.write_text(html, encoding='utf8')
    print(output, output.stat().st_size, 'bytes')


if __name__ == '__main__':
    build()
