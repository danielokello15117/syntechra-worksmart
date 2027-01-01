"""Regression checks for the zero-cost, reference-inspired UI refresh."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

from src.analytics import analysis_snapshot
from src.ui_components import ROOT


def test_home_can_load_demo_and_show_consistent_financial_overview():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert any(b.label == "Load bundled synthetic sample" for b in app.button)
    next(b for b in app.button if b.label == "Load bundled synthetic sample").click().run()
    assert not app.exception
    assert len(app.session_state["df"]) == 300
    expected_view, expected = analysis_snapshot(app.session_state["df"])
    assert [m.value for m in app.metric] == [
        f'{expected["income"]:,.0f}', f'{expected["expenses"]:,.0f}',
        f'{expected["net"]:,.0f}', str(expected["count"]),
    ]
    assert len(app.get("plotly_chart")) == 4
    recent = app.dataframe[0].value
    assert len(recent) == 8
    assert recent["transaction_date"].is_monotonic_decreasing
    assert set(recent["transaction_id"]) <= set(expected_view.transaction_id)


def test_dashboard_has_free_insights_and_chart_empty_state(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("WORKSMART_ENABLE_CLAUDE", raising=False)
    upload = AppTest.from_file(str(ROOT / "pages" / "1_Upload.py")).run()
    upload.button[0].click().run()
    dashboard = AppTest.from_file(str(ROOT / "pages" / "3_Dashboard.py"), default_timeout=30)
    dashboard.session_state["df"] = upload.session_state["df"]
    dashboard.run()
    assert not dashboard.exception
    assert any(s.value == "Financial insights" for s in dashboard.subheader)
    assert len(dashboard.get("plotly_chart")) == 4
    dashboard.multiselect[0].set_value([])
    next(b for b in dashboard.button if b.label == "Apply filters").click().run()
    assert not dashboard.exception
    assert dashboard.metric[3].value == "0"
    assert len(dashboard.get("plotly_chart")) == 0
    assert any("No eligible records" in i.value for i in dashboard.info)


def test_style_asset_is_local_and_has_responsive_rules():
    css = (Path(ROOT) / "assets" / "worksmart.css").read_text()
    assert "@media" in css
    assert "stMetric" in css and "stSidebar" in css
    assert "url(" not in css  # No third-party resource or font requests.


def test_theme_toggle_and_workspace_settings():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    next(b for b in app.button if b.label == "Dark mode").click().run()
    assert not app.exception
    assert app.session_state["ws_theme"] == "Dark"
    assert any(b.label == "Light mode" for b in app.button)
    next(b for b in app.button if b.label == "Load bundled synthetic sample").click().run()
    assert app.session_state["ws_theme"] == "Dark"
    assert len(app.session_state["df"]) == 300

    settings = AppTest.from_string(
        "from src.ui_components import apply_design, settings_page\napply_design()\nsettings_page()"
    ).run()
    assert not settings.exception
    settings.radio(key="_ws_appearance_choice").set_value("Dark").run()
    assert settings.session_state["ws_theme"] == "Dark"
    settings.radio(key="_ws_density_choice").set_value("Compact").run()
    assert settings.session_state["ws_density"] == "Compact"
    assert settings.session_state["ws_theme"] == "Dark"
    assert not settings.exception


def test_sidebar_headings_use_full_height_html_blocks_and_escape_section_labels():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    headings = [element.proto.body for element in app.sidebar.get("html")
                if 'class="ws-nav-label"' in element.proto.body]
    assert len(headings) == 4
    assert all('role="heading" aria-level="2"' in heading for heading in headings)
    assert any("Insights &amp; reporting" in heading for heading in headings)
    assert not any("ws-nav-label" in str(element.proto) for element in app.sidebar.get("markdown"))
    assert not app.exception
