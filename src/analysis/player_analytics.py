"""Build Phase 3 player, team, and season analytics from cleaned IPL data."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from src.analysis.player_metrics import calculate_all_metrics
from src.analysis.validate_player_analytics import validate_player_analytics


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "Data" / "processed"
ANALYTICAL_DIR = PROJECT_ROOT / "Data" / "analytical"
REPORTS_DIR = PROJECT_ROOT / "reports"
MATCH_FILE = "cleaned_matches.csv"
DELIVERY_FILE = "cleaned_deliveries.csv"
KPI_REPORT_PATH = REPORTS_DIR / "kpi_definitions.md"
ANALYTICS_REPORT_PATH = REPORTS_DIR / "analytics_report.md"


def _markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        cells = [str(value).replace("|", "\\|").replace("\n", " ") for value in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _display(value: Any, decimals: int = 2) -> str:
    if pd.isna(value):
        return "N/A"
    if isinstance(value, float):
        return f"{value:.{decimals}f}"
    return str(value)


def build_kpi_definitions() -> str:
    return """# Phase 3 KPI Definitions and Assumptions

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
"""


def _analytics_report(
    metrics: dict[str, pd.DataFrame],
    validation: dict[str, bool],
    matches: pd.DataFrame,
    deliveries: pd.DataFrame,
) -> str:
    batting = metrics["batting"]
    bowling = metrics["bowling"]
    team = metrics["team"]
    season = metrics["season"]
    regular_delivery_count = int(deliveries["is_super_over"].eq(0).sum())
    super_over_delivery_count = int(deliveries["is_super_over"].eq(1).sum())
    regular_runs = int(
        deliveries.loc[deliveries["is_super_over"].eq(0), "total_runs"].sum()
    )
    run_leader = batting.iloc[0]
    wicket_leader = bowling.iloc[0]
    career_teams = team.loc[team["period"].eq("all_seasons")].sort_values(
        ["wins", "team"], ascending=[False, True]
    )
    winning_team = career_teams.iloc[0]
    top_batting_rows = [
        [
            row.player,
            int(row.total_runs),
            int(row.innings_played),
            int(row.times_dismissed),
            int(row.not_outs),
            _display(row.batting_average),
            int(row.balls_faced),
            _display(row.strike_rate),
            int(row.highest_score),
        ]
        for row in batting.head(10).itertuples(index=False)
    ]
    top_bowling_rows = [
        [
            row.player,
            int(row.wickets),
            int(row.runs_conceded),
            row.overs,
            _display(row.economy_rate),
            _display(row.bowling_average),
            _display(row.bowling_strike_rate),
            row.best_figures,
            int(row.four_wicket_hauls),
            int(row.five_wicket_hauls),
        ]
        for row in bowling.head(10).itertuples(index=False)
    ]
    team_rows = [
        [
            row.team,
            int(row.matches_played),
            int(row.wins),
            int(row.losses),
            int(row.decided_matches),
            _display(row.win_percentage),
            int(row.total_runs_scored),
            _display(row.average_score),
            int(row.highest_score),
        ]
        for row in career_teams.head(10).itertuples(index=False)
    ]
    season_rows = [
        [
            int(row.season),
            int(row.total_matches),
            int(row.total_runs),
            _display(row.average_runs_per_match),
            int(row.highest_team_score),
            row.leading_run_scorer,
            int(row.leading_run_scorer_runs),
            row.leading_wicket_taker,
            int(row.leading_wicket_taker_wickets),
            row.most_successful_team,
            int(row.most_successful_team_wins),
        ]
        for row in season.itertuples(index=False)
    ]
    validation_rows = [
        [name.replace("_", " "), "PASS" if passed else "FAIL"]
        for name, passed in validation.items()
    ]

    return f"""# IPL Edge Player, Team, and Season Analytics

## Scope

This report is generated only from the verified cleaned CSVs. Source data
covers {int(matches["season"].min())}–{int(matches["season"].max())}. The
{regular_delivery_count:,} regular delivery records are used for player and
team scoring statistics; {super_over_delivery_count:,} Super Over delivery
records are excluded from standard performance totals. No Oracle SQL, dashboard,
Power BI, or external data was used.

## Headline findings

- Matches in the supplied cleaned source: {matches["id"].nunique():,}
- Regular-innings total runs: {regular_runs:,}
- Players with batting appearances: {len(batting):,}
- Players who bowled in regular innings: {len(bowling):,}
- Leading run scorer: **{run_leader["player"]}** ({int(run_leader["total_runs"]):,} runs)
- Leading wicket taker: **{wicket_leader["player"]}** ({int(wicket_leader["wickets"])} credited wickets)
- Most wins across the covered seasons: **{winning_team["team"]}** ({int(winning_team["wins"])} recorded wins)

Rates with zero denominators are left blank in CSV outputs and displayed as
`N/A` here. They are not represented as zero.

## Batting leaders

