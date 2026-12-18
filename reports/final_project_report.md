# IPL Edge — Final Project Report

## Project objective

IPL Edge is a college-level analytics system for exploring Indian Premier
League match, team, venue, batting, and bowling performance. It also includes
a leakage-aware historical pre-match winner estimate, Oracle database
preparation, a multi-page Streamlit application, and Power BI-ready model
tables and documentation.

## Architecture and data lineage

The project keeps original inputs separate from generated outputs:

1. `Data/raw/matches.csv` and `Data/raw/deliveries.csv` are read-only source
   files.
2. `src/transformation/clean_data.py` creates cleaned files in
   `Data/processed/` and produces the data quality report.
3. `src/analysis/` generates exploratory visualizations and player, team, and
   season analytics in `Data/analytical/`.
4. `dashboard/` and `pages/` present verified data in the nine-page Streamlit
   application.
5. `src/prediction/` builds chronological, pre-match model features and
   generated model artifacts.
6. `database/` contains the normalized Oracle schema, loading scripts,
   SQL*Loader control files, views, and analytical/validation queries.
7. `powerbi/` describes the star schema and DAX measures; its export script
   writes Power BI tables to `Data/powerbi/`.

The verified source spans 2008–2017 and contains 636 matches and 150,460
delivery rows. Cleaning retains all matches and writes 150,459 delivery rows
after removing one confirmed exact duplicate. The cleaned match table has 17
columns; `umpire3` was omitted because it was entirely null.

## Technology

The project uses Python, Pandas, NumPy, Matplotlib, Seaborn, Plotly,
Streamlit, and Scikit-learn. Oracle-compatible SQL and SQL*Loader files are
prepared. Power BI CSV tables, DAX definitions, and report design
documentation are prepared for manual import.

## Phase results

### Data cleaning and exploratory analysis

Cleaning preserved missing values instead of inventing data, retained
cricket-specific events such as wides, no-balls, and dismissal types, and
removed only the one confirmed duplicate delivery from the processed copy.
The source files remain unchanged. Quality checks found no dangling delivery
references or score/extras formula mismatches. Season coverage is 2008–2017.

Exploratory analysis includes season and team participation, recorded wins,
toss decisions and outcomes, venues, score distributions, wickets, and
innings-scoring patterns. Visuals and findings are in `reports/eda_report.md`
and `reports/figures/`.

### Player, team, and season analytics

The Phase 3 outputs include batting, bowling, team, season, and
career/season player-comparison CSVs. Player and team scoring statistics
exclude the 81 Super Over delivery rows; regular-innings runs total 194,140.
The outputs retain undefined rates as null rather than substituting zero.
Independent recalculations are documented in
`reports/analytics_report.md`.

### Oracle SQL preparation

The scripts define the seven requested core tables plus supporting season and
venue dimensions, staging tables, constraints, six SQL*Loader control files,
normalized data-loading merges, five views, analytical queries, and
validation queries. An ER diagram is saved as `assets/ER_Diagram.png`.
SQLite-based tests provide supplementary logic checks, but they are not Oracle
execution. Oracle client tools and an Oracle connection were unavailable;
Oracle syntax and execution therefore remain unverified in an Oracle
instance.

### Streamlit dashboard

The Streamlit app has eight analytics pages—overview, batting, bowling,
player comparison, team, season, venue, and match insights—plus the ninth
page for match-winner estimates. Pages use Plotly charts, applicable filters,
KPI cards, and CSV downloads. The prediction page accepts only pre-match
information available after the toss and before the first ball. AppTest
coverage is part of the full automated test suite.

### Machine learning

The supervised dataset has 633 labeled matches; three no-result matches are
excluded because they have no winner label. Logistic Regression, Decision
Tree, and Random Forest are compared using chronological validation and a
later chronological test window. Historical team and head-to-head features
use matches strictly earlier than the prediction date, and same-day results
are withheld.

Random Forest was selected on validation macro-F1 (0.5262) and validation
accuracy (0.5300). On the 118-match final test window, it achieved 0.4915
accuracy, 0.5163 macro precision, 0.5166 macro recall, and 0.4914 macro-F1.
The always-Team-2 baseline had 0.6186 accuracy and 0.3822 macro-F1. The
selected model therefore does not beat that baseline on accuracy, and the
single historical test period is weak evidence of future performance.
Probability outputs are raw model estimates, not calibrated chances.
In-match prediction is not implemented.

### Power BI preparation

Nine star-schema CSV exports are available in `Data/powerbi/`: four
dimensions and five facts (including team-match and team-innings grains).
Their keys and selected totals reconcile with the Phase 2/3 data. Model and
relationship documentation, a schema diagram, DAX measures, six-page
blueprint, and import steps are included in `powerbi/`.

Power BI Desktop was not available during the audit. No `.pbix` file was
created, DAX was not executed in Power BI, and visuals were not validated in
the application.

## Final audit and tests

The Phase 2 cleaning and Phase 3 analytics pipelines were regenerated into a
temporary location and their CSV outputs matched the saved outputs row by
row and value by value. Raw-file SHA-256 values matched the recorded Phase 2
baselines. The final project test run passed **28 tests**. Whole-project
Python compilation passed and `pip check` reported no broken requirements.
Detailed commands and evidence are in `reports/project_testing_report.md`.

## Deliverable inventory

### Completed and locally validated

- [x] Read-only raw CSV preservation and reproducible cleaned outputs.
- [x] Exploratory analysis, charts, and data-quality documentation.
- [x] Batting, bowling, team, season, and player-comparison outputs.
- [x] Nine-page Streamlit application and AppTest coverage.
- [x] Chronological match-winner model, evaluation, and prediction interface.
- [x] Oracle schema/query/view/load-script preparation and ER diagram.
- [x] Power BI CSV export generation, schema documentation, DAX definitions,
      and six-page blueprint.
- [x] Automated tests, compilation, dependency consistency check, and final
      audit reports.

### Prepared but not externally executed

- [ ] Oracle schema creation, SQL*Loader imports, queries, and views require
      an Oracle client and database.
- [ ] Power BI DAX and report visuals require Power BI Desktop.

### Pending manual or future work

- [ ] Create and validate `powerbi/IPL_Edge_Analytics.pbix` in Power BI
      Desktop.
- [ ] Execute and validate Oracle scripts in a compatible Oracle environment.
- [ ] The user explicitly deferred GitHub and Render work; the project has not
      been pushed or deployed.
- [ ] Extend the model with current data and evaluate on future seasons before
      considering practical predictive use.

## Limitations

The supplied historical data ends in 2017 and may contain source-specific
team-name variants. Team labels were kept as provided rather than merged.
The prediction model does not include current squads, injuries, weather, or
live match state and performed below the majority-class baseline on test
accuracy. Oracle execution, Power BI execution, and deployment are not
claimed. Further details are in `reports/known_limitations.md`.
