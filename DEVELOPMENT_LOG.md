# Development Log

## Phase 1 — Project initialization

### Workspace inspection

- Inspected the project root before creating files; it contained no files or
  folders.
- The `python` command resolved to the Windows Store execution alias rather
  than a usable Python runtime. Configured the available Python 3.14.5 runtime
  into the project's isolated `.venv`.

### Files and folders

- Added the initial Streamlit landing page, dependency manifest, README, and
  Git ignore rules.
- Created the planned project folders for data, source modules, dashboard,
  database, reports, notebooks, Power BI, assets, and tests.

### Commands and verification

- `Get-ChildItem -Force` — confirmed the initial workspace was empty.
- `Get-Command python` / `python --version` — found the Windows Store alias;
  the VS Code Python environment integration located the usable runtime.
- `New-Item -ItemType Directory` — created the Phase 1 folder structure.
- Configured `.venv` with Python 3.14.5 and installed all packages listed in
  `requirements.txt`. The environment helper's first automatic dependency
  attempt timed out; selecting `.venv` explicitly and installing the packages
  completed successfully.
- `python -m py_compile app.py` — passed.
- `python -m pip check` — passed; no broken requirements found.
- `streamlit run app.py --server.headless true --server.address 127.0.0.1
  --server.port 8501` — started successfully on loopback.
- `curl.exe` against `http://127.0.0.1:8501/` — returned HTTP 200.
- Streamlit `AppTest` — passed; verified the landing-page title and the
  no-dataset notice rendered without app exceptions.
- Stopped the test server after verification.

### Phase status

Phase 1 is complete. No Phase 1 setup or verification issues remain.

## Phase 2 — Data cleaning and exploratory analysis

### Source inspection

- Read `Data/raw/matches.csv` and `Data/raw/deliveries.csv` using Pandas.
- Found 636 matches across 2008–2017 and 150,460 delivery records.
- Confirmed 1 exact duplicate delivery row: match 221, innings 1, over 4,
  ball 1, SR Tendulkar, 1 run. It is removed only from the cleaned delivery
  output.
- Confirmed `umpire3` is entirely null and excluded it from the cleaned match
  output without inventing values.
- Retained other missing values, including three winners for no-result matches
  and conditional dismissal/fielder values.
- Verified the Rising Pune team-name labels are season-specific in the source
  (plural in 2016, singular in 2017) and retained both labels without merging.

### Files created or updated

- `src/transformation/clean_data.py` — read-only source loading, normalization,
  exact deduplication, validation, cleaned output writing, raw-file hashing,
  and data quality report generation.
- `src/analysis/eda.py` — season, team, toss, venue, scoring, and wicket
  analysis with Matplotlib, Seaborn, and Plotly visualizations.
- `tests/test_phase2_pipeline.py` — real-dataset pipeline checks.
- `Data/processed/cleaned_matches.csv`
- `Data/processed/cleaned_deliveries.csv`
- `reports/data_quality_report.md`
- `reports/eda_report.md`
- `reports/figures/` — two PNG figures and interactive Plotly HTML charts with
  a shared local Plotly JavaScript asset.
- Updated `README.md` and the landing page status text.

### Commands and verification

- `python -m src.transformation.clean_data` — passed; matches 636 → 636,
  deliveries 150,460 → 150,459.
- `python -m src.analysis.eda` — passed; generated 10 charts and the EDA report.
- `python -m pytest -q` — 2 passed.
- Tests verified output row counts, no remaining exact duplicates, match ID
  references, core analytical-field nulls, score/extras formulas, retention of
  wide/no-ball and dismissal records, and unchanged raw-file SHA-256 hashes.
- Data quality checks found no dangling delivery references, team-pair
  mismatches, invalid winner/toss participants, score-formula errors, negative
  score components, or inconsistent dismissal-field pairs.
- Confirmed cleaned runs: 194,313 total = 183,928 batter runs + 10,385 extras.
- Confirmed 145,266 legal delivery records after cleaning; wides and no-balls
  are excluded from legal-ball counts, not removed from data.
- Raw input SHA-256 values before and after the cleaning run matched.

### Phase status

Phase 2 cleaning, validation, and EDA are complete. No original CSV files were
modified. Player analytics, dashboard expansion, ML, SQL execution, Power BI,
GitHub, and deployment work were not started.

