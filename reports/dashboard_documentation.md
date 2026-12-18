# IPL Edge Streamlit Dashboard

## Overview

The dashboard is a read-only interface over the project's verified Phase 2 and
Phase 3 CSV outputs. The prediction page additionally loads the generated
Phase 6 model bundle; it does not retrain the model during dashboard use. The
dashboard does not alter earlier data or SQL outputs or generate sample
statistics. The Streamlit application uses
a nine-page sidebar navigation, shared season/team filters where applicable,
responsive Plotly charts, KPI cards, tables, and CSV exports for the analytical
pages.

Run it from the project root:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The theme is configured in `.streamlit/config.toml` and complemented by
`dashboard/theme.py`. The `dashboard/` package holds validated data loading,
shared components, and match-level calculations. Each dashboard page is a
separate Python file in `pages/`.

## Data sources

| Dashboard input | File | Purpose |
| --- | --- | --- |
| Cleaned matches | `Data/processed/cleaned_matches.csv` | Match, team participants, result, toss, date, and venue filters |
| Cleaned deliveries | `Data/processed/cleaned_deliveries.csv` | Venue scoring, innings/over patterns, and innings phases |
| Batting career metrics | `Data/analytical/batting_stats.csv` | Verified career batting leaderboard |
| Bowling career metrics | `Data/analytical/bowling_stats.csv` | Verified career bowling leaderboard |
| Team metrics | `Data/analytical/team_stats.csv` | All-season and team-season result/scoring data |
| Season metrics | `Data/analytical/season_stats.csv` | Matches, regular-innings runs, team score, and season leaders |
| Player comparison | `Data/analytical/player_comparison.csv` | Player-season metrics and batting/bowling comparisons |
| Pre-match prediction model | `Data/processed/model_artifacts/pre_match_winner_model.joblib` | Trained winner pipeline; created by the Phase 6 training command |

The verified inputs cover 636 matches across 2008–2017, with 150,459 cleaned
delivery records. Standard player, team-score, and over-phase statistics
exclude the 81 Super Over delivery records. Phase 3 career exports contain 465
batting rows and 356 bowling rows; the comparison export contains 495 career
player rows and 1,702 player-season rows. All displayed values are read from
these files or aggregated from the cleaned match/delivery files.

`dashboard/data.py` restricts reads to known project CSVs, validates required
columns, and caches successfully loaded files. If a file is missing,
unreadable, or has an incomplete schema, the affected page displays an
actionable error. A valid but empty table produces an empty-state message. If
the model bundle is missing, the prediction page displays the command needed
to create it.

## Shared navigation and filters

- **Sidebar navigation:** nine pages with distinct icons and titles.
- **Season filter:** `All seasons` or a season found in the Phase 3 season
  export.
- **Team filter:** `All teams` or a source label found in team analytics.
- Team selection filters matches involving that team and is applied to team
  and match/venue views. The career player exports are not team-split, so the
  team selector is intentionally not used to invent team-specific player
  totals.
- Filters are applied to the page's original data rows, not to fixed KPI
  values.

## Page guide

### 1. IPL Overview

Shows matches, distinct comparison players, regular-innings runs, and
bowler-credited wickets. With a season selected, the KPIs use that season's
match and player-season rows; with all seasons selected, they use career or
all-season aggregates. Includes match/run trends and a season snapshot table.

### 2. Batting Analytics

Displays career batting statistics or the selected season's player-comparison
rows. Search supports case-insensitive literal text; filters include minimum
innings and sort metric (runs, average, strike rate, fours, or sixes). Charts
show the selected leaderboard and four/six counts. The table includes runs,
innings, outs, not-outs, averages, strike rate, boundaries, highest score, and
50/100 counts.

### 3. Bowling Analytics

Displays career bowling statistics or the selected season's player-comparison
rows. Search, minimum legal-ball, and sort controls filter the leaderboard.
Charts compare credited wickets and rate measures. The table includes
bowler-credited wickets, runs conceded, legal balls, cricket overs, economy,
average, strike rate, best figures, and four/five-wicket hauls.

### 4. Player Comparison

