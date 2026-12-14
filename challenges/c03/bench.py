"""Compare fixed C2 frames with WebGL timer queries and synchronized wall time."""
from statistics import median
from verify import HERE, WORK, APP, V, launch
import json


def bench():
    errors = []
    with V['sync_playwright']() as p:
        browser = launch(p)
        output = dict(chromium=browser.version, sha256=V['digest'](APP), trials=[])
        for trial in range(3):
            page = V['open_page'](browser, APP, errors)
            row = page.evaluate((HERE / 'time.js').read_text(),
                                dict(p=V['preset']('strong'), hold=36, samples=12))
            page.close()
            print(trial+1, row['renderer'], row['bits'], row.get('invalid'), flush=True)
            for name, timings in row['runs'].items():
                print(name, {k: round(median(v), 4) if v else None for k, v in timings.items()}, flush=True)
            output['trials'].append(row)
        browser.close()
    assert not errors, errors
    (WORK / 'timing.json').write_text(json.dumps(output, indent=2)+'\n')


if __name__ == '__main__':
    bench()