## Phase 3 — Advanced player, team, and season analytics

### Analytics rules

- Read only the verified `Data/processed/cleaned_matches.csv` and
  `Data/processed/cleaned_deliveries.csv`.
- Excluded super-over delivery rows from standard player and team-score
  performance statistics; match participation and recorded results use the
  cleaned match table.
- Counted a batting innings when a player appeared as striker, non-striker, or
  dismissed player. This includes four source players who only appear as
  non-strikers and were dismissed before facing a delivery.
- Counted no-balls as balls faced, but excluded wides; legal bowling balls
  exclude both wides and no-balls.
- Excluded retired hurt from batter dismissals and bowler wickets. Credited
  bowler wickets only for bowled, caught, caught-and-bowled, LBW, stumped, and
  hit wicket. Byes, leg-byes, and penalty runs are not charged to bowlers.
- Used cricket over notation alongside decimal overs. Undefined rates with
  zero denominators remain null.
- Kept source team labels distinct and report ties among season leaders.

### Files created

- `src/analysis/player_metrics.py` — reusable batting, bowling, team, season,
  and player comparison calculations.
- `src/analysis/validate_player_analytics.py` — separate source-level
  recalculation and validation checks.
- `src/analysis/player_analytics.py` — output and report generation.
- `tests/test_player_analytics.py` — independent cricket-statistic checks.
- `Data/analytical/batting_stats.csv` — 465 career batter rows.
- `Data/analytical/bowling_stats.csv` — 356 career bowler rows.
- `Data/analytical/team_stats.csv` — 14 all-season and 84 team-season rows.
- `Data/analytical/season_stats.csv` — 10 season rows.
- `Data/analytical/player_comparison.csv` — 2,197 career and player-season
  comparison rows.
- `reports/kpi_definitions.md` — formulas, cricket rules, and assumptions.
- `reports/analytics_report.md` — output findings and independent validation
  results.
- Updated `README.md` with Phase 3 status and commands. No dashboard, Oracle,
  or Power BI work was started.

### Findings and validation

- Top run scorer in the supplied regular-innings data: SK Raina, 4,540 runs.
- Top bowler: SL Malinga, 154 credited wickets.
- Most recorded wins across the covered seasons: Mumbai Indians, 92.
- 2016 leading run scorer: V Kohli, 973 runs.
- 2015 team-wins leader is tied between Chennai Super Kings and Mumbai Indians
  (10 wins each); both are listed.
- Independent calculations passed for batting counts/rates, bowling
  counts/rates, best figures/hauls, team match and score metrics, season totals
  and leaders, division-by-zero handling, not-outs, and comparison keys.
- Four automated tests passed across the Phase 2 and Phase 3 pipelines.
- Python compilation and Pylance workspace diagnostics passed.

### Phase status

Phase 3 player, team, and season analytics are complete. The original source
CSVs remain unchanged. Oracle SQL, dashboard development, Power BI, machine
learning, and deployment remain out of scope and were not started.

## Phase 4 — Oracle SQL database design

### Design and loading decisions

- Prepared an Oracle 12c+ normalized schema with the seven requested tables
  (`IPL_MATCHES`, `IPL_PLAYERS`, `IPL_TEAMS`, `IPL_DELIVERIES`,
  `PLAYER_BATTING_STATS`, `PLAYER_BOWLING_STATS`, and `TEAM_SEASON_STATS`) and
  two supporting dimensions (`IPL_SEASONS`, `IPL_VENUES`).
- Added primary, foreign, unique, and check constraints, including match
  participant rules, delivery score/extras formulas, dismissal-field pairing,
  and nonnegative cricket-statistic checks.
- Kept a surrogate delivery key and SQL*Loader `RECNUM` source order. The
  cleaned data contains 8 repeated match/super-over/innings/over/ball
  coordinate groups (16 rows) with distinct details, so those coordinates
  must not be a unique key.
- Added six SQL*Loader control files and six staging tables for the cleaned
  match/delivery data and Phase 3 batting, bowling, team, and season CSVs.
  Staging controls truncate only their staging tables; normalized load
  statements use insert-only `MERGE` operations.
