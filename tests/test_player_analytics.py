from pathlib import Path

import numpy as np
import pandas as pd

from src.analysis.player_analytics import run_player_analytics


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "Data" / "processed"


def test_player_metrics_match_independent_delivery_recalculations(
    tmp_path: Path,
) -> None:
    deliveries = pd.read_csv(PROCESSED_DIR / "cleaned_deliveries.csv")
    result = run_player_analytics(
        PROCESSED_DIR / "cleaned_matches.csv",
        PROCESSED_DIR / "cleaned_deliveries.csv",
        tmp_path / "analytical",
        tmp_path / "reports" / "kpi_definitions.md",
        tmp_path / "reports" / "analytics_report.md",
    )
    regular = deliveries.loc[deliveries["is_super_over"].eq(0)].copy()

    top_batter = result["batting"].iloc[0]
    batter_events = regular.loc[regular["batsman"].eq(top_batter["player"])]
    batter_appearances = pd.concat(
        [
            regular.loc[regular["batsman"].eq(top_batter["player"]), ["match_id", "inning"]],
            regular.loc[
                regular["non_striker"].eq(top_batter["player"]), ["match_id", "inning"]
            ],
            regular.loc[
                regular["player_dismissed"].eq(top_batter["player"]),
                ["match_id", "inning"],
            ],
        ],
        ignore_index=True,
    ).drop_duplicates()
    batter_innings = (
        batter_events.groupby(["match_id", "inning"])["batsman_runs"].sum()
    )
    dismissed_out = regular.loc[
        regular["player_dismissed"].eq(top_batter["player"])
        & regular["dismissal_kind"].ne("retired hurt")
    ]
    assert int(top_batter["total_runs"]) == int(batter_events["batsman_runs"].sum())
    assert int(top_batter["balls_faced"]) == int(
        batter_events["wide_runs"].eq(0).sum()
    )
    assert int(top_batter["innings_played"]) == len(batter_appearances)
    assert int(top_batter["times_dismissed"]) == len(dismissed_out)
    assert int(top_batter["not_outs"]) == len(batter_appearances) - len(dismissed_out)
    assert int(top_batter["highest_score"]) == int(batter_innings.max())
    assert int(top_batter["fifties"]) == int(
        batter_innings.ge(50).mul(batter_innings.lt(100)).sum()
    )
    assert int(top_batter["hundreds"]) == int(batter_innings.ge(100).sum())
    assert np.isclose(
        top_batter["strike_rate"],
        100 * top_batter["total_runs"] / top_batter["balls_faced"],
    )

    top_bowler = result["bowling"].iloc[0]
    bowler_events = regular.loc[regular["bowler"].eq(top_bowler["player"])].copy()
    bowler_events["runs_conceded"] = (
        bowler_events["batsman_runs"]
        + bowler_events["wide_runs"]
        + bowler_events["noball_runs"]
    )
    bowler_events["credited_wicket"] = (
        bowler_events["player_dismissed"].notna()
        & bowler_events["dismissal_kind"].isin(
            {"bowled", "caught", "caught and bowled", "lbw", "stumped", "hit wicket"}
        )
    )
    legal_balls = bowler_events["wide_runs"].eq(0) & bowler_events[
        "noball_runs"
    ].eq(0)
    assert int(top_bowler["runs_conceded"]) == int(
        bowler_events["runs_conceded"].sum()
    )
    assert int(top_bowler["legal_balls_bowled"]) == int(legal_balls.sum())
    assert int(top_bowler["wickets"]) == int(
        bowler_events["credited_wicket"].sum()
    )
    assert top_bowler["overs"] == (
        f"{int(legal_balls.sum()) // 6}.{int(legal_balls.sum()) % 6}"
    )
    assert np.isclose(
        top_bowler["economy_rate"],
        6 * top_bowler["runs_conceded"] / top_bowler["legal_balls_bowled"],
    )
    assert np.isclose(
        top_bowler["bowling_average"],
        top_bowler["runs_conceded"] / top_bowler["wickets"],
    )


def test_team_season_division_and_output_validation(tmp_path: Path) -> None:
    matches = pd.read_csv(PROCESSED_DIR / "cleaned_matches.csv")
    deliveries = pd.read_csv(PROCESSED_DIR / "cleaned_deliveries.csv")
    result = run_player_analytics(
        PROCESSED_DIR / "cleaned_matches.csv",
        PROCESSED_DIR / "cleaned_deliveries.csv",
        tmp_path / "analytical",
        tmp_path / "reports" / "kpi_definitions.md",
        tmp_path / "reports" / "analytics_report.md",
    )
    regular = deliveries.loc[deliveries["is_super_over"].eq(0)].copy()

    career_teams = result["team"].loc[result["team"]["period"].eq("all_seasons")]
    for row in career_teams.itertuples(index=False):
        appearances = matches.loc[
            matches["team1"].eq(row.team) | matches["team2"].eq(row.team)
        ]
        assert row.matches_played == appearances["id"].nunique()
        assert row.wins == int(appearances["winner"].eq(row.team).sum())
        assert row.losses == int(
            (appearances["winner"].notna() & appearances["winner"].ne(row.team)).sum()
        )
        team_deliveries = regular.loc[regular["batting_team"].eq(row.team)]
        assert row.total_runs_scored == int(team_deliveries["total_runs"].sum())
        innings_scores = team_deliveries.groupby(["match_id", "inning"])[
            "total_runs"
        ].sum()
        assert row.highest_score == int(innings_scores.max())

    season_by_match = matches.set_index("id")["season"]
    regular["season"] = regular["match_id"].map(season_by_match)
    for row in result["season"].itertuples(index=False):
        source_matches = matches.loc[matches["season"].eq(row.season)]
        source_deliveries = regular.loc[regular["season"].eq(row.season)]
        team_scores = source_deliveries.groupby(
            ["match_id", "inning", "batting_team"]
        )["total_runs"].sum()
        assert row.total_matches == source_matches["id"].nunique()
        assert row.total_runs == int(source_deliveries["total_runs"].sum())
        assert row.highest_team_score == int(team_scores.max())
        assert np.isclose(
            row.average_runs_per_match, row.total_runs / row.total_matches
        )

    no_outs = result["batting"]["times_dismissed"].eq(0)
    no_balls_faced = result["batting"]["balls_faced"].eq(0)
    no_wickets = result["bowling"]["wickets"].eq(0)
    no_legal_balls = result["bowling"]["legal_balls_bowled"].eq(0)
    assert no_outs.any() and result["batting"].loc[
        no_outs, "batting_average"
    ].isna().all()
    assert no_balls_faced.any() and result["batting"].loc[
        no_balls_faced, "strike_rate"
    ].isna().all()
    assert no_wickets.any() and result["bowling"].loc[
        no_wickets, ["bowling_average", "bowling_strike_rate"]
    ].isna().all().all()
    assert result["bowling"].loc[no_legal_balls, "economy_rate"].isna().all()
    assert all(result["validation"].values())
    assert all(path.is_file() for path in result["output_files"].values())
    assert (tmp_path / "reports" / "kpi_definitions.md").is_file()
    assert (tmp_path / "reports" / "analytics_report.md").is_file()
