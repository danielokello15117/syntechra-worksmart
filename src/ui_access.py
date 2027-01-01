"""Streamlit account boundary: no financial data is written to the control plane."""
from datetime import datetime, timezone
import os
import logging
import time

import pandas as pd
import streamlit as st

from src.access import AccessError, Store, REVIEW_TAGS

logger = logging.getLogger(__name__)


def setting(name):
    if os.environ.get(name):
        return os.environ[name]
    try:
        return st.secrets.get(name)
    except (FileNotFoundError, KeyError):
        return None


def database_failure_category(exc):
    """Return a fixed category, never a DSN, credential, hostname, or raw error."""
    detail = str(exc).lower()
    if isinstance(exc, AccessError):
        if "bootstrap administrator" in detail or "password of" in detail or "3–40" in detail:
            return "bootstrap_admin_configuration"
        return "database_configuration"
    state = getattr(exc, "sqlstate", None)
    if state == "42501" or "permission denied" in detail:
        return "database_permissions"
    if state == "28P01" or "password authentication failed" in detail or "authentication failed" in detail:
        return "database_authentication"
    if state == "3D000" or ("database" in detail and "does not exist" in detail):
        return "database_not_found"
    if "certificate" in detail or "ssl" in detail or "tls" in detail:
        return "database_tls"
    if "timeout" in detail or "could not translate host" in detail or "connection refused" in detail or "network is unreachable" in detail:
        return "database_connectivity"
    return "database_initialization"


@st.cache_resource(show_spinner=False)
def _initialize(url, local_path, username, _password):
    # Only configuration and schema initialization are cached, never users or records.
    try:
        store = Store(url=url, local_path=local_path)
        store.initialize(username, _password)
        return store
    except Exception as exc:
        # Never log the exception, traceback, connection string or credentials.
        logger.warning("WorkSmart account initialization failed: %s", database_failure_category(exc))
        raise


def get_store():
    url = setting("WORKSMART_DATABASE_URL")
    # Explicit opt-in for local tests; never a hosted fallback.
    path = os.environ.get("WORKSMART_LOCAL_TEST_DB") if os.environ.get("WORKSMART_LOCAL_TEST_MODE") == "1" else None
    if not url and not path:
        return None
    return _initialize(url, None if url else path, setting("WORKSMART_ADMIN_USERNAME"),
                       setting("WORKSMART_ADMIN_PASSWORD"))


def clear_workspace(principal=None):
    # Remove uploads, generated reports, filters, productivity tasks and auth widget state.
    preferences = {key: st.session_state[key] for key in ("ws_theme", "ws_density")
                   if key in st.session_state}
    st.session_state.clear()
    st.session_state.update(preferences)
    if principal is not None:
        st.session_state["ws_principal"] = principal
        st.session_state["ws_last_interaction"] = time.time()


def account_context():
    """Validate on every full rerun before any protected view executes."""
    principal = st.session_state.get("ws_principal")
    try:
        store = get_store()
        if principal:
            if not store or time.time() - st.session_state.get("ws_last_interaction", 0) > 1800:
                raise AccessError("Session expired.")
            account = store.check(principal)
            st.session_state["ws_last_interaction"] = time.time()
            return store, account
        return store, None
    except Exception:
        if principal:
            clear_workspace()
            st.session_state["ws_access_notice"] = "Account access is unavailable or your session ended. Sign in again when available."
        # Anonymous guests see the account outage on Account access, not as a
        # distracting global banner on each public analytics page.
        # Never expose database exception text or fall back to private uploads.
        return None, None


@st.fragment(run_every="15s")
def heartbeat():
    principal = st.session_state.get("ws_principal")
    if principal:
        try:
            store = get_store()
            if not store or time.time() - st.session_state.get("ws_last_interaction", 0) > 1800:
                raise AccessError("Session expired.")
            store.check(principal)
        except Exception:
            clear_workspace()
            st.session_state["ws_access_notice"] = "Your session ended. Your workspace has been cleared."
            st.rerun(scope="app")


