"""Supplementary SQLite checks for Phase 4 query logic using real CSV outputs."""

import sqlite3
from pathlib import Path

import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def database():
    connection = sqlite3.connect(":memory:")
    files = {
        "matches": ROOT / "Data" / "processed" / "cleaned_matches.csv",
        "deliveries": ROOT / "Data" / "processed" / "cleaned_deliveries.csv",
        "batting_stats": ROOT / "Data" / "analytical" / "batting_stats.csv",
        "bowling_stats": ROOT / "Data" / "analytical" / "bowling_stats.csv",
        "team_stats": ROOT / "Data" / "analytical" / "team_stats.csv",
        "season_stats": ROOT / "Data" / "analytical" / "season_stats.csv",
    }
    for table_name, file_path in files.items():
        pd.read_csv(file_path).to_sql(
            table_name, connection, index=False, if_exists="replace"
        )
    yield connection
    connection.close()


def _as_name_set(value):
    return {name.strip() for name in str(value).split("|")}


def test_leaderboard_order_matches_phase3_career_outputs(database):
    top_batters = database.execute(
        """
        SELECT player, total_runs
        FROM batting_stats
        ORDER BY total_runs DESC, player
        LIMIT 10
        """
    ).fetchall()
    expected_batters = (
        pd.read_csv(ROOT / "Data" / "analytical" / "batting_stats.csv")
        .sort_values(["total_runs", "player"], ascending=[False, True])
        .head(10)[["player", "total_runs"]]
        .itertuples(index=False, name=None)
    )
    assert top_batters == list(expected_batters)

    top_bowlers = database.execute(
        """
        SELECT player, wickets
        FROM bowling_stats
        ORDER BY wickets DESC, bowling_average, player
        LIMIT 10
        """
    ).fetchall()
    expected_bowlers = (
        pd.read_csv(ROOT / "Data" / "analytical" / "bowling_stats.csv")
        .sort_values(
            ["wickets", "bowling_average", "player"],
            ascending=[False, True, True],
            na_position="first",
        )
        .head(10)[["player", "wickets"]]
        .itertuples(index=False, name=None)
    )
    assert top_bowlers == list(expected_bowlers)


def test_season_run_leaders_match_phase3_output(database):
    calculated = database.execute(
        """
        WITH season_runs AS (
            SELECT m.season,
                   d.batsman AS player,
                   SUM(d.batsman_runs) AS runs
            FROM deliveries d
            JOIN matches m ON m.id = d.match_id
            WHERE d.is_super_over = 0
            GROUP BY m.season, d.batsman
        ),
        ranked AS (
            SELECT season, player, runs,
                   DENSE_RANK() OVER (
                       PARTITION BY season ORDER BY runs DESC
                   ) AS season_rank
            FROM season_runs
        )
        SELECT season, player, runs
        FROM ranked
        WHERE season_rank = 1
        """
    ).fetchall()
    calculated_by_season = {}
    for season, player, runs in calculated:
        calculated_by_season.setdefault(int(season), set()).add(
            (player, int(runs))
        )

    expected = pd.read_csv(ROOT / "Data" / "analytical" / "season_stats.csv")
    for row in expected.itertuples(index=False):
        names = _as_name_set(row.leading_run_scorer)
        calculated_names = {
            player
            for player, runs in calculated_by_season[int(row.season)]
            if runs == int(row.leading_run_scorer_runs)
        }
        assert calculated_names == names


def test_season_wicket_leaders_match_phase3_output(database):
    calculated = database.execute(
        """
        WITH season_wickets AS (
            SELECT m.season,
                   d.bowler AS player,
                   COUNT(*) AS wickets
            FROM deliveries d
            JOIN matches m ON m.id = d.match_id
            WHERE d.is_super_over = 0
              AND d.player_dismissed IS NOT NULL
              AND d.dismissal_kind IN (
                  'bowled', 'caught', 'caught and bowled',
                  'lbw', 'stumped', 'hit wicket'
              )
            GROUP BY m.season, d.bowler
        ),
        ranked AS (
            SELECT season, player, wickets,
                   DENSE_RANK() OVER (
                       PARTITION BY season ORDER BY wickets DESC
                   ) AS season_rank
            FROM season_wickets
        )
        SELECT season, player, wickets
        FROM ranked
        WHERE season_rank = 1
        """
    ).fetchall()
    calculated_by_season = {}
    for season, player, wickets in calculated:
        calculated_by_season.setdefault(int(season), set()).add(
            (player, int(wickets))
        )

    expected = pd.read_csv(ROOT / "Data" / "analytical" / "season_stats.csv")
    for row in expected.itertuples(index=False):
        names = _as_name_set(row.leading_wicket_taker)
        calculated_names = {
            player
            for player, wickets in calculated_by_season[int(row.season)]
            if wickets == int(row.leading_wicket_taker_wickets)
        }
        assert calculated_names == names