- Added source-reference prechecks, including validation that both delivery
  teams are among the teams recorded for that match.
- Prepared 17 analytical queries across `analysis_queries.sql` and
  `advanced_queries.sql`, five reporting views, and Oracle-side reconciliation
  queries. Standard performance totals exclude Super Overs.
- Created the ER diagram generator and `assets/ER_Diagram.png`. The diagram
  identifies table keys, relationships, and cardinalities.

### Files created

- `database/schema/create_tables.sql`
- `database/schema/constraints.sql`
- `database/schema/staging_tables.sql`
- `database/loading/matches.ctl`
- `database/loading/deliveries.ctl`
- `database/loading/batting_stats.ctl`
- `database/loading/bowling_stats.ctl`
- `database/loading/team_stats.ctl`
- `database/loading/season_stats.ctl`
- `database/queries/data_loading.sql`
- `database/queries/analysis_queries.sql`
- `database/queries/advanced_queries.sql`
- `database/queries/views.sql`
- `database/queries/validation_queries.sql`
- `database/generate_er_diagram.py`
- `assets/ER_Diagram.png`
- `reports/sql_documentation.md`
- `tests/test_phase4_sql_logic.py`

### Validation and execution

- `python database\generate_er_diagram.py` — generated the ER image; PNG
  verification passed (2977 x 1778).
- `python -m pytest -q` — 10 passed, including SQLite comparisons of career
  leaderboards, season leaders, season totals/highest innings, and independent
  batting/bowling recalculations against the actual Phase 2/3 CSV outputs.
- SQL and SQL*Loader files were reviewed for schema/field mapping consistency;
  SQL syntax, Oracle constraints, SQL*Loader behavior, and database execution
  remain unverified in an Oracle instance.
- Checked for `sqlplus`, `sqlldr`, and `tnsping`; none are available in this
  environment. No Oracle SQL or SQL*Loader script was run, and no Oracle
  execution result is claimed.
- Phase 1–3 data outputs and the original raw CSVs were only read as inputs and
  were not modified during Phase 4.

### Phase status

Phase 4 design and local logical validation are complete. An Oracle instance
and Oracle client tools are still required to validate the scripts against the
actual target database. Dashboard, machine-learning, Power BI, GitHub, and
deployment work remain out of scope pending approval for the next phase.

## Phase 5 — Professional Streamlit dashboard

### Data and implementation decisions

- Built an eight-page Streamlit application over the verified Phase 2 cleaned
  matches/deliveries and Phase 3 batting, bowling, team, season, and player
  comparison CSVs. No previous-phase data or SQL outputs were changed.
- Added allowlisted, cached CSV loading with required-column checks and clear
  page-level errors for missing or invalid inputs; no sample statistics or
  fallback data are generated.
- Kept season and team controls in shared sidebar components. Team filtering
  applies to team and match-derived views; it is not applied to career player
  rows that are not team-split.
- Built match, toss, venue, innings, over, and phase aggregations from cleaned
  source rows. Super Overs are excluded from standard delivery analytics;
  wides/no-balls are excluded from legal-ball counts. Toss win rate uses
  decided matches. The 1–6, 7–15, and 16+ over groupings and run-rate formula
  are defined in the dashboard documentation.
- Used two-column KPI rows so large values remain readable in the expanded
  sidebar layout. All page charts use Plotly and follow the dark sports theme.

### Files created or updated

- `dashboard/__init__.py`
- `dashboard/data.py` — validated cached input loading.
- `dashboard/components.py` — shared filters, KPI cards, chart styling,
  empty states, and CSV serialization/downloads.
- `dashboard/analytics.py` — match filtering, innings scores, toss/venue
  summaries, player search, and over-phase aggregations.
- `dashboard/theme.py` and `.streamlit/config.toml` — dark theme and responsive
  styling.
- `pages/overview.py`
- `pages/batting.py`
- `pages/bowling.py`
- `pages/player_comparison.py`
- `pages/team_analysis.py`
- `pages/season_analysis.py`
- `pages/venue_analysis.py`
- `pages/match_insights.py`
- `tests/test_dashboard.py` — source reconciliation, filter/search, CSV,
  and eight-page AppTest coverage.
- `reports/dashboard_documentation.md` — page guide, data sources, definitions,
  rules, and validation scope.
