"""Build validated, season-grain CSV tables for the IPL Edge Power BI model."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "Data" / "powerbi"
MATCHES_PATH = PROJECT_ROOT / "Data" / "processed" / "cleaned_matches.csv"
DELIVERIES_PATH = PROJECT_ROOT / "Data" / "processed" / "cleaned_deliveries.csv"
ANALYTICAL_DIR = PROJECT_ROOT / "Data" / "analytical"


def _read_csv(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise FileNotFoundError(f"Required verified source file is missing: {path}")
    return pd.read_csv(path, low_memory=False)


def _require_columns(frame: pd.DataFrame, columns: set[str], source: str) -> None:
    missing = columns.difference(frame.columns)
    if missing:
        raise ValueError(f"{source} is missing required columns: {sorted(missing)}")


def _dimension(values: set[str], key_name: str, value_name: str) -> pd.DataFrame:
    names = sorted(value for value in values if pd.notna(value) and str(value).strip())
    return pd.DataFrame(
        {
            key_name: range(1, len(names) + 1),
            value_name: names,
        }
    )


def _assert_unique(frame: pd.DataFrame, columns: list[str], label: str) -> None:
    if frame.duplicated(columns).any():
        raise ValueError(f"{label} contains duplicate keys for {columns}")


def _assert_equal(left: int, right: int, label: str) -> None:
    if left != right:
        raise ValueError(f"{label} does not reconcile: {left} != {right}")


def _make_diagram(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(15, 9))
    fig.patch.set_facecolor("#0b1220")
    ax.set_facecolor("#0b1220")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    boxes = {
        "season": (0.04, 0.75, 0.23, 0.13, "DIMENSION", "DimSeason", "PK SeasonKey\nSeasonYear"),
        "venue": (0.04, 0.54, 0.23, 0.13, "DIMENSION", "DimVenue", "PK VenueKey\nVenueName"),
        "team": (0.37, 0.75, 0.25, 0.13, "DIMENSION", "DimTeam", "PK TeamKey\nTeamName"),
        "player": (0.04, 0.12, 0.23, 0.13, "DIMENSION", "DimPlayer", "PK PlayerKey\nPlayerName"),
        "matches": (0.37, 0.49, 0.25, 0.19, "FACT", "FactMatches", "PK MatchID\nFK SeasonKey, VenueKey\nOne row per match"),
        "team_match": (0.72, 0.74, 0.24, 0.16, "BRIDGE FACT", "FactTeamMatch", "FK MatchID, TeamKey\nTwo team roles per match"),
        "team_innings": (0.72, 0.52, 0.24, 0.16, "FACT", "FactTeamInnings", "FK MatchID, TeamKey\nOne regular team innings"),
        "batting": (0.72, 0.30, 0.24, 0.16, "FACT", "FactBatting", "FK PlayerKey, SeasonKey\nOne player-season row"),
        "bowling": (0.72, 0.08, 0.24, 0.16, "FACT", "FactBowling", "FK PlayerKey, SeasonKey\nOne player-season row"),
    }

    def center(name: str, side: str) -> tuple[float, float]:
        x, y, width, height = boxes[name][:4]
        if side == "left":
            return x, y + height / 2
        if side == "right":
            return x + width, y + height / 2
        if side == "top":
            return x + width / 2, y + height
        return x + width / 2, y

    edges = [
        ("season", "matches", "right", "left"),
        ("season", "batting", "right", "left"),
        ("season", "bowling", "right", "left"),
        ("venue", "matches", "right", "left"),
        ("team", "team_match", "right", "left"),
        ("team", "team_innings", "right", "left"),
        ("player", "batting", "right", "left"),
        ("player", "bowling", "right", "left"),
        ("matches", "team_match", "right", "left"),
        ("matches", "team_innings", "right", "left"),
    ]
    for source, target, source_side, target_side in edges:
        target_point = list(center(target, target_side))
        if target_side == "left":
            target_point[0] -= 0.012
        if source == "season" and target in {"batting", "bowling"}:
            start = center(source, source_side)
            route = [
                start,
                (0.31, start[1]),
                (0.31, 0.92),
                (0.67, 0.92),
                (0.67, target_point[1]),
                tuple(target_point),
            ]
            for first, second in zip(route, route[1:]):
                ax.annotate(
                    "",
                    xy=second,
                    xytext=first,
                    arrowprops={
                        "arrowstyle": "->" if second == route[-1] else "-",
                        "color": "#64748b",
                        "lw": 1.2,
                    },
                    zorder=1,
                )
            continue
        ax.annotate(
            "",
            xy=target_point,
            xytext=center(source, source_side),
            arrowprops={"arrowstyle": "->", "color": "#64748b", "lw": 1.2, "connectionstyle": "arc3,rad=0.08"},
            zorder=1,
        )

    for x, y, width, height, kind, title, details in boxes.values():
        color = "#0f766e" if kind == "DIMENSION" else "#1d4ed8"
        if kind == "BRIDGE FACT":
            color = "#7c3aed"
        patch = FancyBboxPatch(
            (x, y),
            width,
            height,
            boxstyle="round,pad=0.012,rounding_size=0.012",
            facecolor="#111c30",
            edgecolor=color,
            linewidth=1.8,
            zorder=2,
        )
        ax.add_patch(patch)
        ax.text(x + 0.015, y + height - 0.025, kind, color="#93a4bd", fontsize=7, weight="bold", zorder=4)
        ax.text(x + 0.015, y + height - 0.052, title, color="#f8fafc", fontsize=10, weight="bold", zorder=4)
        ax.text(x + 0.015, y + height - 0.075, details, color="#cbd5e1", fontsize=7.5, va="top", zorder=4)

    fig.suptitle("IPL Edge | Power BI Star Schema", color="#f8fafc", fontsize=16, weight="bold", y=0.99)
    fig.text(0.5, 0.95, "All arrows are one-to-many; filters flow from the one-side to the many-side", color="#93a4bd", fontsize=9, ha="center")
    fig.savefig(path, dpi=180, bbox_inches="tight", pad_inches=0.25, facecolor=fig.get_facecolor())
    plt.close(fig)


def build_powerbi_tables() -> dict[str, pd.DataFrame]:
    matches = _read_csv(MATCHES_PATH)
    deliveries = _read_csv(DELIVERIES_PATH)
    player_comparison = _read_csv(ANALYTICAL_DIR / "player_comparison.csv")
    batting_career = _read_csv(ANALYTICAL_DIR / "batting_stats.csv")
    bowling_career = _read_csv(ANALYTICAL_DIR / "bowling_stats.csv")
    team_stats = _read_csv(ANALYTICAL_DIR / "team_stats.csv")
    season_stats = _read_csv(ANALYTICAL_DIR / "season_stats.csv")

    _require_columns(
        matches,
        {"id", "season", "date", "team1", "team2", "toss_winner", "toss_decision", "result", "winner", "venue", "dl_applied", "win_by_runs", "win_by_wickets"},
        "cleaned_matches.csv",
    )
    _require_columns(
        deliveries,
        {"match_id", "inning", "is_super_over", "total_runs"},
        "cleaned_deliveries.csv",
    )
    _require_columns(
        player_comparison,
        {
            "player", "period", "season", "batting_total_runs", "batting_innings_played",
            "batting_times_dismissed", "batting_not_outs", "batting_average",
            "batting_balls_faced", "batting_strike_rate", "batting_fours",
            "batting_sixes", "batting_highest_score", "batting_fifties",
            "batting_hundreds", "bowling_wickets", "bowling_runs_conceded",
            "bowling_legal_balls_bowled", "bowling_overs_decimal",
            "bowling_economy_rate", "bowling_average", "bowling_strike_rate",
            "bowling_best_figures", "bowling_best_wickets",
            "bowling_best_runs_conceded", "bowling_innings_bowled",
            "bowling_four_wicket_hauls", "bowling_five_wicket_hauls",
        },
        "player_comparison.csv",
    )

    if matches["id"].duplicated().any():
        raise ValueError("cleaned_matches.csv contains duplicate match IDs")
    if matches[["team1", "team2", "venue", "season"]].isna().any().any():
        raise ValueError("A required match dimension key is missing")

    match_teams = set(matches["team1"]) | set(matches["team2"])
    player_names = set(player_comparison["player"].dropna())
    player_names.update(batting_career["player"].dropna())
    player_names.update(bowling_career["player"].dropna())
    season_years = {int(value) for value in matches["season"].unique()}
    venue_names = set(matches["venue"].dropna())

    dim_team = _dimension(match_teams, "TeamKey", "TeamName")
    dim_player = _dimension(player_names, "PlayerKey", "PlayerName")
    dim_season = pd.DataFrame(
        {
            "SeasonKey": range(1, len(season_years) + 1),
            "SeasonYear": sorted(season_years),
        }
    )
    dim_venue = _dimension(venue_names, "VenueKey", "VenueName")
    team_keys = dict(zip(dim_team["TeamName"], dim_team["TeamKey"]))
    player_keys = dict(zip(dim_player["PlayerName"], dim_player["PlayerKey"]))
    season_keys = dict(zip(dim_season["SeasonYear"], dim_season["SeasonKey"]))
    venue_keys = dict(zip(dim_venue["VenueName"], dim_venue["VenueKey"]))

    regular_deliveries = deliveries.loc[deliveries["is_super_over"].eq(0)]
    match_runs = regular_deliveries.groupby("match_id", as_index=False)["total_runs"].sum()
    match_runs = match_runs.rename(columns={"total_runs": "TotalMatchRuns"})
    first_innings = regular_deliveries.loc[regular_deliveries["inning"].eq(1)]
    first_innings = first_innings.groupby("match_id", as_index=False)["total_runs"].sum()
    first_innings = first_innings.rename(columns={"total_runs": "FirstInningsRuns"})
    team_innings_source = (
        regular_deliveries.groupby(["match_id", "inning"], as_index=False)
        .agg(Runs=("total_runs", "sum"), TeamName=("batting_team", "first"), TeamCount=("batting_team", "nunique"))
    )
    if team_innings_source["TeamCount"].ne(1).any():
        raise ValueError("A regular match innings contains more than one batting-team label")
    fact_team_innings = team_innings_source.rename(
        columns={"match_id": "MatchID", "inning": "InningsNumber"}
    )[["MatchID", "InningsNumber", "TeamName", "Runs"]].copy()
    fact_team_innings["TeamKey"] = fact_team_innings["TeamName"].map(team_keys)
    fact_team_innings = fact_team_innings.drop(columns=["TeamName"])
    fact_team_innings["MatchID"] = fact_team_innings["MatchID"].astype("int64")
    fact_team_innings["InningsNumber"] = fact_team_innings["InningsNumber"].astype("int64")
    fact_team_innings["TeamKey"] = fact_team_innings["TeamKey"].astype("int64")
    fact_team_innings["Runs"] = fact_team_innings["Runs"].astype("int64")

    fact_matches = matches[
        ["id", "season", "date", "venue", "toss_decision", "result", "dl_applied", "win_by_runs", "win_by_wickets", "winner"]
    ].copy()
    fact_matches = fact_matches.rename(
        columns={
            "id": "MatchID",
            "season": "SeasonYear",
            "date": "MatchDate",
            "venue": "VenueName",
            "toss_decision": "TossDecision",
            "result": "ResultType",
            "dl_applied": "DLApplied",
            "win_by_runs": "WinByRuns",
            "win_by_wickets": "WinByWickets",
            "winner": "WinnerName",
        }
    )
    fact_matches["SeasonKey"] = fact_matches["SeasonYear"].map(season_keys)
    fact_matches["VenueKey"] = fact_matches["VenueName"].map(venue_keys)
    fact_matches["MatchDate"] = pd.to_datetime(fact_matches["MatchDate"], errors="raise").dt.strftime("%Y-%m-%d")
    fact_matches["HasWinner"] = fact_matches["WinnerName"].notna().astype("int8")
    fact_matches = fact_matches.merge(match_runs, left_on="MatchID", right_on="match_id", how="left", validate="one_to_one")
    fact_matches = fact_matches.drop(columns=["match_id"])
    fact_matches = fact_matches.merge(first_innings, left_on="MatchID", right_on="match_id", how="left", validate="one_to_one")
    fact_matches = fact_matches.drop(columns=["match_id", "SeasonYear", "VenueName", "WinnerName"])
    fact_matches["SeasonKey"] = fact_matches["SeasonKey"].astype("int64")
    fact_matches["VenueKey"] = fact_matches["VenueKey"].astype("int64")
    if fact_matches["TotalMatchRuns"].isna().any():
        raise ValueError("At least one match has no regular-innings deliveries to total")
    fact_matches["TotalMatchRuns"] = fact_matches["TotalMatchRuns"].astype("int64")
    fact_matches["FirstInningsRuns"] = fact_matches["FirstInningsRuns"].astype("Int64")

    team_match_rows: list[dict[str, object]] = []
    for row in matches.itertuples(index=False):
        winner = getattr(row, "winner")
        toss_winner = getattr(row, "toss_winner")
        teams_for_match = (getattr(row, "team1"), getattr(row, "team2"))
        if len(set(teams_for_match)) != 2:
            raise ValueError(f"Match {getattr(row, 'id')} does not have two distinct teams")
        if pd.notna(winner) and winner not in teams_for_match:
            raise ValueError(f"Match winner is not a participant for match {getattr(row, 'id')}")
        if pd.notna(toss_winner) and toss_winner not in teams_for_match:
            raise ValueError(f"Toss winner is not a participant for match {getattr(row, 'id')}")
        for role, team_name in zip(("team1", "team2"), teams_for_match):
            team_match_rows.append(
                {
                    "MatchID": int(getattr(row, "id")),
                    "TeamKey": int(team_keys[team_name]),
                    "TeamRole": role,
                    "IsWinner": int(pd.notna(winner) and winner == team_name),
                    "IsTossWinner": int(pd.notna(toss_winner) and toss_winner == team_name),
                    "IsDecidedMatch": int(pd.notna(winner)),
                }
            )
    fact_team_match = pd.DataFrame(team_match_rows)

    season_player_rows = player_comparison.loc[
        player_comparison["period"].eq("season") & player_comparison["season"].notna()
    ].copy()
    season_player_rows["season"] = season_player_rows["season"].astype("int64")
    batting_rows = season_player_rows.loc[season_player_rows["batting_innings_played"].gt(0)].copy()
    fact_batting = pd.DataFrame(
        {
            "PlayerKey": batting_rows["player"].map(player_keys),
            "SeasonKey": batting_rows["season"].map(season_keys),
            "Runs": batting_rows["batting_total_runs"],
            "InningsPlayed": batting_rows["batting_innings_played"],
            "TimesDismissed": batting_rows["batting_times_dismissed"],
            "NotOuts": batting_rows["batting_not_outs"],
            "BattingAverage": batting_rows["batting_average"],
            "BallsFaced": batting_rows["batting_balls_faced"],
            "StrikeRate": batting_rows["batting_strike_rate"],
            "Fours": batting_rows["batting_fours"],
            "Sixes": batting_rows["batting_sixes"],
            "HighestScore": batting_rows["batting_highest_score"],
            "Fifties": batting_rows["batting_fifties"],
            "Hundreds": batting_rows["batting_hundreds"],
        }
    )

    bowling_rows = season_player_rows.loc[season_player_rows["bowling_innings_bowled"].gt(0)].copy()
    fact_bowling = pd.DataFrame(
        {
            "PlayerKey": bowling_rows["player"].map(player_keys),
            "SeasonKey": bowling_rows["season"].map(season_keys),
            "Wickets": bowling_rows["bowling_wickets"],
            "RunsConceded": bowling_rows["bowling_runs_conceded"],
            "LegalBallsBowled": bowling_rows["bowling_legal_balls_bowled"],
            "OversDecimal": bowling_rows["bowling_overs_decimal"],
            "EconomyRate": bowling_rows["bowling_economy_rate"],
            "BowlingAverage": bowling_rows["bowling_average"],
            "BowlingStrikeRate": bowling_rows["bowling_strike_rate"],
            "BestFigures": bowling_rows["bowling_best_figures"],
            "BestFiguresWickets": bowling_rows["bowling_best_wickets"],
            "BestFiguresRunsConceded": bowling_rows["bowling_best_runs_conceded"],
            "InningsBowled": bowling_rows["bowling_innings_bowled"],
            "FourWicketHauls": bowling_rows["bowling_four_wicket_hauls"],
            "FiveWicketHauls": bowling_rows["bowling_five_wicket_hauls"],
        }
    )

    tables = {
        "DimTeam": dim_team,
        "DimPlayer": dim_player,
        "DimSeason": dim_season,
        "DimVenue": dim_venue,
        "FactMatches": fact_matches,
        "FactTeamMatch": fact_team_match,
        "FactTeamInnings": fact_team_innings,
        "FactBatting": fact_batting,
        "FactBowling": fact_bowling,
    }
    _validate_tables(tables, matches, player_comparison, batting_career, bowling_career, team_stats, season_stats)
    return tables


def _validate_tables(
    tables: dict[str, pd.DataFrame],
    matches: pd.DataFrame,
    player_comparison: pd.DataFrame,
    batting_career: pd.DataFrame,
    bowling_career: pd.DataFrame,
    team_stats: pd.DataFrame,
    season_stats: pd.DataFrame,
) -> None:
    _assert_unique(tables["DimTeam"], ["TeamKey"], "DimTeam")
    _assert_unique(tables["DimTeam"], ["TeamName"], "DimTeam labels")
    _assert_unique(tables["DimPlayer"], ["PlayerKey"], "DimPlayer")
    _assert_unique(tables["DimPlayer"], ["PlayerName"], "DimPlayer labels")
    _assert_unique(tables["DimSeason"], ["SeasonKey"], "DimSeason")
    _assert_unique(tables["DimSeason"], ["SeasonYear"], "DimSeason years")
    _assert_unique(tables["DimVenue"], ["VenueKey"], "DimVenue")
    _assert_unique(tables["DimVenue"], ["VenueName"], "DimVenue labels")
    _assert_unique(tables["FactMatches"], ["MatchID"], "FactMatches")
    _assert_unique(tables["FactTeamMatch"], ["MatchID", "TeamKey"], "FactTeamMatch")
    _assert_unique(tables["FactTeamInnings"], ["MatchID", "InningsNumber"], "FactTeamInnings")
    _assert_unique(tables["FactBatting"], ["PlayerKey", "SeasonKey"], "FactBatting")
    _assert_unique(tables["FactBowling"], ["PlayerKey", "SeasonKey"], "FactBowling")
    for name, frame in tables.items():
        if frame.duplicated().any():
            raise ValueError(f"{name} contains an exact duplicate record")

    foreign_keys = [
        ("FactMatches", "SeasonKey", "DimSeason", "SeasonKey"),
        ("FactMatches", "VenueKey", "DimVenue", "VenueKey"),
        ("FactTeamMatch", "MatchID", "FactMatches", "MatchID"),
        ("FactTeamMatch", "TeamKey", "DimTeam", "TeamKey"),
        ("FactTeamInnings", "MatchID", "FactMatches", "MatchID"),
        ("FactTeamInnings", "TeamKey", "DimTeam", "TeamKey"),
        ("FactBatting", "PlayerKey", "DimPlayer", "PlayerKey"),
        ("FactBatting", "SeasonKey", "DimSeason", "SeasonKey"),
        ("FactBowling", "PlayerKey", "DimPlayer", "PlayerKey"),
        ("FactBowling", "SeasonKey", "DimSeason", "SeasonKey"),
    ]
    for table_name, column, parent_name, parent_column in foreign_keys:
        child_values = set(tables[table_name][column].dropna())
        parent_values = set(tables[parent_name][parent_column].dropna())
        if not child_values.issubset(parent_values):
            raise ValueError(f"{table_name}.{column} has values missing from {parent_name}.{parent_column}")

    _assert_equal(len(tables["FactMatches"]), len(matches), "Match row count")
    _assert_equal(len(tables["FactTeamMatch"]), len(matches) * 2, "Team-match bridge row count")
    _assert_equal(
        int(tables["FactMatches"]["TotalMatchRuns"].sum()),
        int(season_stats["total_runs"].sum()),
        "Regular-innings match runs vs season_stats.csv",
    )
    _assert_equal(
        int(tables["FactTeamInnings"]["Runs"].sum()),
        int(tables["FactMatches"]["TotalMatchRuns"].sum()),
        "Regular team-innings runs vs match totals",
    )

    career_player_rows = player_comparison.loc[player_comparison["period"].eq("career")]
    _assert_equal(
        int(tables["FactBatting"]["Runs"].sum()),
        int(career_player_rows["batting_total_runs"].sum()),
        "Season-grain batting runs vs career comparison rows",
    )
    _assert_equal(
        int(tables["FactBowling"]["Wickets"].sum()),
        int(career_player_rows["bowling_wickets"].sum()),
        "Season-grain wickets vs career comparison rows",
    )

    _assert_equal(
        int(tables["FactBatting"]["Runs"].sum()),
        int(batting_career["total_runs"].sum()),
        "Season-grain batter runs vs batting_stats.csv",
    )
    _assert_equal(
        int(tables["FactBowling"]["Wickets"].sum()),
        int(bowling_career["wickets"].sum()),
        "Season-grain bowler wickets vs bowling_stats.csv",
    )

    team_wins = (
        tables["FactTeamMatch"]
        .merge(tables["DimTeam"], on="TeamKey", validate="many_to_one")
        .groupby("TeamName", as_index=False)["IsWinner"]
        .sum()
    )
    expected_team_wins = team_stats.loc[team_stats["period"].eq("all_seasons"), ["team", "wins"]]
    win_check = team_wins.merge(expected_team_wins, left_on="TeamName", right_on="team", validate="one_to_one")
    if len(win_check) != len(expected_team_wins) or not (win_check["IsWinner"] == win_check["wins"]).all():
        raise ValueError("Team wins do not reconcile with team_stats.csv all-season rows")

    team_matches = (
        tables["FactTeamMatch"]
        .merge(tables["DimTeam"], on="TeamKey", validate="many_to_one")
        .groupby("TeamName", as_index=False)["MatchID"]
        .nunique()
    )
    match_check = team_matches.merge(
        team_stats.loc[team_stats["period"].eq("all_seasons"), ["team", "matches_played"]],
        left_on="TeamName",
        right_on="team",
        validate="one_to_one",
    )
    if len(match_check) != len(team_stats.loc[team_stats["period"].eq("all_seasons")]) or not (
        match_check["MatchID"] == match_check["matches_played"]
    ).all():
        raise ValueError("Team match counts do not reconcile with team_stats.csv")

    if set(tables["DimSeason"]["SeasonYear"]) != set(season_stats["season"]):
        raise ValueError("DimSeason does not reconcile with season_stats.csv")
    if set(tables["FactTeamMatch"]["MatchID"]) != set(tables["FactMatches"]["MatchID"]):
        raise ValueError("FactTeamMatch references a missing FactMatches row")
    if not set(tables["FactTeamInnings"]["MatchID"]).issubset(set(tables["FactMatches"]["MatchID"])):
        raise ValueError("FactTeamInnings references a missing FactMatches row")
    if not set(tables["FactTeamInnings"]["TeamKey"]).issubset(set(tables["DimTeam"]["TeamKey"])):
        raise ValueError("FactTeamInnings references a missing DimTeam row")


def main() -> None:
    tables = build_powerbi_tables()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.to_csv(OUTPUT_DIR / f"{name}.csv", index=False, encoding="utf-8")
    _make_diagram(PROJECT_ROOT / "powerbi" / "star_schema.png")

    print(f"Power BI CSV outputs written to {OUTPUT_DIR}")
    for name, frame in tables.items():
        print(f"{name}: {len(frame)} rows, {len(frame.columns)} columns")
    print("Reconciliation checks passed: match/innings runs, batting runs, bowler wickets, team wins, team match counts, and seasons.")
    print(f"Star schema diagram written to {PROJECT_ROOT / 'powerbi' / 'star_schema.png'}")


if __name__ == "__main__":
    main()
