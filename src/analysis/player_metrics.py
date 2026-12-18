"""Cricket-aware player, team, season, and comparison calculations."""

from __future__ import annotations

from typing import Any

import pandas as pd


BOWLER_CREDITED_DISMISSALS = frozenset(
    {"bowled", "caught", "caught and bowled", "lbw", "stumped", "hit wicket"}
)
RETIRED_HURT = "retired hurt"
MATCH_COLUMNS = {"id", "season", "team1", "team2", "winner"}
DELIVERY_COLUMNS = {
    "match_id",
    "inning",
    "is_super_over",
    "batting_team",
    "batsman",
    "non_striker",
    "bowler",
    "batsman_runs",
    "wide_runs",
    "bye_runs",
    "legbye_runs",
    "noball_runs",
    "penalty_runs",
    "total_runs",
    "player_dismissed",
    "dismissal_kind",
}


def _require_schema(
    matches: pd.DataFrame, deliveries: pd.DataFrame
) -> None:
    missing_matches = sorted(MATCH_COLUMNS - set(matches.columns))
    missing_deliveries = sorted(DELIVERY_COLUMNS - set(deliveries.columns))
    if missing_matches or missing_deliveries:
        raise ValueError(
            "Cleaned dataset is missing required columns. "
            f"matches.csv: {missing_matches}; deliveries.csv: {missing_deliveries}"
        )


def _regular_deliveries(
    matches: pd.DataFrame, deliveries: pd.DataFrame
) -> pd.DataFrame:
    _require_schema(matches, deliveries)
    regular = deliveries.loc[deliveries["is_super_over"].eq(0)].copy()
    season_by_match = matches.set_index("id")["season"]
    regular["season"] = regular["match_id"].map(season_by_match)
    if regular["season"].isna().any():
        raise ValueError("A regular delivery row has no matching season.")
    regular["season"] = regular["season"].astype("int64")
    return regular


def _appearances(regular: pd.DataFrame) -> pd.DataFrame:
    appearance_rows = pd.concat(
        [
            regular[["match_id", "inning", "season", "batsman"]].rename(
                columns={"batsman": "player"}
            ),
            regular[["match_id", "inning", "season", "non_striker"]].rename(
                columns={"non_striker": "player"}
            ),
            regular[["match_id", "inning", "season", "player_dismissed"]].rename(
                columns={"player_dismissed": "player"}
            ),
        ],
        ignore_index=True,
    )
    return (
        appearance_rows.dropna(subset=["player"])
        .drop_duplicates(["player", "match_id", "inning", "season"])
        .reset_index(drop=True)
    )


def _group_columns(seasonal: bool) -> list[str]:
    return ["player", "season"] if seasonal else ["player"]


