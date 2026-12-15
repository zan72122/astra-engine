"""Exercise the offline comparison controls and the recorded image pairs."""
import json
from lab import HERE, WORK, chromium, scene
from verify import CASES


def controls(page):
    stats = json.loads((WORK/'checks.json').read_text())['cases']
    for index, pair in enumerate(['AB','CD','EF','GH']):
        page.select_option('#pair',index=index)
        for button, name in zip(['#before','#after'],pair):
            page.click(button)
            opt = dict(seed=72122,motion=0,growth=0)
            opt.update(CASES[name])
            tick = opt.pop('tick')
            assert page.evaluate('NagiFX.options()') == opt
            assert page.evaluate('NagiFX.ticks()') == tick
            assert page.inner_text('#play') == '再生'
            row = stats[name]
            assert page.inner_text('#gaps') == f"{row['gaps']} / {row['branches']}"
            assert page.get_attribute(button,'aria-pressed') == 'true'
    page.click('#step')
    assert page.inner_text('#stamp') == '36 tick'
    page.fill('#scrub','431')
    page.click('#step')
    assert page.inner_text('#stamp') == '0 tick'
    page.select_option('#speed','.25')
    page.click('#play')
    page.wait_for_function('NagiFX.ticks()>432 && __fps>0')
    page.click('#play')
    ticks = page.evaluate('NagiFX.ticks()')
    page.fill('#seed','91827')
    page.press('#seed','Tab')
    assert page.evaluate('NagiFX.options().seed') == 91827
    assert page.evaluate('NagiFX.ticks()') == ticks
    page.fill('#seed','0')
    page.press('#seed','Tab')
    assert page.evaluate('NagiFX.options().seed') == 72122
    for w,h in [(320,640),(390,844),(768,1024),(960,540),(1440,900)]:
        page.set_viewport_size({'width':w,'height':h})
        assert page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
            document.querySelector('canvas').getBoundingClientRect().width>0"""), w


def report(page):
    page.goto((WORK/'COMPARE.html').as_uri())
    page.wait_for_function("""() => document.images.length===11 &&
        [...document.images].every(im=>im.naturalWidth===960 && im.naturalHeight===540)""")
    for i in range(1,5):
        button = page.locator(f'#p{i} button').first
        button.click()
        assert button.get_attribute('aria-pressed')=='true'
        button.click()
    for pressed in ['true','false']:
        page.click('#step')
        assert page.get_attribute('#step','aria-pressed') == pressed
        assert page.locator('#p4 .next:visible').count() == (2 if pressed=='true' else 0)


if __name__ == '__main__':
    with chromium() as browser, scene(browser) as page:
        controls(page)
        report(page)
    print('PASS')