- Updated `app.py` with the eight-page navigation, `README.md` with current
  launch instructions/status, and `requirements.txt` to require Streamlit
  1.49+ for the supported chart-width API.

### Findings and verification

- Dashboard source coverage: 636 matches across 2008–2017 and 150,459 cleaned
  delivery rows. Career comparison rows show 495 distinct players; displayed
  all-season totals reconcile to 194,140 regular-innings runs and 6,663
  bowler-credited wickets.
- `.venv\Scripts\python.exe -m pytest -q` — 19 passed. AppTest visited all
  eight pages and checked for page exceptions, Plotly charts, and download
  buttons; additional tests cover season/team UI filters, literal player
  search, phase legal-ball/run reconciliation, toss/venue totals, and CSV
  round-tripping.
- `.venv\Scripts\python.exe -m compileall -q app.py dashboard pages` — passed.
- Pylance workspace diagnostics — no issues reported.
- Started Streamlit on loopback and confirmed `curl.exe` received HTTP 200.
  Reviewed the live overview in a browser; the dark navigation, responsive KPI
  layout, filters, and charts rendered. Stopped the temporary server after
  verification.
- Re-read the raw CSV files and computed their SHA-256 hashes; dashboard code
  only reads raw files indirectly through the prior cleaned outputs and does
  not write to `Data/raw/`.
- No Oracle database, deployment, ML, or Power BI work was done in this phase.

### Phase status

Phase 5 dashboard implementation, documentation, and local validation are
complete. Machine learning and Power BI remain unstarted; the app is not
deployed.

## Phase 6 — IPL match winner prediction

### Dataset and prediction boundary

- Inspected the project tree, Phase 2 cleaning/EDA reports, Phase 3 KPI and
  analytics reports, Phase 4 SQL documentation, Phase 5 dashboard guide, and
  prior development log before implementation.
- Used only `Data/processed/cleaned_matches.csv`: 636 rows, 17 columns, 14
  exact source team labels, 35 venues, and dates from 2008-04-18 through
  2017-05-21. The cleaned file has no exact duplicate rows or duplicate match
  IDs. Five selected pre-match categorical inputs have no missing source
  values.
- Excluded the three no-result rows from supervised target training because
  they have no winner label. They do not update historical win/head-to-head
  counts. No rows were removed to address duplicates; no raw data or
  analytical CSVs were modified.
- Defined the deployed mode as **pre-match after the toss, before the first
  ball**. Team labels, venue, toss decision/winner side, and strictly
  pre-date win/head-to-head features are used. `winner` is target/history-only,
  never a model input. Match `date` is used only for chronological ordering
  and splitting.
- Calculated historical features using matches with dates strictly before
  each row. Outcomes from matches on the same date are withheld from one
  another's features. Team labels are not alias-merged. Numeric and
  categorical imputers plus one-hot encoding are fitted inside scikit-learn
  pipelines.
- In-match prediction is explicitly **not implemented**: this page has no
  live score, innings, wickets, overs, or target inputs and does not mix
  delivery-derived live state into the pre-match model.

### Model selection and measured results

- Outer chronological holdout begins **2016-04-10**: 515 training matches
  through 2016-04-09 and 118 later test matches through 2017-05-21.
- A second chronological validation period begins 2014-04-29 and has 100
  matches. Model selection uses validation macro-F1 and then validation
  accuracy. The selected model is refit on the full outer training period for
  test scoring; only after test scoring is it refit on all 633 labeled matches
  through 2017-05-21 for the saved prediction bundle.
- Compared Logistic Regression, Decision Tree, and Random Forest. **Random
  Forest** was selected on validation: accuracy 0.5300, macro precision
  0.5277, macro recall 0.5272, macro-F1 0.5262.
- Random Forest final chronological test metrics: accuracy **0.4915**, macro
  precision **0.5163**, macro recall **0.5166**, macro-F1 **0.4914**.
  Confusion matrix (actual rows Team 2/Team 1; predicted columns Team 2/Team
  1): `[[30, 43], [17, 28]]`.
