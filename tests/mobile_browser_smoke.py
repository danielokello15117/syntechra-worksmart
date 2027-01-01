"""Real Chromium responsive smoke test. Run separately from pytest.

    python -m pip install 'playwright>=1.51,<2'
    python -m playwright install chromium
    python tests/mobile_browser_smoke.py

Uses only the local Streamlit server and the bundled fictional data.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = "http://127.0.0.1:8765"
SIZES = [(320, 700, 1), (390, 844, 2), (768, 1024, 2), (1440, 900, 4)]
EXPECTED = ["93,240,000", "119,989,000", "-26,749,000", "278"]


def wait_for_server():
    for _ in range(60):
        try:
            with urlopen(URL + "/_stcore/health", timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(1)
    raise RuntimeError("Streamlit did not start")


def assert_layout(page, width, columns_per_row):
    # Streamlit can briefly retain hidden chart nodes and detach old nodes
    # while rerunning. Capture only a complete rendered snapshot, atomically.
    dimensions = page.wait_for_function("""() => {
      const rect = node => {
        const r = node.getBoundingClientRect();
        return {left:r.left,right:r.right,top:r.top,width:r.width};
      };
      const main = document.querySelector('[data-testid="stMain"]');
      const metrics = [...document.querySelectorAll('[data-testid="stMetric"]')];
      const charts = [...document.querySelectorAll('.js-plotly-plot')].filter(
        x => x.getBoundingClientRect().width > 0 &&
             x.getBoundingClientRect().height > 0 &&
             getComputedStyle(x).visibility !== 'hidden');
      const values = [...document.querySelectorAll('[data-testid="stMetricValue"]')]
        .map(x => x.innerText);
      if (!main || metrics.length !== 4 || charts.length !== 4 ||
          !charts.every(x => x.querySelector('.main-svg')) ||
          JSON.stringify(values) !== JSON.stringify(["93,240,000", "119,989,000", "-26,749,000", "278"]))
        return false;
      return {viewport:innerWidth,main:rect(main),
        scroll:main.scrollWidth,client:main.clientWidth,
        body:document.documentElement.scrollWidth,
        metrics:metrics.map(rect),charts:charts.map(rect),values};
    }""", timeout=60_000).json_value()
    assert dimensions["viewport"] == width, dimensions
    assert dimensions["body"] <= width + 2, dimensions
    assert dimensions["scroll"] <= dimensions["client"] + 2, dimensions
    assert len(dimensions["charts"]) == 4, dimensions
    for box in dimensions["metrics"] + dimensions["charts"]:
        assert box["width"] > 0 and box["left"] >= -2 and box["right"] <= width + 2, dimensions
    first_top = dimensions["metrics"][0]["top"]
    assert sum(abs(box["top"] - first_top) < 3 for box in dimensions["metrics"]) == columns_per_row, dimensions
    if width <= 900:
        for previous, chart in zip(dimensions["charts"], dimensions["charts"][1:]):
            assert chart["top"] > previous["top"], dimensions
    assert dimensions["values"] == EXPECTED, dimensions
    assert page.get_by_test_id("stException").count() == 0


def run_viewport(browser, width, height, columns_per_row):
    context = browser.new_context(
        viewport={"width": width, "height": height}, device_scale_factor=1,
        is_mobile=width <= 640, has_touch=width <= 640,
    )
    page = context.new_page()
    page.set_default_timeout(60_000)
    try:
        page.goto(URL)
        page.get_by_role("button", name="Load bundled synthetic sample").wait_for()
        # Auto sidebar should not cover the phone's first-run content.
        if width <= 640:
            page.get_by_role("button", name="Expand sidebar").wait_for()
            page.get_by_role("button", name="Workspace menu").wait_for()
            page.get_by_role("button", name="Workspace menu").click()
            page.get_by_role("link", name="Account access", exact=True).last.wait_for()
            page.get_by_role("button", name="Workspace menu").click()
        page.get_by_role("button", name="Load bundled synthetic sample").click()
        page.get_by_text(EXPECTED[0], exact=True).wait_for()
        assert_layout(page, width, columns_per_row)
        page.get_by_role("link", name="Open financial dashboard").click()
        page.get_by_role("heading", name="Financial dashboard", exact=True).wait_for()
        assert_layout(page, width, columns_per_row)
        page.get_by_role("button", name="Remove Supplies", exact=True).click()
        page.get_by_role("button", name="Apply filters").click()
        expect(page.get_by_test_id("stMetricValue").nth(3)).to_have_text("240", timeout=60_000)
        page.get_by_role("button", name="Reset filters").click()
        expect(page.get_by_test_id("stMetricValue").nth(1)).to_have_text(EXPECTED[1], timeout=60_000)
        assert_layout(page, width, columns_per_row)
        # Verify native navigation and all primary pages after the sample loads.
        # The compact menu remains accessible when the sidebar is collapsed.
        if width >= 1001:
            page.get_by_role("button", name="Collapse sidebar").click()
            page.get_by_role("button", name="Workspace menu").wait_for()
            page.get_by_role("button", name="Expand sidebar").click()
        # Verify the native navigation opens on a phone and PDF still works.
        expand = page.get_by_role("button", name="Expand sidebar")
        if expand.is_visible():
            expand.click()
        page.get_by_test_id("stSidebar").get_by_role("link", name="PDF report", exact=True).click()
        page.get_by_role("heading", name="Export financial PDF report").wait_for()
        collapse = page.get_by_role("button", name="Collapse sidebar")
        if width <= 640 and collapse.is_visible():
            collapse.click()
        page.get_by_role("button", name="Generate PDF", exact=True).click()
        page.get_by_role("button", name="Download PDF report").wait_for()
        assert page.get_by_test_id("stException").count() == 0
        print(f"PASS {width}×{height}: {columns_per_row} KPI(s) per row; charts, filters, navigation, PDF", flush=True)
    finally:
        context.close()


def main():
    with tempfile.TemporaryFile(mode="w+t") as log:
        server = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", "8765",
             "--server.address", "127.0.0.1", "--server.headless", "true"],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
        )
        try:
            wait_for_server()
            with sync_playwright() as playwright:
                executable = os.environ.get("WORKSMART_CHROMIUM")
                browser = playwright.chromium.launch(**({"executable_path": executable} if executable else {}))
                try:
                    for size in SIZES:
                        run_viewport(browser, *size)
                finally:
                    browser.close()
        except Exception:
            log.seek(0)
            print(log.read()[-12000:], file=sys.stderr)
            raise
        finally:
            server.terminate()
            try:
                server.wait(timeout=10)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()


if __name__ == "__main__":
    main()
