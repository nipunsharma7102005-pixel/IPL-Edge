"""Generate dataset-backed IPL exploratory analysis and visualizations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROCESSED_DIR = PROJECT_ROOT / "Data" / "processed"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"
REPORT_PATH = PROJECT_ROOT / "reports" / "eda_report.md"
MATCH_FILE = "cleaned_matches.csv"
DELIVERY_FILE = "cleaned_deliveries.csv"


def _markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        cells = [str(value).replace("|", "\\|").replace("\n", " ") for value in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _save_plotly(figure: go.Figure, path: Path) -> None:
    figure.update_layout(
        template="plotly_white",
        font={"family": "Arial, sans-serif", "color": "#172033"},
        title_font={"size": 20, "color": "#102A43"},
        margin={"l": 55, "r": 30, "t": 75, "b": 55},
    )
    figure.write_html(
        path,
        include_plotlyjs="directory",
        full_html=True,
        auto_open=False,
    )


def _make_charts(
    season_counts: pd.DataFrame,
    participation: pd.DataFrame,
    team_wins: pd.DataFrame,
    toss_decisions: pd.DataFrame,
    toss_outcomes: pd.DataFrame,
    venue_counts: pd.DataFrame,
    team_innings: pd.DataFrame,
    innings: pd.DataFrame,
    run_counts: pd.DataFrame,
    scoring_trends: pd.DataFrame,
    figures_dir: Path,
) -> list[tuple[str, str]]:
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")
    created: list[tuple[str, str]] = []

    fig, axis = plt.subplots(figsize=(12, 5.5))
    axis.plot(
        season_counts["season"],
        season_counts["matches"],
        color="#D1495B",
        marker="o",
        linewidth=2.5,
    )
    axis.set(
        title="IPL Matches by Season",
        xlabel="Season",
        ylabel="Matches",
    )
    axis.set_xticks(season_counts["season"].tolist())
    axis.tick_params(axis="x", rotation=45)
    fig.tight_layout()
    fig.savefig(figures_dir / "season_match_distribution.png", dpi=160)
    plt.close(fig)
    created.append(("Season-wise match distribution", "season_match_distribution.png"))

    fig, axis = plt.subplots(figsize=(12, 7))
    sns.barplot(
        data=participation.sort_values("matches"),
        x="matches",
        y="team",
        color="#2A9D8F",
        ax=axis,
    )
    axis.set(
        title="Team Match Participation",
        xlabel="Matches played",
        ylabel="Source team label",
    )
    fig.tight_layout()
    fig.savefig(figures_dir / "team_match_participation.png", dpi=160)
    plt.close(fig)
    created.append(("Team-wise match participation", "team_match_participation.png"))

    win_rate = toss_decisions.copy()
    toss_decision_figure = px.bar(
        win_rate,
        x="toss_decision",
        y="matches",
        color="toss_decision",
        text="matches",
        title="Toss Decisions and Match Outcomes",
        hover_data={"match_win_pct": ":.1f", "matches": True},
        labels={
            "toss_decision": "Toss decision",
            "matches": "Matches",
            "match_win_pct": "Toss-winning team also won (%)",
        },
        color_discrete_sequence=["#E76F51", "#457B9D", "#A8DADC"],
    )
    toss_decision_figure.update_traces(textposition="outside")
    _save_plotly(toss_decision_figure, figures_dir / "toss_decision_analysis.html")
    created.append(("Toss decision analysis (interactive)", "toss_decision_analysis.html"))

    toss_outcome_figure = px.bar(
        toss_outcomes,
        x="outcome",
        y="matches",
        color="outcome",
        text="matches",
        title="Toss Winner versus Recorded Match Winner",
        labels={"outcome": "Outcome", "matches": "Matches"},
        color_discrete_sequence=["#2A9D8F", "#E9C46A", "#8D99AE"],
    )
    toss_outcome_figure.update_traces(textposition="outside")
    _save_plotly(toss_outcome_figure, figures_dir / "toss_winner_vs_match_winner.html")
    created.append(("Toss winner versus match winner (interactive)", "toss_winner_vs_match_winner.html"))

    venue_figure = px.bar(
        venue_counts.sort_values("matches"),
        x="matches",
        y="venue",
        orientation="h",
        title="Venues by Match Count (Top 15)",
        labels={"venue": "Venue", "matches": "Matches"},
        color="matches",
        color_continuous_scale="Teal",
    )
    _save_plotly(venue_figure, figures_dir / "venue_match_distribution.html")
    created.append(("Venue-wise match distribution (interactive)", "venue_match_distribution.html"))

    wins_figure = px.bar(
        team_wins.sort_values("wins"),
        x="wins",
        y="team",
        orientation="h",
        title="Recorded Match Wins by Team",
        labels={"team": "Source team label", "wins": "Wins"},
        color="wins",
        color_continuous_scale="Sunset",
    )
    _save_plotly(wins_figure, figures_dir / "team_match_wins.html")
    created.append(("Most successful teams by recorded wins (interactive)", "team_match_wins.html"))

    score_figure = px.bar(
        team_innings.head(15).sort_values("total_runs"),
        x="total_runs",
        y="label",
        orientation="h",
        hover_data=["match_id", "inning", "batting_team", "venue"],
        title="Highest Team Innings Scores (Regular Innings)",
        labels={"label": "Team · match · innings", "total_runs": "Runs"},
        color="total_runs",
        color_continuous_scale="Oranges",
    )
    _save_plotly(score_figure, figures_dir / "highest_team_scores.html")
    created.append(("Highest team scores (interactive)", "highest_team_scores.html"))

    run_figure = px.bar(
        run_counts,
        x="runs",
        y="deliveries",
        title="Runs Recorded per Delivery",
        labels={"runs": "Runs on delivery (including extras)", "deliveries": "Delivery records"},
        color="deliveries",
        color_continuous_scale="Blues",
    )
    _save_plotly(run_figure, figures_dir / "run_distribution.html")
    created.append(("Run distribution (interactive)", "run_distribution.html"))

    wicket_figure = px.histogram(
        innings,
        x="wickets",
        nbins=max(1, int(innings["wickets"].max()) + 1),
        title="Wicket Distribution per Regular Innings",
        labels={"wickets": "Wickets", "count": "Innings"},
        color_discrete_sequence=["#D1495B"],
    )
    _save_plotly(wicket_figure, figures_dir / "wicket_distribution.html")
    created.append(("Wicket distribution (interactive)", "wicket_distribution.html"))

    trend_figure = go.Figure()
    trend_figure.add_trace(
        go.Scatter(
            x=scoring_trends["inning"],
            y=scoring_trends["mean_runs"],
            name="Mean",
            mode="lines+markers",
            line={"color": "#D1495B", "width": 3},
        )
    )
    trend_figure.add_trace(
        go.Scatter(
            x=scoring_trends["inning"],
            y=scoring_trends["median_runs"],
            name="Median",
            mode="lines+markers",
            line={"color": "#457B9D", "width": 3},
        )
    )
    trend_figure.update_layout(
        title="Scoring Trends across Innings",
        xaxis_title="Innings number",
        yaxis_title="Team runs per innings",
    )
    _save_plotly(trend_figure, figures_dir / "innings_scoring_trends.html")
    created.append(("Scoring trends across innings (interactive)", "innings_scoring_trends.html"))

    return created


def analyze(
    matches_path: Path = PROCESSED_DIR / MATCH_FILE,
    deliveries_path: Path = PROCESSED_DIR / DELIVERY_FILE,
    figures_dir: Path = FIGURES_DIR,
    report_path: Path = REPORT_PATH,
) -> dict[str, Any]:
    """Analyze the cleaned outputs and generate charts and a Markdown report."""
    for path in (matches_path, deliveries_path):
        if not path.is_file():
            raise FileNotFoundError(f"Cleaned input is missing: {path}")

    matches = pd.read_csv(matches_path, parse_dates=["date"])
    deliveries = pd.read_csv(deliveries_path)
    required_match_columns = {
        "id",
        "season",
        "team1",
        "team2",
        "toss_winner",
        "toss_decision",
        "winner",
        "venue",
    }
    required_delivery_columns = {
        "match_id",
        "inning",
        "batting_team",
        "total_runs",
        "wide_runs",
        "noball_runs",
    }
    missing_matches = sorted(required_match_columns - set(matches.columns))
    missing_deliveries = sorted(required_delivery_columns - set(deliveries.columns))
    if missing_matches or missing_deliveries:
        raise ValueError(
            f"Cleaned input schema is incomplete. Matches: {missing_matches}; "
            f"deliveries: {missing_deliveries}"
        )

    regular = deliveries.loc[deliveries["is_super_over"].eq(0)].copy()
    season_counts = (
        matches.groupby("season", as_index=False)
        .agg(matches=("id", "nunique"))
        .sort_values("season")
    )
    participation_rows = matches.melt(
        id_vars=["id"],
        value_vars=["team1", "team2"],
        value_name="team",
    )
    participation = (
        participation_rows.groupby("team", as_index=False)
        .agg(matches=("id", "nunique"))
        .sort_values(["matches", "team"], ascending=[False, True])
    )
    team_wins = (
        matches.loc[matches["winner"].notna()]
        .groupby("winner", as_index=False)
        .agg(wins=("id", "nunique"))
        .rename(columns={"winner": "team"})
        .sort_values(["wins", "team"], ascending=[False, True])
    )

    decision_frame = matches.loc[
        matches["toss_decision"].notna()
    ].copy()
    decision_frame["toss_winner_also_won"] = (
        decision_frame["winner"].notna()
        & decision_frame["toss_winner"].eq(decision_frame["winner"])
    )
    toss_decisions = (
        decision_frame.groupby("toss_decision", as_index=False)
        .agg(
            matches=("id", "nunique"),
            decided_matches=("winner", "count"),
            toss_winner_match_wins=("toss_winner_also_won", "sum"),
        )
    )
    toss_decisions["match_win_pct"] = (
        toss_decisions["toss_winner_match_wins"]
        .div(toss_decisions["decided_matches"].replace(0, pd.NA))
        .mul(100)
    )
    toss_decisions["match_win_pct"] = toss_decisions["match_win_pct"].fillna(0)
    toss_outcome_frame = decision_frame.loc[
        decision_frame["winner"].notna()
    ].copy()
    toss_outcome_frame["outcome"] = toss_outcome_frame.apply(
        lambda row: (
            "Toss winner also won"
            if row["toss_winner"] == row["winner"]
            else "Toss winner lost"
        ),
        axis=1,
    )
    no_result_tosses = int(decision_frame["winner"].isna().sum())
    toss_outcomes = (
        toss_outcome_frame["outcome"]
        .value_counts()
        .rename_axis("outcome")
        .reset_index(name="matches")
    )
    if no_result_tosses:
        toss_outcomes = pd.concat(
            [
                toss_outcomes,
                pd.DataFrame(
                    [{"outcome": "No result", "matches": no_result_tosses}]
                ),
            ],
            ignore_index=True,
        )

    venue_counts = (
        matches.groupby("venue", dropna=False, as_index=False)
        .agg(matches=("id", "nunique"))
        .sort_values(["matches", "venue"], ascending=[False, True])
        .head(15)
    )

    innings_keys = ["match_id", "inning", "batting_team"]
    innings = (
        regular.groupby(innings_keys, as_index=False)
        .agg(
            total_runs=("total_runs", "sum"),
            delivery_records=("ball", "size"),
        )
    )
    if "dismissal_kind" in regular.columns:
        dismissal_kind = regular["dismissal_kind"].astype("string")
        wicket_rows = regular.loc[
            regular["player_dismissed"].notna()
            & dismissal_kind.str.casefold().ne("retired hurt").fillna(False)
        ]
        wicket_counts = (
            wicket_rows.groupby(innings_keys, as_index=False)
            .agg(wickets=("player_dismissed", "count"))
        )
    else:
        wicket_counts = pd.DataFrame(columns=innings_keys + ["wickets"])
    innings = innings.merge(wicket_counts, on=innings_keys, how="left")
    innings["wickets"] = innings["wickets"].fillna(0).astype("int64")

    match_context = matches[["id", "season", "venue"]].rename(
        columns={"id": "match_id"}
    )
    innings = innings.merge(match_context, on="match_id", how="left")
    innings["label"] = innings.apply(
        lambda row: (
            f"{row['batting_team']} · match {row['match_id']} · "
            f"innings {row['inning']}"
        ),
        axis=1,
    )
    team_innings = innings.sort_values(
        ["total_runs", "match_id", "inning"], ascending=[False, True, True]
    ).reset_index(drop=True)
    run_counts = (
        regular["total_runs"]
        .value_counts()
        .sort_index()
        .rename_axis("runs")
        .reset_index(name="deliveries")
    )
    scoring_trends = (
        innings.groupby("inning", as_index=False)
        .agg(
            mean_runs=("total_runs", "mean"),
            median_runs=("total_runs", "median"),
            innings=("match_id", "size"),
        )
        .sort_values("inning")
    )

    dismissal_counts = (
        regular["dismissal_kind"]
        .value_counts(dropna=True)
        .rename_axis("dismissal_kind")
        .reset_index(name="dismissal_records")
    ) if "dismissal_kind" in regular.columns else pd.DataFrame(
        columns=["dismissal_kind", "dismissal_records"]
    )
    run_distribution_rows = [
        [int(row.runs), int(row.deliveries)]
        for row in run_counts.itertuples(index=False)
    ]
    wicket_distribution = (
        innings["wickets"]
        .value_counts()
        .sort_index()
        .rename_axis("wickets")
        .reset_index(name="innings")
    )
    wicket_distribution_rows = [
        [int(row.wickets), int(row.innings)]
        for row in wicket_distribution.itertuples(index=False)
    ]
    regular_wicket_events = int(
        dismissal_counts.loc[
            dismissal_counts["dismissal_kind"].str.casefold().ne("retired hurt"),
            "dismissal_records",
        ].sum()
    )

    charts = _make_charts(
        season_counts,
        participation,
        team_wins,
        toss_decisions,
        toss_outcomes,
        venue_counts,
        team_innings,
        innings,
        run_counts,
        scoring_trends,
        figures_dir,
    )

    toss_denominator = int(decision_frame["winner"].notna().sum())
    toss_winner_match_wins = int(
        (
            decision_frame["winner"].notna()
            & decision_frame["toss_winner"].eq(decision_frame["winner"])
        ).sum()
    )
    toss_rate = (
        100 * toss_winner_match_wins / toss_denominator
        if toss_denominator
        else 0.0
    )
    wide_count = int(regular["wide_runs"].gt(0).sum())
    no_ball_count = int(regular["noball_runs"].gt(0).sum())
    legal_count = int(
        regular["wide_runs"].eq(0).mul(regular["noball_runs"].eq(0)).sum()
    )
    highest_score = team_innings.iloc[0]
    highest_wicket_innings = innings.sort_values(
        ["wickets", "match_id"], ascending=[False, True]
    ).iloc[0]
    zero_run_share = (
        100 * int(regular["total_runs"].eq(0).sum()) / len(regular)
        if len(regular)
        else 0.0
    )

    season_rows = [
        [int(row.season), int(row.matches)]
        for row in season_counts.itertuples(index=False)
    ]
    participation_rows_for_report = [
        [row.team, int(row.matches)]
        for row in participation.itertuples(index=False)
    ]
    wins_rows = [
        [row.team, int(row.wins)]
        for row in team_wins.head(10).itertuples(index=False)
    ]
    toss_rows = [
        [
            row.toss_decision,
            int(row.matches),
            int(row.decided_matches),
            int(row.toss_winner_match_wins),
            f"{row.match_win_pct:.1f}%",
        ]
        for row in toss_decisions.itertuples(index=False)
    ]
    venue_rows = [
        [row.venue, int(row.matches)]
        for row in venue_counts.head(10).itertuples(index=False)
    ]
    highest_score_rows = [
        [
            row.batting_team,
            int(row.match_id),
            int(row.inning),
            int(row.total_runs),
            row.venue,
        ]
        for row in team_innings.head(10).itertuples(index=False)
    ]
    trend_rows = [
        [
            int(row.inning),
            int(row.innings),
            f"{row.mean_runs:.2f}",
            f"{row.median_runs:.1f}",
        ]
        for row in scoring_trends.itertuples(index=False)
    ]
    dismissal_rows = [
        [row.dismissal_kind, int(row.dismissal_records)]
        for row in dismissal_counts.itertuples(index=False)
    ]

    chart_links = "\n".join(
        f"- [{title}](figures/{filename})" for title, filename in charts
    )
    report = f"""# Exploratory Data Analysis Report