- Test class counts are 73 Team 2 wins and 45 Team 1 wins. The
  always-Team-2 baseline has 0.6186 accuracy and 0.3822 macro-F1. All trained
  models have lower test accuracy but higher macro-F1 than this baseline; the
  single holdout does not establish a robust future advantage. The Decision
  Tree had the highest final-test macro-F1 (0.5083) but was not selected using
  test results.

### Files created or updated

- `src/prediction/__init__.py`
- `src/prediction/match_winner.py` — validation, chronological features,
  leakage-safe splits, preprocessing, training, selection, and prediction
  validation.
- `src/prediction/train_match_winner.py` — training command, artifact saving,
  confusion matrix, permutation importance, and generated evaluation report.
- `pages/match_winner_prediction.py` — new pre-match prediction interface
  with distinct teams, venue, toss selections, estimates, probabilities,
  model name, and disclaimer.
- `Data/processed/model_artifacts/` — model bundle, fitted preprocessor,
  comparison CSV, evaluation metadata, confusion matrix, and feature
  importance image/CSV. These generated artifacts are covered by the existing
  processed-data ignore rule and can be recreated with the documented command.
- `reports/ml_methodology.md`
- `reports/ml_evaluation_report.md`
- `tests/test_match_winner_prediction.py` — input/data checks, manual
  historical-rate validation, future/same-day leakage tests, imputation,
  chronological model evaluation, artifacts, invalid selections, and
  prediction-page inference.
- Updated `app.py` with the ninth page; added the optional no-global-filter
  page entry pattern in `dashboard/components.py` without changing the
  existing pages' default behavior; declared `joblib` in `requirements.txt`;
  updated `README.md` and `reports/dashboard_documentation.md`.

### Commands and verification

- `.venv\Scripts\python.exe -m src.prediction.train_match_winner` — passed;
  generated all requested model artifacts and the measured evaluation report.
- `.venv\Scripts\python.exe -m pytest -q` — **28 passed**, including all eight
  original dashboard pages and the new prediction page.
- `.venv\Scripts\python.exe -m compileall -q app.py dashboard pages
  src\prediction tests\test_match_winner_prediction.py` — passed.
- `.venv\Scripts\python.exe -m pip check` — no broken requirements.
- Live Streamlit returned HTTP 200. Browser interaction rendered the new page,
  accepted the pre-match selections, and displayed the predicted team,
  selected model, probability chart, history cutoff, and disclaimer without
  an app exception. The temporary server was stopped afterward.
- Raw `matches.csv` and `deliveries.csv` SHA-256 hashes exactly matched the
  Phase 2 data-quality report baselines.
- Pylance workspace diagnostics returned no issues for indexed user files.

### Phase status and limitations

Phase 6 pre-match model development and integration are complete. Test
performance is weak relative to the majority-class accuracy baseline and
should be treated cautiously. The prediction page explicitly does not support
in-match forecasting. Power BI, GitHub, and Render deployment were not started.

## Phase 7 — Power BI integration

### Source inspection and model decisions

- Inspected the cleaned match/delivery exports, Phase 3 batting, bowling, team,
  season, and player-comparison CSVs, Oracle SQL scripts and documentation,
  project reports, README, and this development log.
- Confirmed 636 match rows (2008–2017), 150,459 cleaned delivery rows, 14
  exact team labels, 35 venues, 495 player labels, 10 seasons, and no exact
  duplicate rows in the selected Phase 3 source exports.
- Built player facts from the 1,702 `period = season` rows of
  `player_comparison.csv`; career batting/bowling files are reconciliation
  sources, not additional imported facts. Team and season summary CSVs are
  also used for checks rather than redundant summary facts.
- Added `FactTeamMatch` because each match stores two participant roles plus
  toss and match winners. Two team-match rows per match avoid multiple active
  team-role relationships. Added `FactTeamInnings` to retain the correct
  match/innings/team grain for scoring analysis, excluding Super Overs.
- Preserved source team, player, and venue labels exactly. Generated surrogate
  keys from sorted labels and documented that all tables must be regenerated
  together if source categories change.
- Checked for Power BI Desktop using PATH, installed Windows app packages, and
  registered desktop installations; it was not found. No `.pbix` was created
  or claimed.

### Files created or updated

- `powerbi/prepare_powerbi_data.py` — creates the Power BI CSV tables, checks
  key uniqueness/referential integrity and source totals, and regenerates the
  schema diagram.
