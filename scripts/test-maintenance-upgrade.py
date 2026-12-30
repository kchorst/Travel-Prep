"""Rehearse exact old/new/old artifacts at a stable origin, retaining browser state."""
import sys
import json
from pathlib import Path
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect

tp_old, tp_new, vb_old, vb_new = [Path(x).resolve() for x in sys.argv[1:]]
sys.path.insert(0, str(vb_new.parent / 'tests'))
from browser_acceptance import add_traveler

class Handler(SimpleHTTPRequestHandler):
    def __init__(self, request, client_address, server):
        super().__init__(request, client_address, server, directory=server.release_root)
    def log_message(self, *_):
        pass
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()
    def send_head(self):
        if 'If-Modified-Since' in self.headers:
            del self.headers['If-Modified-Since']
        return super().send_head()

def setup(server, old):
    server.release_root = str(old)
    Thread(target=server.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{server.server_port}/'

def controller(page):
    page.wait_for_function('navigator.serviceWorker.controller !== null', timeout=60000)

def switch(page, server, root, waiting=False):
    server.release_root = str(root)
    page.evaluate("""async () => {
        window.oldMaintenanceController = navigator.serviceWorker.controller;
        const reg = await navigator.serviceWorker.ready;
        await reg.update();
    }""")
    if waiting:
        expect(page.get_by_role('button', name='Update VisaBrowser')).to_be_visible(timeout=60000)
        page.get_by_role('button', name='Update VisaBrowser').click()
    else:
        page.wait_for_function('navigator.serviceWorker.controller !== window.oldMaintenanceController', timeout=60000)
        page.reload()

def tp(browser):
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        base = setup(server, tp_old)
        context = browser.new_context(viewport={'width':390,'height':844})
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(base+'#country=HR')
        expect(page.locator('#app-version')).to_have_text('v1.3.16')
        controller(page)
        expect(page.locator('#destination-view h2').first).to_have_text('Croatia')
        page.locator('summary').filter(has_text='Trip itinerary').click()
        expect(page.locator('#trip-add-current')).to_be_enabled()
        page.locator('#trip-add-current').click()
        expect(page.locator('#trip-stops li')).to_have_count(1)
        page.locator('#download-all-profiles').click()
        expect(page.get_by_text('Saved all 196 profiles for offline use.', exact=True)).to_be_visible(timeout=90000)
        for root, version in [(tp_new,'v1.3.17'),(tp_old,'v1.3.16')]:
            switch(page,server,root)
            expect(page.locator('#app-version')).to_have_text(version,timeout=60000)
            context.set_offline(True)
            page.reload()
            expect(page.locator('#app-version')).to_have_text(version)
            expect(page.locator('#trip-stops li')).to_have_count(1)
            expect(page.locator('#trip-stops li')).to_contain_text('Croatia')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            # Verify the saved region pack still serves different regions without downloading again.
            selector=page.locator('#destination-select')
            index={x['iso']:x for x in json.loads((root/'data/index.json').read_text())['destinations']}
            for code in ['HR','JP','US']:
                selector.select_option(index[code]['id'])
                expect(page.locator('#destination-view h2').first).to_have_text(index[code]['country'],timeout=15000)
            context.set_offline(False)
            print('PASS TP same-origin version',version,'retained itinerary and offline profiles',flush=True)
        assert not errors,errors
        context.close()

def vb(browser):
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        base=setup(server,vb_old)
        context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True)
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(base)
        expect(page.locator('#version')).to_have_text('v0.4.51')
        expect(page.get_by_role('heading', name='Your first traveler')).to_be_visible()
        add_traveler(page,'Maintenance traveler','US')
        controller(page)
        page.get_by_role('button',name='Save offline').click()
        expect(page.locator('#offline-status')).to_contain_text('Saved offline',timeout=90000)
        for root,version in [(vb_new,'v0.4.52'),(vb_old,'v0.4.51')]:
            switch(page,server,root,waiting=True)
            expect(page.locator('#version')).to_have_text(version,timeout=60000)
            context.set_offline(True)
            page.reload()
            expect(page.locator('#version')).to_have_text(version)
            expect(page.get_by_role('heading',name='Plan your trip')).to_be_visible()
            page.goto(base+'#country=JP')
            expect(page.get_by_role('heading',name='Japan',exact=True)).to_be_visible()
            expect(page.get_by_role('heading',name='Maintenance traveler')).to_be_visible()
            page.goto(base+'#home')
            page.get_by_role('dialog').get_by_role('button',name='Discard').click()
            expect(page.get_by_role('heading',name='Plan your trip')).to_be_visible()
            context.set_offline(False)
            print('PASS VB same-origin version',version,'retained traveler and offline passport rules',flush=True)
        assert not errors,errors
        context.close()

with sync_playwright() as p:
    browser=p.chromium.launch()
    tp(browser)
    vb(browser)
    browser.close()
