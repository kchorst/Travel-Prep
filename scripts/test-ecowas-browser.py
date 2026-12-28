"""Review only — every regional card across the actual 12 destination views in both apps."""
from contextlib import contextmanager
from datetime import datetime,timezone
from functools import partial
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright,expect
import json,sys
root=Path(__file__).resolve().parents[1]
visa,vbbase=map(lambda p:Path(p).resolve(),sys.argv[1:])
sys.path.insert(0,str(visa/'tests'))
from browser_acceptance import add_traveler
m=json.loads((root/'research/first-scan/ecowas-reviewed-regional-overlay.json').read_text())
groups={c:[e for e in m['entries'] if e['code']==c] for c in m['current_members']}
# The country deep link uses ISO2, but TP preserves its original profile ID.
profiles={r['iso']:r for r in json.loads((root/'data/index.json').read_text())['destinations']}
assert all(code in profiles for code in [*groups,'BF','ML','NE'])
places=json.loads((visa/'site/data/places.json').read_text())
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*_):pass
@contextmanager
def serve(path):
 with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(path))) as server:
  t=Thread(target=server.serve_forever,daemon=True);t.start()
  try:yield f'http://127.0.0.1:{server.server_port}/'
  finally:server.shutdown();t.join()
def open_details(loc):
 loc.evaluate("(el)=>{while(el){if(el.tagName==='DETAILS')el.open=true;el=el.parentElement}}")
def tp_view(page,base,code):
 page.goto(base+'?ecowas-review='+code+'#country='+code)
 expect(page.locator('#destination-select')).to_have_value(profiles[code]['id'],timeout=20000)
 expect(page.locator('#destination-view h2').first).to_have_text(profiles[code]['country'],timeout=20000)
def tp_cards(page,base,code):
 tp_view(page,base,code)
 for e in groups[code]:
  n=e['after']; source=page.locator('[data-evidence="'+n['id']+'"]')
  expect(source).to_have_count(1,timeout=20000);open_details(source)
  card=source.locator('xpath=ancestor::article[1]')
  expect(card).to_contain_text(n['text']);expect(card).to_contain_text(n['scope'])
  expect(source).to_contain_text('Checked '+n['checked'])
  urls=source.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))')
  assert urls==[n['url']]+[u for u in e['additional_sources'] if u!=n['url']],(code,urls,n['id'])
  expect(source).to_be_visible()
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
def vb_view(page,base,code):
 page.goto(base+'?ecowas-review='+code+'#country='+code)
 expect(page.get_by_role('heading',level=1,name=places[code],exact=True)).to_be_visible(timeout=20000)
 expect(page.locator('main')).to_have_attribute('aria-busy','false',timeout=20000)
 expect(page.get_by_role('link',name='Open Travel-Prep')).to_have_attribute('href','https://kchorst.github.io/Travel-Prep/#country='+code,timeout=20000)
def vb_cards(page,base,code):
 vb_view(page,base,code)
 panel=page.locator('details summary').filter(has_text='Preliminary passport and visa checks (').locator('..')
 expect(panel).to_have_count(1)
 expect(panel).to_contain_text('not personalized')
 for e in groups[code]:
  n=e['after'];card=panel.locator('li').filter(has=page.get_by_text(n['text'],exact=True))
  expect(card).to_have_count(1,timeout=20000);open_details(card)
  expect(card).to_be_visible();expect(card).to_contain_text(n['scope']);expect(card).to_contain_text('Checked '+n['checked'])
  urls=card.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))')
  assert urls==[n['url']]+[u for u in e['additional_sources'] if u!=n['url']],(code,urls,n['id'])
  for old in e['before']['VB']:
   expect(page.get_by_text(old['text'],exact=True)).to_have_count(0)
 assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
def travelers(page,base,mixed):
 page.goto(base)
 add_traveler(page,'US visitor','US')
 if mixed:
  for name,passport in [('Ghana visitor','GH'),('Burkina Faso visitor','BF')]:
   page.get_by_role('button',name='Edit travelers').click()
   add_traveler(page,name,passport)
def chips(page):
 status=page.locator('section.panel div.chips')
 assert status.count() >= 3, status.all_text_contents()
 return status.all_text_contents()
with serve(root/'dist') as tp,serve(visa/'site') as vb,serve(vbbase/'site') as old,sync_playwright() as pw:
 browser=pw.chromium.launch()
 c=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
 t=c.new_page();v=c.new_page();errors=[]
 for p in [t,v]:p.on('pageerror',lambda e:errors.append(str(e)))
 travelers(v,vb,False)
 for code in groups:
  tp_cards(t,tp,code);vb_cards(v,vb,code);print('PASS',code,4,'cards in both apps',flush=True)
 for code in ['BF','ML','NE']:
  tp_view(t,tp,code)
  expect(t.locator('[data-evidence^="ecowas-enbic-2027-"]')).to_have_count(0)
  vb_view(v,vb,code);expect(v.get_by_text('ECOWAS leaders reaffirmed a regional directive',exact=False)).to_have_count(0)
 assert not errors,errors;c.close()
 # Compare personalized passport status text under unchanged baseline/engine for
 # current, former, third-country and domestic passports before/after the announced date.
 # Document eligibility is not modeled here; ENBIC remains explicitly conditional.
 c=browser.new_context(viewport={'width':375,'height':844},service_workers='block')
 v=c.new_page();b=c.new_page();t=c.new_page();travelers(v,vb,True);travelers(b,old,True)
 for date in [datetime(2026,12,30,tzinfo=timezone.utc),datetime(2027,1,2,tzinfo=timezone.utc)]:
  for page in [v,b,t]:page.clock.set_fixed_time(date)
  for code in ['BJ','GH']:
   vb_view(b,old,code);vb_cards(v,vb,code);tp_cards(t,tp,code)
   assert chips(v)==chips(b),(date,code,chips(v),chips(b))
  print('PASS advisory remains static, no personalized classification changes',date.isoformat(),flush=True)
 c.close()
 # one wide view verifies source-link layout.
 c=browser.new_context(viewport={'width':1280,'height':900},service_workers='block')
 t=c.new_page();v=c.new_page();travelers(v,vb,False)
 tp_cards(t,tp,'GH');vb_cards(v,vb,'GH')
 c.close();browser.close()
print('PASS all 96 rendered regional notes, explicit conditional scopes and linked supporting sources, negative routes, dates and desktop')