## Scope

Analysis uses `Data/processed/cleaned_matches.csv` and
`Data/processed/cleaned_deliveries.csv`. It does not alter source or processed
data. Super-over delivery rows are excluded from innings-score, run-per-delivery,
wicket-distribution, and innings-scoring comparisons so those charts describe
regular innings. Match-winner summaries exclude matches with a missing winner.
Team labels are kept exactly as supplied in the source files.

## Overview

- Matches: {matches["id"].nunique()}
- Cleaned delivery records: {len(deliveries)}
- Regular-innings delivery records analyzed: {len(regular)}
- Seasons: {int(season_counts["season"].min())}–{int(season_counts["season"].max())}
- Distinct team labels participating: {participation["team"].nunique()}
- Matches without a recorded winner: {int(matches["winner"].isna().sum())}
- Total runs in cleaned delivery records: {int(deliveries["total_runs"].sum())}
- Regular innings analyzed: {len(innings)}
- Wide delivery records in regular innings: {wide_count}
- No-ball delivery records in regular innings: {no_ball_count}
- Legal delivery records (excluding wides and no-balls): {legal_count}
- Wicket events in regular innings, excluding `retired hurt`:
  {regular_wicket_events}
- Zero-run regular delivery share: {zero_run_share:.2f}%

## 1. Season-wise match distribution

