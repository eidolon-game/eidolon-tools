"""Black-box Chromium tests, using rendered controls and real key, mouse and touch input."""
import argparse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
import os
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument('url', nargs='?', help='Address of an existing site, including trailing slash')
parser.add_argument('--shots', type=Path)
parser.add_argument('--recovery', action='store_true')
args = parser.parse_args()
if args.shots:
    args.shots.mkdir(exist_ok=True, parents=True)


def play(browser, name, width, height, touch=False, english=False):
    errors, requests = [], []
    page = browser.new_page(viewport={'width': width, 'height': height},
                            has_touch=touch, is_mobile=touch, reduced_motion='reduce' if english else 'no-preference')
    page.on('pageerror', lambda e: (errors.append(str(e)),print('Page error',e,flush=True)))
    page.on('requestfailed', lambda r: errors.append(r.url[:120]))
    page.on('request', lambda r: requests.append(r.url))
    page.on('console', lambda m: errors.append(m.text[:160]) if m.type == 'error' else None)
    resp = page.goto(args.url, timeout=30000)
    if resp:
        assert resp.ok, resp.status
    loc = page.locator
    expect(loc('#begin')).to_be_enabled()
    assert page.evaluate('Array.from(document.images).every(i=>i.complete && i.naturalWidth>0)')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert set(requests) == {page.url}, requests
    def shot(step):
        if args.shots:
            page.screenshot(path=args.shots / f'{name}-{step}.png')
    def press(selector):
        item=loc(selector)
        (item.tap if touch else item.click)()
    shot('01')
    if english:
        press('#lang')
    press('#help')
    expect(loc('#reduced')).to_be_checked(checked=english)
    press('#next')
    if not touch:
        press('#audio')
        expect(loc('#audio')).to_have_attribute('aria-pressed', 'true')
    press('#begin')
    expect(loc('#objective')).to_contain_text('Follow' if english else 'Segui')
    if touch:
        press('#pause')
    else:
        page.keyboard.press('Escape')
    expect(loc('#heading')).to_be_visible()
    press('#next')
    expect(loc('#panel')).not_to_be_visible()
    if args.recovery and not touch:
        page.keyboard.down('d')
        expect(loc('#heading')).to_have_text('Sei caduto',timeout=20000)
        page.keyboard.up('d')
        press('#next')
        expect(loc('#hp')).to_have_attribute('aria-valuenow','4')
        page.mouse.click(width*.5,height*.5,button='right')
        expect(loc('#dodge')).to_have_class('circle wait')
    if touch:
        cdp=page.context.new_cdp_session(page)
        def point(id, selector, offset=0):
            r=loc(selector).bounding_box()
            assert r and r['width']>=44 and r['height']>=44
            return dict(id=id,x=r['x']+r['width']/2+offset,y=r['y']+r['height']/2)
        def send(kind,*pts):
            cdp.send('Input.dispatchTouchEvent',dict(type='touch'+kind,touchPoints=list(pts)))
        send('Start',point(1,'#stick'))
        right=point(1,'#stick',39)
        send('Move',right)
    else:
        page.keyboard.down('ArrowRight')
    expect(loc('#objective')).to_contain_text('0/2',timeout=8000)
    expect(loc('#cue')).to_contain_text('Dodge' if english else 'Schiva',timeout=6000)
    shot('02')
    if touch:
        send('Start',right,point(2,'#hit'))
    else:
        page.mouse.move(width*.69,height*.5)
        page.mouse.down()
    expect(loc('#objective')).to_contain_text('1/2',timeout=8000)
    expect(loc('#cue')).to_contain_text('Checkpoint',timeout=10000)
    shot('03')
    if touch:
        send('End')
        send('Start',point(1,'#stick'))
        send('Move',right)
    else:
        page.mouse.up()
    expect(loc('#cue')).to_contain_text('voice' if english else 'voce',timeout=7000)
    shot('04')
    expect(loc('#use')).to_be_visible(timeout=9000)
    if touch:
        send('End')
        press('#use')
    else:
        page.keyboard.up('ArrowRight')
        page.keyboard.press('e')
    expect(loc('#heading')).to_have_text('The dormitory' if english else 'Il dormitorio')
    press('#next')
    expect(loc('#heading')).to_have_text('The front door' if english else 'La porta di casa')
    press('#next')
    expect(loc('#heading')).to_have_text('End of excerpt' if english else 'Fine dell’estratto')
    expect(loc('#story')).to_contain_text('Noah')
    shot('05')
    press('#next')
    expect(loc('#objective')).to_contain_text('Follow' if english else 'Segui')
    assert len(requests)==1 and not errors, (requests,errors)
    print(f'PASS {name} {width}x{height} {"touch" if touch else "keyboard+mouse"} start, combat, gate, anomaly, exit, ending, restart. 3 images. 1 document. 0 errors.',flush=True)
    page.close()


if not args.url:
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *values, **kwargs):
            super().__init__(*values, directory=Path(__file__).resolve().parents[1] / 'dist', **kwargs)

        def do_GET(self):
            if self.path != '/eidolon-web/':
                self.send_error(404)
                return
            self.path = '/index.html'
            super().do_GET()

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    Thread(target=server.serve_forever, daemon=True).start()
    args.url = f'http://127.0.0.1:{server.server_port}/eidolon-web/'

with sync_playwright() as pw:
    chrome=os.getenv('CHROME') or shutil.which('chromium') or shutil.which('google-chrome')
    b=pw.chromium.launch(executable_path=chrome)
    print('Chromium', b.version, args.url, flush=True)
    play(b,'desktop',1280,720)
    play(b,'mobile',390,844,True)
    play(b,'landscape',844,390,True,True)
    b.close()
