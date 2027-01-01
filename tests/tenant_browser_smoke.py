"""Browser-based isolation and revocation check using only fictional files.

Uses disposable LOCAL SQLite solely to test Streamlit session authorization.
Production PostgreSQL is separately exercised by test_access.py.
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
sys.path.insert(0, str(ROOT))
from src.access import Store

URL = "http://127.0.0.1:8868"
PASSWORD = "Fictional-Testing-Password-Only"


def main():
    with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryFile(mode="w+t") as log:
        db = Path(folder) / "test.db"
        store = Store(local_path=db)
        store.initialize("owner", PASSWORD)
        admin = store.authenticate("owner", PASSWORD)
        temp_a = store.issue(admin, "trial-a")
        temp_b = store.issue(admin, "trial-b")
        store.change_password(store.authenticate("trial-b", temp_b), temp_b, PASSWORD)
        env = {**os.environ, "WORKSMART_LOCAL_TEST_MODE": "1", "WORKSMART_LOCAL_TEST_DB": str(db),
               "WORKSMART_ADMIN_USERNAME": "owner", "WORKSMART_ADMIN_PASSWORD": PASSWORD}
        env.pop("WORKSMART_DATABASE_URL", None)
        proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", "8868",
                                 "--server.address", "127.0.0.1", "--server.headless", "true"],
                                cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(60):
                try:
                    if urlopen(URL + "/_stcore/health", timeout=1).status == 200:
                        break
                except OSError:
                    time.sleep(.5)
            else:
                raise RuntimeError("Streamlit did not start")
            with sync_playwright() as pw:
                executable = os.environ.get("WORKSMART_CHROMIUM")
                browser = pw.chromium.launch(**({"executable_path": executable} if executable else {}))

                def link(page, name):
                    page.get_by_test_id("stSidebar").get_by_role("link", name=name, exact=True).click()

                def sign_in(name, password, change=False):
                    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
                    page = ctx.new_page()
                    page.set_default_timeout(60_000)
                    page.goto(URL)
                    link(page, "Account access")
                    page.get_by_label("Username", exact=True).fill(name)
                    page.get_by_label("Password", exact=True).fill(password)
                    page.get_by_role("button", name="Sign in", exact=True).click()
                    page.get_by_text("Signed in as", exact=False).wait_for()
                    if change:
                        page.get_by_text("Set your own password before using the workspace.").wait_for()
                        assert page.get_by_test_id("stSidebar").get_by_role("link", name="Upload", exact=True).count() == 0
                        page.get_by_label("Current password", exact=True).fill(password)
                        page.get_by_label("New password", exact=True).fill(PASSWORD)
                        page.get_by_label("Confirm new password", exact=True).fill(PASSWORD)
                        page.get_by_role("button", name="Change password", exact=True).click()
                        page.get_by_role("button", name="Save review", exact=True).wait_for()
                    assert page.get_by_test_id("stDialog").count() == 0
                    return ctx, page

                def upload(page, name, amount):
                    link(page, "Upload")
                    page.get_by_test_id("stFileUploader").wait_for()
                    data = ("transaction_id,transaction_date,transaction_type,category,amount_ugx,description,currency\n"
                            f"{name},2026-01-01,income,Sales,{amount},synthetic,UGX\n")
                    page.locator("input[type=file]").set_input_files(
                        {"name": name + ".csv", "mimeType": "text/csv", "buffer": data.encode()})
                    page.get_by_role("button", name="Confirm mapping and load dataset").click()
                    page.get_by_role("heading", name="Active dataset", exact=True).wait_for()
                    expect(page.get_by_text(name + ".csv", exact=False).first).to_be_visible()

                ac, a = sign_in("trial-a", temp_a, change=True)
                bc, b = sign_in("trial-b", PASSWORD)
                oc, o = sign_in("owner", PASSWORD)
                upload(a, "A_FAKE_ISOLATION", 1400)
                upload(b, "B_FAKE_ISOLATION", 2900)
                assert "A_FAKE_ISOLATION" not in b.locator("body").inner_text()
                assert "B_FAKE_ISOLATION" not in a.locator("body").inner_text()
                link(o, "Access management")
                o.get_by_role("heading", name="Access management", exact=True).wait_for()
                assert "A_FAKE_ISOLATION" not in o.locator("body").inner_text()
                assert "B_FAKE_ISOLATION" not in o.locator("body").inner_text()
                assert o.get_by_test_id("stSidebar").get_by_role("link", name="Upload", exact=True).count() == 0
                print("PASS: two tenant sessions isolated; administrator has no upload link or dataset content", flush=True)
                a.get_by_role("button", name="Load bundled synthetic sample", exact=True).click()
                for name in ("Home", "Financial dashboard", "Financial explorer", "Data quality",
                             "Review and clean", "Claude narrative", "PDF report", "Productivity tracker", "Settings"):
                    link(a, name)
                    # A completed page render contains its heading and no exception.
                    a.get_by_test_id("stMain").get_by_role("heading", level=1).wait_for()
                    assert a.get_by_test_id("stException").count() == 0, name
                    assert a.get_by_test_id("stSidebar").get_by_role("button", name="Sign out", exact=True).count() == 1, name
                    dims = a.evaluate("""() => {
                        const m = document.querySelector('[data-testid=stMain]');
                        return [document.documentElement.scrollWidth,innerWidth,m.scrollWidth,m.clientWidth];
                    }""")
                    assert dims[0] <= dims[1] + 2 and dims[2] <= dims[3] + 2, (name, dims)
                    print("PASS: desktop layout", name, flush=True)

                row = next(x for x in store.overview(admin)[0] if x["username"] == "trial-a")
                store.manage(admin, row["id"], "revoke")
                a.get_by_text("Your session ended. Your workspace has been cleared.", exact=True).wait_for(timeout=35_000)
                assert a.get_by_test_id("stSidebar").get_by_role("button", name="Sign out", exact=True).count() == 0
                assert store.check(store.authenticate("trial-b", PASSWORD))
                print("PASS: connected revocation clears one workspace; other trial remains authorized", flush=True)
                for ctx in (ac, bc, oc):
                    ctx.close()
                browser.close()
        except Exception:
            log.seek(0)
            print(log.read()[-10000:], file=sys.stderr)
            raise
        finally:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


if __name__ == "__main__":
    main()