def test_delivery_recalculations_reconcile_with_career_stat_csvs(database):
    batter_mismatches = database.execute(
        """
        WITH batter_totals AS (
            SELECT batsman AS player,
                   SUM(batsman_runs) AS total_runs,
                   SUM(CASE WHEN wide_runs = 0 THEN 1 ELSE 0 END) AS balls_faced
            FROM deliveries
            WHERE is_super_over = 0
            GROUP BY batsman
        ),
        dismissals AS (
            SELECT player_dismissed AS player, COUNT(*) AS times_dismissed
            FROM deliveries
            WHERE is_super_over = 0
              AND player_dismissed IS NOT NULL
              AND dismissal_kind <> 'retired hurt'
            GROUP BY player_dismissed
        )
        SELECT COUNT(*)
        FROM batting_stats actual
        LEFT JOIN batter_totals runs ON runs.player = actual.player
        LEFT JOIN dismissals outs ON outs.player = actual.player
        WHERE actual.total_runs <> COALESCE(runs.total_runs, 0)
           OR actual.balls_faced <> COALESCE(runs.balls_faced, 0)
           OR actual.times_dismissed <> COALESCE(outs.times_dismissed, 0)
        """
    ).fetchone()[0]
    assert batter_mismatches == 0

    bowler_mismatches = database.execute(
        """
        WITH recalculated AS (
            SELECT bowler AS player,
                   SUM(batsman_runs + wide_runs + noball_runs) AS runs_conceded,
                   SUM(
                       CASE WHEN wide_runs = 0 AND noball_runs = 0
                            THEN 1 ELSE 0 END
                   ) AS legal_balls_bowled,
                   SUM(
                       CASE WHEN player_dismissed IS NOT NULL
                                  AND dismissal_kind IN (
                                      'bowled', 'caught', 'caught and bowled',
                                      'lbw', 'stumped', 'hit wicket'
                                  )
                            THEN 1 ELSE 0 END
                   ) AS wickets
            FROM deliveries
            WHERE is_super_over = 0
            GROUP BY bowler
        )
        SELECT COUNT(*)
        FROM bowling_stats actual
        LEFT JOIN recalculated calculated ON calculated.player = actual.player
        WHERE actual.wickets <> COALESCE(calculated.wickets, 0)
           OR actual.runs_conceded <> COALESCE(calculated.runs_conceded, 0)
           OR actual.legal_balls_bowled <>
              COALESCE(calculated.legal_balls_bowled, 0)
        """
    ).fetchone()[0]
    assert bowler_mismatches == 0


def test_season_totals_and_highest_innings_match_phase3_output(database):
    totals = database.execute(
        """
        WITH season_runs AS (
            SELECT m.season,
                   COUNT(DISTINCT m.id) AS total_matches,
                   SUM(d.total_runs) AS total_runs
            FROM matches m
            JOIN deliveries d ON d.match_id = m.id
            WHERE d.is_super_over = 0
            GROUP BY m.season
        ),
        innings_scores AS (
            SELECT m.season, d.match_id, d.inning, d.batting_team,
                   SUM(d.total_runs) AS team_score
            FROM matches m
            JOIN deliveries d ON d.match_id = m.id
            WHERE d.is_super_over = 0
            GROUP BY m.season, d.match_id, d.inning, d.batting_team
        ),
        highest_scores AS (
            SELECT season, MAX(team_score) AS highest_team_score
            FROM innings_scores
            GROUP BY season
        )
        SELECT season_runs.season,
               season_runs.total_matches,
               season_runs.total_runs,
               highest_scores.highest_team_score
        FROM season_runs
        JOIN highest_scores USING (season)
        """
    ).fetchall()
    actual = {
        int(season): (int(matches), int(runs), int(highest))
        for season, matches, runs, highest in totals
    }
    expected = pd.read_csv(ROOT / "Data" / "analytical" / "season_stats.csv")
    for row in expected.itertuples(index=False):
        assert actual[int(row.season)] == (
            int(row.total_matches),
            int(row.total_runs),
            int(row.highest_team_score),
        )


def test_sql_design_includes_requested_schema_queries_and_views():
    schema = (ROOT / "database" / "schema" / "create_tables.sql").read_text(
        encoding="utf-8"
    )
    constraints = (ROOT / "database" / "schema" / "constraints.sql").read_text(
        encoding="utf-8"
    )
    query_files = [
        ROOT / "database" / "queries" / "analysis_queries.sql",
        ROOT / "database" / "queries" / "advanced_queries.sql",
    ]
    query_text = "\n".join(path.read_text(encoding="utf-8") for path in query_files)
    views = (ROOT / "database" / "queries" / "views.sql").read_text(
        encoding="utf-8"
    )

    required_tables = [
        "IPL_MATCHES",
        "IPL_PLAYERS",
        "IPL_TEAMS",
        "IPL_DELIVERIES",
        "PLAYER_BATTING_STATS",
        "PLAYER_BOWLING_STATS",
        "TEAM_SEASON_STATS",
    ]
    for table in required_tables:
        assert f"CREATE TABLE {table}" in schema
    assert "FOREIGN KEY" in constraints
    assert sum(1 for line in query_text.splitlines() if line.startswith("-- ")) >= 17
    for view in [
        "VW_BATTING_LEADERBOARD",
        "VW_BOWLING_LEADERBOARD",
        "VW_TEAM_PERFORMANCE",
        "VW_SEASON_SUMMARY",
        "VW_MATCH_SUMMARY",
    ]:
        assert f"VIEW {view}" in views
