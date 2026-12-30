"""Issue 1: verify the local Streamlit foundation without an API key."""
from pathlib import Path
import tomllib

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


def test_home_renders_without_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    app = AppTest.from_file(str(ROOT / "app.py")).run()
    assert not app.exception
    assert app.title[0].value == "SYNTECHRA WorkSmart"


@pytest.mark.parametrize("page", sorted((ROOT / "pages").glob("*.py")), ids=lambda p: p.stem)
def test_all_pages_render_before_upload(page):
    app = AppTest.from_file(str(page)).run()
    assert not app.exception
    assert app.title


def test_sample_loads_in_upload_page():
    app = AppTest.from_file(str(ROOT / "pages" / "1_Upload.py")).run()
    app.button[0].click().run()
    assert not app.exception
    assert len(app.session_state["df"]) == 300


def test_local_configuration():
    config = tomllib.loads((ROOT / ".streamlit" / "config.toml").read_text())
    assert config["server"]["address"] == "127.0.0.1"
    assert config["server"]["maxUploadSize"] == 10
    assert config["browser"]["gatherUsageStats"] is False
    assert (ROOT / ".env.example").read_text().splitlines()[-1] == "ANTHROPIC_API_KEY="
