# IPL Match Winner Prediction Methodology

## Scope and prediction timing

The model uses only the verified `Data/processed/cleaned_matches.csv` file.
It predicts the winning side **after the toss and before the first ball**. The
toss fields are therefore known inputs. The target `team1_won` is 1 when
`team1` is the recorded winner and 0 when `team2` is the recorded winner.

This is not an in-match model. The Streamlit prediction page does not accept a
current score, wickets, innings, overs, target, or delivery state. An
in-match predictor would be a separate model trained on time-stamped
delivery/scoreboard snapshots and must not reuse this pre-match feature set as
if it described live state.

## Dataset inspection and eligibility

The cleaned match file contains 636 rows and 17 columns, covering 2008–2017.
It has 0 exact duplicate rows and 0 duplicate match IDs. The source has 14
distinct exact team labels, 35 venues, and 3 matches without a recorded
winner. The latter are no-result matches and are excluded from supervised
training because they have no winner label; they remain in the cleaned source
and do not add a win/loss to historical form.

Three `winner` values and three `player_of_match` values are missing as
reported in the Phase 2 quality report. Missing `city` and umpire values are
not used as model inputs. The prediction fields `team1`, `team2`, `venue`,
`toss_winner`, and `toss_decision` have no missing source values. Historical
rates are naturally unavailable for teams/meetings with no prior decided
matches; numeric median imputation is fitted inside each training pipeline.
Categorical inputs use most-frequent imputation, and one-hot encoding ignores
unseen categories at prediction time.

Input validation rejects duplicate rows, duplicate/missing match IDs,
invalid dates, a team appearing twice in a match, and recorded winners or toss
winners that are not participants. No source rows are modified or silently
deleted. Only matches with a valid participant winner become labeled training
examples.

## Features

| Feature | Type | Definition and timing |
| --- | --- | --- |
| `team1` | Categorical | Exact source label for the first listed team, known before play |
| `team2` | Categorical | Exact source label for the second listed team, known before play |
| `venue` | Categorical | Exact source venue label |
| `toss_decision` | Categorical | Source `bat` or `field` decision |
| `toss_winner_is_team1` | Numeric indicator | 1 if Team 1 won the toss, otherwise 0; derived from the toss winner and the two participants |
| `team1_win_rate_before` | Numeric | Team 1 wins divided by its prior decided matches |
| `team2_win_rate_before` | Numeric | Team 2 wins divided by its prior decided matches |
| `team1_decided_matches_before` | Numeric | Number of earlier matches with a recorded winner for Team 1 |
| `team2_decided_matches_before` | Numeric | Number of earlier matches with a recorded winner for Team 2 |
| `head_to_head_matches_before` | Numeric | Earlier decided meetings between these exact source labels |
| `team1_head_to_head_win_rate_before` | Numeric | Team 1's share of those earlier decided meetings |

Historical features use only matches with dates **strictly earlier** than the
match being represented. When two matches share a date, neither contributes
its outcome to the other's features. A historical win rate remains missing
until its denominator is nonzero and is imputed using the training partition's
median. No-result matches do not enter the win-rate or head-to-head
denominators. Team aliases are not merged; a newly introduced source label
starts without historical evidence.

## Leakage prevention and exclusions

`winner` is used only to create the training target and update history after
the match date; it is not present in the model feature list. The following
post-match or unavailable fields are excluded: `result`, `player_of_match`,
`win_by_runs`, `win_by_wickets`, final/innings scores, delivery aggregates,
and player performance after the match. The model does not read the Phase 3
analytical CSVs or cleaned deliveries. Match date is used only for ordering,
historical cutoffs, and chronological splits; it is not a feature.

The target values from completed matches during the final test period may
contribute to historical rates for later test-period fixtures, but only after
their dates have passed. This simulates a walk-forward deployment where
previous test-period results would already be known; a current or future
match's result never contributes to its own features.

## Preprocessing and models

The scikit-learn `Pipeline` includes a `ColumnTransformer`:

- Numeric fields: median imputation followed by standardization.
- Categorical fields: most-frequent imputation followed by
  `OneHotEncoder(handle_unknown="ignore")`.

The workflow compares:

1. **Logistic Regression** — balanced class weights, 2,000-iteration limit.
2. **Decision Tree** — maximum depth 5, minimum 10 samples per leaf, balanced
   class weights.
3. **Random Forest** — 300 trees, minimum 5 samples per leaf,
   `balanced_subsample` class weights.

All models use random state 42 for reproducibility. Class weighting is applied
even though the overall target distribution is not severely imbalanced, to
reduce preference for the more common class in the later test window.

## Training, validation, and final test

The outer split is chronological by **distinct match dates**: the earliest
approximately 80% of dates are model-training history; the later dates form
the final test set. In this dataset the test begins on 2016-04-10. No match
date is divided between train and test.

Model selection uses a second chronological split within the outer training
history. Models are ranked by **validation macro-F1**, with validation accuracy
as a tie-breaker. Macro precision, recall, and F1 give both winner classes
equal weight. The selected model is then refit on the complete outer training
period and evaluated once on the later final test period. Final test metrics
are reported for all three models but are not used to select the model.

Once final test metrics are recorded, the chosen model is refit on all labeled
matches through the latest source date for the saved prediction bundle. This
serving refit does not alter the already measured holdout scores; the
evaluation pipeline remains trained only through the outer training cutoff.

## Model interpretation

The saved confusion matrix uses class order Team 2 win, then Team 1 win.
Permutation importance is calculated on the final chronological test set for
interpretation only; it is not used to select or train the classifier. It
measures changes in test macro-F1 under feature permutation and should not be
interpreted as causal impact.

## Artifacts and reproduction

From the project root, run:

```powershell
.\.venv\Scripts\python.exe -m src.prediction.train_match_winner
```

The command saves the model bundle, fitted preprocessing pipeline, model
comparison CSV, evaluation metadata, confusion matrix, and feature-importance
image/CSV under `Data/processed/model_artifacts/`, and refreshes
`reports/ml_evaluation_report.md`. The trained bundle is a local generated
artifact; rerun the command if it is absent.

## Limitations

The data ends in 2017 and does not include current squads, player availability,
weather, updated rules, or current team strength. Team labels and venues
introduced late in the source history have limited training evidence.
Historical win rates are descriptive, not causal. Model probabilities are
estimates and have not been independently calibrated. Performance on a single
historical holdout is uncertain and is not a guarantee of future outcomes.
