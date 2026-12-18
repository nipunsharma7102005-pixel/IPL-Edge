"""IPL Edge dashboard overview."""

import plotly.express as px
import streamlit as st

from dashboard.components import (
    PLOT_COLORS,
    apply_season_filter,
    render_chart,
    render_download,
    render_kpis,
    require_page_tables,
    start_page,
    show_empty_state,
)


filters = start_page(
    "IPL Overview",
    "A season-spanning view of verified match, player, scoring, and bowling data.",
)
tables = require_page_tables("season_stats", "player_comparison")
seasons = apply_season_filter(tables["season_stats"], filters)
comparison = tables["player_comparison"]

if filters.season is None:
    player_rows = comparison.loc[comparison["period"].eq("career")]
else:
    player_rows = comparison.loc[
        comparison["period"].eq("season")
        & comparison["season"].eq(filters.season)
    ]

if seasons.empty:
    show_empty_state("No season records match the current filters.")
else:
    total_matches = int(seasons["total_matches"].sum())
    total_runs = int(seasons["total_runs"].sum())
    total_players = int(player_rows["player"].nunique())
    total_wickets = int(player_rows["bowling_wickets"].sum())
    coverage = (
        str(filters.season)
        if filters.season is not None
        else f"{int(seasons['season'].min())} – {int(seasons['season'].max())}"
    )
    render_kpis(
        [
            ("Matches", f"{total_matches:,}", None),
            ("Players", f"{total_players:,}", None),
            ("Runs", f"{total_runs:,}", None),
            ("Bowler-credited wickets", f"{total_wickets:,}", None),
        ]
    )
    st.caption(f"Season coverage · {coverage} · standard statistics exclude Super Overs.")

    left, right = st.columns(2)
    with left:
        render_chart(
            px.line(
                seasons.sort_values("season"),
                x="season",
                y="total_matches",
                markers=True,
                title="Matches by season",
                labels={"season": "Season", "total_matches": "Matches"},
                color_discrete_sequence=[PLOT_COLORS[0]],
            )
        )
    with right:
        render_chart(
            px.area(
                seasons.sort_values("season"),
                x="season",
                y="total_runs",
                title="Runs by season",
                labels={"season": "Season", "total_runs": "Runs"},
                color_discrete_sequence=[PLOT_COLORS[1]],
            )
        )

    st.subheader("Season snapshot")
    display_columns = [
        "season",
        "total_matches",
        "total_runs",
        "average_runs_per_match",
        "highest_team_score",
        "leading_run_scorer",
        "leading_wicket_taker",
        "most_successful_team",
    ]
    st.dataframe(
        seasons[display_columns].sort_values("season"),
        hide_index=True,
        width="stretch",
    )
    render_download(
        seasons[display_columns],
        "Download season snapshot",
        "ipl_edge_season_snapshot.csv",
        "overview_download",
    )
