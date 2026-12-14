"""Run with Python Playwright and Chromium. Set CHROMIUM to use a system browser."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
import os

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
INDEX = json.loads((ROOT / "data/index.json").read_text(encoding="utf-8"))
PROFILES = {item["iso"]: item for item in INDEX["destinations"]}


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_partial(page, iso):
    expect(page.locator("#first-scan-destination")).to_have_value(iso)
    expect(page.locator("#first-scan-results")).not_to_be_empty()
    expect(page.locator("#linked-destination-notice")).to_contain_text(
        page.locator("#first-scan-destination option:checked").inner_text().split(" (")[0])
    expect(page.locator("#destination-view")).to_be_empty()
    expect(page.locator("#destination-select")).to_have_value("")
    expect(page.locator("#profile-stages")).to_be_hidden()
    for button in ["trip-add-current", "browse-previous", "browse-next"]:
        expect(page.locator("#" + button)).to_be_disabled()


def check_full(page, iso):
    expect(page.locator("#destination-view h2").first).to_have_text(PROFILES[iso]["country"])
    expect(page.locator("#destination-select")).to_have_value(PROFILES[iso]["id"])
    expect(page.locator("#linked-destination-notice")).to_be_hidden()
    expect(page.locator("#profile-stages")).to_be_visible()


def exercise(browser, base, width):
    page = browser.new_page(viewport={"width": width, "height": 820}, service_workers="block")
    errors = []
    page.set_default_timeout(4500)
    page.on("pageerror", lambda exc: errors.append(str(exc)))
    alerts = page.locator("#first-scan-destination")
    page.goto(base + "#country=AS")
    check_partial(page, "AS")
    alerts.select_option("HR")
    check_full(page, "HR")
    page.click("#trip-summary")
    page.click("#trip-add-current")
    expect(page.locator("#trip-stops")).to_contain_text("Croatia")
    alerts.select_option("GU")
    check_partial(page, "GU")
    page.go_back()
    check_full(page, "HR")
    page.go_forward()
    check_partial(page, "GU")
    page.reload()
    check_partial(page, "GU")
    page.select_option("#destination-select", PROFILES["HR"]["id"])
    check_full(page, "HR")
    expect(page.locator("#first-scan-results")).to_be_empty()
    alerts.select_option("AS")
    check_partial(page, "AS")
    page.reload()
    check_partial(page, "AS")
    expect(page.locator("#trip-stops")).to_contain_text("Croatia")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    if width == 375:
        codes = alerts.locator("option").evaluate_all("opts => opts.map(o => o.value)")
        partials = set(codes) - PROFILES.keys() - {"", "GLOBAL-AVIATION"}
        assert {"AS", "GU"} <= partials
        for iso in sorted(partials):
            alerts.select_option(iso)
            check_partial(page, iso)
        print(len(partials), "partial selections passed")
        for iso in sorted(PROFILES):
            alerts.select_option(iso)
            check_full(page, iso)
        print(len(PROFILES), "full selections passed")
    page.goto(base + "#country=UNKNOWN")
    expect(page.locator("#destination-view")).to_be_empty()
    expect(page.locator("#first-scan-results")).to_be_empty()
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
    page.click("#first-scan-panel summary")
    page.select_option("#first-scan-destination", "AS")
    check_partial(page, "AS")
    assert pending
    for route in pending:
        route.continue_()
    page.wait_for_function("shardLoads.size === 0")
    check_partial(page, "AS")
    page.close()
    print("Delayed Croatia response passed")


def offline(browser, base):
    page = browser.new_page(viewport={"width": 375, "height": 820})
    page.goto(base + "#country=HR")
    check_full(page, "HR")
    page.click("#download-all-profiles")
    expect(page.locator("#offline-download-status")).to_contain_text(
        f"Saved all {len(PROFILES)} profiles", timeout=60000)
    page.context.set_offline(True)
    page.goto(base + "#country=AS")
    page.reload()
    check_partial(page, "AS")
    page.select_option("#destination-select", PROFILES["HR"]["id"])
    check_full(page, "HR")
    page.close()
    print("Offline switch passed")


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(ROOT))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/"
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            for size in (375, 768, 1280):
                exercise(browser, url, size)
            delayed(browser, url)
            offline(browser, url)
            browser.close()
        server.shutdown()
