# IPL Edge — Project Testing and Audit Report

## Scope

The final audit checked data lineage and reproducibility, analytics, Python
source, dashboard page tests, model leakage and evaluation, SQL preparation,
Power BI exports, and project documentation. It did not execute Oracle,
Power BI Desktop, GitHub, or Render.

## Test results

| Validation | Result |
| --- | --- |
| Complete automated suite: `.venv\Scripts\python.exe -m pytest -q` | **PASS — 28 passed in 36.79s (final run)** |
| Whole-project compilation: `.venv\Scripts\python.exe -m compileall -q app.py dashboard pages src tests powerbi database` | **PASS** |
| Dependency consistency: `.venv\Scripts\python.exe -m pip check` | **PASS — no broken requirements found** |
| Phase 2/3 pipeline regeneration and saved CSV comparison | **PASS — all checked rows and values matched** |
| Raw input hash comparison with Phase 2 report | **PASS — both SHA-256 values match** |
| Chronological model evaluation compared with saved results | **PASS — comparison and evaluation metadata reproduced** |
| Saved-model repeated inference | **PASS — winner unchanged; probabilities within absolute tolerance `1e-12`** |
| Oracle client availability | **Not available — `sqlplus`, `sqlldr`, and `tnsping` not found** |
| Power BI Desktop / PBIX | **Not available / not created** |

The probability tolerance accounts for insignificant floating-point
summation variation observed across repeated inference (approximately
`1e-16`). The predicted class remained the same.

## Data integrity and reconciliation

- Raw `matches.csv` SHA-256:
  `813b61f95c07978918ed4d0ed2ddf4887ec99a5df89037d54723884df9e18e10`
- Raw `deliveries.csv` SHA-256:
  `6c9d6848abb145e5158a6d2cc647f4a9729cd364a24f5729c00cc75df8042996`
- Both values match the before/after hashes recorded in the Phase 2 quality
  report. No raw file was written during the final audit.
- Cleaned output counts: matches **636**; deliveries **150,459**. Temporary
  regeneration reproduced both saved cleaned files exactly.
- Analytical output row counts and exact comparisons:
  - `batting_stats.csv`: **465**
  - `bowling_stats.csv`: **356**
  - `team_stats.csv`: **98**
  - `season_stats.csv`: **10**
  - `player_comparison.csv`: **2,197**
- Regular-innings run totals reconcile to **194,140**. The EDA cleaning report
  includes Super Over rows and therefore reports **194,313** cleaned runs;
  this is a documented difference in scope, not a conflicting value.
- Phase 3 independent checks cover batting and bowling rates, dismissal and
  not-out handling, team/season totals, highest scores, and null rate
  denominators.

## Dashboard

The existing AppTest suite covers all nine pages (the eight analytics pages
and the prediction page), page-level rendering/errors, applicable filters,
player search, CSV serialization/download controls, and a prediction
inference path. These checks passed as part of the 28-test run. This does not
claim an external browser session or production deployment.

## Machine-learning audit

- The training target is whether Team 1 won. Post-match result fields are
  excluded from model features.
- The outer test is chronological and begins **2016-04-10**; the final holdout
  contains **118** matches. The validation window is also chronological.
- Historical team and head-to-head summaries use only outcomes dated strictly
  before each prediction date; same-day outcomes are withheld.
- The model comparison and metadata reproduced when the evaluation pipeline
  was rerun. The saved model returned the same predicted winner across
  repeated and reloaded inference; probabilities matched within `1e-12`.
- Selection remains based on validation macro-F1, not final-test performance.
  Final test accuracy is lower than the always-Team-2 baseline. No test-set
  threshold tuning or metric-driven model reselection was performed.
- Probabilities are not independently calibrated. See
  `reports/ml_methodology.md` and `reports/ml_evaluation_report.md` for the
  detailed split, class distribution, model metrics, and limits.

## Oracle SQL audit

Static inspection covered the core and supporting table DDL, keys and
constraints, six SQL*Loader control files, staging and merge logic, analytical
queries, views, and validation queries. The repository test suite includes
SQLite supplementary logical checks against project outputs. SQLite testing
does not validate Oracle SQL syntax, Oracle constraints, or SQL*Loader
behavior. No Oracle client or database was available, so no Oracle execution
is claimed.

## Power BI audit

The nine CSV exports (four dimensions and five fact tables) were checked by
the Phase 7 export validation for grain-key uniqueness, duplicate rows,
foreign-key integrity, selected totals, and season coverage. The DAX inventory
was statically checked against exported table/column names. DAX was not
executed, relationships and visuals were not tested in Power BI Desktop, and
no `.pbix` file exists.

## Unresolved external validation

No Python test failures remain. The remaining validation requires tools or
services not available or not authorized in this phase: Oracle execution,
Power BI Desktop report creation and DAX execution, and deployment. The
project was not pushed to GitHub or deployed to Render.