def _batting_stats(
    regular: pd.DataFrame, seasonal: bool
) -> pd.DataFrame:
    output_keys = _group_columns(seasonal)
    appearances = _appearances(regular)
    appearance_keys = ["player", "match_id", "inning", "season"]

    innings_runs = (
        regular.groupby(
            ["batsman", "match_id", "inning", "season"], as_index=False
        )
        .agg(innings_runs=("batsman_runs", "sum"))
        .rename(columns={"batsman": "player"})
    )
    player_innings = appearances.merge(
        innings_runs,
        on=appearance_keys,
        how="left",
        validate="one_to_one",
    )
    player_innings["innings_runs"] = (
        player_innings["innings_runs"].fillna(0).astype("int64")
    )
    inning_aggregations: dict[str, tuple[str, Any]] = {
        "total_runs": ("innings_runs", "sum"),
        "innings_played": ("innings_runs", "size"),
        "highest_score": ("innings_runs", "max"),
        "fifties": (
            "innings_runs",
            lambda scores: int(scores.ge(50).mul(scores.lt(100)).sum()),
        ),
        "hundreds": ("innings_runs", lambda scores: int(scores.ge(100).sum())),
    }
    stats = player_innings.groupby(output_keys, as_index=False).agg(
        **inning_aggregations
    )

    batter_events = regular.assign(
        balls_faced=regular["wide_runs"].eq(0).astype("int64"),
        fours=regular["batsman_runs"].eq(4).astype("int64"),
        sixes=regular["batsman_runs"].eq(6).astype("int64"),
    )
    event_keys = ["batsman", "season"] if seasonal else ["batsman"]
    batter_counts = (
        batter_events.groupby(event_keys, as_index=False)
        .agg(
            balls_faced=("balls_faced", "sum"),
            fours=("fours", "sum"),
            sixes=("sixes", "sum"),
        )
        .rename(columns={"batsman": "player"})
    )
    stats = stats.merge(
        batter_counts, on=output_keys, how="left", validate="one_to_one"
    )

    dismissal_events = regular.loc[
        regular["player_dismissed"].notna()
        & regular["dismissal_kind"]
        .astype("string")
        .str.casefold()
        .ne(RETIRED_HURT)
    ]
    dismissal_keys = (
        ["player_dismissed", "season"] if seasonal else ["player_dismissed"]
    )
    dismissals = (
        dismissal_events.groupby(dismissal_keys, as_index=False)
        .agg(times_dismissed=("player_dismissed", "size"))
        .rename(columns={"player_dismissed": "player"})
    )
    stats = stats.merge(
        dismissals, on=output_keys, how="left", validate="one_to_one"
    )

    zero_count_columns = [
        "balls_faced",
        "fours",
        "sixes",
        "times_dismissed",
    ]
    for column in zero_count_columns:
        stats[column] = stats[column].fillna(0).astype("int64")
    stats["not_outs"] = stats["innings_played"] - stats["times_dismissed"]
    if stats["not_outs"].lt(0).any():
        raise ValueError("A batter has more dismissals than innings played.")

    stats["batting_average"] = stats["total_runs"].div(
        stats["times_dismissed"].where(stats["times_dismissed"].ne(0))
    )
    stats["strike_rate"] = (
        stats["total_runs"].div(
            stats["balls_faced"].where(stats["balls_faced"].ne(0))
        )
        * 100
    )
    columns = [
        *output_keys,
        "total_runs",
        "innings_played",
        "times_dismissed",
        "not_outs",
        "batting_average",
        "balls_faced",
        "strike_rate",
        "fours",
        "sixes",
        "highest_score",
        "fifties",
        "hundreds",
    ]
    return stats[columns].sort_values(
        ["total_runs", "player"], ascending=[False, True]
    ).reset_index(drop=True)


