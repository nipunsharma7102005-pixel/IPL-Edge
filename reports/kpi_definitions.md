# Phase 3 KPI Definitions and Assumptions

## Dataset scope

All metrics are calculated only from
`Data/processed/cleaned_matches.csv` and
`Data/processed/cleaned_deliveries.csv`. Records with `is_super_over = 1` are
excluded from standard player, team-score, and season-score statistics because
Super Overs are tie-breakers rather than regular innings. Match participation
and recorded match outcomes still use the full cleaned matches table.

Team labels are preserved exactly as supplied. The source labels
`Rising Pune Supergiants` (2016) and `Rising Pune Supergiant` (2017) remain
separate; no alias mapping or external reference data was introduced.

## Batting metrics

| Metric | Definition |
|---|---|
| Total runs | Sum of `batsman_runs` for deliveries where the player is `batsman`; extras are not batter runs. |
| Innings played | Distinct regular match innings where the player appears as `batsman`, `non_striker`, or `player_dismissed`. Including non-striker appearances preserves batters dismissed before facing a delivery. |
| Times dismissed | Dismissal records for the player, excluding `retired hurt`, which is not an out for batting-average purposes. |
| Not outs | Innings played minus times dismissed. |
| Batting average | Total runs / times dismissed. `N/A` when the player has zero dismissals. |
| Balls faced | Delivery records where the player is striker and `wide_runs = 0`. No-balls count as balls faced; wides do not. |
| Strike rate | Total runs / balls faced × 100. `N/A` when no balls were faced. |
| Fours / sixes | Striker deliveries with `batsman_runs` exactly 4 / exactly 6. Overthrows are not treated as boundaries. |
| Highest score | Highest sum of `batsman_runs` by player in one match innings. |
| 50s / 100s | Innings scores from 50 through 99 / scores of 100 or more. |

## Bowling metrics

| Metric | Definition |
|---|---|
| Wickets | Dismissals credited to the bowler: `bowled`, `caught`, `caught and bowled`, `lbw`, `stumped`, and `hit wicket`. |
| Not credited to bowler | `run out`, `retired hurt`, `obstructing the field`, and any dismissal type outside the credited set. These are retained in the source and not counted as bowler wickets. |
| Runs conceded | `batsman_runs + wide_runs + noball_runs`. Byes, leg-byes, and penalty runs are not charged to the bowler. |
| Legal balls | Delivery records with both `wide_runs = 0` and `noball_runs = 0`. |
| Overs | Cricket notation `legal_balls // 6` followed by `legal_balls % 6` (for example `4.2` means four overs and two balls). |
| Decimal overs | Legal balls / 6; used only for rate calculations. |
| Economy | Runs conceded / decimal overs. `N/A` if no legal ball was bowled. |
| Bowling average | Runs conceded / credited wickets. `N/A` when no wicket was credited. |
| Bowling strike rate | Legal balls / credited wickets. `N/A` when no wicket was credited. |
| Best figures | Best regular-innings spell by most credited wickets, then fewest runs conceded. |
| Four-wicket hauls | Innings with exactly four credited wickets. |
| Five-wicket hauls | Innings with five or more credited wickets. |

## Team and season metrics

| Metric | Definition |
|---|---|
| Matches played | Distinct matches where the team is `team1` or `team2`. |
| Wins / losses | Match rows where the recorded `winner` is / is not the team. No-result matches are neither wins nor losses. |
| Decided matches | Wins plus losses (matches with a recorded winner). |
| Win percentage | Wins / decided matches × 100. `N/A` if no match outcome is recorded. |
| Total runs scored | Sum of `total_runs` from regular innings where the team is batting. |
| Average team score | Total regular-innings runs / number of regular team innings with deliveries. |
| Highest team score | Highest regular-innings total for that team. |
| Season average runs per match | Total regular-innings runs by both teams / number of matches in the season. |
| Season leader | Highest season aggregate. Ties are listed together in sorted name order. |
| Most successful team | Team with the greatest recorded wins in that season. Ties are listed together. |

## Output shape

- `batting_stats.csv` and `bowling_stats.csv` contain one career row per player.
- `team_stats.csv` contains `all_seasons` rows and per-season rows. `season` is
  blank only for the all-seasons row.
- `season_stats.csv` contains one row per season.
- `player_comparison.csv` contains both `career` and `season` rows with batting
  and bowling fields side by side. Undefined rates stay blank (`N/A` in reports)
  rather than being replaced with zero.
