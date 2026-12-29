"""S21J view-only aviation release gate.
Run after TP old/new dist builds:
  python -u scripts/test-aviation-rendered.py tpbase . vbbase visa
Uses full exact checkouts, never edits app or source files.
"""
from contextlib import contextmanager
from datetime import datetime, timezone
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect
import json, re, sys

oldtp,newtp,oldvb,newvb = map(lambda s: Path(s).resolve(),sys.argv[1:5])
sys.path.insert(0,str(newvb/'tests'))
from browser_acceptance import add_traveler

# Source evidence must stay byte-exact; this release clarifies how historical
# capacity language is presented, not a new legal classification or data merge.
def same(old,new,files):
    for f in files:
        a,b=old/f,new/f
        assert a.is_file() and b.is_file(), f
        assert a.read_bytes()==b.read_bytes(),f'Unexpected source change: {f}'
same(oldtp,newtp,['travel-restrictions.js','travel-restrictions-update.js','first-scan-alerts.js',
                  'travel-topics.mjs','destination-index.mjs','research/s10-coverage.csv','research/s10-review.csv'])
same(oldvb,newvb,['site/travel-restrictions.js','site/travel-restrictions-update.js','site/first-scan-alerts.js',
                  'site/reviewed.js','site/rules.js','site/health.js','site/tourist.js'])
for rel in ['research/first-scan','data']:
    def files(root):
        return {p.relative_to(root) for p in (root/rel).rglob('*') if p.is_file()}
    aa,bb=files(oldtp),files(newtp)
    assert aa==bb,(rel,aa-bb,bb-aa)
    same(oldtp,newtp,aa-({Path('data/index.json')} if rel=='data' else set()))
def vb_data(root):
    return {p.relative_to(root) for p in (root/'site/data').rglob('*') if p.is_file()}
assert vb_data(oldvb)==vb_data(newvb)
same(oldvb,newvb,vb_data(oldvb))
a=json.loads((oldtp/'data/index.json').read_text());b=json.loads((newtp/'data/index.json').read_text())
assert a.pop('dataVersion')!=b.pop('dataVersion')
assert a==b
assert len(a['destinations'])==196
assert 'Version 1.3.14">v1.3.14' in (newtp/'index.html').read_text()
assert 'travel-engine-shell-v94' in (newtp/'sw.js').read_text()
assert 'key !== "travel-engine-shell-v93"' in (newtp/'sw.js').read_text()
assert "export const version = '0.4.50';" in (newvb/'site/version.js').read_text()
print('PASS exact source records, country data, all original registries and traveler engine inputs preserved; fingerprints/version advanced',flush=True)

profiles={r['iso']:r for r in json.loads((newtp/'data/index.json').read_text())['destinations']}
places=json.loads((newvb/'site/data/places.json').read_text())
scan=json.loads((newtp/'first-scan-alerts.js').read_text().split('=',1)[1].strip().rstrip(';'))
countries=scan['destinations']

# Representative stale-source coverage: national, operator, FAA, and nothing to
# weaken in EL AL / Syria. Each item is an ID present in historical audited data.
TP_CASES={
 'JP':'jp-mlit-april-2026-implementation-JP',
 'SG':'stage-20261202-sg-before_go-power_bank_air',
 'TH':'stage-20261202-th-before_go-power_bank_air',
 'ET':'et-ethiopian-air-power-banks-ET',
 'US':'prior-8aaf62578d6fc445',
}
VB_CASES={
 'JP':('jp-mlit-april-2026-implementation-JP','Japan\'s MLIT passenger notice states'),
 'SG':('stage-20261202-sg-before_go-power_bank_air','Flights departing Singapore allow at most two power banks'),
 'TH':('stage-20261202-th-before_go-power_bank_air','For flights covered by CAAT Requirement 122'),
 'BT':('s2-20261128-c59-bt-before_go-power_bank_air','Drukair allows at most two power banks'),
}
PROTECT={'IL':'stage-20261202-il-before_go-power_bank_air','SY':'s19-prioritized-0172'}

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
@contextmanager
def serve(path):
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(path))) as server:
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        try:yield f'http://127.0.0.1:{server.server_port}/'
        finally:server.shutdown();thread.join()

def show(loc):
    loc.evaluate("(el)=>{while(el){if(el.tagName==='DETAILS')el.open=true;el=el.parentElement}}")
