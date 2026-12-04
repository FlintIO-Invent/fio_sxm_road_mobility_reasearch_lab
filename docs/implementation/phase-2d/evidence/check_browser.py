"""Capture and verify the five pages from a loopback-only Chrome session."""

import argparse
import json
import re
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("url")
parser.add_argument("output", type=Path)
parser.add_argument("--before", action="store_true")
parser.add_argument(
    "--chrome", default="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)
args = parser.parse_args()
assert urlsplit(args.url).hostname == "127.0.0.1"
args.output.mkdir(parents=True, exist_ok=True)

pages = {
    "executive-summary": ("Executive Summary", "How Sint Maarten moves"),
    "network-performance": (
        "Network Performance",
        "A small number of corridors" if args.before else "Network performance and ranked",
    ),
    "peak-hour-demand": ("Peak-Hour Demand", "How modeled delay responds"),
    "network-improvements": ("Network Improvements", "Modeled delay changes"),
    "evidence-limitations": ("Evidence & Limitations", "A structured basis for prioritisation"),
}
observations, errors, console, blocked, failures = [], [], set(), set(), []


def protect(page):
    def route(request):
        host = urlsplit(request.request.url).hostname
        if host not in {"127.0.0.1", None}:
            blocked.add(host)
            request.abort()
        else:
            request.continue_()

    page.route("**/*", route)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "console", lambda message: console.add(message.text) if message.type == "error" else None
    )
    page.on(
        "response",
        lambda response: failures.append({"status": response.status, "url": response.url})
        if response.status >= 400
        else None,
    )


def open_sidebar(page):
    button = page.get_by_test_id("stExpandSidebarButton")
    if button.is_visible():
        button.click()
    sidebar = page.get_by_test_id("stSidebar")
    page.wait_for_function(
        "document.querySelector('[data-testid=stSidebar]').getBoundingClientRect().left >= 0"
    )
    return sidebar


def choose_baseline(page, value):
    open_sidebar(page).get_by_role("combobox").click()
    page.get_by_role("option", name=value).click()


def use_page(page, title):
    sidebar = open_sidebar(page)
    sidebar.get_by_role("link", name=re.compile(re.escape(title), re.I)).click()
    close = sidebar.get_by_test_id("stSidebarCollapseButton").get_by_role("button")
    if page.viewport_size["width"] < 768 and close.is_visible():
        close.click()
    return page.get_by_test_id("stMain")


def inspect_plot(chart):
    plot = chart.locator(".js-plotly-plot")
    plot.wait_for()
    return plot.evaluate("""element => element.data.map(trace => ({
        name: trace.name, type: trace.type,
        count: (trace.lon || trace.x).length,
        labels: (trace.text || []).length,
        sample: (trace.text || []).filter(Boolean).slice(0, 2),
        x: Array.from(trace.lon || trace.x).slice(0, 4)
    }))""")


flags = [
    "--enable-webgl",
    "--use-gl=angle",
    "--use-angle=swiftshader",
    "--enable-unsafe-swiftshader",
]
with sync_playwright() as playwright:
    chromium = playwright.chromium
    browser = chromium.launch(executable_path=args.chrome, headless=True, args=flags)
    browser_version = browser.version
    for width, height in ((1440, 1050), (768, 1024), (390, 844)):
        page = browser.new_page(viewport={"width": width, "height": height})
        page.set_default_timeout(45000)
        protect(page)
        page.goto(args.url, timeout=45000)
        page.get_by_role("heading", level=1).first.wait_for()
        choose_baseline(page, "25,000 veh")
        for slug, (title, heading) in pages.items():
            start = perf_counter()
            main = use_page(page, title)
            main.get_by_role("heading", name=re.compile(heading)).wait_for()
            main.get_by_text(re.compile("25,000 requested")).first.wait_for()
            assert main.get_by_test_id("stException").count() == 0
            main.evaluate("(el) => el.scrollTop = 0")
            sizes = page.evaluate("""() => ({
                document: document.documentElement.scrollWidth,
                main: document.querySelector('[data-testid=stMain]').scrollWidth,
                viewport: innerWidth
            })""")
            entry = {"width": width, "page": slug, "seconds": perf_counter() - start, **sizes}
            if not args.before:
                assert sizes["document"] <= width and sizes["main"] <= width, entry
            page.screenshot(path=args.output / f"{width}-{slug}.png", animations="disabled")

            if slug in {"network-performance", "network-improvements"}:
                chart = main.get_by_test_id("stPlotlyChart").last
                chart.scroll_into_view_if_needed()
                entry["initial_traces"] = inspect_plot(chart)
                if args.before:
                    page.screenshot(
                        path=args.output / f"{width}-{slug}-map.png", animations="disabled"
                    )
                else:
                    expected = (
                        "Ranked bottleneck segments"
                        if slug == "network-performance"
                        else "Indicative connection"
                    )
                    assert [item["name"] for item in entry["initial_traces"]] == [
                        "Road network",
                        expected,
                    ]
                    assert all(
                        item["type"] == "scatter" and item["count"] == item["labels"]
                        for item in entry["initial_traces"]
                    )
                    assert chart.locator(".scatterlayer .js-line").count() >= 2
                    assert main.get_by_role("link", name="OpenStreetMap contributors").count() == 1
                    page.screenshot(
                        path=args.output / f"{width}-{slug}-local.png", animations="disabled"
                    )
                    if width == 1440:
                        # Keyboard-operate the browser's native radio control.
                        radio = main.get_by_role("radio", name="Local map")
                        radio.focus()
                        radio.press("ArrowRight")
                        chart.locator("canvas.maplibregl-canvas").wait_for()
                        entry["maplibre_traces"] = inspect_plot(chart)
                        assert all(
                            item["type"] == "scattermap" for item in entry["maplibre_traces"]
                        )
                        assert (
                            entry["maplibre_traces"][-1]["sample"]
                            == entry["initial_traces"][-1]["sample"]
                        )
                        page.screenshot(
                            path=args.output / f"{width}-{slug}-maplibre.png", animations="disabled"
                        )
            observations.append(entry)
        if not args.before:
            choose_baseline(page, "18,000 veh")
            main = use_page(page, "Peak-Hour Demand")
            main.get_by_role("heading", name="No matched demand assessment is available").wait_for()
            main.get_by_text(re.compile("18,000 requested")).first.wait_for()
            if width == 1440:
                page.screenshot(path=args.output / "unmatched-baseline.png", animations="disabled")
        page.close()
    browser.close()

    if not args.before:
        browser = chromium.launch(
            executable_path=args.chrome, headless=True, args=["--disable-webgl", "--disable-webgl2"]
        )
        page = browser.new_page(viewport={"width": 1024, "height": 850})
        protect(page)
        page.goto(args.url, timeout=45000)
        page.get_by_role("heading", level=1).first.wait_for()
        assert not page.evaluate("Boolean(document.createElement('canvas').getContext('webgl2'))")
        choose_baseline(page, "25,000 veh")
        main = use_page(page, "Network Performance")
        chart = main.get_by_test_id("stPlotlyChart").last
        chart.locator(".scatterlayer .js-line").first.wait_for(timeout=45000)
        assert all(item["type"] == "scatter" for item in inspect_plot(chart))
        chart.scroll_into_view_if_needed()
        page.screenshot(path=args.output / "webgl-disabled.png", animations="disabled")
        browser.close()
proof = dict(
    browser=browser_version,
    pages=observations,
    uncaught=errors,
    console_errors=sorted(console),
    blocked_hosts=sorted(blocked),
    http_errors=failures,
)
print(json.dumps(proof, indent=2))
if not args.before:
    assert not errors, errors
