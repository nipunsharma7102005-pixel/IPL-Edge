"""Dataset-backed match, venue, toss, and innings-phase aggregations."""

from __future__ import annotations

import pandas as pd

from dashboard.components import DashboardFilters


PHASE_ORDER = ["Powerplay (1-6)", "Middle (7-15)", "Death (16+)"]


def filter_matches(
    matches: pd.DataFrame, filters: DashboardFilters
) -> pd.DataFrame:
    selected = matches
    if filters.season is not None:
        selected = selected.loc[selected["season"].eq(filters.season)]
    if filters.team is not None:
        selected = selected.loc[
            selected["team1"].eq(filters.team) | selected["team2"].eq(filters.team)
        ]
    return selected.copy()


def regular_deliveries(
    deliveries: pd.DataFrame,
    matches: pd.DataFrame,
) -> pd.DataFrame:
    match_ids = matches["id"].unique()
    selected = deliveries.loc[
        deliveries["match_id"].isin(match_ids)
        & deliveries["is_super_over"].eq(0)
    ].copy()
    return selected


def innings_scores(
    matches: pd.DataFrame,
    deliveries: pd.DataFrame,
) -> pd.DataFrame:
    """Return one regular-innings score row with match and venue context."""
    regular = regular_deliveries(deliveries, matches)
    if regular.empty:
        return pd.DataFrame(
            columns=[
                "match_id",
                "inning",
                "batting_team",
                "total_runs",
                "season",
                "venue",
            ]
        )
    scores = (
        regular.groupby(
            ["match_id", "inning", "batting_team"],
            as_index=False,
        )
        .agg(total_runs=("total_runs", "sum"))
    )
    context = matches[["id", "season", "venue"]].rename(
        columns={"id": "match_id"}
    )
    return scores.merge(context, on="match_id", how="left", validate="many_to_one")


def toss_summary(matches: pd.DataFrame) -> pd.DataFrame:
    valid = matches.loc[matches["toss_decision"].notna()].copy()
    if valid.empty:
        return pd.DataFrame(
            columns=[
                "toss_decision",
                "matches",
                "decided_matches",
                "toss_winner_match_wins",
                "win_percentage",
            ]
        )
    valid["toss_winner_match_wins"] = (
        valid["winner"].notna() & valid["winner"].eq(valid["toss_winner"])
    ).astype("int64")
    summary = (
        valid.groupby("toss_decision", as_index=False)
        .agg(
            matches=("id", "nunique"),
            decided_matches=("winner", "count"),
            toss_winner_match_wins=("toss_winner_match_wins", "sum"),
        )
    )
    summary["win_percentage"] = (
        100
        * summary["toss_winner_match_wins"].div(
            summary["decided_matches"].where(summary["decided_matches"].ne(0))
        )
    )
    return summary


def toss_outcomes(matches: pd.DataFrame) -> pd.DataFrame:
    valid = matches.loc[matches["toss_decision"].notna()].copy()
    if valid.empty:
        return pd.DataFrame(columns=["outcome", "matches"])
    valid["outcome"] = "Toss winner lost"
    valid.loc[valid["winner"].isna(), "outcome"] = "No result"
    valid.loc[
        valid["winner"].notna() & valid["winner"].eq(valid["toss_winner"]),
        "outcome",
    ] = "Toss winner also won"
    return (
        valid.groupby("outcome", as_index=False)
        .agg(matches=("id", "nunique"))
        .sort_values("outcome")
    )


def venue_summaries(
    matches: pd.DataFrame,
    deliveries: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    scores = innings_scores(matches, deliveries)
    venue_matches = (
        matches.groupby("venue", as_index=False)
        .agg(matches=("id", "nunique"))
        .sort_values(["matches", "venue"], ascending=[False, True])
    )
    if scores.empty:
        venue_scores = pd.DataFrame(
            columns=["venue", "innings", "average_innings_score", "highest_score"]
        )
    else:
        venue_scores = (
            scores.groupby("venue", as_index=False)
            .agg(
                innings=("total_runs", "size"),
                average_innings_score=("total_runs", "mean"),
                highest_score=("total_runs", "max"),
            )
            .sort_values("average_innings_score", ascending=False)
        )

    participants = pd.concat(
        [
            matches[["id", "season", "venue", "team1", "winner"]].rename(
                columns={"team1": "team"}
            ),
            matches[["id", "season", "venue", "team2", "winner"]].rename(
                columns={"team2": "team"}
            ),
        ],
        ignore_index=True,
    ).drop_duplicates(["id", "team"])
    participants["wins"] = participants["winner"].eq(participants["team"]).astype(
        "int64"
    )
    venue_teams = (
        participants.groupby(["venue", "team"], as_index=False)
        .agg(matches=("id", "nunique"), wins=("wins", "sum"))
        .sort_values(["venue", "wins", "team"], ascending=[True, False, True])
    )
    return venue_matches.merge(venue_scores, on="venue", how="left"), venue_teams


def phase_scoring(deliveries: pd.DataFrame) -> pd.DataFrame:
    regular = deliveries.loc[deliveries["is_super_over"].eq(0)].copy()
    if regular.empty:
        return pd.DataFrame(
            columns=["phase", "total_runs", "legal_balls", "wickets", "run_rate"]
        )
    regular["phase"] = pd.cut(
        regular["over"],
        bins=[0, 6, 15, float("inf")],
        labels=PHASE_ORDER,
        include_lowest=True,
        right=True,
    )
    regular["legal_balls"] = (
        regular["wide_runs"].eq(0) & regular["noball_runs"].eq(0)
    ).astype("int64")
    regular["wickets"] = (
        regular["player_dismissed"].notna()
        & regular["dismissal_kind"].astype("string").ne("retired hurt")
    ).astype("int64")
    summary = (
        regular.groupby("phase", observed=False, as_index=False)
        .agg(
            total_runs=("total_runs", "sum"),
            legal_balls=("legal_balls", "sum"),
            wickets=("wickets", "sum"),
        )
    )
    summary["run_rate"] = (
        6
        * summary["total_runs"].div(
            summary["legal_balls"].where(summary["legal_balls"].ne(0))
        )
    )
    return summary


def over_scoring(deliveries: pd.DataFrame) -> pd.DataFrame:
    regular = deliveries.loc[deliveries["is_super_over"].eq(0)].copy()
    if regular.empty:
        return pd.DataFrame(columns=["over", "average_runs", "innings"])
    innings_overs = (
        regular.groupby(["match_id", "inning", "over"], as_index=False)
        .agg(total_runs=("total_runs", "sum"))
    )
    return (
        innings_overs.groupby("over", as_index=False)
        .agg(
            average_runs=("total_runs", "mean"),
            innings=("match_id", "size"),
        )
        .sort_values("over")
    )


def filter_player_search(frame: pd.DataFrame, query: str) -> pd.DataFrame:
    search = query.strip()
    if not search:
        return frame.copy()
    return frame.loc[
        frame["player"]
        .astype("string")
        .str.contains(search, case=False, na=False, regex=False)
    ].copy()
