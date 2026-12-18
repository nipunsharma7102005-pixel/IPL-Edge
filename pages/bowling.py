"""Bowling leaderboard and rate comparisons."""

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.analytics import filter_player_search
from dashboard.components import (
    PLOT_COLORS,
    render_chart,
    render_download,
    render_kpis,
    require_page_tables,
    start_page,
    show_empty_state,
)


def _bowling_rows(career: pd.DataFrame, comparison: pd.DataFrame, season: int | None):
    if season is None:
        return career.copy()
    seasonal = comparison.loc[
        comparison["period"].eq("season") & comparison["season"].eq(season)
    ].copy()
    return seasonal.rename(
        columns={
            "bowling_wickets": "wickets",
            "bowling_runs_conceded": "runs_conceded",
            "bowling_legal_balls_bowled": "legal_balls_bowled",
            "bowling_overs": "overs",
            "bowling_overs_decimal": "overs_decimal",
            "bowling_economy_rate": "economy_rate",
            "bowling_strike_rate": "bowling_strike_rate",
            "bowling_best_figures": "best_figures",
            "bowling_best_wickets": "best_wickets",
            "bowling_best_runs_conceded": "best_runs_conceded",
            "bowling_innings_bowled": "innings_bowled",
            "bowling_four_wicket_hauls": "four_wicket_hauls",
            "bowling_five_wicket_hauls": "five_wicket_hauls",
        }
    )


filters = start_page(
    "Bowling Analytics",
    "Explore credited wickets, bowling rates, best figures, and wicket hauls.",
)
tables = require_page_tables("bowling_stats", "player_comparison")
bowling = _bowling_rows(
    tables["bowling_stats"], tables["player_comparison"], filters.season
)

if bowling.empty:
    show_empty_state("No bowling records are available for this season.")
else:
    left, right = st.columns([1.2, 1])
    with left:
        search = st.text_input(
            "Search bowler",
            placeholder="Type a player name",
            key="bowling_search",
        )
    with right:
        sort_metric = st.selectbox(
            "Rank by",
            ["wickets", "economy_rate", "bowling_average", "bowling_strike_rate"],
            format_func=lambda value: value.replace("_", " ").title(),
        )
    maximum_balls = int(bowling["legal_balls_bowled"].max())
    minimum_balls = st.slider(
        "Minimum legal balls",
        min_value=0,
        max_value=maximum_balls,
        value=0,
        key="bowling_min_balls",
    )

    filtered = filter_player_search(bowling, search)
    filtered = filtered.loc[filtered["legal_balls_bowled"].ge(minimum_balls)]
    if filtered.empty:
        show_empty_state("No bowlers match the current search and filters.")
    else:
        ascending = sort_metric != "wickets"
        ranked = filtered.sort_values(
            [sort_metric, "wickets", "player"],
            ascending=[ascending, False, True],
            na_position="last",
        )
        leader = ranked.iloc[0]
        render_kpis(
            [
                ("Leading bowler", str(leader["player"]), None),
                ("Credited wickets", f"{int(leader['wickets']):,}", None),
                ("Economy", "—" if pd.isna(leader["economy_rate"]) else f"{leader['economy_rate']:.2f}", None),
                ("Best figures", str(leader["best_figures"]), None),
            ]
        )
        top = ranked.head(12).sort_values("wickets", ascending=True)
        left, right = st.columns(2)
        with left:
            render_chart(
                px.bar(
                    top,
                    x="wickets",
                    y="player",
                    orientation="h",
                    title="Top credited wicket takers",
                    labels={"wickets": "Credited wickets"},
                    color="wickets",
                    color_continuous_scale=["#29415b", PLOT_COLORS[0]],
                )
            )
        with right:
            render_chart(
                px.scatter(
                    ranked,
                    x="economy_rate",
                    y="bowling_average",
                    size="wickets",
                    color="wickets",
                    hover_name="player",
                    title="Economy versus bowling average",
                    labels={
                        "economy_rate": "Economy rate",
                        "bowling_average": "Bowling average",
                    },
                    color_continuous_scale="Viridis",
                )
            )

        st.subheader("Bowling leaderboard")
        output_columns = [
            "player",
            "wickets",
            "runs_conceded",
            "legal_balls_bowled",
            "overs",
            "economy_rate",
            "bowling_average",
            "bowling_strike_rate",
            "best_figures",
            "four_wicket_hauls",
            "five_wicket_hauls",
        ]
        display = ranked[output_columns].reset_index(drop=True)
        st.dataframe(display, hide_index=True, width="stretch")
        render_download(
            display,
            "Download bowling CSV",
            "ipl_edge_bowling_analytics.csv",
            "bowling_download",
        )