Compare selected players using the Phase 3 `player_comparison.csv`. Users can
choose career or season scope, search names, and select two or more players.
Career or single-season batting metrics are shown in a radar chart normalized
to the maximum selected value for each metric; the table retains actual values.
Bowling measures are charted separately to avoid mixing their distinct units.
When all seasons are shown, line charts compare selected players' season runs
and credited wickets rather than averaging repeated player-season rows.

### 5. Team Analysis

Shows recorded wins, losses, win percentage, matches, and regular-innings
scoring. `All seasons` displays career team rows; selecting a year displays
team-season rows. Charts compare wins/losses, average innings score and win
percentage, and seasonal runs. Source team labels are not merged or renamed.

### 6. Season Analysis

Displays season match counts, total regular-innings runs, average runs per
match, highest team score, leading run scorer, leading wicket taker, and
most-successful-team leaders. Tied leaders remain as provided by the verified
Phase 3 output.

### 7. Venue Analysis

Uses filtered cleaned matches and regular delivery rows to show match counts,
average team innings score, and highest team score per venue. A venue selector
shows each participating source team label's match and recorded-win counts.
The global team filter keeps matches involving that team.

### 8. Match Insights

Shows toss-decision rates and toss-winner outcomes, score distributions by
innings, and average runs by over number. Toss win percentages exclude matches
without a recorded winner; no-result counts remain visible. Powerplay/middle/
death phases use the explicit dashboard grouping below.

### 9. Match Winner Prediction

Provides a pre-match winner estimate using the model trained from
`Data/processed/cleaned_matches.csv`. Users choose two distinct source teams,
venue, toss winner, and toss decision. The model uses source labels and
historical team/head-to-head form available before the match date; it displays
the estimated winner, model name, class probabilities, and the historical data
cutoff used for form features. The page shows an explicit disclaimer and
handles a missing model artifact with a training command.

This is **not an in-match prediction page**. It does not accept or use live
score, wickets, overs, innings, or target. See
`reports/ml_methodology.md` for feature definitions, leakage controls,
chronological evaluation, and limitations.

## Metric and cricket rules

- Batting/bowling career and season metrics are sourced from the validated
  Phase 3 CSVs. The dashboard does not recalculate their averages or strike
  rates.
- Phase 3 excludes Super Overs from standard player and team-score statistics.
  The dashboard excludes them from delivery-derived scoring and phase charts.
- Team scores and phase runs use `total_runs`, so recorded extras are included.
- A legal ball requires both `wide_runs = 0` and `noball_runs = 0`.
- Toss-winning-team match-win percentage uses only matches with a recorded
  winner as its denominator.
- Innings phase grouping: overs 1–6 are **Powerplay**, 7–15 are **Middle**, and
  over 16 onward is **Death**. The labels describe the dashboard's fixed
  grouping, not a season-specific historical playing-condition rule.
- Phase run rate is calculated as `6 × phase total_runs / phase legal_balls`.
  The dashboard labels it as runs per six legal deliveries.
- Dismissal counts in match insight KPIs exclude `retired hurt`; the
  bowler-credited wicket totals on player pages use the Phase 3 definition.
- Venue average score means average regular team-innings total among innings
  represented in the cleaned deliveries.
- Team results use the source `winner` field. No-result matches are neither
  wins nor losses in Phase 3 team win-percentage calculations.
- Player names and team labels remain as supplied by the source; no external
  alias mapping is introduced.

## Tables and downloads

The eight analytical pages offer a CSV download of the current displayed
summary or filtered rows. Download data is serialized from the same DataFrame
shown by that page using UTF-8 CSV encoding. Exports follow active filters
where applicable and do not write back into `Data/analytical/`. The prediction
page displays model output but does not export a match or training dataset.

## Validation

`tests/test_dashboard.py` checks the verified input row counts, season/team
filters, toss and venue aggregates, legal-ball/run totals by phase, literal
player search, CSV serialization, all eight original pages rendering without Streamlit
exceptions, page charts/download buttons, and the overview's filtered KPI
values. `tests/test_match_winner_prediction.py` covers the new page and model
workflow. AppTest checks dashboard rendering without starting a browser
server. The application can also be started locally using the command above.

Power BI, external data, and deployment are outside this dashboard phase.