def global_text(text):
    # A fixed effective date is deliberately retained for future itineraries
    # rather than changed according to the device's clock or timezone.
    t=' '.join(text.split())
    assert re.search(r'1\s+Jan(?:uary)?\s+2027|Jan(?:uary)?\s+1,?\s+2027|2027-01-01',t,re.I),t
    assert 'IATA' in t and re.search(r'100\s*Wh',t,re.I),t
    assert re.search(r'(?:at most|up to|(?:no )?more than|maximum(?: of)?)\s+(?:two|2)|(?:two|2)\s+power banks',t,re.I),t
    assert re.search(r'cabin|carry.on|hand baggage',t,re.I),t
    assert re.search(r'operat(?:ing|or)|carrier|airline',t,re.I),t
    assert re.search(r'covered|appl(?:y|ies|icable)|governed|scope',t,re.I),t
    assert re.search(r'other|ordinary|separate|distinct',t,re.I) and re.search(r'spare batter',t,re.I),t
    assert re.search(r'over\s+100|above\s+100|exceed(?:ing|s)?\s+100|>\s*100|no more than\s+100|not exceeding\s+100|up to\s+100|maximum\s+(?:of\s+)?100|100\s*Wh\s+or\s+less',t,re.I),t
    return t
def check_global(page,new):
    loc=page.locator('[data-aviation-2027]')
    if not new:
        expect(loc).to_have_count(0);return
    expect(loc).to_have_count(1)
    show(loc);expect(loc).to_be_visible()
    global_text(loc.inner_text())
    urls=loc.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))')
    assert any('iata.org/' in u and 'dgr-68' in u for u in urls),urls
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')

run_num=0
def go(page,url,app,code):
    global run_num
    run_num+=1
    page.goto(url+f'?av-gate={run_num}#country='+code)
    if app=='TP':
        if code in profiles:
            expect(page.locator('#destination-select')).to_have_value(profiles[code]['id'],timeout=30000)
            expect(page.locator('#destination-view h2').first).to_have_text(profiles[code]['country'],timeout=30000)
        else:
            expect(page.locator('#destination-view h2').first).to_contain_text(countries[code]['name'],timeout=30000)
    else:
        expect(page.get_by_role('heading',level=1,name=places[code],exact=True)).to_be_visible(timeout=30000)
        expect(page.locator('main')).to_have_attribute('aria-busy','false',timeout=30000)
def cb_source_tp(page,rid):
    # Match actual evidence element, not full-page text or a linked reference.
    s=page.locator(f'[data-evidence="{rid}"]').first
    expect(s).to_be_attached(timeout=30000)
    show(s)
    card=s.locator('xpath=ancestor::article[1]')
    data={'text':card.locator('xpath=./p[not(@class="scope") and not(@data-aviation-qualifier)]').first.inner_text(),'scope':card.locator('p.scope').first.inner_text(),
          'evidence':s.inner_text(),'urls':s.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))')}
    return data,card
def cb_source_vb(page,snippet):
    notes=page.locator('details summary').filter(has_text='Border and baggage rules').locator('..')
    expect(notes).to_have_count(1)
    card=notes.locator('li').filter(has_text=snippet).first
    expect(card).to_be_attached(timeout=30000);show(card)
    # Original note text, scope and source stay in their existing visible card;
    # added qualifier may itself contain one additional link.
    direct=card.locator('xpath=./p')
    vals=direct.evaluate_all('(xs)=>xs.map(x=>x.textContent)')
    links=card.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))')
    return dict(paragraphs=vals,links=links),card
def local_marker(page,rid,card):
    marker=card.locator(f'[data-aviation-qualifier="{rid}"]').first
    expect(marker).to_be_attached(timeout=30000);show(marker);expect(marker).to_be_visible()
    assert re.search(r'IATA|2027|carrier|operator|airline',marker.inner_text(),re.I),marker.inner_text()
    assert card.locator(f'[data-aviation-qualifier="{rid}"]').count()>=1, f'Qualifier must be visibly adjacent: {rid}'
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
def chips(page):
    status=page.locator('section.panel div.chips')
    assert status.count()>=2,status.all_text_contents()  # One group summary plus the one seeded traveler.
    return status.all_text_contents()

