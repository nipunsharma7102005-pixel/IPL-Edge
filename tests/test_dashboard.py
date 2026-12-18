"""Tests for dashboard data, filters, exports, and every Streamlit page."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

import pandas as pd
from pandas.testing import assert_frame_equal
from streamlit.testing.v1 import AppTest

from dashboard.analytics import (
    filter_matches,
    filter_player_search,
    phase_scoring,
    toss_outcomes,
    toss_summary,
    venue_summaries,
)
from dashboard.components import DashboardFilters, dataframe_csv_bytes
from dashboard.data import load_table


ROOT = Path(__file__).resolve().parents[1]
PAGE_TITLES = {
    "pages/overview.py": "IPL Overview",
    "pages/batting.py": "Batting Analytics",
    "pages/bowling.py": "Bowling Analytics",
    "pages/player_comparison.py": "Player Comparison",
    "pages/team_analysis.py": "Team Analysis",
    "pages/season_analysis.py": "Season Analysis",
    "pages/venue_analysis.py": "Venue Analysis",
    "pages/match_insights.py": "Match Insights",
}


def test_dashboard_loads_verified_analytical_exports():
    assert len(load_table("batting_stats")) == 465
    assert len(load_table("bowling_stats")) == 356
    assert len(load_table("team_stats")) == 98
    assert len(load_table("season_stats")) == 10
    comparison = load_table("player_comparison")
    assert int(comparison["period"].eq("career").sum()) == 495
    assert int(comparison["period"].eq("season").sum()) == 1702


def test_match_and_team_filters_use_real_match_rows():
    matches = load_table("matches")
    team = "Mumbai Indians"
    filters = DashboardFilters(season=2017, team=team)
    selected = filter_matches(matches, filters)
    expected = matches.loc[
        matches["season"].eq(2017)
        & (matches["team1"].eq(team) | matches["team2"].eq(team))
    ]
    assert selected["id"].tolist() == expected["id"].tolist()
    assert not selected.empty


def test_toss_and_venue_totals_reconcile_to_cleaned_csvs():
    matches = load_table("matches")
    deliveries = load_table("deliveries")
    toss = toss_summary(matches)
    outcomes = toss_outcomes(matches)
    venue, _ = venue_summaries(matches, deliveries)

    assert int(toss["matches"].sum()) == matches["id"].nunique()
    assert int(toss["decided_matches"].sum()) == int(matches["winner"].notna().sum())
    assert int(toss["toss_winner_match_wins"].sum()) == int(
        matches["winner"].eq(matches["toss_winner"]).sum()
    )
    assert int(outcomes["matches"].sum()) == matches["id"].nunique()
    assert int(venue["matches"].sum()) == matches["id"].nunique()


def test_phase_scoring_and_player_search_are_cricket_aware():
    deliveries = load_table("deliveries")
    phase_totals = phase_scoring(deliveries)
    regular = deliveries.loc[deliveries["is_super_over"].eq(0)]
    assert int(phase_totals["total_runs"].sum()) == int(regular["total_runs"].sum())
    assert int(phase_totals["legal_balls"].sum()) == int(
        (regular["wide_runs"].eq(0) & regular["noball_runs"].eq(0)).sum()
    )

    batting = load_table("batting_stats")
    assert set(filter_player_search(batting, "kohli")["player"]) == {
        "V Kohli",
        "T Kohli",
    }
    assert filter_player_search(batting, "[").empty


def test_csv_download_payload_round_trips_without_changing_values():
    source = load_table("season_stats").head(3).reset_index(drop=True)
    exported = pd.read_csv(BytesIO(dataframe_csv_bytes(source)))
    assert_frame_equal(exported, source, check_dtype=False)


def test_every_navigation_page_renders_with_a_csv_download():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()

    for index, (path, title) in enumerate(PAGE_TITLES.items()):
        if index:
            app.switch_page(path).run()
        assert not app.exception, f"{path}: {[error.message for error in app.exception]}"
        assert [element.value for element in app.title] == [title]
        assert app.get("plotly_chart"), f"{path} did not render a Plotly chart"
        assert app.get("download_button"), f"{path} did not render a CSV download"


def test_sidebar_season_filter_changes_overview_values():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.selectbox(key="dashboard_season").select("2017").run()
    assert app.selectbox(key="dashboard_season").value == "2017"
    season = load_table("season_stats").loc[
        lambda frame: frame["season"].eq(2017)
    ].iloc[0]
    comparison = load_table("player_comparison")
    season_players = comparison.loc[
        comparison["period"].eq("season") & comparison["season"].eq(2017)
    ]
    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics == {
        "Matches": f"{int(season['total_matches']):,}",
        "Players": f"{season_players['player'].nunique():,}",
        "Runs": f"{int(season['total_runs']):,}",
        "Bowler-credited wickets": f"{int(season_players['bowling_wickets'].sum()):,}",
    }
    assert "2017" in " ".join(element.value for element in app.caption)


def test_sidebar_team_filter_restricts_team_analysis_table():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.switch_page("pages/team_analysis.py").run()
    app.selectbox(key="dashboard_team").select("Mumbai Indians").run()

    assert not app.exception
    team_tables = [
        element.value
        for element in app.dataframe
        if "team" in element.value.columns
    ]
    assert team_tables
    assert set(team_tables[-1]["team"]) == {"Mumbai Indians"}


def test_player_search_widget_filters_visible_batting_table():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    app.switch_page("pages/batting.py").run()
    app.text_input(key="batting_search").set_value("V Kohli").run()

    assert not app.exception
    player_tables = [
        element.value
        for element in app.dataframe
        if "player" in element.value.columns
    ]
    assert player_tables
    assert player_tables[0]["player"].tolist() == ["V Kohli"]
