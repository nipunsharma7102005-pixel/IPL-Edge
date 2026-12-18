"""Validated, cached access to the project's verified CSV outputs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parents[1]

TABLE_PATHS = {
    "matches": PROJECT_ROOT / "Data" / "processed" / "cleaned_matches.csv",
    "deliveries": PROJECT_ROOT / "Data" / "processed" / "cleaned_deliveries.csv",
    "batting_stats": PROJECT_ROOT / "Data" / "analytical" / "batting_stats.csv",
    "bowling_stats": PROJECT_ROOT / "Data" / "analytical" / "bowling_stats.csv",
    "team_stats": PROJECT_ROOT / "Data" / "analytical" / "team_stats.csv",
    "season_stats": PROJECT_ROOT / "Data" / "analytical" / "season_stats.csv",
    "player_comparison": PROJECT_ROOT
    / "Data"
    / "analytical"
    / "player_comparison.csv",
}

REQUIRED_COLUMNS = {
    "matches": {
        "id",
        "season",
        "date",
        "team1",
        "team2",
        "toss_winner",
        "toss_decision",
        "winner",
        "venue",
        "result",
    },
    "deliveries": {
        "match_id",
        "inning",
        "batting_team",
        "bowling_team",
        "over",
        "ball",
        "is_super_over",
        "total_runs",
        "batsman_runs",
        "wide_runs",
        "noball_runs",
        "player_dismissed",
        "dismissal_kind",
    },
    "batting_stats": {
        "player",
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
    },
    "bowling_stats": {
        "player",
        "wickets",
        "runs_conceded",
        "legal_balls_bowled",
        "overs",
        "economy_rate",
        "bowling_average",
        "bowling_strike_rate",
        "best_figures",
    },
    "team_stats": {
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
    },
    "season_stats": {
        "season",
        "total_matches",
        "total_runs",
        "highest_team_score",
        "average_runs_per_match",
        "leading_run_scorer",
        "leading_run_scorer_runs",
        "leading_wicket_taker",
        "leading_wicket_taker_wickets",
        "most_successful_team",
        "most_successful_team_wins",
    },
    "player_comparison": {
        "player",
        "period",
        "season",
        "batting_total_runs",
        "batting_innings_played",
        "batting_average",
        "batting_strike_rate",
        "batting_fours",
        "batting_sixes",
        "batting_highest_score",
        "bowling_wickets",
        "bowling_economy_rate",
        "bowling_average",
        "bowling_strike_rate",
    },
}


class DashboardDataError(ValueError):
    """Raised when a dashboard CSV is absent, unreadable, or incomplete."""


@st.cache_data(show_spinner=False)
def load_table(table_name: str) -> pd.DataFrame:
    """Read and schema-check one known project CSV without changing it."""
    if table_name not in TABLE_PATHS:
        raise ValueError(f"Unknown dashboard dataset: {table_name}")

    path = TABLE_PATHS[table_name]
    if not path.is_file():
        raise DashboardDataError(
            f"Required dataset is unavailable: {path.relative_to(PROJECT_ROOT)}. "
            "Run the documented data pipeline or restore the verified CSV."
        )

    try:
        frame = pd.read_csv(path)
    except (
        OSError,
        UnicodeDecodeError,
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
    ) as error:
        raise DashboardDataError(
            f"Could not read {path.relative_to(PROJECT_ROOT)}: {error}"
        ) from error

    missing_columns = sorted(REQUIRED_COLUMNS[table_name] - set(frame.columns))
    if missing_columns:
        raise DashboardDataError(
            f"{path.relative_to(PROJECT_ROOT)} is missing required columns: "
            f"{', '.join(missing_columns)}"
        )
    return frame


def load_page_tables(*table_names: str) -> dict[str, pd.DataFrame] | None:
    """Load a page's datasets and show an actionable error instead of crashing."""
    try:
        return {name: load_table(name) for name in table_names}
    except DashboardDataError as error:
        st.error("Dashboard data could not be loaded.")
        st.caption(str(error))
        return None
