"""Team win, loss, and scoring analysis."""

import plotly.express as px
import streamlit as st

from dashboard.components import (
    PLOT_COLORS,
    apply_season_filter,
    apply_team_filter,
    render_chart,
    render_download,
    render_kpis,
    require_page_tables,
    start_page,
    show_empty_state,
)


filters = start_page(
    "Team Analysis",
    "Review recorded results, win rates, and team scoring by season.",
)
tables = require_page_tables("team_stats")
team_stats = tables["team_stats"]

if filters.season is None:
    selected_stats = team_stats.loc[team_stats["period"].eq("all_seasons")].copy()
    trend_stats = team_stats.loc[team_stats["period"].eq("season")].copy()
else:
    selected_stats = team_stats.loc[team_stats["period"].eq("season")].copy()
    trend_stats = selected_stats.copy()
selected_stats = apply_team_filter(selected_stats, filters)
trend_stats = apply_team_filter(trend_stats, filters)
selected_stats = apply_season_filter(selected_stats, filters)
trend_stats = apply_season_filter(trend_stats, filters)

if selected_stats.empty:
    show_empty_state("No team records match the current filters.")
else:
    leader = selected_stats.sort_values(
        ["wins", "win_percentage", "team"],
        ascending=[False, False, True],
        na_position="last",
    ).iloc[0]
    win_rate = (
        "—"
        if leader["win_percentage"] != leader["win_percentage"]
        else f"{leader['win_percentage']:.1f}%"
    )
    render_kpis(
        [
            ("Top team", str(leader["team"]), None),
            ("Wins", f"{int(leader['wins']):,}", None),
            ("Win percentage", win_rate, None),
            ("Runs scored", f"{int(selected_stats['total_runs_scored'].sum()):,}", None),
        ]
    )

    left, right = st.columns(2)
    with left:
        results = selected_stats.melt(
            id_vars="team",
            value_vars=["wins", "losses"],
            var_name="result",
            value_name="matches",
        )
        render_chart(
            px.bar(
                results,
                x="team",
                y="matches",
                color="result",
                barmode="group",
                title="Team wins and losses",
                labels={"team": "Team", "matches": "Matches"},
                color_discrete_sequence=PLOT_COLORS[:2],
            )
        )
    with right:
        render_chart(
            px.scatter(
                selected_stats,
                x="average_score",
                y="win_percentage",
                size="matches_played",
                color="team",
                hover_name="team",
                title="Average innings score versus win percentage",
                labels={
                    "average_score": "Average team innings score",
                    "win_percentage": "Win percentage",
                    "matches_played": "Matches played",
                },
                color_discrete_sequence=PLOT_COLORS,
            )
        )

    if not trend_stats.empty:
        st.subheader("Season-wise team scoring")
        trend_stats = trend_stats.sort_values(["season", "team"])
        render_chart(
            px.line(
                trend_stats,
                x="season",
                y="total_runs_scored",
                color="team",
                markers=True,
                title="Regular-innings runs by team and season",
                labels={
                    "season": "Season",
                    "total_runs_scored": "Runs scored",
                    "team": "Team",
                },
                color_discrete_sequence=PLOT_COLORS,
            ),
            key="team_season_scoring",
        )

    st.subheader("Team performance table")
    display = selected_stats.sort_values(
        ["wins", "team"], ascending=[False, True]
    ).reset_index(drop=True)
    st.dataframe(display, hide_index=True, width="stretch")
    render_download(
        display,
        "Download team CSV",
        "ipl_edge_team_analytics.csv",
        "team_download",
    )