- `Data/powerbi/DimTeam.csv` (14 rows), `DimPlayer.csv` (495),
  `DimSeason.csv` (10), and `DimVenue.csv` (35).
- `Data/powerbi/FactMatches.csv` (636 rows), `FactTeamMatch.csv` (1,272),
  `FactTeamInnings.csv` (1,270), `FactBatting.csv` (1,552), and
  `FactBowling.csv` (1,142).
- `powerbi/star_schema.png`
- `powerbi/data_model_documentation.md`
- `powerbi/relationships.md`
- `powerbi/dax_measures.dax`
- `powerbi/dashboard_blueprint.md`
- `powerbi/README.md` — includes manual import and `.pbix` creation steps.
- Updated root `README.md` with Phase 7 status, export command, and Power BI
  Desktop limitation.

### Reconciliation and validation

- Export builder completed and confirmed unique dimension/fact-grain keys,
  no exact duplicate output rows, and valid foreign keys.
- Match and team-innings totals both reconcile to **194,140 regular-innings
  runs**. Player-season batter runs reconcile to **183,765** and credited
  bowler wickets to **6,663**. Team wins, team match counts, and season labels
  reconcile with the Phase 3 CSVs.
- Static DAX inventory check found all 37 table/column references in the
  exported CSV schemas and confirmed all requested measures are present.
  DAX expressions were not executed because Power BI Desktop is unavailable.
- `.venv\Scripts\python.exe .\powerbi\prepare_powerbi_data.py` — passed.
- `.venv\Scripts\python.exe -m py_compile .\powerbi\prepare_powerbi_data.py`
  — passed.
- `.venv\Scripts\python.exe -m pytest -q` — **28 passed**.
- Power BI model relationship validation, visual rendering, and saving an
  actual `.pbix` remain pending manual work in Power BI Desktop. GitHub and
  Render deployment were not started.

### Phase status

Power BI data preparation, schema design, DAX definitions, six-page blueprint,
and manual import guidance are complete. Actual `.pbix` creation and in-Desktop
validation are pending; no deployment work was started.

## Phase 8 — Final project audit and integration testing

### Audit scope and findings

- Inspected project structure, Phase 2/3 outputs and reports, Python
  transformation/analysis/dashboard/prediction modules, tests, Oracle schema
  and query scripts, Power BI exports/documentation, README, and this log.
- Regenerated the Phase 2 cleaning outputs and Phase 3 analytics into a
  temporary location. The two cleaned CSVs and all five analytical CSVs
  matched their saved versions row-for-row and value-for-value.
- Recomputed the SHA-256 hashes of `Data/raw/matches.csv` and
  `Data/raw/deliveries.csv`; both matched the Phase 2 before/after values.
  Raw datasets and previous-phase outputs were not modified.
- Reconciled the documented difference between EDA cleaned-delivery runs
  (194,313, including Super Overs) and standard Phase 3 regular-innings runs
  (194,140, excluding 81 Super Over deliveries).
- Audited the chronological ML split and feature timing. Re-running model
  evaluation reproduced the saved comparison and metadata. Repeated/reloaded
  saved-model inference returned the same winner; probabilities agreed within
  absolute tolerance `1e-12` (observed floating-point differences were about
  `1e-16`).
- Clarified the prediction function documentation to describe output
  probabilities as raw estimates. Added a regression assertion for repeated
  saved-model inference with a floating-point tolerance.
- Reviewed Oracle schema, constraints, SQL*Loader controls, data-loading
  merges, views, analytical queries, and validation queries statically.
  SQLite-based project tests are supplementary logic checks only. Confirmed
  `sqlplus`, `sqlldr`, and `tnsping` are unavailable; no Oracle execution is
  claimed.
- Confirmed Power BI exports and static schema/DAX-reference checks from Phase
  7. Power BI Desktop remains unavailable; no PBIX was created and no DAX was
  executed in Power BI.

### Files created or updated

- `reports/final_project_report.md` — project summary and completed/prepared/
  pending deliverable inventory.
- `reports/project_testing_report.md` — audit scope, test evidence, and
  external execution limits.
- `reports/known_limitations.md` — data, model, Oracle, Power BI, and
  deployment limitations.
