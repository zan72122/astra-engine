"""Check the built, offline demo. lab.scene also fails on page errors and HTTP requests."""
from lab import chromium, scene


def controls(page):
    page.emulate_media(reduced_motion='reduce')
    page.reload()
    page.wait_for_function('window.__engineReady')
    assert page.evaluate('[__particleCount, __fps, NagiFX.fx.ticks()]') == [32, 0, 360]
    assert page.get_attribute('#play', 'aria-label') == '再生'

    def pose():
        return page.evaluate('Array.from(NagiFX.fx.geometry().slice(0, 12))')

    initial = pose()
    for tick in [1200, 120, 360]:
        page.fill('#scrub', str(tick))
        assert page.evaluate('NagiFX.fx.ticks()') == tick
    assert pose() == initial

    for index in range(8):
        button = page.locator(f'[data-model="{index}"]')
        button.click()
        assert button.get_attribute('aria-pressed') == 'true'
        assert page.inner_text('#stamp') == '360 tick'
        assert page.input_value('#seed') == '72122'
        assert page.evaluate("""() => {
            const fx = NagiFX.fx, s = fx.stats();
            const read = id => document.getElementById(id).textContent;
            return fx.ticks() === 360 && +read('air') + s.contacts === s.count &&
                +read('contacts') === s.contacts && +read('penetrations') === s.penetrations &&
                read('angle') === s.maxAngle.toFixed(2) + '°';
        }""")
    page.click('[data-model="6"]')
    assert pose() == initial

    for value in ['91827', '0', '2147483648', '']:
        page.fill('#seed', value)
        page.press('#seed', 'Tab')
        assert page.input_value('#seed') == '91827'
        assert page.evaluate('NagiFX.fx.ticks()') == 360
        assert pose() != initial

    page.click('#step')
    assert page.inner_text('#stamp') == '361 tick'
    page.select_option('#speed', '.25')
    page.click('#play')
    page.wait_for_function('NagiFX.fx.ticks() > 361 && __fps > 0')
    page.click('#play')
    tick = page.evaluate('NagiFX.fx.ticks()')
    page.click('#step')
    assert page.evaluate('NagiFX.fx.ticks()') == tick + 1
    page.fill('#scrub', '1439')
    page.click('#play')
    page.wait_for_function('NagiFX.fx.ticks() < 120')
    page.click('#play')
    page.click('#restart')
    assert page.inner_text('#stamp') == '0 tick'

    for width, height in [(320, 640), (390, 844), (768, 1024), (960, 540), (1440, 900)]:
        page.set_viewport_size({'width': width, 'height': height})
        assert page.evaluate("""() => {
            const canvas = document.getElementById('scene');
            const box = canvas.getBoundingClientRect();
            return document.documentElement.scrollWidth <= innerWidth &&
                canvas.width === 960 && canvas.height === 540 && box.width > 0 &&
                Math.abs(box.height - box.width * 9/16) < 1;
        }"""), width


if __name__ == '__main__':
    with chromium() as browser, scene(browser) as page:
        controls(page)
    print('PASS')
