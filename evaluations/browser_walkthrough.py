"""Optional Playwright smoke test. Start a fresh disposable lab first.
Running this walkthrough resets all three scenarios. Requires explicit opt-in.
"""

import os
import sys

if "--reset-test-lab" not in sys.argv:
    raise SystemExit("Use --reset-test-lab only against disposable synthetic state.")
from playwright.sync_api import sync_playwright

p = sync_playwright().start()
b = p.chromium.launch(executable_path=os.getenv("TEST_CHROMIUM"))
t = b.new_page(viewport={"width": 1440, "height": 960})
t.on("pageerror", lambda e: print("ERROR", e))
t.set_default_timeout(20000)
t.goto("http://127.0.0.1:8765/lab")
t.wait_for_selector(".hero")


def click(a):
    t.click('[data-act="' + a + '"]')
    t.wait_for_selector("#scenario:enabled")


def confirm():
    t.click("dialog button[type=submit]")
    t.wait_for_selector("#scenario:enabled")


for scenario in ["change-guardian", "cve-management", "incident-commander"]:
    t.select_option("#scenario", scenario)
    t.wait_for_selector("#scenario:enabled")
    t.click("#reset")
    confirm()
    click("tab3")
    click("compare")
    assert "All three paths reached" in t.inner_text("body")
    click("tab0")
    click("run")
    print(scenario, t.inner_text("h1"))
    click("approve")
    confirm()
    t.reload()
    t.wait_for_selector(".hero")
    click("run")
    assert "Verify the revised case" in t.inner_text("body")
    click("run")
    click("compare")
    assert "One sandbox attempt avoided" in t.inner_text("body")
    if scenario == "change-guardian":
        click("tab1")
        click("expire")
        confirm()
        click("correct")
        confirm()
        click("approve")
        confirm()
        click("tab2")
        click("custom")
        t.fill("#text", "MRN 000-00-0000")
        confirm()
        assert "[REDACTED]" in t.inner_text("body")
        click("evaluate")
        assert "8 / 8" in t.inner_text("body")
        click("tab5")
        with t.expect_download() as d:
            click("export")
        assert "000-00-0000" not in d.value.path().read_text()
        for width in [390, 1024, 1440]:
            t.set_viewport_size({"width": width, "height": 880})
            for i in range(6):
                click("tab" + str(i))
                assert t.evaluate("document.body.scrollWidth") <= width, (width, i)
    print("passed")
b.close()
p.stop()
