"""Run with Python Playwright and Chromium. Set CHROMIUM to use a system browser."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os

from playwright.sync_api import expect, sync_playwright

SOURCE = Path(__file__).resolve().parents[1]
ROOT = Path(os.getenv("PREVIEW_ROOT", SOURCE))
ROWS = {r["code"]: r for r in json.loads((SOURCE / "research/destination-index.json").read_text())["destinations"]}
INDEX = json.loads((ROOT / "data/index.json").read_text(encoding="utf-8"))
PROFILES = {item["iso"]: item for item in INDEX["destinations"]}


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_partial(page, iso):
    expect(page.locator("#destination-select")).to_have_value("limited:" + iso)
    expect(page.locator("#destination-view h2")).to_have_text(ROWS[iso]["name"])
    expect(page.locator("#destination-view")).to_contain_text("Limited coverage")
    expect(page.locator("#destination-view .coverage")).to_have_count(1)
    expect(page.locator("#profile-stages")).to_be_hidden()
    expect(page.locator("#trip-add-current")).to_be_disabled()
    expect(page.locator("#browse-mode-nearest")).to_be_disabled()
    expect(page.locator("#browse-next")).to_be_enabled()


def check_full(page, iso):
    expect(page.locator("#destination-view h2").first).to_have_text(ROWS[iso]["name"])
    expect(page.locator("#destination-select")).to_have_value(PROFILES[iso]["id"])
    expect(page.locator("#linked-destination-notice")).to_be_hidden()
    expect(page.locator("#profile-stages")).to_be_visible()


def verify_sources(page, iso):
    # Compare every original ID with the evidence rendered for this destination.
    assert page.evaluate("""code => {
      const global = code === "GLOBAL-AVIATION";
      const root = document.querySelector(global ? "#aviation-guidance" : "#destination-view");
      const expected = [
        ...(firstScanTravelAlerts.notes[code] || []).map(n => ["alerts",n]),
        ...(travelRestrictions[code] || []).map(n => ["restrictions",n])
      ];
      const nodes = [...root.querySelectorAll("[data-evidence]")];
      if (nodes.length !== expected.length) return false;
      if (!global) {
        const ids = [...root.querySelectorAll(".topic[id^=topic-]")].map(t=>t.id).sort();
        if (root.querySelector("[data-topic-count]")?.dataset.topicCount !== String(ids.length)) return false;
        const links = [...root.querySelectorAll(".topic-index button")];
        const names = links.map(b=>b.textContent);
        if (new Set(ids).size !== ids.length ||
            JSON.stringify(ids) !== JSON.stringify(links.map(b=>"topic-"+b.dataset.related).sort()) ||
            names.some((v,i)=>i && names[i-1].localeCompare(v,"en")>0)) return false;
        if (root.querySelectorAll("[data-record]").length !== ({AS:2,HR:1,JP:2}[code] || 0)) return false;
        if (root.querySelectorAll(".guide").length !== 1 ||
            document.querySelector("#first-scan-panel, #first-scan-results, #first-scan-destination")) return false;
        if (expected.some(([,n])=>n.status==="conflicting_authority_guidance") !== !!root.querySelector(".dispute")) return false;
      }
      return expected.every(([source,n]) => {
        const el = nodes.find(e => e.dataset.source === source && e.dataset.evidence === n.id);
        if (!el || !el.closest("article").textContent.includes(n.text.trim()) ||
            !el.closest("article").textContent.includes(n.scope) ||
            !el.textContent.includes(n.checked || "Check date unavailable") ||
            el.querySelector("a")?.getAttribute("href") !== n.url) return false;
        const links = [...el.querySelectorAll("a")].slice(1).map(a=>a.getAttribute("href"));
        if (JSON.stringify(links)!==JSON.stringify(n.additionalUrls || [])) return false;
        if (n.status === "conflicting_authority_guidance" &&
            !el.closest("article").textContent.includes("Conflicting guidance")) return false;
        return true;
      }) && [...root.querySelectorAll("[data-related]")].every(b =>
        document.getElementById("topic-" + b.dataset.related));
    }""", iso), iso


def priorities(page, count):
    links = page.locator("#destination-view [data-record]")
    expect(links).to_have_count(count)
    for button in links.all():
        key = button.get_attribute("data-record")
        button.press("Enter")
        record = page.locator(f'[data-evidence="{key}"] a:focus')
        expect(record).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


def exercise(browser, base, width):
    page = browser.new_page(viewport={"width": width, "height": 820}, service_workers="block")
    errors = []
    page.set_default_timeout(4500)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    picker = page.locator("#destination-select")
    page.goto(base + "#country=AS")
    check_partial(page, "AS")
    priorities(page, 2)
    expect(page.locator("#topic-DEPARTURE")).to_contain_text("TSA")
    expect(page.locator("#topic-DRIVING")).to_contain_text("Drive on the right")
    expect(page.locator("#topic-CUSTOMS")).to_contain_text("Arriving passengers")
    page.locator(".topic-index summary").press("Enter")
    jump = page.locator(".topic-index button").first
    code = jump.get_attribute("data-related")
    jump.press("Enter")
    expect(page.locator("#topic-" + code + " > summary")).to_be_focused()
    expect(page.locator(".topic-index[open]")).to_have_count(0)
    picker.select_option(PROFILES["PH"]["id"])
    check_full(page, "PH")
    page.locator(".dispute button").press("Enter")
    expect(page.locator("#topic-ARRIVAL_FORMS > summary")).to_be_focused()
    expect(page.locator("#topic-ARRIVAL_FORMS")).to_contain_text("Conflicting guidance")
    picker.select_option(PROFILES["JP"]["id"])
    check_full(page, "JP")
    priorities(page, 2)
    verify_sources(page, "JP")
    picker.select_option(PROFILES["HR"]["id"])
    check_full(page, "HR")
    priorities(page, 1)
    page.get_by_role("button", name="Arrive", exact=True).click()
    expect(page.locator("#stage-arrival24h img").first).to_be_visible()
    link = page.locator("#stage-arrival24h [data-related]").first
    target = link.get_attribute("data-related")
    link.click()
    expect(page.locator("#topic-" + target + " article").first).to_be_visible()
    page.locator("#topic-" + target + " article summary").first.click()
    expect(page.locator("#topic-" + target + " [data-evidence]").first).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("button", name="Overview", exact=True).click()
    expect(page.locator(".guide-section[open]")).to_have_count(0)
    page.click("#trip-summary")
    page.click("#trip-add-current")
    expect(page.locator("#trip-stops")).to_contain_text("Croatia")
    picker.select_option("limited:GU")
    check_partial(page, "GU")
    page.go_back()
    check_full(page, "HR")
    page.go_forward()
    check_partial(page, "GU")
    page.reload()
    check_partial(page, "GU")
    page.select_option("#destination-select", PROFILES["HR"]["id"])
    check_full(page, "HR")
    picker.select_option("limited:AS")
    check_partial(page, "AS")
    page.reload()
    check_partial(page, "AS")
    expect(page.locator("#trip-stops")).to_contain_text("Croatia")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.click("#browse-mode-trip")
    check_full(page, "HR")
    page.click("#browse-mode-nearest")
    expect(picker.locator("option")).to_have_count(len(PROFILES))
    page.click("#open-country-search")
    page.fill("#country-search-query", "turkiye")
    page.locator("#country-search-results button").filter(has_text="Turkey").click()
    check_full(page, "TR")
    page.click("#open-country-search")
    page.fill("#country-search-query", "American Samoa")
    page.locator("#country-search-results button").click()
    check_partial(page, "AS")
    page.click("#browse-next")
    expect(picker).not_to_have_value("limited:AS")
    page.click("#browse-previous")
    check_partial(page, "AS")
    picker.select_option(PROFILES["HR"]["id"])
    check_full(page, "HR")
    page.click("#country-map-details summary")
    # Dispatch a click on the actual Leaflet feature path, independent of zoom.
    page.wait_for_function("activeCountryMap && Object.values(activeCountryMap._layers).some(l => l.feature && mapFeatureIso(l.feature) === 'GU' && l.getElement())")
    page.evaluate("""() => {
      const layer = Object.values(activeCountryMap._layers).find(l => l.feature && mapFeatureIso(l.feature) === 'GU');
      layer.getElement().dispatchEvent(new MouseEvent('click', {bubbles: true}));
    }""")
    check_partial(page, "GU")
    assert page.url.endswith("#country=GU")
    if width == 375:
        expect(picker.locator("option")).to_have_count(275)
        expect(page.locator("#first-scan-destination")).to_have_count(0)
        verify_sources(page, "GLOBAL-AVIATION")
        partials = ROWS.keys() - PROFILES.keys()
        assert {"AS", "GU"} <= partials
        for iso in sorted(partials):
            picker.select_option("limited:" + iso)
            check_partial(page, iso)
            verify_sources(page, iso)
        print(len(partials), "partial selections passed")
        for iso in sorted(PROFILES):
            picker.select_option(PROFILES[iso]["id"])
            check_full(page, iso)
            verify_sources(page, iso)
        print(len(PROFILES), "full selections passed")
    page.goto(base + "#country=UNKNOWN")
    expect(page.locator("#destination-view")).to_be_empty()
    expect(page.locator("#linked-destination-notice")).to_be_visible()
    page.goto(base + "#country=US")
    check_full(page, "US")
    assert not errors, errors
    page.close()
    print(width, "passed")


def delayed(browser, base):
    page = browser.new_page(service_workers="block")
    pending = []
    page.route("**/data/regions/*.json", lambda route: pending.append(route))
    page.goto(base + "#country=HR", wait_until="domcontentloaded")
    expect(page.locator("#destination-view")).to_contain_text("Loading Croatia")
    page.select_option("#destination-select", "limited:AS")
    check_partial(page, "AS")
    assert pending
    for route in pending:
        route.continue_()
    page.wait_for_function("shardLoads.size === 0")
    check_partial(page, "AS")
    page.close()
    print("Delayed Croatia response passed")


def missing_region(browser, base):
    page = browser.new_page(service_workers="block")
    page.route("**/data/regions/*.json", lambda route: route.abort())
    page.goto(base + "#country=HR")
    expect(page.locator("#destination-view")).to_contain_text("full profile could not load")
    verify_sources(page, "HR")
    expect(page.locator("#profile-stages")).to_be_hidden()
    page.unroute("**/data/regions/*.json")
    page.reload()
    check_full(page, "HR")
    page.close()
    print("Missing region and retry passed")


def offline(browser, base, width):
    page = browser.new_page(viewport={"width": width, "height": 820})
    page.goto(base + "#country=HR")
    check_full(page, "HR")
    page.evaluate("localStorage.setItem('travelprep-data-version', 'older')")
    page.reload()
    expect(page.locator("#data-update-banner")).to_be_visible()
    page.click("#download-all-profiles")
    expect(page.locator("#offline-download-status")).to_contain_text(
        f"Saved all {len(PROFILES)} profiles", timeout=60000)
    expect(page.locator("#data-update-banner")).to_be_hidden()
    page.context.set_offline(True)
    page.goto(base + "#country=AS")
    page.reload()
    check_partial(page, "AS")
    page.select_option("#destination-select", PROFILES["HR"]["id"])
    check_full(page, "HR")
    verify_sources(page, "HR")
    priorities(page, 1)
    page.select_option("#destination-select", PROFILES["JP"]["id"])
    check_full(page, "JP")
    priorities(page, 2)
    page.close()
    print(width, "Offline switch passed")


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            for size in (375, 768, 1280):
                exercise(browser, url, size)
            delayed(browser, url)
            missing_region(browser, url)
            for size in (375, 768, 1280):
                offline(browser, url, size)
            browser.close()
        server.shutdown()
