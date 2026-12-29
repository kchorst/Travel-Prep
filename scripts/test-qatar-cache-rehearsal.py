"""S21K exact installed-client upgrade/rollback after the published aviation release."""
import hashlib, json, os, sys
from pathlib import Path
from functools import partial
from contextlib import contextmanager
from tempfile import TemporaryDirectory
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect

oldtp, newtp, oldvb, newvb = [Path(x).resolve() for x in sys.argv[1:5]]
sys.path.insert(0, str(newvb/'tests'))
from browser_acceptance import add_traveler
review = json.loads((newtp/'research/first-scan/cross-app-source-supersessions.json').read_text())['supersessions'][0]
note, old = review['after'], review['before']['TP']
regional=[r for r in json.loads((newtp/'research/first-scan/ecowas-reviewed-regional-overlay.json').read_text())['entries'] if r['code']=='GH']
urgent={r['code']:r['after'] for r in json.loads((newtp/'research/first-scan/urgent-entry-source-rechecks.json').read_text())['rechecks']}
assert len(regional)==4 and set(urgent)=={'MN','LS'}
country_names={'AW':'Aruba','HR':'Croatia','GH':'Ghana','MN':'Mongolia','JP':'Japan','QA':'Qatar'}

transit = 'For airside airport transit in Aruba, NetherlandsWorldwide states no visa is needed between 07:00 and 23:00 if you hold an onward ticket and remain within the international transit area. Check other entry or visa rules if your itinerary leaves that area or falls outside the stated window.'
results = {'steps': [], 'checks': []}

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args): pass
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()
    def copyfile(self, source, outputfile):
        try: super().copyfile(source, outputfile)
        except (BrokenPipeError, ConnectionResetError): pass

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def fingerprint(root, files):
    return {key: digest(root/key) for key in files}

def cache_keys(page):
    return page.evaluate('async () => (await caches.keys()).sort()')

def show(locator):
    locator.evaluate("(el)=>{while(el){if(el.tagName==='DETAILS')el.open=true;el=el.parentElement}}")

navigation_count = 0
def select(page, app, code):
    global navigation_count
    navigation_count += 1
    # Full navigation/reload avoids the comparison's guarded hash transition.
    page.goto(url[app]+(f'?scope-rehearsal={navigation_count}' if app=='VB' else '')+f'#country={code}')
    page.reload()
    if app == 'TP':
        expect(page.locator('#destination-view h2').first).to_have_text(country_names[code],timeout=30000)
    else:
        expect(page.get_by_role('heading',level=1,name=country_names[code],exact=True)).to_be_visible(timeout=30000)
        expect(page.locator('main')).to_have_attribute('aria-busy','false')

def projected_notes(app,e,new):
    return [e['after']]

def check_regional(page,app,new):
    panel=None
    if app=='VB':
        panel=page.locator('details summary').filter(has_text='Preliminary passport and visa checks (').locator('..')
        expect(panel).to_have_count(1)
        expect(panel).to_contain_text('not personalized')
    for e in regional:
        n=e['after']
        prior=projected_notes(app,e,new)
        for r in prior:
            if app=='TP':
                source=page.locator('[data-evidence="'+r['id']+'"]')
                expect(source).to_have_count(1);show(source)
                card=source.locator('xpath=ancestor::article[1]')
                expect(card).to_contain_text(r['text']);expect(card).to_contain_text(r['scope'])
                expect(source).to_contain_text('Checked '+r['checked'])
            else:
                source=card=panel.locator('li').filter(has=page.get_by_text(r['text'],exact=True))
                expect(card).to_have_count(1);show(card)
                expect(card).to_contain_text(r['scope']);expect(card).to_contain_text('Checked '+r['checked'])
            urls=source.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))')
            assert urls==[r['url']]+[u for u in e['additional_sources'] if u!=r['url']],(app,new,r['id'],urls)
            expect(source).to_be_visible()
    # Exact regional guidance persists unchanged in baseline and candidate.
    e=next(e for e in regional if e['after']['id']=='ecowas-enbic-2027-GH')
    if app=='TP':
        expect(page.locator('[data-evidence="'+e['after']['id']+'"]')).to_have_count(1)
    else:
        expect(panel.locator('li').filter(has=page.get_by_text(e['after']['text'],exact=True))).to_have_count(1)

