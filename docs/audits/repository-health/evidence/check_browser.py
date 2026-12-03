"""Capture a loopback-only Streamlit audit using the existing Chrome installation."""
from collections import Counter
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

BASE_URL = "http://127.0.0.1:18676"
chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
pages = [
    ("executive-summary", "/", "SXM Mobility Strategy Brief"),
    ("network-performance", "/island_traffic_stress_test", "Network Performance"),
    ("peak-hour-demand", "/run_demand_reduction", "Peak-Hour Demand"),
    ("network-improvements", "/run_bottleneck_bypass", "Network Improvements"),
    ("evidence-and-limitations", "/design", "Evidence & Limitations"),
]

with sync_playwright() as play:
    browser = play.chromium.launch(
        executable_path=chrome,
        headless=True,
        args=["--enable-webgl", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
    )
    case = browser.new_context(viewport={"width": 1440, "height": 1050}, device_scale_factor=1)
    page = case.new_page()
    problems = Counter()
    page.on("pageerror", lambda error: problems.update([str(error).splitlines()[0][:200]]))
    page.on("requestfailed", lambda req: problems.update([(urlsplit(req.url).hostname, req.failure)]))
    page.on("response", lambda response: problems.update([(urlsplit(response.url).hostname, response.status)]) if response.status >= 400 else None)
    path = Path("evidence")
    for name, url, label in pages:
        problems.clear()
        start = perf_counter()
        resp = page.goto(BASE_URL + url, wait_until="domcontentloaded", timeout=1120000)
        page.locator("h1").first.wait_for(timeout=1120000)
        charts = page.get_by_test_id("stPlotlyChart")
        if name != "evidence-and-limitations":
            charts.first.wait_for(timeout=120000)
        ready = perf_counter() - start
        page.wait_for_timeout(1200)
        print(name, resp.status, page.url, "heading", page.locator("h1").first.inner_text(),
              "metrics", page.get_by_test_id("stMetric").count(), "charts", charts.count(),
              "exceptions", page.get_by_test_id("stException").count(), "ready", round(ready, 3),
              "map canvas", page.locator("canvas.mapboxgl-canvas").count(), "issues", dict(problems), flush=True)
        page.screenshot(path=path / (name + ".png"), animations="disabled", timeout=15000)
        if name in {"network-performance", "network-improvements"}:
            charts.first.screenshot(path=path / (name + "-map.png"), timeout=15000)
        if name == "network-improvements":
            chooser = page.get_by_test_id("stSelectbox").first
            before = chooser.inner_text()
            chooser.locator("[role=combobox]").click()
            options = page.get_by_role("option")
            options.nth(1).click(timeout=4000)
            page.wait_for_timeout(750)
            print("connector choice changed", before != chooser.inner_text(), "chart present", charts.count(), flush=True)

    mobile = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
    mobile.goto(BASE_URL)
    mobile.locator("h1").first.wait_for(timeout=1120000)
    print("mobile viewport and body scroll width", mobile.evaluate("[innerWidth, document.body.scrollWidth]"),
          "menu toggles", mobile.get_by_test_id("stSidebarCollapsedControl").count(), flush=True)
    print("mobile visible nav toggle", mobile.get_by_test_id("stSidebarCollapsedControl").count(),
          "main width", mobile.locator("section[data-testid=stMain]").evaluate("e => [e.clientWidth,e.scrollWidth]"), flush=True)
    mobile.screenshot(path=path / "executive-summary-mobile.png", animations="disabled")
    browser.close()
