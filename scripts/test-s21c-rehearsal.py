"""Run against built artifacts. All mutations stay in temporary loopback fixtures."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path
from tempfile import TemporaryDirectory
from shutil import copytree, rmtree
from playwright.sync_api import sync_playwright, expect
import hashlib, json, os

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def copyfile(self, source, outputfile):
        try:
            super().copyfile(source, outputfile)
        except (ConnectionResetError, BrokenPipeError):
            pass  # A failed install cancels the remaining shell requests.

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

def switch(source, revision=None):
    if tp.exists():
        rmtree(tp)
    copytree(source, tp)
    if revision:
        sw = tp / "sw.js"
        sw.write_text(sw.read_text().replace("shell-v89", "shell-v" + revision))

def update(page, expected):
    state = page.evaluate("""async () => {
      const reg = await navigator.serviceWorker.ready;
      const result = new Promise(resolve => reg.addEventListener("updatefound", () => {
        const worker = reg.installing;
        worker.addEventListener("statechange", () => {
          if (["activated","redundant"].includes(worker.state)) resolve(worker.state);
        });
      }, {once:true}));
      await reg.update();
      return Promise.race([result,new Promise(resolve=>setTimeout(()=>resolve("timeout"),30000))]);
    }""")
    assert state == expected, state

def saved(page, candidate):
    expect(page.locator("#destination-select option:checked")).to_contain_text("Croatia")
    expect(page.locator("#trip-stops")).to_contain_text("Croatia")
    expect(page.locator("#update-reminder-interval")).to_have_value("7")
    expect(page.locator("#first-scan-panel")).to_have_count(0)
    expect(page.locator("#destination-view [data-record]")).to_have_count(1)

def exercise(browser, base):
    context = browser.new_context(viewport={"width":375,"height":820})
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_default_timeout(10000)
    url = base + "Travel-Prep/"
    page.goto(url + "#country=HR")
    expect(page.locator("#destination-select option:checked")).to_contain_text("Croatia")
    page.select_option("#update-reminder-interval","7")
    page.click("#trip-summary")
    page.click("#trip-add-current")
    page.click("#download-all-profiles")
    expect(page.locator("#offline-download-status")).to_contain_text("Saved all",timeout=60000)
    page.goto(url)
    page.reload()
    saved(page,False)
    print("Production trip and offline profiles saved")
    switch("dist")
    (tp/"guidance-view.mjs").unlink()
    update(page,"redundant")
    context.set_offline(True)
    page.reload()
    saved(page,False)
    print("Interrupted shell kept production offline")
    switch("dist")
    context.set_offline(False)
    update(page,"activated")
    context.set_offline(True)
    page.reload()
    saved(page,True)
    expect(page.locator("#app-version")).to_have_text("v1.3.10")
    expect(page.locator("#data-update-banner")).to_be_visible()
    print("Candidate restored trip, reminder and destination offline")
    path = tp/"data/index.json"
    original = path.read_bytes()
    index = json.loads(original)
    shard = index["shards"]["asia"]
    body = (tp/shard["url"]).read_bytes()+b"\n"
    shard["sha256"] = hashlib.sha256(body).hexdigest()
    shard["url"] = "./data/regions/asia."+shard["sha256"][:16]+".json"
    index["dataVersion"] = "rehearsal"
    path.write_text(json.dumps(index))
    (tp/shard["url"]).write_bytes(b"corrupt")
    context.set_offline(False)
    check = "async () => (await (await fetch('./data/index.json')).json()).dataVersion"
    assert page.evaluate(check)==json.loads(original)["dataVersion"]
    context.set_offline(True)
    page.goto(url+"#country=JP")
    page.reload()
    expect(page.locator("#destination-view h2").first).to_have_text("Japan")
    expect(page.locator("[data-record]")).to_have_count(2)
    print("Rejected corrupt replacement and reopened Japan offline")
    context.set_offline(False)
    (tp/shard["url"]).write_bytes(body)
    assert page.evaluate(check)=="rehearsal"
    page.reload()
    expect(page.locator("#data-update-banner")).to_be_visible()
    page.click("#download-all-profiles")
    expect(page.locator("#offline-download-status")).to_contain_text("Saved all",timeout=60000)
    expect(page.locator("#data-update-banner")).to_be_hidden()
    context.set_offline(True)
    page.reload()
    expect(page.locator("[data-record]")).to_have_count(2)
    context.set_offline(False)
    path.write_bytes(original)
    page.goto(url+"#country=HR")
    saved(page,True)
    for width in (375,768,1280):
        page.set_viewport_size({"width":width,"height":820})
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
        jump = page.get_by_role("button",name="Details and evidence",exact=True)
        assert jump.bounding_box()["height"] >= 44
        jump.press("Enter")
        expect(page.locator("[data-evidence] a:focus")).to_be_visible()
    link = page.locator(".visa-link").get_attribute("href")
    assert link=="https://kchorst.github.io/VisaBrowser/#country=HR",link
    visa = context.new_page()
    visa.on("pageerror",lambda e: errors.append(str(e)))
    visa.goto(link.replace("https://kchorst.github.io/",base))
    expect(visa.locator("main")).to_contain_text("Croatia")
    for codes in (["US"],["US","JP","RW"]):
        people = [dict(id=c,name="Test "+c,passport=c,documents=[]) for c in codes]
        visa.evaluate("p=>localStorage.setItem('visabrowser.v1',JSON.stringify({passengers:p,saved:[]}))",people)
        visa.reload()
        for c in codes:
            expect(visa.locator("main")).to_contain_text("Test "+c)
        back = visa.locator('main a[href$="#country=HR"]').first.get_attribute("href")
        assert back=="https://kchorst.github.io/Travel-Prep/#country=HR",back
        page.goto(back.replace("https://kchorst.github.io/",base))
        saved(page,True)
    print("Single and mixed passport round trips passed")
    for code, key, phrase in [('GU','1005','fewer than six'),('MP','1099','groups below six')]:
        page.goto(url+"#country="+code)
        card = page.locator('[data-evidence="s19-prioritized-'+key+'"]')
        expect(card).to_have_count(1)
        card.evaluate("e => { for(let p=e.parentElement;p;p=p.parentElement) if(p.tagName==='DETAILS') p.open=true; }")
        expect(card.locator("xpath=ancestor::article[1]")).to_contain_text(phrase)
        expect(card.locator('a')).to_have_attribute('href','https://uscode.house.gov/us/usc/t54/subtitleI-divisionA-chapter1009.html')
    print("Guam and American Memorial Park photography cards verified")
    # Check one newly added record from each wave in the rendered destination.
    for code, key, phrase, source in [('GT', 's19-prioritized-0804', 'If you exceeded your authorized sta', 'https://controlmigratorio.igm.gob.gt/index.php/component/content/article/requisitos-salir-gt?catid=8'), ('VC', 's19-prioritized-1479', 'Before exporting conch, check the i', 'https://foreign.gov.vc/foreign/index.php/applying-for-an-export-licence'), ('AQ', 's19-prioritized-1851', 'On IAATO-member Antarctic trips, re', 'https://iaato.org/faqs/what-is-the-antarctic-treaty'), ('ZW', 's19-prioritized-1993', 'Before bringing a drone into Zimbab', 'https://www.zimra.co.zw/index.php?Itemid=85&catid=4%3Astory&id=2207%3Aafritac-south-consultant-visits-zimra&option=com_content&view=article')]:
        page.goto(url+"#country="+code)
        card = page.locator('[data-evidence="'+key+'"]')
        expect(card).to_have_count(1)
        card.evaluate("e => { for(let p=e.parentElement;p;p=p.parentElement) if(p.tagName==='DETAILS') p.open=true; }")
        expect(card.locator("xpath=ancestor::article[1]")).to_contain_text(phrase)
        expect(card.locator('a')).to_have_attribute('href',source)
    print("Waves 15–18 source-linked cards verified")
    # Verify an existing source-linked, route-scoped entry in both apps.
    evidence = Path("release-evidence")
    evidence.mkdir(exist_ok=True)
    page.goto(url+"#country=GT")
    record = page.locator('[data-evidence="s19-prioritized-0545"]')
    expect(record).to_have_count(1)
    record.evaluate("e => { for(let p=e.parentElement;p;p=p.parentElement) if(p.tagName==='DETAILS') p.open=true; }")
    expect(record.locator('a')).to_have_attribute('href','https://www.senabed.gob.gt/2020/images/Informacion.publica/10.01/Ley_contra_el_lavado_de_dinero_y_otros_activos_actualizada.pdf#page=8')
    visa.goto(base+"VisaBrowser/#country=GT")
    dialog = visa.get_by_role("dialog",name="Save these requirements before leaving?")
    if dialog.is_visible():
        dialog.get_by_role("button",name="Discard",exact=True).click()
    section = visa.locator('details').filter(has=visa.get_by_text('Border and baggage rules',exact=True))
    section.locator('summary').click()
    note = section.locator('li').filter(has_text='If entering or leaving Guatemala carrying cash')
    expect(note).to_have_count(1)
    expect(note).to_contain_text("USD 10,000")
    expect(note.locator('a')).to_have_attribute('href','https://www.senabed.gob.gt/2020/images/Informacion.publica/10.01/Ley_contra_el_lavado_de_dinero_y_otros_activos_actualizada.pdf#page=8')
    for width in (375,1280):
        for target,element,name in ((page,record,'travel-prep'),(visa,note,'visabrowser')):
            target.set_viewport_size({"width":width,"height":820})
            assert target.evaluate("document.documentElement.scrollWidth<=innerWidth"), (name,width)
            element.scroll_into_view_if_needed()
            target.screenshot(path=str(evidence/f"{name}-GT-{width}.png"))
    visa.goto(base+"VisaBrowser/#country=ZW")
    dialog = visa.get_by_role("dialog",name="Save these requirements before leaving?")
    if dialog.is_visible():
        dialog.get_by_role("button",name="Discard",exact=True).click()
    section = visa.locator('details').filter(has=visa.get_by_text('Border and baggage rules',exact=True))
    section.locator('summary').click()
    note = section.locator('li').filter(has_text='Before bringing a drone into Zimbabwe')
    expect(note).to_have_count(1)
    expect(note.locator('a')).to_have_attribute('href', 'https://www.zimra.co.zw/index.php?Itemid=85&catid=4%3Astory&id=2207%3Aafritac-south-consultant-visits-zimra&option=com_content&view=article')
    print("New Zimbabwe drone-import evidence verified in VisaBrowser")
    currency = section.locator('li').filter(has_text='Before leaving Zimbabwe, confirm the cash and currency rules')
    expect(currency).to_have_count(1)
    expect(currency).to_contain_text("US$2,000")
    expect(currency).to_contain_text("Nonresidents")
    expect(currency.locator('a')).to_have_attribute('href','https://www.zimra.co.zw/profile/2014-importation-and-exportation-of-currency-by-travellers')
    expect(section).not_to_contain_text("US$10,000 equivalent outbound")
    page.goto(url+"#country=ZW")
    corrected = page.locator('[data-evidence="stage-20261202-round4-zw-during_visit-departure"]')
    expect(corrected).to_have_count(1)
    corrected.evaluate("e => { for(let p=e.parentElement;p;p=p.parentElement) if(p.tagName==='DETAILS') p.open=true; }")
    expect(corrected.locator('a')).to_have_attribute('href','https://www.zimra.co.zw/profile/2014-importation-and-exportation-of-currency-by-travellers')
    expect(corrected.locator('xpath=ancestor::article[1]')).to_contain_text("US$2,000")
    expect(page.locator("#destination-view")).not_to_contain_text("US$10,000 equivalent outbound")
    print("Zimbabwe superseded threshold removed, current source and nonresident conditions verified")

    page.goto(url+"#country=HR")
    saved(page,True)
    print("New GT source-linked evidence passed in both apps at 375 and 1280")
    switch(os.environ["PRODUCTION_ROOT"],"91")
    update(page,"activated")
    context.set_offline(True)
    page.reload()
    saved(page,False)
    expect(page.locator("#app-version")).to_have_text("v1.3.9")
    assert visa.evaluate("JSON.parse(localStorage.getItem('visabrowser.v1')).passengers.length")==3
    assert not errors,errors
    print("Rollback restored production offline with trip and traveler storage intact")
    context.close()

with TemporaryDirectory() as directory:
    tp = Path(directory)/"Travel-Prep"
    switch(os.environ["PRODUCTION_ROOT"])
    copytree(os.environ["VISA_ROOT"],Path(directory)/"VisaBrowser")
    with ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=directory)) as server:
        Thread(target=server.serve_forever,daemon=True).start()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            print(browser.version)
            exercise(browser,f"http://127.0.0.1:{server.server_port}/")
            browser.close()
        server.shutdown()
