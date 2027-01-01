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
        return {left:r.left,right:r.right,top:r.top,bottom:r.bottom,width:r.width};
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
      const toolbar=document.querySelector('.st-key-ws_topbar');
      const heading=document.querySelector('.st-key-ws_page_heading');
      return {viewport:innerWidth,main:rect(main),toolbar:toolbar&&rect(toolbar),heading:heading&&rect(heading),
        scroll:main.scrollWidth,client:main.clientWidth,
        body:document.documentElement.scrollWidth,
        metrics:metrics.map(rect),charts:charts.map(rect),values};
    }""", timeout=60_000).json_value()
    assert dimensions["viewport"] == width, dimensions
    assert dimensions["toolbar"] and 0 <= dimensions["toolbar"]["top"] <= 70, dimensions
    assert dimensions["heading"] and dimensions["heading"]["top"] <= 170, dimensions
    assert -2 <= dimensions["heading"]["top"] - dimensions["toolbar"]["bottom"] <= 28, dimensions
    assert dimensions["body"] <= width + 2, dimensions
    assert dimensions["scroll"] <= dimensions["client"] + 2, dimensions
    assert len(dimensions["charts"]) == 4, dimensions
    for box in dimensions["metrics"] + dimensions["charts"]:
        assert box["width"] > 0 and box["left"] >= -2 and box["right"] <= width + 2, dimensions
    boxes = dimensions["metrics"] + dimensions["charts"]
    for index, a in enumerate(boxes):
        for b in boxes[index + 1:]:
            # More than two pixels of intersection in both axes means
            # distinct dashboard cards overlap rather than sit side by side.
            assert min(a["right"], b["right"]) - max(a["left"], b["left"]) <= 2 or min(a["bottom"], b["bottom"]) - max(a["top"], b["top"]) <= 2, dimensions
    first_top = dimensions["metrics"][0]["top"]
    assert sum(abs(box["top"] - first_top) < 3 for box in dimensions["metrics"]) == columns_per_row, dimensions
    if width <= 900:
        for previous, chart in zip(dimensions["charts"], dimensions["charts"][1:]):
            assert chart["top"] > previous["top"], dimensions
    assert dimensions["values"] == EXPECTED, dimensions
    assert page.get_by_test_id("stException").count() == 0


def assert_sidebar_geometry(page, *, hover=False):
    """Regression for headings hidden by the first active/hovered nav row."""
    sidebar = page.get_by_test_id("stSidebar")
    labels = sidebar.locator(".ws-nav-label")
    expect(sidebar).to_have_attribute("data-collapsed", "false")
    expect(labels.first).to_be_visible()
    # Check the expanded sidebar rather than a partially collapsed frame.
    # CSS disables native width animation so the minimum must be immediately
    # usable on opening, including the narrowest supported phone viewport.
    page.wait_for_function("""() => {
      const sidebar=document.querySelector('[data-testid="stSidebar"][data-collapsed="false"]');
      return sidebar && sidebar.getBoundingClientRect().width >= Math.min(240, innerWidth * .9) - 1;
    }""")
    # Check all groups, including headings at the end of the scrollable sidebar.
    rows = sidebar.locator(".ws-nav-label, [data-testid=stPageLink] a")
    boxes = rows.evaluate_all("""nodes => nodes.map(node => {
        const r = node.getBoundingClientRect();
        return {text:node.textContent, top:r.top, bottom:r.bottom, width:r.width, height:r.height};
    })""")
    # Layout measurements are independent of whether a row is currently scrolled off screen.
    assert len(boxes) >= 2, boxes
    for item in boxes:
        assert item["height"] > 0 and item["width"] >= 140, boxes
    for before, after in zip(boxes, boxes[1:]):
        assert before["bottom"] <= after["top"] + 1, (before, after)
    # A paint-only overlay can leave geometry unchanged: make the heading visible
    # and verify a point within it still hits the heading when the first link is hovered.
    if hover:
        for heading in labels.all():
            heading.scroll_into_view_if_needed()
            heading_text = heading.inner_text()
            # The label and link live in one explicit keyed group container.
            group = heading.locator("xpath=ancestor::*[contains(@class,'st-key-ws_nav_group_')][1]")
            first = group.get_by_role("link").first
            first.hover()
            assert heading.evaluate("""node => {
                const r = node.getBoundingClientRect();
                return node.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
            }"""), heading_text
    print("PASS: sidebar section titles and navigation rows do not intersect", flush=True)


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
        page.get_by_text("Analysis filters", exact=True).click()
        page.get_by_role("button", name="Remove Supplies", exact=True).click()
        page.get_by_role("button", name="Apply filters").click()
        expect(page.get_by_test_id("stMetricValue").nth(3)).to_have_text("240", timeout=60_000)
        if not page.get_by_role("button", name="Reset filters").is_visible():
            page.get_by_text("Analysis filters", exact=True).click()
        page.get_by_role("button", name="Reset filters").click()
        expect(page.get_by_test_id("stMetricValue").nth(1)).to_have_text(EXPECTED[1], timeout=60_000)
        assert_layout(page, width, columns_per_row)
        # Hover must not move or enlarge adjacent cards or navigation rows.
        if width >= 1001:
            assert_sidebar_geometry(page, hover=True)
            nav = page.get_by_test_id("stSidebar").get_by_role("link", name="Financial dashboard", exact=True)
            neighbor = page.get_by_test_id("stSidebar").get_by_role("link", name="Financial explorer", exact=True)
            before, adjacent = nav.bounding_box(), neighbor.bounding_box()
            nav.hover()
            after, next_after = nav.bounding_box(), neighbor.bounding_box()
            assert all(abs(before[k] - after[k]) < 2 for k in ("x", "y", "width", "height")), (before, after)
            assert all(abs(adjacent[k] - next_after[k]) < 2 for k in ("x", "y", "width", "height")), (adjacent, next_after)
            assert after["y"] + after["height"] <= next_after["y"] + 1, (after, next_after)
            # A pseudo-element painted over the next link can leave its
            # bounding box unchanged, so also verify the next row remains
            # the actual hit target while hovering its neighbor.
            assert neighbor.evaluate("""node => {
                const r = node.getBoundingClientRect();
                return node.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
            }""")
        page.get_by_role("button", name="Dark mode", exact=True).click()
        expect(page.get_by_role("button", name="Light mode", exact=True)).to_be_visible()
        page.wait_for_function("getComputedStyle(document.querySelector('[data-testid=stMain]')).backgroundColor === 'rgb(17, 30, 48)'")
        assert_layout(page, width, columns_per_row)
        if width >= 1001:
            assert_sidebar_geometry(page, hover=True)
            page.get_by_test_id("stSidebar").get_by_role("link", name="Settings", exact=True).click()
            page.get_by_role("heading", name="Settings", exact=True).wait_for()
            page.get_by_text("Compact", exact=True).click()
            page.wait_for_function("getComputedStyle(document.documentElement).getPropertyValue('--ws-gap').trim() === '.52rem'")
            page.get_by_text("Light", exact=True).click()
            page.wait_for_function("getComputedStyle(document.querySelector('[data-testid=stMain]')).backgroundColor === 'rgb(242, 245, 249)'")
            assert_sidebar_geometry(page, hover=True)
            # Check every guest page, including each group's first active link.
            for link, heading in (
                ("Home", "SYNTECHRA WorkSmart"),
                ("Upload", "Upload & map transactions"),
                ("Data quality", "Data quality"),
                ("Review and clean", "Review and clean data"),
                ("Financial explorer", "Financial explorer"),
                ("Claude narrative", "Claude narrative"),
                ("Productivity tracker", "Productivity tracker"),
                ("Account access", "Account access"),
            ):
                page.get_by_test_id("stSidebar").get_by_role("link", name=link, exact=True).click()
                page.get_by_role("heading", name=heading, exact=True, level=1).wait_for()
                assert_sidebar_geometry(page, hover=True)
                assert page.get_by_test_id("stException").count() == 0, link
                dims = page.evaluate("""() => {
                    const m = document.querySelector('[data-testid=stMain]');
                    return [document.documentElement.scrollWidth,innerWidth,m.scrollWidth,m.clientWidth];
                }""")
                assert dims[0] <= dims[1] + 2 and dims[2] <= dims[3] + 2, (link, dims)
            page.get_by_test_id("stSidebar").get_by_role("link", name="Financial dashboard", exact=True).click()
            page.get_by_role("heading", name="Financial dashboard", exact=True).wait_for()
            assert_layout(page, width, columns_per_row)
        else:
            page.get_by_role("button", name="Light mode", exact=True).click()
            expect(page.get_by_role("button", name="Dark mode", exact=True)).to_be_visible()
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
        assert_sidebar_geometry(page, hover=width >= 1001)
        page.get_by_test_id("stSidebar").get_by_role("link", name="PDF report", exact=True).click()
        page.get_by_role("heading", name="Export financial PDF report").wait_for()
        collapse = page.get_by_role("button", name="Collapse sidebar")
        if width <= 640 and collapse.is_visible():
            collapse.click()
        page.get_by_role("button", name="Generate PDF", exact=True).click()
        page.get_by_role("button", name="Download PDF report").wait_for()
        assert page.get_by_test_id("stException").count() == 0
        print(f"PASS {width}×{height}: {columns_per_row} KPI(s) per row; toolbar gap, card geometry, theme, filters, navigation, PDF", flush=True)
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
