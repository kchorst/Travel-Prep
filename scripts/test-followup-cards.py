"""Independent user-facing source visibility checks for every new record."""
import json,pathlib,contextlib,http.server,threading,functools
from playwright.sync_api import sync_playwright,expect
root=pathlib.Path(__file__).resolve().parents[1]
rows=sum([json.loads((root/f'review/research/s19-{batch}-candidates.json').read_text()) for batch in ('f01', 'f02', 'f03', 'f04', 'f05', 'f06', 'f07', 'f08', 'f09', 'f10', 'f11', 'f12', 'f13', 'f14', 'f15', 'f16')],[])
@contextlib.contextmanager
def serve(directory):
 handler=functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(directory))
 with http.server.ThreadingHTTPServer(('127.0.0.1',0),handler) as server:
  t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
  try:yield f'http://127.0.0.1:{server.server_port}/'
  finally:server.shutdown();t.join()
(root/'release-evidence').mkdir(exist_ok=True)
places=json.loads((root/'visa/site/data/places.json').read_text())
places.update({'CD':'Congo (Democratic Republic of the Congo)','CG':'Congo (Republic of the Congo)'})
results=[]
# In the maintenance release only, check the exact reviewed successor for records
# deliberately corrected by S22. Other historical assertions stay unchanged.
maintenance={}
for name in ('maintenance-reviewed-overlay.json','maintenance-reviewed-direct.json'):
 path=root/'research/first-scan'/name
 if path.exists():
  for entry in json.loads(path.read_text())['entries']:
   key=(entry['product'],entry['code'],entry['id'])
   assert key not in maintenance,key
   maintenance[key]=entry
with serve(root/'dist') as tp,serve(root/'visa/site') as vb,sync_playwright() as p:
 browser=p.chromium.launch()
 for app,base in [('TP',tp),('VB',vb)]:
  page=browser.new_page(viewport={'width':390,'height':844},service_workers='block')
  page.set_default_timeout(15000)
  errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
  for item in rows:
   if app=='VB' and item['apps']!='TP+VB':continue
   code=item['code'];r=item['record']
   correction=maintenance.get((app,code,r['id']))
   if correction:
    assert correction['before']['text']==r['text'], (app,code,r['id'],'unexpected historical text')
    r=correction['after']
    print('Reviewed successor',app,code,r['id'],flush=True)
   changed=page.url!=base+'#country='+code
   if changed:page.goto(base+'#country='+code)
   if app=='TP':
    locator=page.locator('[data-evidence="'+r['id']+'"]')
    expect(locator).to_have_count(1)
    article=locator.locator('xpath=ancestor::article[1]')
    expect(article).to_contain_text(r['text'])
    expect(article).to_contain_text(r['scope'])
    expect(locator.locator('a')).to_have_attribute('href',r['url'])
   else:
    if changed and any(x['app']=='VB' for x in results):
     discard=page.get_by_role('button',name='Discard',exact=True)
     expect(discard).to_be_visible()
     discard.click()
    form=page.get_by_role('form',name='First traveler details')
    locator=page.locator('details li').filter(has_text=r['text'])
    form.or_(locator).first.wait_for(state='attached')
    if form.count():
     form.get_by_label('Traveler name or initials').fill('Visitor')
     form.get_by_label('Passport country').select_option('US')
     form.get_by_role('button',name='Save first traveler').click()
    # Identical regional advisories occur across several destinations. Wait for
    # the requested screen's final render, not a matching card on the previous screen.
    expect(page.get_by_role('heading',level=1,name=places[code],exact=True)).to_be_visible()
    expect(page.locator('main')).to_have_attribute('aria-busy','false')
    locator=page.locator('details li').filter(has_text=r['text'])
    expect(locator).to_have_count(1)
    expect(locator).to_contain_text(r['scope'])
    expect(locator.locator('a')).to_have_attribute('href',r['url'])
   # Expand all ancestors to confirm the evidence is user-accessible, not just in JS.
   if app=='VB':
    section=locator.locator('xpath=ancestor::details[1]')
    if not section.evaluate('el=>el.open'): section.locator('summary').click()
   else:
    locator.evaluate('(el)=>{while(el){if(el.tagName==="DETAILS")el.open=true;el=el.parentElement}}')
   expect(locator).to_be_visible()
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(app,code)
   results.append({'app':app,'code':code,'id':r['id'],'source_visible':True})
   print(app,code,r['id'],'PASS',flush=True)
  assert not errors,errors
  page.close()
 browser.close()
assert len(results)==len(rows)+sum(x["apps"]=="TP+VB" for x in rows)
(root/'release-evidence'/'f16-browser-results.json').write_text(json.dumps(results,indent=2)+'\n')
