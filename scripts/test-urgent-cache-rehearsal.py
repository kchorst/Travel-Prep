"""Urgent entry alert installed-client upgrade/rollback against exact pinned release artifacts."""
import hashlib, json, os, sys
from pathlib import Path
from datetime import datetime, timezone
from functools import partial
from contextlib import contextmanager
from tempfile import TemporaryDirectory
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from playwright.sync_api import sync_playwright, expect

oldtp, newtp, oldvb, newvb = [Path(x).resolve() for x in sys.argv[1:5]]
sys.path.insert(0, str(newvb/'tests'))
from browser_acceptance import add_traveler
reviews={r['code']:r for r in json.loads((newtp/'research/first-scan/urgent-entry-source-rechecks.json').read_text())['rechecks']}
names_by_code={'MN':'Mongolia','LS':'Lesotho'}
reasons=['The last verified temporary tourist visa exemption','A December 22 report citing the Korean Embassy']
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
        expect(page.locator('#destination-view h2').first).to_have_text(names_by_code[code],timeout=30000)
    else:
        expect(page.get_by_role('heading',level=1,name=names_by_code[code],exact=True)).to_be_visible(timeout=30000)
        expect(page.locator('main')).to_have_attribute('aria-busy','false')

def tp_check(page,new,code):
    expect(page.locator('#app-version')).to_have_text('v1.3.12' if new else 'v1.3.11')
    expect(page.locator('#trip-stops')).to_contain_text('Croatia')
    expect(page.locator('#update-reminder-interval')).to_have_value('7')
    expected_index = tp_versions[new]
    shell = 'travel-engine-shell-v92' if new else 'travel-engine-shell-v91'
    keys = cache_keys(page)
    assert shell in keys,(shell,keys)
    if new: assert 'travel-engine-shell-v91' in keys,keys
    else: assert 'travel-engine-shell-v92' not in keys,keys
    found = page.evaluate("""async shell => {
      const c = await caches.open(shell);
      const res = await c.match(new URL('data/index.json', location.href));
      return (await res.json()).dataVersion;
    }""",shell)
    assert found==expected_index,(found,expected_index)
    r=reviews[code];note=r['after']
    card=page.locator('[data-evidence="'+note['id']+'"]')
    expect(card).to_have_count(1 if new else 0)
    if new:
        show(card);art=card.locator('xpath=ancestor::article[1]')
        expect(art).to_contain_text(note['text'])
        expect(art).to_contain_text(note['scope'])
        expect(card).to_contain_text(note['checked'])
        expect(card.locator('a')).to_have_attribute('href',note['url'])
        expect(card).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    return {'shell_cache_keys':keys,'dataVersion':found}

def vb_check(page,new,code):
    expect(page.locator('#version')).to_have_text('v0.4.48' if new else 'v0.4.47')
    people=page.evaluate("JSON.parse(localStorage.getItem('visabrowser.v1')).passengers")
    assert people==original_people,people
    keys=cache_keys(page)
    version='0.4.48' if new else '0.4.47'
    app_shells=[k for k in keys if k.startswith('visabrowser-shell:')]
    assert len(app_shells)==1 and f':{version}:' in app_shells[0],keys
    r=reviews[code];note=r['after'] if new else r['before']['VB']
    other=r['before']['VB'] if new else r['after']
    card=page.locator('details li').filter(has=page.get_by_text(note['text'],exact=True))
    expect(card).to_have_count(1);show(card);expect(card).to_be_visible()
    expect(card).to_contain_text(note['scope'])
    expect(card).to_contain_text('Checked '+note['checked'])
    expect(card.get_by_role('link',name=note['authority'])).to_have_attribute('href',note['url'])
    expect(page.get_by_text(other['text'],exact=True)).to_have_count(0)
    expect(page.get_by_role('link',name='Open Travel-Prep')).to_have_attribute('href',f'https://kchorst.github.io/Travel-Prep/#country={code}')
    if code=='MN':
        for reason in reasons:
            loc=page.get_by_text(reason,exact=False).first
            expect(loc).to_have_count(1 if new else 0)
            if new: show(loc);expect(loc).to_be_visible()
        if new:
            group=page.locator('details').filter(has=page.locator('summary').filter(has_text='Group Summary · Needs Review'))
            expect(group).to_have_count(1);show(group.locator('summary'))
            chip=group.locator('.chips .chip').filter(has_text='2 pending verification')
            detail=group.locator('p.muted').filter(has_text='2 pending verification')
            for pending in (chip,detail):
                expect(pending).to_have_count(1);expect(pending).to_have_text('2 pending verification');expect(pending).to_be_visible()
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
    for code in ('MN','LS'):
        select(page,app,code)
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
    expect(page.locator('#version')).to_have_text('v0.4.48' if new else 'v0.4.47',timeout=60000)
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
    files=['index.html','sw.js','first-scan-alerts.js','data/index.json']
    if app=='VB': files=['index.html','sw.js','first-scan-alerts.js','version.js','reviewed.js','data/index.json','data/offline-manifest.json']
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
                vb.clock.set_fixed_time(datetime(2027,1,1,tzinfo=timezone.utc))
                add_traveler(vb,'Austria visitor','AT')
                vb.get_by_role('button',name='Edit travelers').click()
                add_traveler(vb,'Korea visitor','KR')
                original_people=vb.evaluate("JSON.parse(localStorage.getItem('visabrowser.v1')).passengers")
                assert len(original_people)==2 and [p['passport'] for p in original_people]==['AT','KR']
                vb.get_by_role('button',name='Save offline').click()
                expect(vb.locator('#offline-status')).to_contain_text('Saved offline',timeout=120000)
                for app in ('TP','VB'):
                    check(app,pages[app],False,'initial')
                    check(app,pages[app],False,'initial',True)
                results['steps'].append('old offline installation and storage')
                # Before switching, ensure an online connection to exact old revision.
                for app in ('TP','VB'):
                    select(pages[app],app,'MN')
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
                    select(pages[app],app,'MN')
                switch('TP',oldtp/'dist');tp_update(tp)
                switch('VB',oldvb/'site');vb_update(vb,False)
                for app in ('TP','VB'):
                    check(app,pages[app],False,'rollback')
                    check(app,pages[app],False,'rollback-before-resave',True)
                if tp.locator('#data-update-banner').is_visible(): tp_save(tp)
                check('TP',tp,False,'rollback-after-resave',True)
                results['steps'].append('rollback actual pinned old drafts and reopen offline')
                assert not errors,errors
                browser.close()
            results['status']='PASS'
        finally:
            results['page_errors']=errors
            server.shutdown();thread.join()
            Path('urgent-cache-rehearsal-receipt.json').write_text(json.dumps(results,indent=2))
            print('REHEARSAL RECEIPT',json.dumps(results),flush=True)