def calculate_batting_stats(
    matches: pd.DataFrame, deliveries: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return career and season batting summaries from regular innings."""
    regular = _regular_deliveries(matches, deliveries)
    return _batting_stats(regular, seasonal=False), _batting_stats(
        regular, seasonal=True
    )


def _format_cricket_overs(legal_balls: int) -> str:
    return f"{legal_balls // 6}.{legal_balls % 6}"


def _bowling_stats(
    regular: pd.DataFrame, seasonal: bool
) -> pd.DataFrame:
    output_keys = _group_columns(seasonal)
    bowling_events = regular.copy()
    bowling_events["bowler_runs_conceded"] = (
        bowling_events["batsman_runs"]
        + bowling_events["wide_runs"]
        + bowling_events["noball_runs"]
    )
    bowling_events["legal_balls"] = (
        bowling_events["wide_runs"].eq(0)
        & bowling_events["noball_runs"].eq(0)
    ).astype("int64")
    bowling_events["bowler_wickets"] = (
        bowling_events["player_dismissed"].notna()
        & bowling_events["dismissal_kind"]
        .astype("string")
        .str.casefold()
        .isin(BOWLER_CREDITED_DISMISSALS)
    ).astype("int64")

    event_keys = ["bowler", "season"] if seasonal else ["bowler"]
    stats = (
        bowling_events.groupby(event_keys, as_index=False)
        .agg(
            runs_conceded=("bowler_runs_conceded", "sum"),
            legal_balls_bowled=("legal_balls", "sum"),
            wickets=("bowler_wickets", "sum"),
        )
        .rename(columns={"bowler": "player"})
    )

    innings_keys = [
        "bowler",
        "match_id",
        "inning",
        "season",
    ]
    bowling_innings = (
        bowling_events.groupby(innings_keys, as_index=False)
        .agg(
            innings_runs_conceded=("bowler_runs_conceded", "sum"),
            innings_wickets=("bowler_wickets", "sum"),
        )
        .rename(columns={"bowler": "player"})
    )
    haul_stats = (
        bowling_innings.assign(
            four_wicket_haul=bowling_innings["innings_wickets"].eq(4).astype("int64"),
            five_wicket_haul=bowling_innings["innings_wickets"].ge(5).astype("int64"),
        )
        .groupby(output_keys, as_index=False)
        .agg(
            innings_bowled=("innings_wickets", "size"),
            four_wicket_hauls=("four_wicket_haul", "sum"),
            five_wicket_hauls=("five_wicket_haul", "sum"),
        )
    )
    stats = stats.merge(
        haul_stats, on=output_keys, how="left", validate="one_to_one"
    )

    sort_columns = [
        *output_keys,
        "innings_wickets",
        "innings_runs_conceded",
        "match_id",
        "inning",
    ]
    ascending = [True] * len(output_keys) + [False, True, True, True]
    best = (
        bowling_innings.sort_values(sort_columns, ascending=ascending)
        .drop_duplicates(output_keys, keep="first")
        [output_keys + ["innings_wickets", "innings_runs_conceded"]]
        .rename(
            columns={
                "innings_wickets": "best_wickets",
                "innings_runs_conceded": "best_runs_conceded",
            }
        )
    )
    stats = stats.merge(best, on=output_keys, how="left", validate="one_to_one")
    stats["best_figures"] = stats.apply(
        lambda row: f"{int(row['best_wickets'])}/{int(row['best_runs_conceded'])}",
        axis=1,
    )
    stats["overs"] = stats["legal_balls_bowled"].map(_format_cricket_overs)
    stats["overs_decimal"] = stats["legal_balls_bowled"] / 6
    stats["economy_rate"] = stats["runs_conceded"].div(
        stats["legal_balls_bowled"].where(stats["legal_balls_bowled"].ne(0))
    ) * 6
    stats["bowling_average"] = stats["runs_conceded"].div(
        stats["wickets"].where(stats["wickets"].ne(0))
    )
    stats["bowling_strike_rate"] = stats["legal_balls_bowled"].div(
        stats["wickets"].where(stats["wickets"].ne(0))
    )
    columns = [
        *output_keys,
        "wickets",
        "runs_conceded",
        "legal_balls_bowled",
        "overs",
        "overs_decimal",
        "economy_rate",
        "bowling_average",
        "bowling_strike_rate",
        "best_figures",
        "best_wickets",
        "best_runs_conceded",
        "innings_bowled",
        "four_wicket_hauls",
        "five_wicket_hauls",
    ]
    return stats[columns].sort_values(
        ["wickets", "runs_conceded", "player"],
        ascending=[False, True, True],
    ).reset_index(drop=True)


def calculate_bowling_stats(
    matches: pd.DataFrame, deliveries: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return career and season bowling summaries from regular innings."""
    regular = _regular_deliveries(matches, deliveries)
    return _bowling_stats(regular, seasonal=False), _bowling_stats(
        regular, seasonal=True
    )


def _team_metrics(
    participants: pd.DataFrame, innings: pd.DataFrame, seasonal: bool
) -> pd.DataFrame:
    group_keys = ["team", "season"] if seasonal else ["team"]
    metrics = (
        participants.groupby(group_keys, as_index=False)
        .agg(
            matches_played=("match_id", "nunique"),
            wins=("won", "sum"),
            losses=("lost", "sum"),
        )
    )
    score_keys = ["batting_team", "season"] if seasonal else ["batting_team"]
    scores = (
        innings.groupby(score_keys, as_index=False)
        .agg(
            innings_played=("total_runs", "size"),
            total_runs_scored=("total_runs", "sum"),
            highest_score=("total_runs", "max"),
        )
        .rename(columns={"batting_team": "team"})
    )
    metrics = metrics.merge(
        scores, on=group_keys, how="left", validate="one_to_one"
    )
    count_columns = [
        "innings_played",
        "total_runs_scored",
        "highest_score",
    ]
    for column in count_columns:
        metrics[column] = metrics[column].fillna(0).astype("int64")
    metrics["decided_matches"] = metrics["wins"] + metrics["losses"]
    metrics["win_percentage"] = metrics["wins"].div(
        metrics["decided_matches"].where(metrics["decided_matches"].ne(0))
    ) * 100
    metrics["average_score"] = metrics["total_runs_scored"].div(
        metrics["innings_played"].where(metrics["innings_played"].ne(0))
    )
    return metrics


def calculate_team_stats(
    matches: pd.DataFrame, deliveries: pd.DataFrame
) -> pd.DataFrame:
    """Return all-season and per-season team performance rows."""
    regular = _regular_deliveries(matches, deliveries)
    participants = matches.melt(
        id_vars=["id", "season", "winner"],
        value_vars=["team1", "team2"],
        var_name="team_position",
        value_name="team",
    ).rename(columns={"id": "match_id"})
    participants = participants.drop_duplicates(["match_id", "team"]).copy()
    participants["won"] = (
        participants["winner"].notna()
        & participants["team"].eq(participants["winner"])
    ).astype("int64")
    participants["lost"] = (
        participants["winner"].notna()
        & participants["team"].ne(participants["winner"])
    ).astype("int64")

    innings = (
        regular.groupby(
            ["match_id", "inning", "batting_team", "season"], as_index=False
        )
        .agg(total_runs=("total_runs", "sum"))
    )
    all_seasons = _team_metrics(participants, innings, seasonal=False)
    all_seasons.insert(0, "period", "all_seasons")
    all_seasons.insert(1, "season", pd.NA)
    by_season = _team_metrics(participants, innings, seasonal=True)
    by_season.insert(0, "period", "season")
    team_stats = pd.concat([all_seasons, by_season], ignore_index=True)
    team_stats["season"] = team_stats["season"].astype("Int64")
    return team_stats[
        [
            "period",
            "season",
            "team",
            "matches_played",
            "wins",
            "losses",
            "decided_matches",
            "win_percentage",
            "innings_played",
            "total_runs_scored",
            "average_score",
            "highest_score",
        ]
    ].sort_values(
        ["period", "season", "team"],
        na_position="first",
    ).reset_index(drop=True)


def _leader_names(
    frame: pd.DataFrame, group: str, metric: str, output_name: str
) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=[group, output_name, f"{output_name}_value"])
    maxima = frame.groupby(group)[metric].transform("max")
    leaders = frame.loc[frame[metric].eq(maxima)]
    return (
        leaders.groupby(group, as_index=False)
        .agg(
            **{
                output_name: ("player" if "player" in leaders.columns else "team", lambda values: " | ".join(sorted(set(values)))),
                f"{output_name}_value": (metric, "max"),
            }
        )
    )