def private_upload_allowed():
    principal = st.session_state.get("ws_principal")
    if not principal:
        return False
    try:
        store = get_store()
        row = store.check(principal) if store else None
        return bool(row and row["role"] == "trial" and not row["must_change"])
    except Exception:
        return False


def date_text(epoch):
    return datetime.fromtimestamp(epoch, tz=timezone.utc).strftime("%d %b %Y, %H:%M UTC") if epoch is not None else "—"


def record_visit(store, account, path):
    if not (store and account and account["role"] == "trial" and not account["must_change"]):
        return
    if path == "Access" or st.session_state.get("ws_last_page") == path:
        return
    try:
        store.visit(st.session_state.ws_principal, path)
        st.session_state["ws_last_page"] = path
    except Exception:
        clear_workspace()
        st.session_state["ws_access_notice"] = "Account access could not be verified. Your workspace has been cleared."
        st.rerun()


def access_page():
    from src.ui_components import page_heading
    page_heading("Account access", "Sign in with the 30-day credentials issued by SYNTECHRA.")
    st.caption("Trial accounts record sign-ins, feature visits, active days and optional structured reviews. Financial files are processed in server session memory, never stored in the account database.")
    store, account = account_context()
    if account:
        st.write(f"Signed in as **{account['username']}**")
        if account["role"] == "trial":
            st.caption(f"Trial expires: {date_text(account['expires_at'])}")
        if account["must_change"]:
            st.warning("Set your own password before using the workspace.")
        with st.form("change_password", clear_on_submit=True):
            old = st.text_input("Current password", type="password", max_chars=128)
            new = st.text_input("New password", type="password", max_chars=128)
            repeat = st.text_input("Confirm new password", type="password", max_chars=128)
            change = st.form_submit_button("Change password", type="primary")
        if change:
            try:
                if new != repeat:
                    raise AccessError("The new passwords do not match.")
                principal = store.change_password(st.session_state.ws_principal, old, new)
                clear_workspace(principal)
                st.rerun()
            except AccessError as exc:
                st.error(str(exc))
            except Exception:
                st.error("Account service unavailable.")
        if account["role"] == "trial" and not account["must_change"]:
            with st.form("trial_feedback", clear_on_submit=True):
                st.subheader("Review your experience")
                st.caption("Only a rating and predefined topic are saved. Do not submit confidential information.")
                rating = st.select_slider("Rating", options=[1, 2, 3, 4, 5], value=5)
                topic = st.selectbox("Feedback topic", REVIEW_TAGS)
                submitted = st.form_submit_button("Save review")
            if submitted:
                try:
                    store.review(st.session_state.ws_principal, rating, topic)
                    st.success("Your review was saved.")
                except Exception:
                    st.error("Review could not be saved. Please try again.")
        return
    if not store:
        st.info("Trial access is not configured or temporarily unavailable. The fictional-data demo remains available.")
        return
    with st.container(border=True, key="ws_signin"):
        with st.form("sign_in", clear_on_submit=True, border=False):
            username = st.text_input("Username", max_chars=40)
            password = st.text_input("Password", type="password", max_chars=128)
            submitted = st.form_submit_button("Sign in", type="primary", width="stretch")
        if submitted:
            now = time.monotonic()
            if now - st.session_state.get("ws_last_attempt", -1000) < 2:
                st.error("Please wait before trying again.")
                return
            st.session_state["ws_last_attempt"] = now
            try:
                principal = store.authenticate(username, password)
                clear_workspace(principal)
                st.rerun()
            except AccessError as exc:
                st.error(str(exc))
            except Exception:
                st.error("Account service unavailable.")


