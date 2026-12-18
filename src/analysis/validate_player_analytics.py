"""Independent source-to-output checks for Phase 3 player and team metrics."""

from __future__ import annotations

import numpy as np
import pandas as pd


CREDITED_DISMISSALS = {
    "bowled",
    "caught",
    "caught and bowled",
    "lbw",
    "stumped",
    "hit wicket",
}


def _equal(left: pd.Series, right: pd.Series) -> bool:
    if len(left) != len(right):
        return False
    return bool(
        np.allclose(
            pd.to_numeric(left, errors="coerce").to_numpy(dtype=float),
            pd.to_numeric(right, errors="coerce").to_numpy(dtype=float),
            rtol=1e-10,
            atol=1e-10,
            equal_nan=True,
        )
    )


def _career_source_check(
    matches: pd.DataFrame, deliveries: pd.DataFrame, outputs: dict[str, pd.DataFrame]
) -> dict[str, bool]:
    regular = deliveries.loc[deliveries["is_super_over"].eq(0)].copy()

    player_appearances = pd.concat(
        [
            regular[["match_id", "inning", "batsman"]].rename(
                columns={"batsman": "player"}
            ),
            regular[["match_id", "inning", "non_striker"]].rename(
                columns={"non_striker": "player"}
            ),
            regular[["match_id", "inning", "player_dismissed"]].rename(
                columns={"player_dismissed": "player"}
            ),
        ],
        ignore_index=True,
    ).dropna(subset=["player"])
    player_appearances = player_appearances.drop_duplicates(
        ["player", "match_id", "inning"]
    )
    batter_names = sorted(player_appearances["player"].unique())
    batting_reference = pd.DataFrame({"player": batter_names})
    batting_reference = batting_reference.merge(
        player_appearances.groupby("player", as_index=False)
        .agg(innings_played=("inning", "size")),
        on="player",
        how="left",
        validate="one_to_one",
    )
    batter_events = regular.assign(
        balls_faced=regular["wide_runs"].eq(0).astype("int64"),
        fours=regular["batsman_runs"].eq(4).astype("int64"),
        sixes=regular["batsman_runs"].eq(6).astype("int64"),
    )
    batting_counts = (
        batter_events.groupby("batsman", as_index=False)
        .agg(
            total_runs=("batsman_runs", "sum"),
            balls_faced=("balls_faced", "sum"),
            fours=("fours", "sum"),
            sixes=("sixes", "sum"),
        )
        .rename(columns={"batsman": "player"})
    )
    batting_reference = batting_reference.merge(
        batting_counts, on="player", how="left", validate="one_to_one"
    )
    dismissal_events = regular.loc[
        regular["player_dismissed"].notna()
        & regular["dismissal_kind"].astype("string").str.casefold().ne("retired hurt")
    ]
    dismissal_counts = (
        dismissal_events.groupby("player_dismissed", as_index=False)
        .agg(times_dismissed=("player_dismissed", "size"))
        .rename(columns={"player_dismissed": "player"})
    )
    batting_reference = batting_reference.merge(
        dismissal_counts, on="player", how="left", validate="one_to_one"
    )
    player_innings_runs = (
        regular.groupby(["batsman", "match_id", "inning"], as_index=False)
        .agg(innings_runs=("batsman_runs", "sum"))
        .rename(columns={"batsman": "player"})
    )
    innings_reference = (
        player_appearances.merge(
            player_innings_runs,
            on=["player", "match_id", "inning"],
            how="left",
            validate="one_to_one",
        )
        .fillna({"innings_runs": 0})
    )
    player_scores = (
        innings_reference.groupby("player", as_index=False)
        .agg(
            highest_score=("innings_runs", "max"),
            fifties=(
                "innings_runs",
                lambda scores: int(scores.ge(50).mul(scores.lt(100)).sum()),
            ),
            hundreds=("innings_runs", lambda scores: int(scores.ge(100).sum())),
        )
    )
    batting_reference = batting_reference.merge(
        player_scores, on="player", how="left", validate="one_to_one"
    )
    batting_reference[
        ["total_runs", "balls_faced", "fours", "sixes", "times_dismissed"]
    ] = batting_reference[
        ["total_runs", "balls_faced", "fours", "sixes", "times_dismissed"]
    ].fillna(0)
    batting_reference["times_dismissed"] = batting_reference[
        "times_dismissed"
    ].astype("int64")
    batting_reference["not_outs"] = (
        batting_reference["innings_played"] - batting_reference["times_dismissed"]
    )
    batting_reference["batting_average"] = batting_reference["total_runs"].div(
        batting_reference["times_dismissed"].where(
            batting_reference["times_dismissed"].ne(0)
        )
    )
    batting_reference["strike_rate"] = (
        batting_reference["total_runs"].div(
            batting_reference["balls_faced"].where(
                batting_reference["balls_faced"].ne(0)
            )
        )
        * 100
    )
    batting_output = outputs["batting"].sort_values("player").reset_index(drop=True)
    batting_reference = batting_reference.sort_values("player").reset_index(drop=True)
    batting_columns = [
        "total_runs",
        "innings_played",
        "times_dismissed",
        "not_outs",
        "balls_faced",
        "fours",
        "sixes",
        "highest_score",
        "fifties",
        "hundreds",
        "batting_average",
        "strike_rate",
    ]
    batting_ok = len(batting_output) == len(batting_reference) and all(
        _equal(batting_output[column], batting_reference[column])
        for column in batting_columns
    )

    bowling_reference = pd.DataFrame(
        {"player": sorted(regular["bowler"].dropna().unique())}
    )
    bowling_events = regular.assign(
        _runs_conceded=(
            regular["batsman_runs"] + regular["wide_runs"] + regular["noball_runs"]
        ),
        _legal_ball=(
            regular["wide_runs"].eq(0) & regular["noball_runs"].eq(0)
        ).astype("int64"),
        _credited_wicket=(
            regular["player_dismissed"].notna()
            & regular["dismissal_kind"].astype("string").str.casefold().isin(
                CREDITED_DISMISSALS
            )
        ).astype("int64"),
    )
    bowling_counts = (
        bowling_events.groupby("bowler", as_index=False)
        .agg(
            runs_conceded=("_runs_conceded", "sum"),
            legal_balls_bowled=("_legal_ball", "sum"),
            wickets=("_credited_wicket", "sum"),
        )
        .rename(columns={"bowler": "player"})
    )
    bowling_reference = bowling_reference.merge(
        bowling_counts, on="player", how="left", validate="one_to_one"
    )
    bowling_reference["economy_rate"] = (
        6
        * bowling_reference["runs_conceded"].div(
            bowling_reference["legal_balls_bowled"].where(
                bowling_reference["legal_balls_bowled"].ne(0)
            )
        )
    )
    bowling_reference["bowling_average"] = bowling_reference["runs_conceded"].div(
        bowling_reference["wickets"].where(bowling_reference["wickets"].ne(0))
    )
    bowling_reference["bowling_strike_rate"] = bowling_reference[
        "legal_balls_bowled"
    ].div(bowling_reference["wickets"].where(bowling_reference["wickets"].ne(0)))
    bowling_output = outputs["bowling"].sort_values("player").reset_index(drop=True)
    bowling_reference = bowling_reference.sort_values("player").reset_index(drop=True)
    bowling_columns = [
        "wickets",
        "runs_conceded",
        "legal_balls_bowled",
        "economy_rate",
        "bowling_average",
        "bowling_strike_rate",
    ]
    bowling_ok = len(bowling_output) == len(bowling_reference) and all(
        _equal(bowling_output[column], bowling_reference[column])
        for column in bowling_columns
    )
    bowling_innings_reference = (
        bowling_events.groupby(["bowler", "match_id", "inning"], as_index=False)
        .agg(
            innings_runs_conceded=("_runs_conceded", "sum"),
            innings_wickets=("_credited_wicket", "sum"),
        )
        .rename(columns={"bowler": "player"})
    )
    bowling_haul_reference = (
        bowling_innings_reference.assign(
            four_wicket_hauls=bowling_innings_reference["innings_wickets"]
            .eq(4)
            .astype("int64"),
            five_wicket_hauls=bowling_innings_reference["innings_wickets"]
            .ge(5)
            .astype("int64"),
        )
        .groupby("player", as_index=False)
        .agg(
            four_wicket_hauls=("four_wicket_hauls", "sum"),
            five_wicket_hauls=("five_wicket_hauls", "sum"),
        )
    )
    bowling_best_reference = (
        bowling_innings_reference.sort_values(
            ["player", "innings_wickets", "innings_runs_conceded", "match_id", "inning"],
            ascending=[True, False, True, True, True],
        )
        .drop_duplicates("player", keep="first")
        .rename(
            columns={
                "innings_wickets": "best_wickets",
                "innings_runs_conceded": "best_runs_conceded",
            }
        )
    )
    bowling_output = bowling_output.merge(
        bowling_haul_reference,
        on="player",
        how="left",
        validate="one_to_one",
        suffixes=("", "_reference"),
    ).merge(
        bowling_best_reference[["player", "best_wickets", "best_runs_conceded"]],
        on="player",
        how="left",
        validate="one_to_one",
        suffixes=("", "_reference"),
    )
    bowling_spell_ok = bool(
        _equal(
            bowling_output["four_wicket_hauls"],
            bowling_output["four_wicket_hauls_reference"],
        )
        if "four_wicket_hauls_reference" in bowling_output.columns
        else True
    )
    bowling_spell_ok = bowling_spell_ok and _equal(
        bowling_output["five_wicket_hauls"],
        bowling_output["five_wicket_hauls_reference"],
    )
    bowling_spell_ok = bowling_spell_ok and _equal(
        bowling_output["best_wickets"], bowling_output["best_wickets_reference"]
    )
    bowling_spell_ok = bowling_spell_ok and _equal(
        bowling_output["best_runs_conceded"],
        bowling_output["best_runs_conceded_reference"],
    )
    bowling_spell_ok = bowling_spell_ok and (
        bowling_output["best_figures"]
        == bowling_output["best_wickets"].astype(str)
        + "/"
        + bowling_output["best_runs_conceded"].astype(str)
    ).all()

    regular_season = regular.merge(
        matches[["id", "season"]].rename(columns={"id": "match_id"}),
        on="match_id",
        how="left",
        validate="many_to_one",
        suffixes=("", "_source"),
    )
    team_score_reference = (
        regular_season.groupby("batting_team", as_index=False)
        .agg(total_runs_scored=("total_runs", "sum"))
        .rename(columns={"batting_team": "team"})
    )
    career_teams = outputs["team"].loc[
        outputs["team"]["period"].eq("all_seasons")
    ].sort_values("team")
    team_score_reference = (
        career_teams[["team"]]
        .merge(team_score_reference, on="team", how="left", validate="one_to_one")
        .fillna({"total_runs_scored": 0})
        .sort_values("team")
        .reset_index(drop=True)
    )
    career_teams = career_teams.sort_values("team").reset_index(drop=True)
    team_runs_ok = _equal(
        career_teams["total_runs_scored"],
        team_score_reference["total_runs_scored"],
    )
    participants = matches.melt(
        id_vars=["id", "season", "winner"],
        value_vars=["team1", "team2"],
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
    innings_source = (
        regular_season.groupby(
            ["match_id", "inning", "batting_team", "season"], as_index=False
        )
        .agg(total_runs=("total_runs", "sum"))
        .rename(columns={"batting_team": "team"})
    )
    team_checks: list[bool] = []
    for period, group_keys in [
        ("all_seasons", ["team"]),
        ("season", ["team", "season"]),
    ]:
        expected_matches = participants.groupby(group_keys, as_index=False).agg(
            matches_played=("match_id", "nunique"),
            wins=("won", "sum"),
            losses=("lost", "sum"),
        )
        expected_innings = innings_source.groupby(
            group_keys, as_index=False
        ).agg(
            innings_played=("total_runs", "size"),
            total_runs_scored=("total_runs", "sum"),
            highest_score=("total_runs", "max"),
        )
        expected = expected_matches.merge(
            expected_innings,
            on=group_keys,
            how="left",
            validate="one_to_one",
        ).fillna(
            {
                "innings_played": 0,
                "total_runs_scored": 0,
                "highest_score": 0,
            }
        )
        expected["decided_matches"] = expected["wins"] + expected["losses"]
        expected["win_percentage"] = expected["wins"].div(
            expected["decided_matches"].where(expected["decided_matches"].ne(0))
        ) * 100
        expected["average_score"] = expected["total_runs_scored"].div(
            expected["innings_played"].where(expected["innings_played"].ne(0))
        )
        actual = outputs["team"].loc[
            outputs["team"]["period"].eq(period)
        ].copy()
        merge_keys = ["team"] + (["season"] if period == "season" else [])
        actual = actual.merge(
            expected,
            on=merge_keys,
            how="outer",
            validate="one_to_one",
            suffixes=("", "_reference"),
            indicator=True,
        )
        fields = [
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
        team_checks.append(
            actual["_merge"].eq("both").all()
            and all(
                _equal(actual[field], actual[f"{field}_reference"])
                for field in fields
            )
        )

    expected_season_matches = (
        matches.groupby("season")["id"].nunique().sort_index()
    )
    actual_season_matches = outputs["season"].set_index("season")[
        "total_matches"
    ].sort_index()
    season_matches_ok = expected_season_matches.equals(actual_season_matches)
    expected_season_runs = (
        regular_season.groupby("season")["total_runs"].sum().sort_index()
    )
    actual_season_runs = outputs["season"].set_index("season")[
        "total_runs"
    ].sort_index()
    season_runs_ok = _equal(
        expected_season_runs.reset_index(drop=True),
        actual_season_runs.reset_index(drop=True),
    )
    season_score_reference = (
        innings_source.groupby("season", as_index=False)
        .agg(highest_team_score=("total_runs", "max"))
    )
    season_scores = outputs["season"][
        ["season", "highest_team_score"]
    ].merge(
        season_score_reference,
        on="season",
        how="outer",
        validate="one_to_one",
        suffixes=("", "_reference"),
        indicator=True,
    )
    season_highest_ok = season_scores["_merge"].eq("both").all() and _equal(
        season_scores["highest_team_score"],
        season_scores["highest_team_score_reference"],
    )
    season_average_ok = _equal(
        outputs["season"].sort_values("season")["average_runs_per_match"],
        (
            expected_season_runs
            .div(expected_season_matches)
            .sort_index()
            .reset_index(drop=True)
        ),
    )

    def independently_joined_leaders(
        frame: pd.DataFrame, group: str, player_column: str, metric: str
    ) -> pd.DataFrame:
        maxima = frame.groupby(group)[metric].transform("max")
        leaders = frame.loc[frame[metric].eq(maxima)]
        return (
            leaders.groupby(group)
            .agg(
                names=(player_column, lambda values: " | ".join(sorted(set(values)))),
                value=(metric, "max"),
            )
            .reset_index()
        )

    batter_seasons = regular_season.groupby(
        ["season", "batsman"], as_index=False
    ).agg(total_runs=("batsman_runs", "sum"))
    run_leaders = independently_joined_leaders(
        batter_seasons, "season", "batsman", "total_runs"
    )
    credited_season_events = regular_season.loc[
        regular_season["player_dismissed"].notna()
        & regular_season["dismissal_kind"]
        .astype("string")
        .str.casefold()
        .isin(CREDITED_DISMISSALS)
    ]
    bowler_seasons = credited_season_events.groupby(
        ["season", "bowler"], as_index=False
    ).agg(wickets=("player_dismissed", "size"))
    wicket_leaders = independently_joined_leaders(
        bowler_seasons, "season", "bowler", "wickets"
    )
    team_season_wins = participants.groupby(
        ["season", "team"], as_index=False
    ).agg(wins=("won", "sum"))
    team_leaders = independently_joined_leaders(
        team_season_wins, "season", "team", "wins"
    )
    leader_checks = outputs["season"][
        [
            "season",
            "leading_run_scorer",
            "leading_run_scorer_runs",
            "leading_wicket_taker",
            "leading_wicket_taker_wickets",
            "most_successful_team",
            "most_successful_team_wins",
        ]
    ].merge(
        run_leaders.rename(
            columns={"names": "run_names", "value": "run_value"}
        ),
        on="season",
        validate="one_to_one",
    ).merge(
        wicket_leaders.rename(
            columns={"names": "wicket_names", "value": "wicket_value"}
        ),
        on="season",
        validate="one_to_one",
    ).merge(
        team_leaders.rename(
            columns={"names": "team_names", "value": "team_value"}
        ),
        on="season",
        validate="one_to_one",
    )
    season_leaders_ok = bool(
        leader_checks["leading_run_scorer"].eq(leader_checks["run_names"]).all()
        and _equal(
            leader_checks["leading_run_scorer_runs"], leader_checks["run_value"]
        )
        and leader_checks["leading_wicket_taker"]
        .eq(leader_checks["wicket_names"])
        .all()
        and _equal(
            leader_checks["leading_wicket_taker_wickets"],
            leader_checks["wicket_value"],
        )
        and leader_checks["most_successful_team"]
        .eq(leader_checks["team_names"])
        .all()
        and _equal(
            leader_checks["most_successful_team_wins"], leader_checks["team_value"]
        )
    )

    zero_out_rows = outputs["batting"]["times_dismissed"].eq(0)
    zero_ball_rows = outputs["batting"]["balls_faced"].eq(0)
    zero_wicket_rows = outputs["bowling"]["wickets"].eq(0)
    zero_legal_ball_rows = outputs["bowling"]["legal_balls_bowled"].eq(0)
    division_ok = bool(
        outputs["batting"].loc[zero_out_rows, "batting_average"].isna().all()
        and outputs["batting"].loc[zero_ball_rows, "strike_rate"].isna().all()
        and outputs["bowling"].loc[zero_wicket_rows, "bowling_average"].isna().all()
        and outputs["bowling"].loc[
            zero_wicket_rows, "bowling_strike_rate"
        ].isna().all()
        and outputs["bowling"].loc[
            zero_legal_ball_rows, "economy_rate"
        ].isna().all()
        and not np.isinf(outputs["batting"]["batting_average"]).any()
        and not np.isinf(outputs["batting"]["strike_rate"]).any()
        and not np.isinf(outputs["bowling"]["economy_rate"]).any()
        and not np.isinf(outputs["bowling"]["bowling_average"]).any()
        and not np.isinf(outputs["bowling"]["bowling_strike_rate"]).any()
    )
    not_outs_ok = bool(
        outputs["batting"]["not_outs"].ge(0).all()
        and (
            outputs["batting"]["innings_played"]
            == outputs["batting"]["times_dismissed"] + outputs["batting"]["not_outs"]
        ).all()
    )

    comparison_keys = {"player", "period", "season"}
    expected_comparison_keys = set()
    for frame, period in [
        (outputs["batting"], "career"),
        (outputs["batting_season"], "season"),
        (outputs["bowling"], "career"),
        (outputs["bowling_season"], "season"),
    ]:
        for row in frame[["player"] + (["season"] if "season" in frame.columns else [])].itertuples(
            index=False, name=None
        ):
            expected_comparison_keys.add(
                (row[0], period, row[1] if period == "season" else None)
            )
    comparison = outputs["comparison"]
    actual_comparison_keys = {
        (
            row.player,
            row.period,
            None if pd.isna(row.season) else int(row.season),
        )
        for row in comparison[["player", "period", "season"]].itertuples(index=False)
    }

    return {
        "batting_counts_and_rates_match_independent_recalculation": bool(batting_ok),
        "bowling_counts_and_rates_match_independent_recalculation": bool(bowling_ok),
        "bowling_best_figures_and_hauls_match_innings_recalculation": bool(
            bowling_spell_ok
        ),
        "team_runs_match_regular_delivery_totals": bool(team_runs_ok),
        "team_matches_results_scores_and_rates_match_source": all(team_checks),
        "season_match_counts_match_matches_source": bool(season_matches_ok),
        "season_run_totals_match_regular_delivery_source": bool(season_runs_ok),
        "season_highest_scores_match_source_innings": bool(season_highest_ok),
        "season_average_runs_per_match_matches_source": bool(season_average_ok),
        "season_leaders_match_independent_recalculation": season_leaders_ok,
        "division_by_zero_rates_are_null_not_infinite": division_ok,
        "not_outs_are_innings_minus_actual_dismissals": not_outs_ok,
        "comparison_rows_cover_career_and_season_player_keys": (
            comparison_keys.issubset(comparison.columns)
            and expected_comparison_keys == actual_comparison_keys
        ),
        "zero_dismissal_batters_checked": bool(zero_out_rows.any()),
        "zero_wicket_bowlers_checked": bool(zero_wicket_rows.any()),
    }


def validate_player_analytics(
    matches: pd.DataFrame,
    deliveries: pd.DataFrame,
    outputs: dict[str, pd.DataFrame],
) -> dict[str, bool]:
    """Recompute primary metrics from cleaned deliveries and validate outputs."""
    checks = _career_source_check(matches, deliveries, outputs)
    failed = [name for name, passed in checks.items() if not passed]
    if failed:
        raise ValueError(
            "Independent player analytics validation failed: " + ", ".join(failed)
        )
    return checks
