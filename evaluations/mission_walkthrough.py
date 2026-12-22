import os, sys

if "--reset-test-lab" not in sys.argv:
    raise SystemExit("Requires --reset-test-lab on a disposable lab.")
from playwright.sync_api import sync_playwright

p = sync_playwright().start()
b = p.chromium.launch(executable_path=os.getenv("TEST_CHROMIUM"))
t = b.new_page(viewport={"width": 1440, "height": 980})
errors = []
t.on("pageerror", lambda e: errors.append(str(e)))
t.set_default_timeout(20000)
t.goto("http://127.0.0.1:8765")
t.wait_for_selector(".guide")


def click(a):
    t.click('[data-op="' + a + '"]')
    t.wait_for_selector("button[data-op=reset]:enabled")


def confirm():
    t.click("#submit")
    t.wait_for_selector("button[data-op=reset]:enabled")


def shot(n):
    pass


click("reset")
confirm()
shot("m1")
for a in (
    "assess",
    "recall",
    "plan",
    "override",
    "test",
    "approve",
    "transfer",
    "verify",
    "compare",
):
    click(a)
    if a == "approve":
        confirm()
        t.reload()
        t.wait_for_selector(".guide")
    if a in ["plan", "test", "transfer", "compare"]:
        shot("m" + a)
    print(a, t.inner_text("h1"), t.inner_text("#notice"))
assert "One repeat" in t.inner_text("h1")
for w in [1440, 1024, 390]:
    t.set_viewport_size({"width": w, "height": 890})
    for i in range(4):
        t.click(f'[data-tab="{i}"]')
        if i == 2 and w == 1440:
            click("evaluate")
            assert "0 false holds" in t.inner_text("body")
            shot("mcontrols")
            click("probe")
            confirm()
        if i == 1 and w == 1440:
            shot("mmemory")
        assert t.evaluate("document.body.scrollWidth") <= w, (w, i)
assert not errors, errors
b.close()
p.stop()
