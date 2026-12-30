"""Exact staged VisaBrowser cards through real browser; offline pack check is CI-only."""
import collections, json, os, sys
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
root=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(root/'tests'))
from browser_acceptance import add_traveler,production
rows=json.loads(Path(sys.argv[2]).read_text())['entries']
places=json.loads((root/'site/data/places.json').read_text())
groups=collections.defaultdict(list)
for r in rows:
    if r['product']=='VB': groups[r['code']].append(r)
with ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root/'site')) as srv:
    Thread(target=srv.serve_forever,daemon=True).start()
    base=f'http://127.0.0.1:{srv.server_port}/'
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get('MAINTENANCE_CHROMIUM'))
        context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        page=context.new_page()
        errs=[]
        page.on('pageerror',lambda e:errs.append(str(e)))
        page.goto(base)
        add_traveler(page,'Maintenance traveler','US')
        checked=0
        for code,records in groups.items():
            page.goto(base+'#country='+code)
            # Changing country with an unsaved result opens a real navigation guard.
            guard = page.get_by_role('dialog', name='Save these requirements before leaving?')
            if checked:
                expect(guard).to_be_visible(timeout=15000)
                guard.get_by_role('button', name='Discard').click()
            # Identical regional wording may still be in the previous destination DOM.
            expect(page.get_by_role('heading', name=places[code], exact=True)).to_be_visible(timeout=15000)
            expect(page.locator('#main')).to_have_attribute('aria-busy','false')
            print('CHECK',code,len(records),flush=True)
            for rec in records:
                hit=page.get_by_text(rec['after']['text'],exact=True).first
                hit.wait_for(state='attached',timeout=10000)
                hit.evaluate("(e)=>{for(let n=e.parentElement;n;n=n.parentElement)if(n.tagName==='DETAILS')n.open=true}")
                expect(hit).to_be_visible()
                checked+=1
        assert not errs,errs
        print(f'PASS {checked} staged VB cards across {len(groups)} destinations')
        context.close()
        production(browser,base)
        print('PASS VB pack and offline reload')
        browser.close()
