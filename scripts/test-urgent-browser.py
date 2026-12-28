"""Exercise Mongolia and Lesotho urgent alerts on real app builds."""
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
from datetime import datetime, timezone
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
reviews=json.loads((root/'research/first-scan/urgent-entry-source-rechecks.json').read_text())['rechecks']
with serve(root/'dist') as tp,serve(visa/'site') as vb,sync_playwright() as p:
 browser=p.chromium.launch()
 for width in (375,390,1280):
  for review in reviews:
   code,note=review['code'],review['after']
   for app,base in [('TP',tp),('VB',vb)]:
    page=browser.new_page(viewport={'width':width,'height':844},service_workers='block')
    page.set_default_timeout(20000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    if app=='VB':
     page.clock.set_fixed_time(datetime(2027,1,1,tzinfo=timezone.utc))
     page.goto(base)
     add_traveler(page,'Austria visitor','AT')
     if code=='MN':
      page.get_by_role('button',name='Edit travelers').click()
      add_traveler(page,'Korea visitor','KR')
    page.goto(base+'#country='+code)
    if app=='TP':
     expect(page.locator('#destination-view h2').first).to_have_text('Mongolia' if code=='MN' else 'Lesotho')
     loc=page.locator('[data-evidence="'+note['id']+'"]')
     expect(loc).to_have_count(1);expand(loc)
     art=loc.locator('xpath=ancestor::article[1]')
     expect(art).to_contain_text(note['text']);expect(art).to_contain_text(note['scope'])
     expect(loc).to_contain_text(note['checked']);expect(loc.locator('a')).to_have_attribute('href',note['url'])
     expect(loc).to_be_visible()
    else:
     expect(page.get_by_role('heading',level=1,name='Mongolia' if code=='MN' else 'Lesotho',exact=True)).to_be_visible()
     expect(page.locator('main')).to_have_attribute('aria-busy','false')
     card=page.locator('details li').filter(has=page.get_by_text(note['text'],exact=True))
     expect(card).to_have_count(1);expand(card);expect(card).to_be_visible()
     expect(card).to_contain_text(note['scope']);expect(card).to_contain_text('Checked '+note['checked'])
     expect(card.get_by_role('link',name=note['authority'])).to_have_attribute('href',note['url'])
     if code=='MN':
      for reason in ['The last verified temporary tourist visa exemption','A December 22 report citing the Korean Embassy']:
       loc=page.get_by_text(reason,exact=False).first;expect(loc).to_have_count(1);expand(loc);expect(loc).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors,errors;page.context.close()
    print('PASS urgent',app,code,width,flush=True)
 browser.close()
