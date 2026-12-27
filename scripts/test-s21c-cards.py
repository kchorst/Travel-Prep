"""Exact user-visible source and scoped corrections; prior cards tested independently."""
import json,pathlib,contextlib,http.server,threading,functools
from playwright.sync_api import sync_playwright,expect
root=pathlib.Path(__file__).resolve().parents[1]
manifest=json.loads((root/'research/s21c/manifest.json').read_text())
@contextlib.contextmanager
def serve(directory):
 handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(directory))
 with http.server.ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
  t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  try:yield f'http://127.0.0.1:{server.server_port}/'
  finally:server.shutdown();t.join()
results=[]
with serve(root/'dist') as tp,serve(root/'visa/site') as vb,sync_playwright() as p:
 browser=p.chromium.launch()
 for item in manifest['additions']+manifest['replacements']:
  app=item['repo']; code=item['code'];r=item.get('after') or item['record']
  base=tp if app=='Travel-Prep' else vb
  page=browser.new_page(viewport={'width':390,'height':844},service_workers='block')
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(base+'#country='+code)
  if app=='Travel-Prep':
   # Alert presentation may use an evidence ID or a preliminary-card wrapper.
   locator=page.locator('[data-evidence="'+r['id']+'"]')
   if item['file']=='first-scan-alerts.js':
    page.get_by_text(r['text'],exact=False).first.wait_for(state='attached')
    locator=page.get_by_text(r['text'],exact=False).first
    locator.evaluate('(el)=>{while(el){if(el.tagName==="DETAILS")el.open=true;el=el.parentElement}}')
    expect(locator).to_be_visible()
    assert page.locator('a[href="'+r['url']+'"]').count()>=1
   else:
    expect(locator).to_have_count(1)
    article=locator.locator('xpath=ancestor::article[1]')
    expect(article).to_contain_text(r['text'])
    expect(article).to_contain_text(r['scope'])
    expect(locator.locator('a')).to_have_attribute('href',r['url'])
    locator.evaluate('(el)=>{while(el){if(el.tagName==="DETAILS")el.open=true;el=el.parentElement}}')
    expect(locator).to_be_visible()
  else:
   form=page.get_by_role('form',name='First traveler details')
   locator=page.locator('details li').filter(has_text=r['text'])
   form.or_(locator).first.wait_for(state='attached')
   if form.count():
    form.get_by_label('Traveler name or initials').fill('Visitor')
    form.get_by_label('Passport country').select_option('US')
    form.get_by_role('button',name='Save first traveler').click()
   expect(page.locator('main')).to_have_attribute('aria-busy','false')
   expect(locator).to_have_count(1)
   expect(locator).to_contain_text(r['scope'])
   expect(locator.locator('a')).to_have_attribute('href',r['url'])
   section=locator.locator('xpath=ancestor::details[1]')
   if not section.evaluate('el=>el.open'):section.locator('summary').click()
   expect(locator).to_be_visible()
  assert not errors, errors
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  results.append(dict(app=app,code=code,id=r['id'],source_visible=True))
  print(app,code,r['id'],'PASS',flush=True)
  page.close()
 browser.close()
assert len(results)==9
(root/'release-evidence').mkdir(exist_ok=True)
(root/'release-evidence/s21c-browser-results.json').write_text(json.dumps(results,indent=2)+'\n')
