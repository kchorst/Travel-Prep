"""Exercise Aruba shared advisory and BR traveler-specific action on real app builds."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from contextlib import contextmanager
from playwright.sync_api import sync_playwright,expect
import json,sys
root=Path(__file__).resolve().parents[1]
visa=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(visa/'tests'))
from browser_acceptance import add_traveler
review=json.loads((root/'research/first-scan/cross-app-source-supersessions.json').read_text())['supersessions'][0]
note=review['after']; old=review['before']['TP']['text']
transit='For airside airport transit in Aruba, NetherlandsWorldwide states no visa is needed between 07:00 and 23:00 if you hold an onward ticket and remain within the international transit area. Check other entry or visa rules if your itinerary leaves that area or falls outside the stated window.'
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
@contextmanager
def serve(path):
 with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(path))) as server:
  t=Thread(target=server.serve_forever,daemon=True);t.start()
  try:yield f'http://127.0.0.1:{server.server_port}/'
  finally:server.shutdown();t.join()
def expand(loc):
 loc.evaluate("(el)=>{while(el){if(el.tagName==='DETAILS')el.open=true;el=el.parentElement}}")
def check_tp(page):
 expect(page.locator('#destination-view h2').first).to_have_text('Aruba',timeout=20000)
 expect(page.locator('#app-version')).to_have_text('v1.3.11')
 loc=page.locator('[data-evidence="'+note['id']+'"]')
 expect(loc).to_have_count(1);expand(loc)
 art=loc.locator('xpath=ancestor::article[1]')
 expect(art).to_contain_text(note['text'])
 expect(art).to_contain_text(note['scope'])
 expect(loc).to_contain_text(note['checked'])
 expect(loc.locator('a')).to_have_attribute('href',note['url'])
 expect(loc).to_be_visible()
 expect(page.get_by_text(old,exact=True)).to_have_count(0)
 trans=page.locator('[data-evidence="s19-prioritized-0326"]')
 expect(trans).to_have_count(1);expand(trans)
 expect(trans.locator('xpath=ancestor::article[1]')).to_contain_text(transit)
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
def check_vb(page):
 expect(page.get_by_role('heading',level=1,name='Aruba',exact=True)).to_be_visible(timeout=20000)
 expect(page.locator('main')).to_have_attribute('aria-busy','false')
 expect(page.get_by_text('Check current Aruba pre-travel authorization before departure',exact=True)).to_be_visible()
 expect(page.get_by_role('link',name='TRIP Aruba registration and ED Card transition')).to_have_attribute('href',note['url'])
 expect(page.get_by_text('Complete Aruba’s ED Card',exact=True)).to_have_count(0)
 expect(page.get_by_role('link',name='Open Travel-Prep')).to_have_attribute('href','https://kchorst.github.io/Travel-Prep/#country=AW')
 card=page.locator('details li').filter(has=page.get_by_text(note['text'],exact=True))
 expect(card).to_have_count(1);expand(card);expect(card).to_be_visible()
 expect(card).to_contain_text(note['scope']);expect(card).to_contain_text('Checked '+note['checked'])
 expect(card.get_by_role('link',name=note['authority'])).to_have_attribute('href',note['url'])
 trans=page.get_by_text(transit,exact=True);expect(trans).to_have_count(1);expand(trans);expect(trans).to_be_visible()
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
with serve(root/'dist') as tp,serve(visa/'site') as vb,sync_playwright() as p:
 browser=p.chromium.launch()
 for width in (375,390,1280):
  for app,base,check in [('TP',tp,check_tp),('VB',vb,check_vb)]:
   page=browser.new_page(viewport={'width':width,'height':844},service_workers='allow' if width==375 else 'block')
   page.set_default_timeout(20000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   if app=='VB':
    page.goto(base);add_traveler(page,'Brazil visitor','BR')
   page.goto(base+'#country=AW');check(page)
   if width==375:
    if app=='TP':
     page.click('#download-all-profiles')
     expect(page.locator('#offline-download-status')).to_contain_text('Saved all 196 profiles',timeout=90000)
     page.wait_for_function("async () => (await caches.keys()).includes('travel-engine-shell-v91')")
    else:
     page.get_by_role('button',name='Save offline').click()
     expect(page.locator('#offline-status')).to_contain_text('Saved offline',timeout=90000)
     page.wait_for_function("async () => (await caches.keys()).some(k=>k.includes(':0.4.47:'))")
    page.context.set_offline(True);page.reload();check(page);page.context.set_offline(False)
   assert not errors,errors;page.context.close()
   print('PASS Aruba',app,width,flush=True)
 browser.close()
