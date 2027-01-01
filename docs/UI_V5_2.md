# WorkSmart 5.2 — navigation geometry and frontend review

## Measured defect in the hosted v5 UI

On the hosted Account access page, the ACCOUNT label occupied y=487.36–505.53 pixels, while its first link began at y=492.72 pixels. The selected (or hovered) link covered 12.81 pixels of the label. The parent Streamlit Markdown container had a computed bottom margin of -16 pixels and was visibly shorter than its content. Increasing z-index would only hide the issue or let the label cover the link instead.

The v5 hotfix on GitHub repairs that wrapper's geometry without modifying backend code. This v5.2 branch incorporates the earlier v5.1 layout and permanently changes the sidebar sections to separate named containers and full-height, semantic HTML headings. It also migrates the remaining custom hero markup to HTML and aligns Streamlit's native light-theme base colors with the WorkSmart palette.

## Regression coverage

- Each heading and navigation link must occupy a positive-height box.
- Consecutive sidebar heading/link rectangles must not intersect, including on mobile and when compact density is selected.
- With the adjacent first link hovered, the section label must still be the topmost hit target.
- Desktop navigation exercises all public pages and checks document/main horizontal overflow and Streamlit exceptions.
- Existing responsive chart, metric, filter, theme, PDF, tenant isolation and revocation checks are preserved.
- The native sidebar collapse control and always-available workspace menu are retained.

Local pytest: 71 passed, 1 skipped (database integration not configured locally), 1 upstream pytest deprecation warning. Chromium is unavailable in this executor, so v5.2 browser CI must run before deploying the full redesign. The hotfix is separately subject to CI and a live visual review.

## Release hardening

Settings is a permitted trial usage event, and the authenticated browser test
exercises it without losing the session. Database initialization failures log
a fixed, non-secret category to operator logs; connection strings and raw
exceptions are not logged. TLS verification remains mandatory.
