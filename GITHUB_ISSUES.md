# SYNTECHRA WorkSmart: GitHub issues backlog

Create these issues in order. Milestones: M1 Foundation & workflow (1–7); M2 Dashboard (8–10); M3 AI & reporting (11–14); M4 Training, testing & pilot (15–18).

## Issue #1: Initialize Streamlit repository
**Labels:** `phase:foundation`, `priority:P0`
**Milestone:** M1
**Depends on:** None
**Description:** Create app.py, src/, pages/, tests/, docs/, sample_data/, requirements.txt, .gitignore and .env.example.
**Acceptance criteria:** App launches locally; README setup works; secrets ignored.
- [x] Implement (local)
- [x] Add tests or verification evidence (local)
- [x] Update documentation (local)

**Publication status:** Source tree and CI verified on public GitHub main at commit `78ec44f`; see [foundation verification](docs/ISSUE_1_VERIFICATION.md).

## Issue #2: Create synthetic data and data dictionary
**Labels:** `phase:foundation`, `priority:P0`
**Milestone:** M1
**Depends on:** None
**Description:** Provide reproducible UGX sample transactions with documented defects and expected test cases.
**Acceptance criteria:** CSV has 300 rows, contains missing dates, invalid amounts, duplicate IDs and inconsistent categories; no real personal data.
- [x] Implement (local)
- [x] Add tests or verification evidence (local)
- [x] Update documentation (local)

**Publication status:** Published at v2 (commit 10ee8da); GitHub Actions passed. See [Issue 2 verification](docs/ISSUE_2_VERIFICATION.md).

## Issue #3: Upload and preview CSV/XLSX
**Labels:** `phase:ingestion`, `priority:P0`
**Milestone:** M1
**Depends on:** #1
**Description:** Limit uploads to 10 MB; validate extension/content; select Excel sheet; show preview.
**Acceptance criteria:** Valid files load; corrupt, oversized and unsupported files fail gracefully.
- [x] Implement (local)
- [x] Add tests or verification evidence (local; mocked Claude provider where applicable)
- [x] Update documentation (local)