{_markdown_table(["Season", "Matches"], season_rows)}

![Season-wise match distribution](figures/season_match_distribution.png)

## 2. Team-wise match participation

Participation counts each match for both participating teams. Source-provided
team labels remain separate; this avoids silently merging names.

{_markdown_table(["Team label", "Matches"], participation_rows_for_report)}

![Team match participation](figures/team_match_participation.png)

## 3. Most successful teams

Wins use the recorded `winner` field. Three no-result matches have no winner
and are excluded. This is a raw label-based count; it does not merge aliases.

{_markdown_table(["Team label", "Recorded wins"], wins_rows)}

## 4–5. Toss decision and toss winner versus match winner

The toss-decision win percentage uses only matches with a recorded winner as
the denominator; no-result matches are reported separately and excluded from
that percentage.

{_markdown_table(["Decision", "Matches", "With winner", "Toss winner also won", "Rate"], toss_rows)}

Across matches with a recorded winner, the toss-winning team also appears as
the recorded match winner in {toss_winner_match_wins} of {toss_denominator}
matches ({toss_rate:.2f}%).

- Toss outcome categories: {", ".join(f"{row.outcome}: {int(row.matches)}" for row in toss_outcomes.itertuples(index=False))}

Interactive charts:

- [Toss decision analysis](figures/toss_decision_analysis.html)
- [Toss winner versus match winner](figures/toss_winner_vs_match_winner.html)