def admin_page():
    from src.ui_components import page_heading
    page_heading("Access management", "Trial accounts, usage, and structured feedback — never financial records.")
    store, account = account_context()
    if not store or not account or account["role"] != "admin":
        st.error("Administrator access required.")
        st.stop()
    principal = st.session_state.ws_principal
    try:
        accounts, usage, audit = store.overview(principal)
    except Exception:
        st.error("Account service unavailable.")
        st.stop()
    counts = st.columns(4)
    counts[0].metric("Trial accounts", len(accounts))
    counts[1].metric("Active", sum(a["status"] == "Active" for a in accounts))
    counts[2].metric("Expired / revoked", sum(a["status"] != "Active" for a in accounts))
    counts[3].metric("Page visits", sum(a["visits"] for a in accounts))
    st.caption("Visits count page transitions, not financial activity or time spent. All dates use UTC.")
    st.button("Refresh account metrics", key="refresh_metrics")
    st.subheader("Issue a 30-day trial")
    with st.form("issue_trial", clear_on_submit=True):
        username = st.text_input("New username", max_chars=40)
        issue = st.form_submit_button("Create trial", type="primary")
    if issue:
        try:
            password = store.issue(principal, username)
            st.success("Trial created. Copy the temporary password now; it is not stored in plaintext.")
            st.code(password)
            # Intentional one-render display only, never retained in session state.
            accounts, usage, audit = store.overview(principal)
        except AccessError as exc:
            st.error(str(exc))
        except Exception:
            st.error("Unable to create trial.")
    if accounts:
        st.subheader("Trial directory")
        display = pd.DataFrame([{ "Username": a["username"], "Status": a["status"],
            "Issued": date_text(a["created_at"]), "Expires": date_text(a["expires_at"]),
            "Last login": date_text(a["last_login"]), "Active days": a["active_days"],
            "Last active": a["last_active"], "Page visits": a["visits"],
            "Rating": a["rating"], "Feedback": a["topic"]} for a in accounts])
        st.dataframe(display, hide_index=True, width="stretch")
        with st.form("manage_trial"):
            selected = st.selectbox("Trial account", [a["id"] for a in accounts],
                                    format_func=lambda ident: next(a["username"] for a in accounts if a["id"] == ident))
            action = st.radio("Access action", ["revoke", "renew", "reset"],
                              format_func={"revoke":"Revoke access", "renew":"Renew for 30 days", "reset":"Reset password"}.get)
            confirm = st.checkbox("Confirm this action. Existing sessions will be invalidated.")
            submitted = st.form_submit_button("Apply action")
        # Form checkbox doesn't rerun until submit, so use server confirmation instead.
        if submitted and not confirm:
            st.error("Confirm the access change before submitting.")
        if submitted and confirm:
            try:
                password = store.manage(principal, selected, action)
                st.success("Access updated. Reload the page to refresh the directory.")
                if password:
                    st.code(password)
                    st.caption("Copy this temporary password now. It will not be displayed again.")
            except AccessError as exc:
                st.error(str(exc))
            except Exception:
                st.error("Unable to update access.")
    else:
        st.info("No trial accounts yet.")
    left, right = st.columns(2)
    with left, st.container(border=True):
        st.subheader("Feature usage")
        if usage:
            st.bar_chart(pd.DataFrame(usage).set_index("page")["visits"])
        else:
            st.caption("Page visits will appear when trials use the workspace.")
    with right, st.container(border=True):
        st.subheader("Trial feedback")
        rated = [a["rating"] for a in accounts if a["rating"] is not None]
        st.metric("Average rating", f"{sum(rated)/len(rated):.1f} / 5" if rated else "No reviews")
        st.caption(f"{len(rated)} structured reviews")
    st.subheader("Access audit")
    if audit:
        st.dataframe(pd.DataFrame([{**r, "created_at": date_text(r["created_at"])} for r in audit]),
                     hide_index=True, width="stretch")
    else:
        st.caption("Account creation and access changes appear here.")