**Evidence:** [v3 milestone verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

## Issue #4: Map transaction fields
**Labels:** `phase:ingestion`, `priority:P0`
**Milestone:** M1
**Depends on:** #3
**Description:** UI maps transaction_id, date, type, category, amount, description, currency.
**Acceptance criteria:** Alternate column names can be mapped; required fields enforced.
- [x] Implement (local)
- [x] Add tests or verification evidence (local; mocked Claude provider where applicable)
- [x] Update documentation (local)

**Evidence:** [v3 milestone verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

## Issue #5: Implement data-quality engine
**Labels:** `phase:quality`, `priority:P0`
**Milestone:** M1
**Depends on:** #4
**Description:** Detect missing required fields, invalid dates, nonnumeric amounts, duplicates and category inconsistencies.
**Acceptance criteria:** Counts and row references match fixture expectations; tests cover each defect.
- [x] Implement (local)
- [x] Add tests or verification evidence (local; mocked Claude provider where applicable)
- [x] Update documentation (local)

**Evidence:** [v3 milestone verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

## Issue #6: Build non-destructive cleaning review
**Labels:** `phase:quality`, `priority:P0`
**Milestone:** M1
**Depends on:** #5
**Description:** Preview proposed fixes and allow explicit approval; retain original bytes.
**Acceptance criteria:** No silent deletion or fabricated values; export reflects only approved changes.
- [x] Implement (local)
- [x] Add tests or verification evidence (local; mocked Claude provider where applicable)
- [x] Update documentation (local)

**Evidence:** [v3 milestone verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

## Issue #7: Export cleaned CSV/XLSX
**Labels:** `phase:quality`, `priority:P0`
**Milestone:** M1
**Depends on:** #6
**Description:** Provide cleaned file and issue log.
**Acceptance criteria:** Downloaded data matches approved changes; original preserved.
- [x] Implement (local)
- [x] Add tests or verification evidence (local; mocked Claude provider where applicable)
- [x] Update documentation (local)

**Evidence:** [v3 milestone verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

## Issue #8: Define metrics and currency rules
**Labels:** `phase:analytics`, `priority:P0`
**Milestone:** M2
**Depends on:** #5
**Description:** Compute income, expenses, net movement and counts from validated data; exclude invalid records and separate currencies.
**Acceptance criteria:** Unit tests cover signs, date boundaries, missing values, mixed currencies.
- [x] Implement (local)
- [x] Add tests or verification evidence (local; mocked Claude provider where applicable)
- [x] Update documentation (local)

**Evidence:** [v3 milestone verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

## Issue #9: Build interactive dashboard
**Labels:** `phase:analytics`, `priority:P0`
**Milestone:** M2
**Depends on:** #8
**Description:** KPIs and Plotly monthly trends, category expenses, transaction volume; date/category filters.
**Acceptance criteria:** Visual totals reconcile with filtered records.
- [x] Implement (local)
- [x] Add tests or verification evidence (local; mocked Claude provider where applicable)
- [x] Update documentation (local)

**Evidence:** [v3 milestone verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

## Issue #10: Implement task time tracker
**Labels:** `phase:productivity`, `priority:P0`
**Milestone:** M2
**Depends on:** #1
**Description:** Capture manual and assisted durations, task name, date and notes; calculate difference and percentage.
**Acceptance criteria:** Zero manual duration shows N/A; negative savings retained; no invented timings.
- [x] Implement (local)
- [x] Add tests or verification evidence (local; mocked Claude provider where applicable)
- [x] Update documentation (local)

**Evidence:** [v3 milestone verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

## Issue #11: Integrate Claude for narrative summaries
**Labels:** `phase:ai`, `priority:P1`
**Milestone:** M3
**Depends on:** #8
**Description:** Use Anthropic SDK and environment secrets; send aggregated metrics only by default.
**Acceptance criteria:** API errors handled; no raw transactions transmitted by default.
- [x] Implement (local)
- [x] Add tests or verification evidence (local; mocked Claude provider where applicable)
- [x] Update documentation (local)

**Evidence:** [v3 milestone verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

## Issue #12: Add narrative verification safeguards
**Labels:** `phase:ai`, `priority:P1`
**Milestone:** M3
**Depends on:** #11
**Description:** Show input metrics, label AI text, flag unsupported causal claims; user reviews before PDF export.
**Acceptance criteria:** Narratives cannot overwrite deterministic calculations; review step visible.
- [x] Implement (local)
- [x] Add tests or verification evidence (local; mocked Claude provider where applicable)
- [x] Update documentation (local)

**Evidence:** [v3 milestone verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

## Issue #13: Generate downloadable PDF report
**Labels:** `phase:reporting`, `priority:P0`
**Milestone:** M3
**Depends on:** #9
**Description:** Include period, currency, metrics, charts, quality notes, optional reviewed AI narrative and methodology.
**Acceptance criteria:** PDF values reconcile with dashboard; report works with AI disabled.
- [x] Implement (local)
- [x] Add tests or verification evidence (local; mocked Claude provider where applicable)
- [x] Update documentation (local)

**Evidence:** [v3 milestone verification](docs/STAGES_3_TO_AI_VERIFICATION.md).

## Issue #14: Save and reopen analysis runs
**Labels:** `phase:persistence`, `priority:P1`
**Milestone:** M3
**Depends on:** #8
**Description:** SQLite metadata, timestamps, metrics, quality counts, task timing; local single-user MVP.
**Acceptance criteria:** Saved run can be reopened; raw data retention disclosed.
- [ ] Implement
- [ ] Add tests or verification evidence
- [ ] Update documentation

## Issue #15: Write guided tutorial and sample exercise
**Labels:** `phase:training`, `priority:P1`
**Milestone:** M4
**Depends on:** #13
**Description:** Six modules: upload, mapping, cleaning, dashboards, Claude, reports/time tracking; add answer key.
**Acceptance criteria:** New tester can complete exercise without developer assistance.
- [ ] Implement
- [ ] Add tests or verification evidence
- [ ] Update documentation

## Issue #16: Automate regression and edge-case tests
**Labels:** `phase:testing`, `priority:P0`
**Milestone:** M4
**Depends on:** #5
**Description:** pytest for ingestion, mapping, quality, metrics, tracker, AI failure and PDF.
**Acceptance criteria:** Tests pass; no crash on empty/corrupt data.
- [ ] Implement
- [ ] Add tests or verification evidence
- [ ] Update documentation

## Issue #17: Run three-user usability pilot
**Labels:** `phase:pilot`, `priority:P1`
**Milestone:** M4
**Depends on:** #15
**Description:** Give 3 testers same synthetic task; record manual/assisted times, accuracy, completion and feedback.
**Acceptance criteria:** Results documented honestly; consent obtained; limitations listed.
- [ ] Implement
- [ ] Add tests or verification evidence
- [ ] Update documentation

## Issue #18: Publish demonstration and portfolio evidence
**Labels:** `phase:release`, `priority:P1`
**Milestone:** M4
**Depends on:** #17
**Description:** README, screenshots, demo video, architecture, sample data, test results, contribution statement.
**Acceptance criteria:** Repo has reproducible demo and no committed secrets.
- [ ] Implement
- [ ] Add tests or verification evidence
- [ ] Update documentation
