"""Exercise real controls, deterministic restart, comparison media and narrow screens."""
from lab import HERE, chromium, digest, scene

SIZES = [(1366, 768), (960, 540), (768, 1024), (568, 320), (390, 844), (320, 568)]


def layout(page):
    for width, height in SIZES:
        page.set_viewport_size({'width': width, 'height': height})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width


def controls(page):
    page.locator('#play').click()
    page.locator('#reset').click()
    assert page.evaluate('NagiFX.core.ticks()') == 360
    page.locator('#step').click()
    assert page.evaluate('NagiFX.core.ticks()') == 361
    page.locator('#rate').select_option('24000')
    assert page.evaluate('NagiFX.core.ticks() === 360 && NagiFX.core.rainRejected()>0')
    page.locator('#rate').select_option('4800')
    assert page.evaluate('NagiFX.core.rainRejected()===0 && __particleCount===4270')
    page.locator('#layers').select_option('1')
    for selector in ('#wave', '#bounded', '#aligned'):
        page.locator(selector).uncheck()
    page.locator('#mask').check()
    assert page.evaluate("""() => {
        const snap=()=>{NagiFX.frame(360);return document.querySelector('canvas').toDataURL()};
        const a=snap();
        NagiFX.frame(700,{rate:24000,probe:0});
        return a===snap();
    }""")
    page.locator('#mask').uncheck()
    assert page.evaluate("""() => {
        const snap=()=>{NagiFX.frame(360);return document.querySelector('canvas').toDataURL()};
        const a=snap();
        NagiFX.frame(900,{rate:0});
        return a===snap();
    }""")
    layout(page)
    page.locator('#play').click()
    page.wait_for_function('NagiFX.core.ticks()>362 && __fps>0')
    page.locator('#play').click()


def pictures(page):
    page.set_viewport_size({"width": 1366, "height": 768})
    page.goto((HERE / 'COMPARE.html').as_uri())
    assert digest() in page.inner_text('body')
    assert page.evaluate("""async () => {
        const images=[...document.images];
        await Promise.all(images.map(i=>i.decode()));
        return images.length===6 && images.every(i=>i.naturalWidth===960 && i.naturalHeight===540);
    }""")
    page.locator('#p3 button').click()
    assert page.locator('#p3 button').get_attribute('aria-pressed') == 'true'
    page.locator('#p3 button').click()
    layout(page)


if __name__ == '__main__':
    with chromium() as browser, scene(browser) as page:
        controls(page)
        pictures(page)
        print('PASS', SIZES)
