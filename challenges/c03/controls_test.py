"""Exercise C03 controls and compare fixed replays to the real C2 and C03 canvases."""
from verify import V, WORK, APP, launch


def test(browser, errors):
    page = V['open_page'](browser, APP, errors)
    assert page.evaluate("method==='local' && NagiFX.solo && !selector.disabled")
    page.evaluate('NagiFX.pause(true)')
    for index, hold in enumerate([0,36,120]):
        page.locator('#compare button').nth(index).click()
        for mode in ['add','density','axis','local']:
            page.select_option('#method',mode)
            assert page.evaluate('NagiFX.paused && NagiFX.core.ticks()')==360+hold
            actual = page.evaluate("()=>{draw(1);return $('gpu').toDataURL('image/webp',.96)}")
            if hold:
                assert actual==(WORK/f'{mode}-{hold}.url').read_text()
    for width,height in [(320,640),(390,844),(844,390),(960,540),(1120,720)]:
        page.set_viewport_size(dict(width=width,height=height))
        for solo in [True,False]:
            dims = page.evaluate("""single=>{
                NagiFX.select(1,single);
                draw(1);
                const r=compare.getBoundingClientRect();
                const overlaps=Array.from(document.querySelectorAll(
                  '.stats,.sceneInfo,.transport,#throttle,#open')).filter(el=>{
                    const b=el.getBoundingClientRect();
                    return b.width && r.left<b.right && r.right>b.left && r.top<b.bottom && r.bottom>b.top;
                });
                return [document.documentElement.scrollWidth,
                        r.left>=0 && r.right<=innerWidth && r.width>0,
                        overlaps.map(el=>el.id||el.className),$('gpu').getContext('webgl2').getError()];
            }""",solo)
            assert dims==[width,True,[],0],(width,height,solo,dims)
    for i in (0,2,1):
        page.locator('.tile').nth(i).click()
        page.locator('#compare').wait_for(state='visible' if i==1 else 'hidden', timeout=4000)
        ticks = page.evaluate('worlds.map(w=>w.core.ticks())')
        page.locator('#step').click()
        assert page.evaluate('worlds.map(w=>w.core.ticks())')==[n+1 for n in ticks]
    page.select_option('#method','density')
    page.locator('#throttle button').first.tap()
    assert page.evaluate('NagiFX.preset')==V['preset']('weak')
    # Reuse C2's import, export and re-open test, redirecting all downloads.
    round_trip = V['round_trip']
    round_trip.__globals__['WORK'] = WORK
    round_trip(page,'weak')
    assert page.locator('#method').count()==1 and page.locator('#method').input_value()=='density'
    page.locator('#throttle button').last.click()
    page.mouse.move(640,240)
    page.mouse.down()
    page.mouse.move(510,350,steps=3)
    assert page.evaluate('held!==null')
    page.mouse.up()
    assert page.evaluate('held===null')
    page.close()

    # Also compare losslessly to the independent C2 HTML, including sky and background.
    c2 = V['open_page'](browser, WORK/'C2.html', errors)
    c03 = V['open_page'](browser, APP, errors)
    c03.select_option('#method','add')
    for key in ('weak','strong','D2'):
        for hold in (0,36,120):
            args = dict(slot=1,p=V['preset'](key),hold=hold,raw=False)
            probe = V['CAPTURE'].replace("toDataURL('image/webp',.94)",'toDataURL()')
            pair = [tab.evaluate(probe,args) for tab in (c2,c03)]
            assert pair[0]==pair[1], (key,hold)
    c2.close()
    c03.close()


if __name__ == '__main__':
    errors = []
    with V['sync_playwright']() as p:
        browser = launch(p)
        test(browser,errors)
        browser.close()
    assert not errors,errors
    print('PASS: fixed replays, layout, Studio, JSON/HTML, input, C2 PNGs')
