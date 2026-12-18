# IPL Edge — Known Limitations

## Source data

- Supplied match and delivery data covers **2008–2017** only; it is not a
  current-season dataset.
- Source team labels are retained exactly. Similar or season-specific labels
  are not automatically merged, which can split historical aggregates.
- Some source columns are missing or inapplicable. `umpire3` was entirely
  null and was excluded from cleaned analytical matches. Missing values were
  not fabricated.
- Phase 3 player and team performance statistics exclude Super Overs; match
  participation and recorded results use the cleaned match table. EDA totals
  that include Super Overs should not be compared directly to regular-innings
  performance totals without accounting for this scope.

## Machine learning

- The winner model is trained on only 633 labeled matches from the 2008–2017
  period. The final chronological holdout has 118 matches and cannot establish
  reliable future performance.
- The selected Random Forest has 0.4915 test accuracy, below the
  always-Team-2 baseline accuracy of 0.6186, despite a higher macro-F1
  (0.4914 vs. 0.3822). Performance should be considered weak.
- The model predicts only after the toss and before the first ball. It is not
  an in-match predictor and does not use current squads, player availability,
  injuries, weather, or live match state.
- Team aliases are not merged. Newly seen categories and sparse historical
  records reduce available evidence.
- The output probabilities are raw model estimates and have not been
  independently calibrated. They are not guaranteed outcome chances or
  betting advice.

## Oracle database

- Oracle DDL, SQL*Loader control files, queries, and views are prepared but
  were not run against Oracle. Oracle clients (`sqlplus`, `sqlldr`, and
  `tnsping`) and an Oracle connection were unavailable.
- SQLite tests are supplementary logic checks only; they do not prove Oracle
  syntax, constraints, loader mappings, or runtime behavior.
- Table creation, loading, grants, and query execution remain to be tested in
  a compatible Oracle 12c+ environment.

## Power BI

- Data exports, star-schema design, relationships, DAX definitions, and a
  six-page blueprint are prepared. Power BI Desktop was unavailable during
  the audit.
- DAX has not been executed and report relationships/visuals have not been
  validated in Power BI.
- No `.pbix` report has been created. It must be created and checked manually
  using the instructions in `powerbi/README.md`.

## Deployment and environment

- The project was not pushed to GitHub and was not deployed to Render; those
  tasks were explicitly outside the approved phases.
- The workspace root is not a Git repository, so repository history and
  remote configuration were not part of this audit.
- The final test suite validates local Python behavior and Streamlit AppTest
  paths; it is not a production load, browser compatibility, or hosted-service
  test.