- Updated `README.md` with Phase 8 status and report links.
- Updated `tests/test_match_winner_prediction.py` with repeat-inference
  tolerance coverage.
- Updated `src/prediction/match_winner.py` probability wording during the
  audit; no model inputs, calculations, or persisted metrics were changed.

### Commands and final verification

- `.venv\Scripts\python.exe -m pytest -q` — **28 passed in 36.79s** on the
  final run. This
  includes all nine Streamlit AppTest pages and the data, analytics, ML, and
  supplementary SQLite SQL checks.
- `.venv\Scripts\python.exe -m compileall -q app.py dashboard pages src tests
  powerbi database` — passed.
- `.venv\Scripts\python.exe -m pip check` — passed; no broken requirements.
- Re-ran chronological ML evaluation and checked it against saved model
  comparison/evaluation artifacts — matched; inference stable within
  `1e-12` probability tolerance.
- Oracle client availability check — `sqlplus`, `sqlldr`, and `tnsping` not
  found. Oracle scripts remain prepared but not executed.
- Power BI Desktop was unavailable; actual `.pbix` creation, DAX execution,
  and visual validation remain pending.
- GitHub and Render deployment were not started, as required.

### Phase status

Phase 8 audit, reporting, and local integration testing are complete. No
automated test failures remain. Oracle and Power BI application validation,
PBIX creation, and deployment are explicitly pending external/manual work.

## Phase 9 — Render deployment preparation

### Repository and deployment inspection

- Verified the working tree is clean on `main`; local HEAD and `origin/main`
  both match `2697e8cdd4707f3f2761e0ca02913605af2d12bc`.
- Inspected `app.py`, `requirements.txt`, `.gitignore`, dashboard loaders,
  all nine dashboard routes, data/model path constants, local data files, and
  saved model artifacts. There was no existing `render.yaml`.
- Confirmed dashboard inputs resolve from project-relative `Data/processed/`
  and `Data/analytical/` paths. The local model bundle loads with Python
  3.14.5, scikit-learn 1.10.0, and joblib 1.6.0.
- Confirmed the initial repository commit contained only `.gitkeep`
  placeholders for raw/processed/analytical data directories. Added narrow
  `.gitignore` exceptions for the cleaned CSVs, analytical CSVs, and full
  model-artifact set needed by the hosted dashboard. Raw source CSVs remain
  ignored.
- Measured the runtime files needed for a fully functional deployment,
  including all generated model artifacts: 16,951,695 bytes. Raw CSVs are not
  required at runtime and were not selected for deployment.
- Opened Render's official dashboard; it showed the sign-in page. No login,
  service creation, or deployment was performed.
- Consulted Render's Blueprint and Python-version documentation. The current
  documentation lists Python 3.14.10 as the default; the Blueprint pins this
  version explicitly.
- `.venv\Scripts\python.exe -m pytest -q` — **28 passed in 35.20s**.
- `.venv\Scripts\python.exe -m compileall -q app.py dashboard pages src` —
  passed.
- `.venv\Scripts\python.exe -m pip check` — passed; no broken requirements.
- Verified exact case-sensitive local paths for the runtime CSV/model files
  and confirmed all required files are included in the deployment changes.
- Confirmed the saved Random Forest bundle loads locally. The Render YAML was
  reviewed against current Render documentation but has not been validated by
  Render's schema validator.

### Files created or updated

- `render.yaml` — Python web service on `main`, free plan, build/start
  commands, `0.0.0.0:$PORT` binding, Python version, and health check.
- `reports/deployment_guide.md` — configuration, runtime-file prerequisites,
  official Render sign-in steps, and Blueprint deployment instructions.
- `reports/deployment_testing_report.md` — verified repository state, local
  readiness evidence, and pending live tests.
- Updated `README.md` and this log with the current deployment status.

### Status and blockers

- No Render service, build, runtime, or live URL exists yet.
- Manual sign-in and GitHub repository authorization are required through
  Render's official dashboard.
- The dashboard could not function from the initial GitHub checkout because
  runtime files were absent. The user explicitly authorized publishing only
  these runtime files (16,951,695 bytes); they are included in the deployment
  preparation. Raw source CSVs remain excluded.
- The Blueprint has not been validated by Render.
- No analytics calculations or dashboard pages were changed.