def check_aviation(page,app,new,code):
    global_note=page.locator('[data-aviation-2027="global"]')
    expect(global_note).to_have_count(1)
    if True:
        show(global_note)
        expect(global_note).to_be_visible()
        expect(global_note).to_contain_text('1 January 2027')
        expect(global_note).to_contain_text('100 Wh')
        assert any('iata.org/' in u and 'dgr-68' in u for u in global_note.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))'))
    if code=='JP':
        rid='jp-mlit-april-2026-implementation-JP'
        if app=='TP':
            old_source=page.locator(f'[data-evidence="{rid}"]').first
            expect(old_source).to_be_attached()
            show(old_source)
            card=old_source.locator('xpath=ancestor::article[1]')
        else:
            panel=page.locator('details summary').filter(has_text='Border and baggage rules').locator('..')
            card=panel.locator('li').filter(has_text="Japan's MLIT passenger notice states").first
        expect(card).to_be_attached()
        show(card)
        expect(card).to_contain_text('160 Wh ceiling')
        expect(card).to_contain_text('Checked')
        qualifier=card.locator(f'[data-aviation-qualifier="{rid}"]').first
        expect(qualifier).to_have_count(1)
        if True:
            show(qualifier)
            expect(qualifier).to_be_visible()
            expect(qualifier).to_contain_text('100 Wh')

def check_qatar(page,app,new,code):
    for kind in ('entry','refill'):
        loc=page.locator('[data-qatar-medicine-current="'+kind+'"]')
        if not new or code!='QA':
            expect(loc).to_have_count(0)
            continue
        expect(loc.first).to_be_attached()
        show(loc.first)
        expect(loc.first).to_be_visible()
        expect(loc.first).to_contain_text('MOPH')
        assert 'https://fli.moph.gov.qa/GuideEn.pdf' in loc.first.locator('a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))')
        if kind=='entry':
            expect(loc.first).to_contain_text('10 days')
            expect(loc.first).to_contain_text('60 days')
            expect(loc.first).to_contain_text('declare')
        else:
            expect(loc.first).to_contain_text('licensed local doctor')

def check_urgent(page,app,code):
    n=urgent[code]
    if app=='TP':
        source=page.locator('[data-evidence="'+n['id']+'"]')
        expect(source).to_have_count(1);show(source)
        card=source.locator('xpath=ancestor::article[1]')
        expect(card).to_contain_text(n['text']);expect(card).to_contain_text(n['scope'])
        expect(source).to_contain_text(n['checked'])
    else:
        source=card=page.locator('details li').filter(has=page.get_by_text(n['text'],exact=True))
        expect(card).to_have_count(1);show(card)
        expect(card).to_contain_text(n['scope']);expect(card).to_contain_text('Checked '+n['checked'])
    expect(source.locator('a')).to_have_attribute('href',n['url'])
    expect(source).to_be_visible()

def tp_check(page,new,code):
    expect(page.locator('#app-version')).to_have_text('v1.3.15' if new else 'v1.3.14')
    expect(page.locator('#trip-stops')).to_contain_text('Croatia')
    expect(page.locator('#update-reminder-interval')).to_have_value('7')
    expected_index = tp_versions[new]
    shell = 'travel-engine-shell-v95' if new else 'travel-engine-shell-v94'
    keys = cache_keys(page)
    assert shell in keys,(shell,keys)
    if new: assert 'travel-engine-shell-v94' in keys,keys
    else: assert 'travel-engine-shell-v95' not in keys,keys
    # Read the actual cache, not an online fetch. Pinned cached index must match.
    found = page.evaluate("""async shell => {
      const c = await caches.open(shell);
      const res = await c.match(new URL('data/index.json', location.href));
      return (await res.json()).dataVersion;
    }""",shell)
    assert found==expected_index,(found,expected_index)
    if code=='AW':
        card=page.locator('[data-evidence="'+note['id']+'"]')
        expect(card).to_have_count(1);show(card)
        art=card.locator('xpath=ancestor::article[1]')
        selected=note
        expect(art).to_contain_text(selected['text'])
        expect(art).to_contain_text(selected['scope'])
        expect(card).to_contain_text(selected['checked'])
        expect(card.locator('a')).to_have_attribute('href',selected['url'])
        expect(page.get_by_text(old['text'],exact=True)).to_have_count(0)
        t=page.locator('[data-evidence="s19-prioritized-0326"]')
        expect(t).to_have_count(1);show(t)
        expect(t.locator('xpath=ancestor::article[1]')).to_contain_text(transit)
    elif code=='GH': check_regional(page,'TP',new)
    elif code=='MN': check_urgent(page,'TP',code)
    elif code in ('JP','QA'): pass
    else:
        expect(page.locator('#destination-view [data-record]')).to_have_count(1)
        expect(page.locator('.visa-link')).to_have_attribute('href','https://kchorst.github.io/VisaBrowser/#country=HR')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    return {'shell_cache_keys':keys,'dataVersion':found}