## 6. Venue-wise match distribution

Top venues are shown below; the interactive chart contains the same top-15
venue selection.

{_markdown_table(["Venue", "Matches"], venue_rows)}

[Interactive venue chart](figures/venue_match_distribution.html)

## 7. Highest team scores

Team innings totals sum `total_runs` by match, innings, and batting team.
Regular innings only are included; super overs are excluded.

{_markdown_table(["Team", "Match ID", "Innings", "Runs", "Venue"], highest_score_rows)}

Highest observed regular-innings total: **{int(highest_score["total_runs"])}**
runs by **{highest_score["batting_team"]}** in match
**{int(highest_score["match_id"])}**, innings **{int(highest_score["inning"])}**
({highest_score["venue"]}).

[Interactive highest-scores chart](figures/highest_team_scores.html)

## 8. Run distribution

The distribution counts runs per recorded regular-innings delivery, including
runs recorded as extras. Wides and no-balls are retained as delivery records
and are not counted as legal balls.

- Runs: {int(regular["total_runs"].min())} to {int(regular["total_runs"].max())} per record
- Zero-run share: {zero_run_share:.2f}%

{_markdown_table(["Runs on delivery", "Delivery records"], run_distribution_rows)}

[Interactive run distribution](figures/run_distribution.html)

## 9. Wicket distribution and dismissal types

