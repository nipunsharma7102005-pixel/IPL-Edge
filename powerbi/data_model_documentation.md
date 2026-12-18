# IPL Edge Power BI Data Model

## Status and source boundary

This phase prepares CSVs and model documentation; it does not create or
validate a `.pbix` report. The Power BI Desktop application was not found on
PATH, in the Windows app package list, or in the registered desktop
installations checked for this workspace. See [README.md](README.md) for the
manual import steps.

The export builder reads only:

- `Data/processed/cleaned_matches.csv`
- `Data/processed/cleaned_deliveries.csv`
- `Data/analytical/player_comparison.csv`
- `Data/analytical/batting_stats.csv`
- `Data/analytical/bowling_stats.csv`
- `Data/analytical/team_stats.csv`
- `Data/analytical/season_stats.csv`

Original raw files, cleaned files, analytical files, SQL scripts, and Python
analytics are not changed. The builder writes separate Power BI tables under
`Data/powerbi/`. It uses player-season rows from `player_comparison.csv` for
season facts and checks those aggregates against the existing career and team
reports. Career and season summary CSVs are not both imported as facts, which
would duplicate player metrics.

## Schema and grain

| Table | Grain | Primary key | Foreign keys / role |
|---|---|---|---|
| `DimSeason` | One row per source season | `SeasonKey` | `SeasonYear` is the displayed year |
| `DimVenue` | One row per exact source venue label | `VenueKey` | No alias merging |
| `DimTeam` | One row per exact source team label | `TeamKey` | Used by team participation and innings facts |
| `DimPlayer` | One row per exact source player label | `PlayerKey` | Shared by batting and bowling facts |
| `FactMatches` | One row per cleaned match | `MatchID` | `SeasonKey`, `VenueKey` |
| `FactTeamMatch` | One row per match-team role (two per match) | Composite `MatchID`, `TeamKey` | `MatchID`, `TeamKey`; winner/toss/decision flags |
| `FactTeamInnings` | One row per regular match innings and batting team | Composite `MatchID`, `InningsNumber` | `MatchID`, `TeamKey`; `Runs` |
| `FactBatting` | One row per player-season with batting activity | Composite `PlayerKey`, `SeasonKey` | Player and season dimensions |
| `FactBowling` | One row per player-season with bowling activity | Composite `PlayerKey`, `SeasonKey` | Player and season dimensions |

`FactTeamMatch` is a factless role bridge. The cleaned match file stores Team
1, Team 2, toss winner, and match winner in separate columns; a single team
relationship to all four roles would create ambiguous filters. The bridge
records each participating team once per match and flags whether that team
won, won the toss, and played a decided match.

`FactTeamInnings` is included to support venue and team scoring at the correct
innings grain. It is derived from regular deliveries only; Super Overs are
excluded. The source has 1,270 regular team-innings rows: 634 matches have two
regular innings and two have one. Its score total reconciles with the regular
match totals.

## Export inventory

The current verified export contains:

| Table | Rows | Notes |
|---|---:|---|
| `DimTeam` | 14 | Exact source labels |
| `DimPlayer` | 495 | Exact source labels |
| `DimSeason` | 10 | Seasons 2008–2017 |
| `DimVenue` | 35 | Exact source labels |
| `FactMatches` | 636 | Includes no-result matches |
| `FactTeamMatch` | 1,272 | Exactly two distinct teams per match |
| `FactTeamInnings` | 1,270 | Regular innings; no Super Overs |
| `FactBatting` | 1,552 | Player-season rows with batting innings |
| `FactBowling` | 1,142 | Player-season rows with bowling innings |

All dimension keys and declared fact-grain keys are unique. The builder checks
that match runs agree with `season_stats.csv`, batting runs and bowler wickets
agree with both player-season and career outputs, team wins and matches agree
with all-season `team_stats.csv`, and season coverage agrees with
`season_stats.csv`. Any failed check stops export generation with an explicit
error.

Surrogate keys are assigned deterministically from sorted source labels for a
reproducible snapshot. If source categories change, regenerate and reload all
tables together; do not append new dimension rows without rebuilding dependent
foreign keys.

## Measure and aggregation rules

- `FactMatches[TotalMatchRuns]` and `FactTeamInnings[Runs]` sum `total_runs`
  from regular deliveries, including extras and excluding Super Overs.
- `FactMatches[FirstInningsRuns]` is the score in regular innings 1. Matches
  without an innings 1 score remain blank for this measure.
- `FactBatting[Runs]` is batter runs, not team totals. Strike rate is calculated
  from total batter runs and balls faced, excluding wides as in Phase 3.
- `FactBowling[Wickets]` contains only bowler-credited wickets from the
  verified Phase 3 player comparison output. Economy and bowling average DAX
  use aggregate runs/balls or runs/wickets, not sums or unweighted averages of
  player-season rates.
- Win percentage is wins divided by decided team matches. No-result matches
  remain in match participation but not in the win-percentage denominator.
- Best bowling figures are ranked by most wickets and then fewest runs
  conceded within the current report filter context.

The full measure definitions and their intended aggregation behavior are in
[`dax_measures.dax`](dax_measures.dax).

## Diagram and detailed relationships

![IPL Edge Power BI star schema](star_schema.png)

The one-to-many relationships, foreign-key columns, and single-direction filter
settings are listed in [`relationships.md`](relationships.md).
