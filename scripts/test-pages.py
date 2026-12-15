"""Read-only smoke test against the release artifact or GitHub Pages."""
import json
import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
version = "v" + json.loads((root/"package.json").read_text())["version"]
data_version = json.loads((root/"data/index.json").read_text())["dataVersion"]
public = "https://kchorst.github.io/Travel-Prep/"
base = os.getenv("PREVIEW_URL", public)

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    print("Chromium", browser.version, base)
    # Wait for both the shell and matching index before populating a fresh cache.
    request = pw.request.new_context()
    for attempt in range(24):
        try:
            html = request.get(base,headers={"Cache-Control":"no-cache"},timeout=12000)
            index = request.get(base+"data/index.json",timeout=12000)
            if html.ok and index.ok and (">"+version+"</span>") in html.text() and index.json()["dataVersion"] == data_version:
                break
        except Exception as error:
            print("Waiting for Pages",str(error)[:120])
        time.sleep(5)
    else:
        raise RuntimeError("Matching shell and index did not reach Pages")
    print("Matched", version, data_version)
    page = browser.new_page(viewport={"width":375,"height":820})
    errors = []
    page.on("pageerror",lambda e: errors.append(str(e)))
    expect.set_options(timeout=20000)
    page.goto(base+"#country=HR")
    expect(page.locator("#app-version")).to_have_text(version)
    expect(page.locator("#destination-select option")).to_have_count(275)
    expect(page.locator("#destination-view h2").first).to_have_text("Croatia")
    page.locator("[data-record]").press("Enter")
    expect(page.locator("[data-evidence] a:focus")).to_be_visible()
    visa = page.locator(".visa-link").get_attribute("href")
    assert visa == "https://kchorst.github.io/VisaBrowser/#country=HR"
    if base == public:
        other = browser.new_page()
        other.goto(visa)
        expect(other.locator("main")).to_contain_text("Croatia")
        other.close()
        print("Live VisaBrowser opened Croatia")
    page.click("#download-all-profiles")
    expect(page.locator("#offline-download-status")).to_contain_text("Saved all 196 profiles",timeout=90000)
    print("Croatia, 275 options, evidence and offline download passed")
    page.context.set_offline(True)
    for code, name, count in [("AS","American Samoa",2),("JP","Japan",2),("HR","Croatia",1)]:
        page.goto(base+"#country="+code)
        page.reload()
        expect(page.locator("#destination-view h2").first).to_have_text(name)
        expect(page.locator("[data-record]")).to_have_count(count)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        print("Offline reload passed",name)
    assert not errors,errors
    browser.close()