Wicket totals are counted from dismissal records, excluding `retired hurt`,
which is present as a player-dismissed record in this source but is not a
bowler/team wicket. Other dismissal categories are preserved.

- Highest wicket count in a regular innings: {int(highest_wicket_innings["wickets"])}
  ({highest_wicket_innings["batting_team"]}, match
  {int(highest_wicket_innings["match_id"])}, innings
  {int(highest_wicket_innings["inning"])})
- Regular-innings wicket events excluding `retired hurt`: {regular_wicket_events}

{_markdown_table(["Wickets in innings", "Number of innings"], wicket_distribution_rows)}

{_markdown_table(["Dismissal kind", "Records"], dismissal_rows)}

[Interactive wicket distribution](figures/wicket_distribution.html)

## 10. Scoring trends across innings

{_markdown_table(["Innings", "Innings count", "Mean runs", "Median runs"], trend_rows)}

[Interactive innings scoring trends](figures/innings_scoring_trends.html)

## Generated charts

{chart_links}

## Interpretation limits

These are descriptive statistics for the supplied historical files, not causal
claims. Team-name variants are retained as distinct labels. No player-ranking,
predictive-model, or dashboard work is included in this phase.
"""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report, encoding="utf-8")
    return {
        "matches": len(matches),
        "deliveries": len(deliveries),
        "regular_deliveries": len(regular),
        "innings": len(innings),
        "season_counts": season_counts,
        "participation": participation,
        "team_wins": team_wins,
        "toss_decisions": toss_decisions,
        "toss_outcomes": toss_outcomes,
        "venue_counts": venue_counts,
        "team_innings": team_innings,
        "innings_summary": innings,
        "scoring_trends": scoring_trends,
        "dismissal_counts": dismissal_counts,
        "charts": charts,
        "toss_winner_match_wins": toss_winner_match_wins,
        "toss_denominator": toss_denominator,
        "legal_delivery_records": legal_count,
    }


def main() -> None:
    result = analyze()
    print("Exploratory analysis completed.")
    print(f"Matches: {result['matches']}; delivery records: {result['deliveries']}")
    print(f"Charts generated: {len(result['charts'])}")
    print(f"Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
