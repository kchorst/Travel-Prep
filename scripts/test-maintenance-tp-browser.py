import collections
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from threading import Thread
from playwright.sync_api import sync_playwright

root = Path(sys.argv[1]).resolve()
patches = json.loads(Path(sys.argv[2]).read_text())['entries']
patches = [r for r in patches if r['product']=='TP']
by_destination = collections.defaultdict(list)
for record in patches:
    by_destination[record['code']].append(record)
profile_ids = {row['iso']:row['id'] for row in json.loads((root/'data/index.json').read_text())['destinations']}
server = ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=root))
Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv('MAINTENANCE_CHROMIUM'),args=['--no-sandbox'])
    context = browser.new_context(viewport={'width':390,'height':844})
    page = context.new_page()
    errors, failures = [], []
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(f'http://127.0.0.1:{server.server_port}/')
    selector = page.locator('#destination-select')
    for code, records in by_destination.items():
        selector.select_option(profile_ids.get(code,'limited:'+code))
        def check(record):
            body = page.locator('#destination-view')
            hit = body.get_by_text(record['after']['text'],exact=True).first
            hit.wait_for(state='attached',timeout=2500)
            hit.evaluate("(e)=>{for(let n=e.parentElement;n;n=n.parentElement)if(n.tagName==='DETAILS')n.open=true}")
            assert hit.is_visible()
        for record in records:
            try:
                check(record)
            except Exception as exc:
                failures.append((code,record['id'],str(exc).splitlines()[0]))
    print(f'{len(patches)-len(failures)}/{len(patches)} staged cards render across {len(by_destination)} destinations')
    for f in failures: print('CARD',*f)
    assert not errors,errors
    page.locator('#download-all-profiles').click()
    page.get_by_text('Saved all',exact=False).first.wait_for(timeout=60000)
    context.set_offline(True)
    page.reload()
    check(records[-1])
    print('Save Offline and offline reload passed; no uncaught page errors')
    assert not failures
