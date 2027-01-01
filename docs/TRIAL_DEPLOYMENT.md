# WorkSmart enterprise trial preview (v5)

## What is implemented

- Public synthetic-data demo; private upload controls require a valid trial session.
- PostgreSQL account, usage, review and access-audit tables; no transaction, upload,
  financial aggregate, report, or productivity-task fields in the control plane.
- 30-day trial from issuance (UTC, exactly 30 × 24 hours), renewal starts a new
  30-day interval. Revoke, password reset, renewal and password change invalidate
  previous sessions; checks run before each page and approximately every 15
  seconds while an authenticated browser is connected.
- Uniquely salted PBKDF2-HMAC-SHA256 password hashes (600,000 iterations), temporary
  passwords and required first-login changes, five-failure 15-minute account
  lockout, generic login failures, 30-minute inactivity timeout.
- Administrator-only account directory, usage by feature/page, active days, last
  login/activity, structured ratings/topics, and access change audit. Administrators
  cannot access trial datasets through the application. Reviews deliberately have
  no free-text field to reduce accidental confidential-data collection.
- Financial files, transformations and exports stay in the user's Streamlit
  session memory; no account or usage table stores them. No external AI calls
  for authenticated trials. A new login, logout or detected expiry clears the
  active session state. Downloaded copies cannot be revoked.
- No paid Claude API needed.

## Activate hosted trials on the free tier

1. Open https://console.neon.tech/ and create a free PostgreSQL project dedicated
   to WorkSmart. Verify the current plan and limits; do not enable paid usage.
2. Create a dedicated database and role. Use the project's Connect dialog to
   copy its PostgreSQL URL; choose a pooled connection if available. Keep the
   URL private. The application enforces TLS hostname and certificate verification
   using a system trust store, overriding weaker sslmode values.
3. In Streamlit Community Cloud, open WorkSmart > Manage app > Settings > Secrets.
   Add the following **root-level** TOML keys (replace placeholders locally).
   Do not send actual credentials via chat or commit them to GitHub.

   ```toml
   WORKSMART_DATABASE_URL = "postgresql://ROLE:PASSWORD@HOST/DATABASE?sslmode=verify-full"
   WORKSMART_ADMIN_USERNAME = "your_chosen_admin_username"
   WORKSMART_ADMIN_PASSWORD = "YOUR_UNIQUE_RANDOM_PASSWORD_AT_LEAST_16_CHARACTERS"
   ```

   Retain existing unrelated secrets. Use the provider's exact URL, with the
   connection options it provides; the driver verifies TLS even if the provider
   URL says sslmode=require. Create a unique strong admin password in a password
   manager. Save/reboot. The initial administrator is created only when no admin
   exists; changing the bootstrap secret later does not overwrite that account.
   Remove the bootstrap password secret after initial successful login and
   restart. Retain the database URL. Change the admin password in Account access
   as needed. Maintain an authorized database backup/recovery process.
4. Open https://syntechra-worksmart.streamlit.app/ > Workspace menu (or sidebar)
   > Account access. Sign in with the administrator credentials. Create one
   30-day trial and copy the generated temporary password once. Share it securely
   with that recipient, not in public.
5. Open a separate private/incognito browser window. Sign in as the trial user,
   change the temporary password, test with **fictional data only**, review the
   app and submit a structured rating. Verify the admin directory reflects
   visits and review but contains no data from the file.
6. Revoke the test account; check that its next interaction fails and the
   connected session is cleared by the heartbeat. Renew it, sign back in, and
   verify the old workspace does not return.

Without a database, only the synthetic demo is available. In case of a database
failure the app refuses new private uploads and ends authenticated sessions.

## Security and operational limits

This is an enterprise-style trial **preview**, not an independently audited
production confidential-data service. Streamlit runs computations on the hosted
server; the infrastructure operator or repository/deployment administrator with
code or server access could in principle instrument or inspect processing. The
application-level admin dashboard itself does not provide data access. This is
not end-to-end encryption or a zero-knowledge architecture. Obtain organizational
approval and independent security review before using real confidential files.
For a stronger privacy guarantee use client-side processing or isolated,
customer-controlled deployments with a separate control plane.

Account passwords are local authentication, not MFA/SSO. Free-tier service quotas,
sleeping, outages and database availability may affect response times; no SLA.
No persistent user workspace or cross-device sync; re-upload after session loss.
Browser-displayed/cached or already exported data cannot be retroactively removed.
The 15-second check is best-effort while connected, not a hard network-level
revocation promise. Structured reviews are associated with account usernames.
Before public onboarding, establish a privacy notice, consent for usage telemetry,
retention/deletion policy, backups, monitoring, incident response, rate limiting
at the edge and independent penetration testing. Avoid using real names as
trial usernames unless required.

## Offline development

Production uses PostgreSQL. For test-only local SQLite use explicit environment
variables WORKSMART_LOCAL_TEST_MODE=1 and WORKSMART_LOCAL_TEST_DB with a disposable
private database path, and provide the bootstrap secrets locally. Never set
local test mode in deployed Streamlit. No real secret should appear in source
control or screenshots. Run python -m pytest -q. Browser smoke tests:
python tests/mobile_browser_smoke.py and python tests/tenant_browser_smoke.py (require Playwright Chromium).
