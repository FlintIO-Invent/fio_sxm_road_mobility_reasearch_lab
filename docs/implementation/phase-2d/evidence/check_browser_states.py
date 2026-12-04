"""Verify browser states on isolated, loopback fixture servers with external traffic blocked."""

import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

parser = argparse.ArgumentParser()
parser.add_argument("connector_url")
parser.add_argument("corrupt_url")
parser.add_argument("output", type=Path)
parser.add_argument(
    "--chrome", default="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)
args = parser.parse_args()
assert all(urlsplit(url).hostname == "127.0.0.1" for url in (args.connector_url, args.corrupt_url))
args.output.mkdir(parents=True, exist_ok=True)
errors, console, result = [], set(), {}


def open_reference(browser, url):
    page = browser.new_page(viewport={"width": 1440, "height": 1050})
    page.set_default_timeout(60000)
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on(
        "console", lambda message: console.add(message.text) if message.type == "error" else None
    )
    page.route(
        "**/*",
        lambda r: r.continue_()
        if urlsplit(r.request.url).hostname in {"127.0.0.1", None}
        else r.abort(),
    )
    page.goto(url, timeout=60000)
    sidebar = page.get_by_test_id("stSidebar")
    sidebar.get_by_role("combobox").click()
    page.get_by_role("option", name="25,000 veh").click()
    main = page.get_by_test_id("stMain")
    main.get_by_text(re.compile("25,000 requested")).first.wait_for()
    return page, sidebar, main


def connector_trace(chart):
    return chart.locator(".js-plotly-plot").evaluate("""el => {
        const trace = el.data.find(row => row.name === 'Indicative connection');
        return trace && {x: Array.from(trace.x), y: Array.from(trace.y), text: Array.from(trace.text)}
    }""")


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=args.chrome, headless=True)
    page, sidebar, main = open_reference(browser, args.connector_url)
    sidebar.get_by_role("link", name="Network Improvements").click()
    main.get_by_role(
        "heading", name="Modeled delay changes for matched network concepts"
    ).wait_for()
    select = main.get_by_role("combobox", name="Connection to display")
    chart = main.get_by_test_id("stPlotlyChart")
    chart.scroll_into_view_if_needed()
    first = connector_trace(chart)
    assert first is not None
    select.click()
    options = page.get_by_role("option")
    labels = options.all_text_contents()
    assert len(labels) >= 2
    options.nth(1).click()
    main.get_by_text(re.compile("Map shows case")).first.wait_for()
    plot = chart.locator(".js-plotly-plot")
    plot.wait_for()
    page.wait_for_function(
        """before => {
      const plot = document.querySelector('[data-testid=stMain] .js-plotly-plot');
      const trace = plot?.data?.find(row => row.name === 'Indicative connection');
      return trace && (JSON.stringify(trace.x) !== JSON.stringify(before.x) ||
                       JSON.stringify(trace.y) !== JSON.stringify(before.y));
    }""",
        arg=first,
    )
    second = connector_trace(chart)
    assert second is not None and first["x"] != second["x"]
    assert len(second["x"]) == len(second["y"]) == len(second["text"])
    chart.scroll_into_view_if_needed()
    # Hide the base layer so the tooltip check targets a connector endpoint.
    chart.locator(".legend .traces").filter(has_text="Road network").click()
    point = plot.evaluate("""el => {
        const trace = el.data.find(row => row.name === 'Indicative connection');
        const box = el.getBoundingClientRect();
        const {xaxis, yaxis} = el._fullLayout;
        return [box.left + xaxis._offset + xaxis.l2p(trace.x[0]),
                box.top + yaxis._offset + yaxis.l2p(trace.y[0])];
    }""")
    page.mouse.move(*point)
    chart.locator(".hoverlayer").get_by_text(
        re.compile("Schematic straight-line distance")
    ).first.wait_for()
    page.screenshot(path=args.output / "connector-hover.png", animations="disabled")
    result["connector_selection"] = {
        "first": first,
        "second": second,
        "choices": labels,
        "hover": True,
    }

    sidebar.get_by_role("link", name="Evidence & Limitations").click()
    main.get_by_text("Analysis provenance", exact=True).click()
    main.get_by_text(re.compile("Some cases leave trips unserved")).wait_for()
    main.get_by_text(re.compile("Benefits are withheld")).wait_for()
    page.screenshot(path=args.output / "non-comparable-closure.png", animations="disabled")
    assert main.get_by_test_id("stException").count() == 0

    page, sidebar, main = open_reference(browser, args.corrupt_url)
    sidebar.get_by_role("link", name="Peak-Hour Demand").click()
    main.get_by_role("heading", name="No matched demand assessment is available").wait_for()
    main.get_by_text(re.compile("Checksum or parent reference changed")).wait_for()
    assert main.get_by_test_id("stException").count() == 0
    page.screenshot(path=args.output / "corrupt-comparison.png", animations="disabled")
    result.update(corrupt_results_controlled=True, unserved_warning=True, withheld_benefits=True)
    browser.close()
print(json.dumps({**result, "uncaught": errors, "console_errors": sorted(console)}, indent=2))
assert not errors, errors