def vb_check(page,new,code):
    expect(page.locator('#version')).to_have_text('v0.4.51' if new else 'v0.4.50')
    people=page.evaluate("JSON.parse(localStorage.getItem('visabrowser.v1')).passengers")
    assert people==original_people,people
    keys=cache_keys(page)
    version='0.4.51' if new else '0.4.50'
    app_shells=[k for k in keys if k.startswith('visabrowser-shell:')]
    assert len(app_shells)==1 and f':{version}:' in app_shells[0],keys
    if code=='AW':
        expect(page.get_by_role('heading',level=2,name='Brazil visitor',exact=True)).to_be_visible()
        expect(page.locator('main .chips').filter(has_text='Visa-free').first).to_be_visible()
        expect(page.get_by_text('Check current Aruba pre-travel authorization before departure',exact=True)).to_be_visible()
        expect(page.get_by_text('Complete Aruba’s ED Card',exact=True)).to_have_count(0)
        route = page.get_by_role('link',name='TRIP Aruba registration and ED Card transition')
        expect(route).to_have_attribute('href',note['url'])
        expect(page.get_by_role('link',name='Open Travel-Prep')).to_have_attribute('href','https://kchorst.github.io/Travel-Prep/#country=AW')
        card=page.locator('details li').filter(has=page.get_by_text(note['text'],exact=True))
        expect(card).to_have_count(1)
        show(card);expect(card).to_be_visible()
        expect(card).to_contain_text(note['scope'])
        expect(card).to_contain_text('Checked '+note['checked'])
        expect(card.get_by_role('link',name=note['authority'])).to_have_attribute('href',note['url'])
        t=page.get_by_text(transit,exact=True)
        expect(t).to_have_count(1);show(t);expect(t).to_be_visible()
    elif code=='GH': check_regional(page,'VB',new)
    elif code=='MN': check_urgent(page,'VB',code)
    elif code in ('JP','QA'): pass
    else:
        expect(page.get_by_role('heading',level=2,name='Brazil visitor',exact=True)).to_be_visible()
        expect(page.locator('main a[href$="#country=HR"]').first).to_have_attribute('href','https://kchorst.github.io/Travel-Prep/#country=HR')
    expect(page.locator('#offline-status')).to_contain_text('Offline dataset',timeout=30000)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    pack=page.evaluate("""async () => {
      const c=await caches.open('visabrowser-offline-meta:'+encodeURIComponent('/VisaBrowser/'));
      const r=await c.match(new URL('data/__active-offline-pack',location.href));
      return await r.json();
    }""")
    assert pack['version']==vb_pack_version,(pack,vb_pack_version)
    assert pack['cache'] in keys,keys
    return {'shell_cache_keys':keys,'passports':[p['passport'] for p in people],'pack_version':pack['version']}

def check(app,page,new,phase,offline=False):
    page.context.set_offline(offline)
    for code in ('QA','JP','GH','AW','MN','HR'):
        select(page,app,code)
        check_aviation(page,app,new,code)
        check_qatar(page,app,new,code)
        data=(tp_check if app=='TP' else vb_check)(page,new,code)
        results['checks'].append({'app':app,'phase':phase,'offline':offline,'destination':code,**data})
    page.context.set_offline(False)
    print('PASS',app,phase,'offline' if offline else 'online',data,flush=True)

def switch(app,target):
    # One symlink replacement per app, same origin and scope throughout.
    next_link=Path(folder)/('.next-'+app)
    next_link.symlink_to(target,target_is_directory=True)
    os.replace(next_link,Path(folder)/names[app])

def tp_update(page):
    # Await actual old-controller replacement; no edited sw.js or synthetic version.
    state=page.evaluate("""async () => {
      const sw=navigator.serviceWorker, old=sw.controller, reg=await sw.ready;
      const changed=new Promise(resolve=>sw.addEventListener('controllerchange',()=>resolve(sw.controller && sw.controller!==old),{once:true}));
      await reg.update();
      return Promise.race([changed,new Promise(resolve=>setTimeout(()=>resolve(false),45000))]);
    }""")
    assert state is True,'TP controller did not change'
    page.reload()
    print('TP controller changed',flush=True)

def vb_update(page,new):
    page.evaluate("""async () => {
      const sw=navigator.serviceWorker;
      window.rehearsalOldController=sw.controller;
      await (await sw.ready).update();
    }""")
    page.wait_for_function('async () => !!(await navigator.serviceWorker.ready).waiting',timeout=45000)
    update=page.get_by_role('button',name='Update VisaBrowser')
    expect(update).to_be_visible()
    # The test should keep all traveler state; save/discard only comparison view.
    update.click()
    dialog=page.get_by_role('dialog')
    if dialog.is_visible():
        dialog.get_by_role('button',name='Discard',exact=True).click()
    expect(page.locator('#version')).to_have_text('v0.4.51' if new else 'v0.4.50',timeout=60000)
    page.wait_for_function('!!navigator.serviceWorker.controller')
    expect(update).to_be_hidden()
    print('VB waiting worker applied and app reloaded',flush=True)

