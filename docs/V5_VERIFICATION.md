# v5 enterprise trial preview: local verification

Tested on January 1, 2027. All transactions, accounts, credentials and reviews in
tests were fictional and disposable. Existing v4.1 remains the live deployment
until the complete v5 branch passes remote checks and is merged.

## Results

* Python regression and access tests: 69 passed, 1 skipped with the disposable
  PostgreSQL integration service absent in that particular run. An upstream
  pytest/anyio deprecation warning remained; no test failed.
* Actual PostgreSQL 16.2 database integration: 8 access tests passed, including
  SQL dialect, initialization, authorization, expiry/renewal/revocation, password
  changes, metadata-only views, and review storage. The test explicitly uses
  isolated localhost with TLS disabled; production connections force certificate
  and hostname verification. Neon connection and credentials are not tested yet.
* Real headless Chromium responsive smoke: four viewport sizes (320×700, 390×844,
  768×1024, 1440×900), KPI arrangements, financial chart layout, filters,
  navigation, and PDF creation/export.
* Separate real Chromium contexts: trial A's temporary password required a change
  before access; two trials independently uploaded distinct fictional files.
  The administrator's dashboard displayed neither file name nor financial content;
  the admin role had no upload page. The browser visited Home, dashboard,
  explorer, quality, cleaning, narrative, PDF and productivity without
  exceptions or root-level horizontal overflow. Revocation of the connected
  trial cleared its workspace and the other trial remained authorized.

These checks are evidence of prototype behavior, not penetration testing,
production certification, physical-device coverage, or guaranteed zero-knowledge
security. Remote CI, live app deployment and free-tier PostgreSQL activation
are separate acceptance gates. See TRIAL_DEPLOYMENT.md.
