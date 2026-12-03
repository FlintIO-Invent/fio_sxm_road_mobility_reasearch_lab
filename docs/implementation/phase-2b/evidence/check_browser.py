import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

evidence = Path(sys.argv[1])
data = evidence / (sys.argv[2] if len(sys.argv) > 2 else "research") / "processed" / "runs"
baselines = {}
for path in data.glob("baseline__*/manifest.json"):
    meta = json.loads(path.read_text())
    baselines[round(meta["total_demand_vph"])] = meta["run_name"]
full = baselines[25000]
other = baselines[18000]
names = ["Executive Summary", "Network Performance", "Peak-Hour Demand",
         "Network Improvements", "Evidence & Limitations"]

headings = [
    "How Sint Maarten moves",
    "A small number of corridors",
    "How modeled delay responds",
    "Modeled delay changes",
    "A structured basis for prioritisation",
]

with sync_playwright() as play:
    browser = play.chromium.launch(
        executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        headless=True,
        args=["--enable-webgl", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
    )
    page = browser.new_page(viewport={"width": 1440, "height": 1050})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"http://127.0.0.1:{sys.argv[3] if len(sys.argv) > 3 else 18678}/", timeout=120000)
    page.set_default_timeout(90000)
    sidebar = page.get_by_test_id("stSidebar")
    sidebar.get_by_role("combobox").wait_for()
    sidebar.get_by_role("link", name=re.compile(names[2], re.I)).click()
    page.get_by_role("heading", name="No matched demand assessment is available").wait_for()
    page.get_by_test_id("stMain").get_by_text(other, exact=True).first.wait_for()
    page.screenshot(path=evidence / "unrelated-baseline-empty.png")

    sidebar.get_by_role("combobox").click()
    page.get_by_role("option", name="25,000 veh/h").click()
    page.get_by_role("heading", name="How modeled delay responds to reduced peak-hour demand").wait_for()
    for name, heading in zip(names, headings):
        sidebar.get_by_role("link", name=re.compile(name, re.I)).click()
        main = page.get_by_test_id("stMain")
        main.get_by_role("heading", name=re.compile(heading, re.I)).wait_for()
        main.get_by_text(full, exact=True).first.wait_for()
        if name in {names[0], names[1], names[2], names[3]}:
            main.get_by_test_id("stPlotlyChart").first.wait_for()
        if name == names[4]:
            main.get_by_text("Analysis provenance", exact=True).click()
            main.get_by_test_id("stDataFrame").last.wait_for()
        assert main.get_by_test_id("stException").count() == 0, name
        slug = re.sub(r"[^a-z]+", "-", name.lower()).strip("-")
        page.screenshot(path=evidence / (slug + ".png"), animations="disabled")
        print(name, "selected", full, "charts", main.get_by_test_id("stPlotlyChart").count(), flush=True)
    assert not errors, errors
    print("No cross-baseline fallback; matching selection persisted across all five pages.", flush=True)
    browser.close()