def tp_save(page):
    page.click('#download-all-profiles')
    expect(page.locator('#offline-download-status')).to_contain_text('Saved all 196 profiles',timeout=90000)
    expect(page.locator('#data-update-banner')).to_be_hidden()

vb_pack_version=json.loads((oldvb/'site/data/offline-manifest.json').read_text())['version']
assert vb_pack_version==json.loads((newvb/'site/data/offline-manifest.json').read_text())['version']
tp_versions={False:json.loads((oldtp/'dist/data/index.json').read_text())['dataVersion'],True:json.loads((newtp/'dist/data/index.json').read_text())['dataVersion']}
assert tp_versions[False]!=tp_versions[True]
results['artifacts']={}
for app, label, root in [('TP','old',oldtp/'dist'),('TP','new',newtp/'dist'),('VB','old',oldvb/'site'),('VB','new',newvb/'site')]:
    files=['index.html','sw.js','first-scan-alerts.js','guidance-view.mjs','data/index.json']
    if app=='VB': files=['index.html','sw.js','first-scan-alerts.js','version.js','reviewed.js','app.js','data/index.json','data/offline-manifest.json']
    # All relevant generation inputs and outputs hashed before serving.
    results['artifacts'][app+'-'+label]=fingerprint(root,files)
print('Pinned artifact hashes',json.dumps(results['artifacts']),flush=True)
names={'TP':'Travel-Prep','VB':'VisaBrowser'}
errors=[]
with TemporaryDirectory() as folder:
    switch('TP',oldtp/'dist');switch('VB',oldvb/'site')
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=folder)) as server:
        thread=Thread(target=server.serve_forever,daemon=True);thread.start()
        url={app:f'http://127.0.0.1:{server.server_port}/{name}/' for app,name in names.items()}
        results['same_scope_urls']=url
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                pages={}
                for app in ('TP','VB'):
                    ctx=browser.new_context(viewport={'width':375,'height':844})
                    page=ctx.new_page();pages[app]=page
                    page.on('pageerror',lambda e,a=app: errors.append([a,str(e)]))
                    page.set_default_timeout(20000)
                tp,vb=pages['TP'],pages['VB']
                # Seed real UI storage and complete offline packs before any update.
                tp.goto(url['TP']+'#country=HR')
                expect(tp.locator('#destination-select option:checked')).to_contain_text('Croatia')
                tp.select_option('#update-reminder-interval','7')
                tp.click('#trip-summary');tp.click('#trip-add-current')
                tp.wait_for_function('!!navigator.serviceWorker.controller')
                tp_save(tp)
                vb.goto(url['VB']);vb.wait_for_function('!!navigator.serviceWorker.controller')
                add_traveler(vb,'Brazil visitor','BR')
                original_people=vb.evaluate("JSON.parse(localStorage.getItem('visabrowser.v1')).passengers")
                assert len(original_people)==1 and original_people[0]['passport']=='BR'
                vb.get_by_role('button',name='Save offline').click()
                expect(vb.locator('#offline-status')).to_contain_text('Saved offline',timeout=120000)
                for app in ('TP','VB'):
                    check(app,pages[app],False,'initial')
                    check(app,pages[app],False,'initial',True)
                results['steps'].append('old offline installation and storage')
                # Before switching, ensure an online connection to exact old revision.
                for app in ('TP','VB'):
                    select(pages[app],app,'GH')
                switch('TP',newtp/'dist');tp_update(tp)
                switch('VB',newvb/'site');vb_update(vb,True)
                for app in ('TP','VB'):
                    check(app,pages[app],True,'upgrade')
                    # Prove already installed data usable offline *before* any refreshed pack.
                    check(app,pages[app],True,'upgrade-before-resave',True)
                if tp.locator('#data-update-banner').is_visible(): tp_save(tp)
                check('TP',tp,True,'upgrade-after-resave',True)
                results['steps'].append('upgrade actual candidate and reopen offline')
                for app in ('TP','VB'):
                    select(pages[app],app,'GH')
                switch('TP',oldtp/'dist');tp_update(tp)
                switch('VB',oldvb/'site');vb_update(vb,False)
                for app in ('TP','VB'):
                    check(app,pages[app],False,'rollback')
                    check(app,pages[app],False,'rollback-before-resave',True)
                if tp.locator('#data-update-banner').is_visible(): tp_save(tp)
                check('TP',tp,False,'rollback-after-resave',True)
                results['steps'].append('rollback actual pinned aviation releases and reopen offline')
                assert not errors,errors
                browser.close()
            results['status']='PASS'
        finally:
            results['page_errors']=errors
            server.shutdown();thread.join()
            Path('qatar-cache-rehearsal-receipt.json').write_text(json.dumps(results,indent=2))
            print('REHEARSAL RECEIPT',json.dumps(results),flush=True)
