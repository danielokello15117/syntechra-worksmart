import sqlite3
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.access import Store, AccessError, TRIAL_SECONDS, Principal, verify_password
from src.workflow import activate_dataset
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
ADMIN_PASSWORD = "Synthetic-Administrator-Password-Only"
NEW_PASSWORD = "Synthetic-Trial-New-Password"


@pytest.fixture
def control(tmp_path):
    now = [1_800_000_000]
    path = tmp_path / "accounts.sqlite3"
    store = Store(local_path=path, clock=lambda: now[0])
    store.initialize("owner", ADMIN_PASSWORD)
    admin = store.authenticate("OWNER", ADMIN_PASSWORD)
    return store, admin, now, path


def trial(store, admin, username):
    temp = store.issue(admin, username)
    principal = store.authenticate(username, temp)
    assert store.check(principal)["must_change"]
    principal = store.change_password(principal, temp, NEW_PASSWORD)
    assert not store.check(principal)["must_change"]
    return principal


def test_trial_expiry_boundary_revoke_renew_reset(control):
    store, admin, now, _ = control
    a = trial(store, admin, "tester-a")
    assert store.check(a)["expires_at"] == now[0] + TRIAL_SECONDS
    now[0] += TRIAL_SECONDS - 1
    assert store.check(a)
    now[0] += 1
    with pytest.raises(AccessError):
        store.check(a)
    with pytest.raises(AccessError):
        store.authenticate("tester-a", NEW_PASSWORD)
    store.manage(admin, a.user_id, "renew")
    with pytest.raises(AccessError):
        store.check(a)
    a = store.authenticate("tester-a", NEW_PASSWORD)
    store.manage(admin, a.user_id, "revoke")
    with pytest.raises(AccessError):
        store.check(a)
    store.manage(admin, a.user_id, "renew")
    a = store.authenticate("tester-a", NEW_PASSWORD)
    temp = store.manage(admin, a.user_id, "reset")
    with pytest.raises(AccessError):
        store.check(a)
    with pytest.raises(AccessError):
        store.authenticate("tester-a", NEW_PASSWORD)
    assert store.check(store.authenticate("tester-a", temp))["must_change"]


def test_admin_access_metadata_only_and_review_allowlist(control):
    store, admin, _, path = control
    a = trial(store, admin, "customer-a")
    b = trial(store, admin, "customer-b")
    with pytest.raises(AccessError):
        store.overview(a)
    with pytest.raises(AccessError):
        store.issue(a, "bad-user")
    with pytest.raises(AccessError):
        store.manage(a, b.user_id, "revoke")
    with pytest.raises(AccessError):
        store.manage(admin, admin.user_id, "revoke")
    with pytest.raises(AccessError):
        store.visit(a, "CONFIDENTIAL_FILENAME.csv")
    with pytest.raises(AccessError):
        store.review(a, 5, "CONFIDENTIAL_DESCRIPTION")
    with pytest.raises(AccessError):
        store.review(a, 6, "Ease of use")
    store.visit(a, "Dashboard")
    store.visit(a, "Dashboard")
    store.visit(b, "Upload")
    store.visit(a, "Settings")
    store.review(a, 5, "Reporting")
    accounts, usage, audit = store.overview(admin)
    index = {x["username"]: x for x in accounts}
    assert index["customer-a"]["visits"] == 3
    assert index["customer-b"]["visits"] == 1
    assert index["customer-a"]["rating"] == 5 and index["customer-b"]["rating"] is None
    assert all("password_hash" not in row for row in accounts)
    assert {row["page"] for row in usage} == {"Dashboard", "Upload", "Settings"}
    assert len(audit) == 2
    assert b"CONFIDENTIAL" not in path.read_bytes()
    assert NEW_PASSWORD.encode() not in path.read_bytes()
    with sqlite3.connect(path) as db:
        hashes = [row[0] for row in db.execute("SELECT password_hash FROM ws_accounts WHERE role='trial'")]
        assert hashes[0] != hashes[1]
        assert all(verify_password(NEW_PASSWORD, h) for h in hashes)
        fields = {r[1] for table in ("ws_accounts","ws_usage","ws_reviews","ws_access_audit")
                  for r in db.execute(f"PRAGMA table_info({table})")}
        assert fields.isdisjoint({"filename","transaction_id","amount","raw","dataframe","report","description"})


def test_lockout_and_temporary_password_restrictions(control):
    store, admin, now, _ = control
    temp = store.issue(admin, "locked-user")
    for _ in range(5):
        with pytest.raises(AccessError):
            store.authenticate("locked-user", "incorrect")
    with pytest.raises(AccessError):
        store.authenticate("locked-user", temp)
    now[0] += 901
    p = store.authenticate("locked-user", temp)
    assert store.check(p)["must_change"]
    with pytest.raises(AccessError):
        store.visit(p, "Dashboard")
    with pytest.raises(AccessError):
        store.review(p, 5, "Reporting")
    with pytest.raises(AccessError):
        store.check(Principal(p.user_id, p.version+1))


def test_session_workspaces_are_independent():
    a, b = {}, {}
    raw_a, raw_b = b"A confidential example", b"B confidential example"
    activate_dataset(a, pd.DataFrame({"transaction_id":["A"]}), raw=raw_a, name="a.csv")
    activate_dataset(b, pd.DataFrame({"transaction_id":["B"]}), raw=raw_b, name="b.csv")
    a.clear()
    assert b["original_bytes"] == raw_b and b["df"].transaction_id.tolist() == ["B"]