with serve(oldtp/'dist') as to,serve(newtp/'dist') as tn,serve(oldvb/'site') as vo,serve(newvb/'site') as vn,sync_playwright() as pw:
    browser=pw.chromium.launch()
    context=browser.new_context(viewport={'width':375,'height':844},service_workers='block',
                                permissions=['clipboard-read','clipboard-write'])
    # Exercise real browser clipboard. Emulate only the OS native share target
    # unavailable under headless Chromium; init scripts are raw JS, so invoke it.
    context.add_init_script("""(() => {
      Object.defineProperty(navigator,'share',{configurable:true,value:async x=>{window.__shared=x.text}});
    })();""")
    pages={k:context.new_page() for k in ['to','tn','vo','vn']};errors=[]
    for k,page in pages.items():page.on('pageerror',lambda e,k=k:errors.append((k,str(e))))
    for k,url in [('vo',vo),('vn',vn)]:
        pages[k].goto(url);add_traveler(pages[k],'US visitor','US')
    for code,rid in TP_CASES.items():
        for k,url,new in [('to',to,False),('tn',tn,True)]:
            p=pages[k];go(p,url,'TP',code);check_global(p,new)
        od,_=cb_source_tp(pages['to'],rid);nd,card=cb_source_tp(pages['tn'],rid)
        assert od==nd,(code,od,nd)
        local_marker(pages['tn'],rid,card)
        print('PASS TP existing exact text, scope, source, date + adjacent qualifier',code,rid,flush=True)
    for code,(rid,snippet) in VB_CASES.items():
        for k,url,new in [('vo',vo,False),('vn',vn,True)]:
            p=pages[k];go(p,url,'VB',code);check_global(p,new)
        od,_=cb_source_vb(pages['vo'],snippet);nd,card=cb_source_vb(pages['vn'],snippet)
        assert set(od['paragraphs'])<=set(nd['paragraphs']) and set(od['links'])<=set(nd['links']),(code,od,nd)
        local_marker(pages['vn'],rid,card)
        assert chips(pages['vo'])==chips(pages['vn']),code
        print('PASS VB existing exact text, scope, source, date + adjacent qualifier and eligibility parity',code,rid,flush=True)
    for code,rid in PROTECT.items():
        for k,url,app in [('tn',tn,'TP'),('vn',vn,'VB')]:
            p=pages[k];go(p,url,app,code);check_global(p,True)
            expect(p.locator(f'[data-aviation-qualifier="{rid}"]')).to_have_count(0)
        # Existing protected restrictions must remain visible.
        td,tc=cb_source_tp(pages['tn'],rid)
        assert ('one power bank' if code=='IL' else '160 Wh') in td['text'],td
    # Date boundary behavior: static advisory deliberately includes its effective
    # date on BOTH dates, no premature national law claim or disappearance.
    for date in [datetime(2026,12,31,23,59,tzinfo=timezone.utc),datetime(2027,1,1,0,1,tzinfo=timezone.utc)]:
        for k,url,app in [('tn',tn,'TP'),('vn',vn,'VB')]:
            p=pages[k];p.clock.set_fixed_time(date);go(p,url,app,'HR');check_global(p,True)
        pages['vo'].clock.set_fixed_time(date);go(pages['vo'],vo,'VB','HR');assert chips(pages['vo'])==chips(pages['vn'])
        print('PASS dated warning visible, unchanged passport comparison before/after Jan 1',date.isoformat(),flush=True)
    # On a wide screen the same global and local source evidence renders without overflow.
    for k,url,app in [('tn',tn,'TP'),('vn',vn,'VB')]:
        p=pages[k];p.set_viewport_size({'width':1280,'height':900});go(p,url,app,'JP');check_global(p,True)
    p=pages['vn']
    p.evaluate("navigator.clipboard.writeText('')")
    p.get_by_role('button',name='Copy',exact=True).click()
    p.wait_for_function("async () => !!(await navigator.clipboard.readText())")
    copied=p.evaluate('navigator.clipboard.readText()')
    global_text(copied)
    assert 'VisaBrowser · Japan' in copied and 'US visitor' in copied,copied
    assert re.search(r'https://[^\s]+iata\.org/[^\s]+dgr-68',copied),copied
    p.get_by_role('button',name='Share',exact=True).click()
    p.wait_for_function('!!window.__shared')
    shared=p.evaluate('window.__shared')
    global_text(shared)
    assert shared==copied,(shared,copied)
    assert not errors,errors
    print('PASS copy/share global warning and no page errors',flush=True)
    context.close();browser.close()