def calculate_season_stats(
    matches: pd.DataFrame,
    deliveries: pd.DataFrame,
    batting_by_season: pd.DataFrame,
    bowling_by_season: pd.DataFrame,
    team_stats: pd.DataFrame,
) -> pd.DataFrame:
    """Return season totals and leaders from regular innings."""
    regular = _regular_deliveries(matches, deliveries)
    match_totals = (
        matches.groupby("season", as_index=False)
        .agg(total_matches=("id", "nunique"))
    )
    season_runs = (
        regular.groupby("season", as_index=False)
        .agg(total_runs=("total_runs", "sum"))
    )
    innings = (
        regular.groupby(
            ["season", "match_id", "inning", "batting_team"], as_index=False
        )
        .agg(team_score=("total_runs", "sum"))
    )
    highest_scores = (
        innings.groupby("season", as_index=False)
        .agg(highest_team_score=("team_score", "max"))
    )
    season_stats = (
        match_totals.merge(season_runs, on="season", validate="one_to_one")
        .merge(highest_scores, on="season", validate="one_to_one")
    )
    season_stats["average_runs_per_match"] = (
        season_stats["total_runs"] / season_stats["total_matches"]
    )

    run_leaders = _leader_names(
        batting_by_season, "season", "total_runs", "leading_run_scorer"
    ).rename(columns={"leading_run_scorer_value": "leading_run_scorer_runs"})
    wicket_leaders = _leader_names(
        bowling_by_season, "season", "wickets", "leading_wicket_taker"
    ).rename(columns={"leading_wicket_taker_value": "leading_wicket_taker_wickets"})
    season_teams = team_stats.loc[team_stats["period"].eq("season")]
    team_leaders = _leader_names(
        season_teams.rename(columns={"team": "player"}),
        "season",
        "wins",
        "most_successful_team",
    ).rename(columns={"most_successful_team_value": "most_successful_team_wins"})

    season_stats = (
        season_stats.merge(run_leaders, on="season", validate="one_to_one")
        .merge(wicket_leaders, on="season", validate="one_to_one")
        .merge(team_leaders, on="season", validate="one_to_one")
    )
    return season_stats.sort_values("season").reset_index(drop=True)


