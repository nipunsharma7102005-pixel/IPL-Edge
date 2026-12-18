"""Batting leaderboard and player search."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.components import (
    PLOT_COLORS,
    render_chart,
    render_download,
    render_kpis,
    require_page_tables,
    start_page,
    show_empty_state,
)
from dashboard.analytics import filter_player_search


def _batting_rows(career: pd.DataFrame, comparison: pd.DataFrame, season: int | None):
    if season is None:
        return career.copy()
    seasonal = comparison.loc[
        comparison["period"].eq("season") & comparison["season"].eq(season)
    ].copy()
    return seasonal.rename(
        columns={
            "batting_total_runs": "total_runs",
            "batting_innings_played": "innings_played",
            "batting_times_dismissed": "times_dismissed",
            "batting_not_outs": "not_outs",
            "batting_balls_faced": "balls_faced",
            "batting_strike_rate": "strike_rate",
            "batting_fours": "fours",
            "batting_sixes": "sixes",
            "batting_highest_score": "highest_score",
            "batting_fifties": "fifties",
            "batting_hundreds": "hundreds",
        }
    )


filters = start_page(
    "Batting Analytics",
    "Compare run production, scoring rate, boundaries, and individual high scores.",
)
tables = require_page_tables("batting_stats", "player_comparison")
batting = _batting_rows(
    tables["batting_stats"], tables["player_comparison"], filters.season
)

if batting.empty:
    show_empty_state("No batting records are available for this season.")
else:
    left, right = st.columns([1.2, 1])
    with left:
        search = st.text_input(
            "Search batter",
            placeholder="Type a player name",
            key="batting_search",
        )
    with right:
        sort_metric = st.selectbox(
            "Rank by",
            ["total_runs", "batting_average", "strike_rate", "fours", "sixes"],
            format_func=lambda value: value.replace("_", " ").title(),
        )
    maximum_innings = int(batting["innings_played"].max()) if not batting.empty else 0
    minimum_innings = st.slider(
        "Minimum innings",
        min_value=0,
        max_value=maximum_innings,
        value=0,
        key="batting_min_innings",
    )

    filtered = filter_player_search(batting, search)
    filtered = filtered.loc[filtered["innings_played"].ge(minimum_innings)]
    if filtered.empty:
        show_empty_state("No batters match the current search and filters.")
    else:
        ranked = filtered.sort_values(
            [sort_metric, "player"],
            ascending=[sort_metric in {"batting_average", "strike_rate"}, True],
            na_position="last",
        )
        leader = ranked.iloc[0]
        render_kpis(
            [
                ("Leading batter", str(leader["player"]), None),
                ("Runs", f"{int(leader['total_runs']):,}", None),
                ("Average", "—" if pd.isna(leader["batting_average"]) else f"{leader['batting_average']:.2f}", None),
                ("Strike rate", "—" if pd.isna(leader["strike_rate"]) else f"{leader['strike_rate']:.2f}", None),
            ]
        )

        top = ranked.head(12).sort_values(sort_metric, ascending=True)
        left, right = st.columns(2)
        with left:
            render_chart(
                px.bar(
                    top,
                    x=sort_metric,
                    y="player",
                    orientation="h",
                    title=f"Top batters by {sort_metric.replace('_', ' ')}",
                    labels={sort_metric: sort_metric.replace("_", " ").title()},
                    color=sort_metric,
                    color_continuous_scale=["#29415b", PLOT_COLORS[0]],
                )
            )
        with right:
            boundaries = top.melt(
                id_vars="player",
                value_vars=["fours", "sixes"],
                var_name="boundary",
                value_name="count",
            )
            render_chart(
                px.bar(
                    boundaries,
                    x="player",
                    y="count",
                    color="boundary",
                    barmode="group",
                    title="Fours and sixes",
                    labels={"player": "Batter", "count": "Boundaries"},
                    color_discrete_sequence=PLOT_COLORS[:2],
                )
            )

        st.subheader("Batting leaderboard")
        output_columns = [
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
        ]
        display = ranked[output_columns].reset_index(drop=True)
        st.dataframe(display, hide_index=True, width="stretch")
        render_download(
            display,
            "Download batting CSV",
            "ipl_edge_batting_analytics.csv",
            "batting_download",
        )

        st.subheader("Highest individual scores")
        scores = batting.sort_values(
            ["highest_score", "player"], ascending=[False, True]
        ).head(10)
        st.dataframe(
            scores[["player", "highest_score", "total_runs", "innings_played"]],
            hide_index=True,
            width="stretch",
        )