{_markdown_table(["Player", "Runs", "Innings", "Dismissals", "Not outs", "Average", "Balls faced", "Strike rate", "Highest"], top_batting_rows)}

`innings_played` includes regular innings where the player appeared as batter,
non-striker, or dismissed player. This captures non-strikers dismissed before
facing a ball. Balls faced exclude wides but include no-balls.

## Bowling leaders

{_markdown_table(["Bowler", "Wickets", "Runs conceded", "Overs", "Economy", "Average", "Strike rate", "Best", "4-wicket hauls", "5-wicket hauls"], top_bowling_rows)}

Credited wickets exclude run outs, retired hurt, and obstructing the field.
Runs conceded exclude byes, leg-byes, and penalty runs. Legal balls exclude
wides and no-balls. Overs use cricket notation; decimal overs are retained as
a separate numeric field for rate calculations.

## Team performance

Career rows use recorded winners; no-result matches count as matches played but
not as wins or losses. Win percentage uses decided matches (wins plus losses).
Average score is the average regular team innings total, not runs divided by
match appearances.

{_markdown_table(["Team", "Matches", "Wins", "Losses", "Decided", "Win %", "Runs", "Avg innings score", "Highest score"], team_rows)}

`team_stats.csv` also includes season-by-season rows for every source team
label. Names are not merged across seasons.

## Season performance

Season total runs sum both teams' regular-innings deliveries. Average runs per
match divides that season total by the number of matches. Tied leaders are
listed together in the output.

{_markdown_table(["Season", "Matches", "Runs", "Runs / match", "Highest team score", "Leading scorer", "Runs", "Leading wicket taker", "Wickets", "Most successful team", "Wins"], season_rows)}

## Player comparison

`Data/analytical/player_comparison.csv` provides career and season rows with
batting and bowling metrics side by side. Filter `period` to compare careers or
select `period = season` and compare the same player's performance across
seasons. One table can compare multiple batters, multiple bowlers, or
all-rounders without combining role-specific rates.

## Independent validation

Primary batting counts/rates and bowling counts/rates were recomputed directly
from the cleaned delivery rows using separate validation logic. Team scores,
match counts, and season runs were checked against their cleaned source tables.

{_markdown_table(["Check", "Result"], validation_rows)}

## Assumptions and limitations

- Standard player and team-score statistics exclude Super Overs; match
  participation and recorded winners include the source match rows.
- `retired hurt` is retained in source data but does not count as a batting
  dismissal or credited bowling wicket.
- Bowler-creditable dismissal types are limited to the dismissal types present
  in the cleaned source and listed in `reports/kpi_definitions.md`.
- The source-provided team labels are retained. The Rising Pune singular and
  plural labels are from different seasons and are not combined.
- Season boundaries, match results, and player names are taken from the
  cleaned files. No missing player or season statistic was fabricated.
"""


def run_player_analytics(
    matches_path: Path = PROCESSED_DIR / MATCH_FILE,
    deliveries_path: Path = PROCESSED_DIR / DELIVERY_FILE,
    output_dir: Path = ANALYTICAL_DIR,
    kpi_report_path: Path = KPI_REPORT_PATH,
    analytics_report_path: Path = ANALYTICS_REPORT_PATH,
) -> dict[str, Any]:
    """Create all Phase 3 CSVs and reports, then return validated metrics."""
    for path in (matches_path, deliveries_path):
        if not path.is_file():
            raise FileNotFoundError(f"Verified cleaned input is missing: {path}")

    matches = pd.read_csv(matches_path)
    deliveries = pd.read_csv(deliveries_path)
    metrics = calculate_all_metrics(matches, deliveries)
    checks = validate_player_analytics(matches, deliveries, metrics)

    output_dir.mkdir(parents=True, exist_ok=True)
    output_files = {
        "batting": "batting_stats.csv",
        "bowling": "bowling_stats.csv",
        "team": "team_stats.csv",
        "season": "season_stats.csv",
        "comparison": "player_comparison.csv",
    }
    for metric_name, filename in output_files.items():
        metrics[metric_name].to_csv(output_dir / filename, index=False)

    kpi_report_path.parent.mkdir(parents=True, exist_ok=True)
    analytics_report_path.parent.mkdir(parents=True, exist_ok=True)
    kpi_report_path.write_text(build_kpi_definitions(), encoding="utf-8")
    analytics_report_path.write_text(
        _analytics_report(metrics, checks, matches, deliveries),
        encoding="utf-8",
    )
    metrics["validation"] = checks
    metrics["output_files"] = {
        key: output_dir / filename for key, filename in output_files.items()
    }
    return metrics


def main() -> None:
    result = run_player_analytics()
    print("Phase 3 player analytics completed and validated.")
    for name, path in result["output_files"].items():
        frame_key = "comparison" if name == "comparison" else name
        print(f"{path.name}: {len(result[frame_key]):,} rows")
    print(f"KPI definitions: {KPI_REPORT_PATH}")
    print(f"Analytics report: {ANALYTICS_REPORT_PATH}")


if __name__ == "__main__":
    main()