def _period_frame(frame: pd.DataFrame, period: str) -> pd.DataFrame:
    result = frame.copy()
    result["period"] = period
    if "season" not in result.columns:
        result["season"] = pd.Series(pd.NA, index=result.index, dtype="Int64")
    else:
        result["season"] = result["season"].astype("Int64")
    return result


def _prefix_metrics(frame: pd.DataFrame, prefix: str) -> pd.DataFrame:
    return frame.rename(
        columns={
            column: (
                column
                if column.startswith(f"{prefix}_")
                else f"{prefix}_{column}"
            )
            for column in frame.columns
            if column not in {"player", "period", "season"}
        }
    )


def create_player_comparison(
    batting_career: pd.DataFrame,
    batting_by_season: pd.DataFrame,
    bowling_career: pd.DataFrame,
    bowling_by_season: pd.DataFrame,
) -> pd.DataFrame:
    """Join career and season player rows for cross-player/season comparisons."""
    batting = pd.concat(
        [
            _period_frame(batting_career, "career"),
            _period_frame(batting_by_season, "season"),
        ],
        ignore_index=True,
    )
    bowling = pd.concat(
        [
            _period_frame(bowling_career, "career"),
            _period_frame(bowling_by_season, "season"),
        ],
        ignore_index=True,
    )
    comparison = _prefix_metrics(batting, "batting").merge(
        _prefix_metrics(bowling, "bowling"),
        on=["player", "period", "season"],
        how="outer",
        validate="one_to_one",
    )
    count_fields = [
        "batting_total_runs",
        "batting_innings_played",
        "batting_times_dismissed",
        "batting_not_outs",
        "batting_balls_faced",
        "batting_fours",
        "batting_sixes",
        "batting_highest_score",
        "batting_fifties",
        "batting_hundreds",
        "bowling_wickets",
        "bowling_runs_conceded",
        "bowling_legal_balls_bowled",
        "bowling_best_wickets",
        "bowling_best_runs_conceded",
        "bowling_innings_bowled",
        "bowling_four_wicket_hauls",
        "bowling_five_wicket_hauls",
    ]
    for column in count_fields:
        comparison[column] = comparison[column].fillna(0).astype("int64")
    comparison["bowling_overs"] = comparison["bowling_overs"].fillna("0.0")
    comparison["bowling_overs_decimal"] = comparison[
        "bowling_overs_decimal"
    ].fillna(0.0)
    comparison["bowling_best_figures"] = comparison[
        "bowling_best_figures"
    ].fillna("")
    return comparison.sort_values(
        ["player", "period", "season"], na_position="first"
    ).reset_index(drop=True)


def calculate_all_metrics(
    matches: pd.DataFrame, deliveries: pd.DataFrame
) -> dict[str, pd.DataFrame]:
    batting_career, batting_by_season = calculate_batting_stats(matches, deliveries)
    bowling_career, bowling_by_season = calculate_bowling_stats(matches, deliveries)
    team_stats = calculate_team_stats(matches, deliveries)
    season_stats = calculate_season_stats(
        matches,
        deliveries,
        batting_by_season,
        bowling_by_season,
        team_stats,
    )
    comparison = create_player_comparison(
        batting_career,
        batting_by_season,
        bowling_career,
        bowling_by_season,
    )
    return {
        "batting": batting_career,
        "batting_season": batting_by_season,
        "bowling": bowling_career,
        "bowling_season": bowling_by_season,
        "team": team_stats,
        "season": season_stats,
        "comparison": comparison,
    }