def test_public_upload_page_has_no_file_input(monkeypatch):
    monkeypatch.delenv("WORKSMART_DATABASE_URL", raising=False)
    monkeypatch.delenv("WORKSMART_LOCAL_TEST_MODE", raising=False)
    app = AppTest.from_file(str(ROOT / "pages" / "1_Upload.py")).run()
    assert not app.exception
    assert not app.get("file_uploader")
    app.button[0].click().run()
    assert len(app.session_state["df"]) == 300


def test_postgres_connection_requires_postgres_url():
    with pytest.raises(AccessError):
        Store(url="sqlite:///accounts")


def test_postgres_control_plane_if_configured(monkeypatch):
    """CI exercises the actual PostgreSQL SQL dialect on a disposable service.
    Local service has no TLS; the production Store still forces verify-full."""
    import os
    url = os.environ.get("WORKSMART_TEST_POSTGRES_URL")
    if not url:
        pytest.skip("Disposable PostgreSQL integration service not configured")
    from urllib.parse import urlparse
    from uuid import uuid4
    import psycopg
    assert urlparse(url).hostname in {"localhost", "127.0.0.1"}, "Integration test requires a disposable localhost database"
    original_connect = psycopg.connect
    schema = "ws_test_" + uuid4().hex
    with original_connect(url) as conn:
        conn.execute(f"CREATE SCHEMA {schema}")
    def local_test_connect(*args, **kwargs):
        assert kwargs["sslmode"] == "verify-full" and kwargs["sslrootcert"] == "system"
        kwargs["sslmode"] = "disable"  # Only this disposable CI localhost service.
        kwargs.pop("sslrootcert")
        kwargs["options"] = "-c search_path=" + schema
        return original_connect(*args, **kwargs)
    monkeypatch.setattr(psycopg, "connect", local_test_connect)
    try:
        store = Store(url=url)
        store.initialize("test-owner", ADMIN_PASSWORD)
        admin = store.authenticate("test-owner", ADMIN_PASSWORD)
        user = trial(store, admin, "postgres-trial")
        store.visit(user, "Dashboard")
        store.review(user, 4, "Ease of use")
        accounts, usage, audit = store.overview(admin)
        assert accounts[0]["rating"] == 4 and usage[0]["visits"] == 1
        assert audit[0]["action"] == "issue"
        store.manage(admin, user.user_id, "revoke")
        with pytest.raises(AccessError):
            store.check(user)
    finally:
        with original_connect(url) as conn:
            conn.execute(f"DROP SCHEMA {schema} CASCADE")


def test_trial_login_ui_and_upload_permission(monkeypatch, tmp_path):
    path = tmp_path / "ui.sqlite3"
    monkeypatch.setenv("WORKSMART_LOCAL_TEST_MODE", "1")
    monkeypatch.setenv("WORKSMART_LOCAL_TEST_DB", str(path))
    monkeypatch.setenv("WORKSMART_ADMIN_USERNAME", "owner")
    monkeypatch.setenv("WORKSMART_ADMIN_PASSWORD", ADMIN_PASSWORD)
    monkeypatch.delenv("WORKSMART_DATABASE_URL", raising=False)
    store = Store(local_path=path)
    store.initialize("owner", ADMIN_PASSWORD)
    admin = store.authenticate("owner", ADMIN_PASSWORD)
    temp = store.issue(admin, "trial-abc")
    app = AppTest.from_string("from src.ui_access import access_page\naccess_page()", default_timeout=25).run()
    assert not app.exception
    app.text_input[0].input("trial-abc")
    app.text_input[1].input(temp)
    app.button[0].click().run()
    assert not app.exception and app.button[0].label == "Change password"
    app.text_input[0].input(temp)
    app.text_input[1].input(NEW_PASSWORD)
    app.text_input[2].input(NEW_PASSWORD)
    app.button[0].click().run()
    assert not app.exception and any(b.label == "Save review" for b in app.button)
    user = app.session_state["ws_principal"]
    upload = AppTest.from_file(str(ROOT / "pages/1_Upload.py")).run()
    upload.session_state["ws_principal"] = user
    upload.run()
    assert len(upload.get("file_uploader")) == 1
    admin_upload = AppTest.from_file(str(ROOT / "pages/1_Upload.py")).run()
    admin_upload.session_state["ws_principal"] = admin
    admin_upload.run()
    assert not admin_upload.get("file_uploader")
    store.manage(admin, user.user_id, "revoke")
    upload.run()
    assert not upload.get("file_uploader")


def test_database_failure_category_does_not_disclose_secrets():
    from src.ui_access import database_failure_category
    assert database_failure_category(AccessError("Set a bootstrap administrator username and a password of at least 16 characters.")) == "bootstrap_admin_configuration"
    assert database_failure_category(RuntimeError("password authentication failed for private-user: super-secret")) == "database_authentication"
    assert database_failure_category(RuntimeError("SSL certificate verify failed for private-host")) == "database_tls"
    assert database_failure_category(RuntimeError("could not translate host private-host")) == "database_connectivity"
    assert database_failure_category(RuntimeError("password=secret@hostname")) == "database_initialization"
