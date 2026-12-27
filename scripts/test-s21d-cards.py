"""Exercise every reviewed VisaBrowser alert against the actual browser UI."""
import json, sys
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
visa=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(visa/'tests'))
from browser_acceptance import add_traveler, QuietHandler
manifest=json.loads((root/'research/first-scan/visa-reviewed-overrides.json').read_text())
places=json.loads((visa/'site/data/places.json').read_text())
places.update({'CD':'Congo (Democratic Republic of the Congo)','CG':'Congo (Republic of the Congo)'})
groups={}
for c in manifest['candidates']: groups.setdefault(c['code'],[]).append(c['after'])
with ThreadingHTTPServer(('127.0.0.1',0),partial(QuietHandler,directory=str(visa/'site'))) as server, sync_playwright() as pw:
    Thread(target=server.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{server.server_port}/'
    browser=pw.chromium.launch()
    context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,service_workers='block')
    page=context.new_page(); errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(base); add_traveler(page,'Review traveler','US')
    count=0
    for code,notes in groups.items():
        page.goto(base+'?review='+code+'#country='+code)
        expect(page.get_by_role('heading',level=1,name=places[code],exact=True)).to_be_visible(timeout=20000)
        expect(page.locator('main')).to_have_attribute('aria-busy','false')
        summary=page.locator('details summary').filter(has_text='Preliminary passport and visa checks (')
        expect(summary).to_be_visible(timeout=20000)
        details=summary.locator('..')
        if details.get_attribute('open') is None: summary.click()
        for n in notes:
            card=details.locator('li').filter(has=page.get_by_text(n['text'],exact=True))
            expect(card).to_have_count(1)
            expect(card.get_by_text(n['text'],exact=True)).to_be_visible()
            expect(card.get_by_role('link',name=n['authority'],exact=True)).to_have_attribute('href',n['url'])
            expect(card).to_contain_text(n['scope'])
            expect(card).to_contain_text('Checked '+n['checked'])
            count+=1
        if code == 'KR':
            supersession = next(c for c in manifest['candidates'] if c.get('review_type') == 'source_supersession')
            expect(page.get_by_text(supersession['before']['text'],exact=True)).to_have_count(0)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),code
        print(f'PASS {code} {len(notes)} reviewed cards',flush=True)
    assert count==len(manifest['candidates']) and not errors,errors
    browser.close()
    server.shutdown()
print(f'PASS all {count} cards in {len(groups)} destination views')
