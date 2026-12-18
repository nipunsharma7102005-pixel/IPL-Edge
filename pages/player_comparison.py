"""Compare player batting and bowling performance."""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard.analytics import filter_player_search
from dashboard.components import (
    PLOT_COLORS,
    render_chart,
    render_download,
    require_page_tables,
    start_page,
    show_empty_state,
)


filters = start_page(
    "Player Comparison",
    "Compare career totals or season-level performance using verified player metrics.",
)
tables = require_page_tables("player_comparison")
comparison = tables["player_comparison"]
scope = st.radio(
    "Comparison scope",
    ["Career", "Season performance"],
    horizontal=True,
    key="comparison_scope",
)

if scope == "Career":
    options_frame = comparison.loc[comparison["period"].eq("career")].copy()
else:
    options_frame = comparison.loc[comparison["period"].eq("season")].copy()
    if filters.season is not None:
        options_frame = options_frame.loc[
            options_frame["season"].eq(filters.season)
        ]

if options_frame.empty:
    show_empty_state("No player comparison rows match the current scope and season.")
else:
    search = st.text_input(
        "Find players",
        placeholder="Search by player name",
        key="comparison_search",
    )
    searched = filter_player_search(options_frame, search)
    player_options = sorted(searched["player"].dropna().unique().tolist())
    if not player_options:
        show_empty_state("No players match that search.")
    else:
        default_players = player_options[: min(3, len(player_options))]
        selected_players = st.multiselect(
            "Players to compare",
            options=player_options,
            default=default_players,
            key="comparison_players",
        )
        selected = options_frame.loc[
            options_frame["player"].isin(selected_players)
        ].copy()
        if selected.empty:
            show_empty_state("Select at least one player to see their metrics.")
        else:
            if scope == "Season performance" and filters.season is None:
                st.caption(
                    "All seasons are shown. Select a season in the sidebar to "
                    "compare players within one season."
                )
            st.dataframe(
                selected.sort_values(["player", "season"], na_position="first"),
                hide_index=True,
                width="stretch",
            )

            has_one_row_per_player = not selected.duplicated("player").any()
            if (
                scope == "Season performance"
                and filters.season is None
                and not has_one_row_per_player
            ):
                left, right = st.columns(2)
                with left:
                    render_chart(
                        px.line(
                            selected,
                            x="season",
                            y="batting_total_runs",
                            color="player",
                            markers=True,
                            title="Player runs across seasons",
                            labels={
                                "season": "Season",
                                "batting_total_runs": "Runs",
                            },
                            color_discrete_sequence=PLOT_COLORS,
                        )
                    )
                with right:
                    render_chart(
                        px.line(
                            selected,
                            x="season",
                            y="bowling_wickets",
                            color="player",
                            markers=True,
                            title="Credited wickets across seasons",
                            labels={
                                "season": "Season",
                                "bowling_wickets": "Credited wickets",
                            },
                            color_discrete_sequence=PLOT_COLORS,
                        )
                    )

            if len(selected_players) >= 2 and has_one_row_per_player:
                batting_metrics = [
                    ("batting_total_runs", "Runs"),
                    ("batting_average", "Average"),
                    ("batting_strike_rate", "Strike rate"),
                    ("batting_fours", "Fours"),
                    ("batting_sixes", "Sixes"),
                ]
                available_batting = [
                    (column, label)
                    for column, label in batting_metrics
                    if column in selected.columns and selected[column].notna().any()
                ]
                if available_batting:
                    figure = go.Figure()
                    for player in selected_players:
                        player_rows = selected.loc[selected["player"].eq(player)]
                        player_values = player_rows[
                            [column for column, _ in available_batting]
                        ].mean(numeric_only=True)
                        denominators = selected[
                            [column for column, _ in available_batting]
                        ].max()
                        scaled = [
                            (
                                float(player_values[column] / denominators[column])
                                if pd.notna(player_values[column])
                                and denominators[column] > 0
                                else 0.0
                            )
                            for column, _ in available_batting
                        ]
                        figure.add_trace(
                            go.Scatterpolar(
                                r=scaled + [scaled[0]],
                                theta=[label for _, label in available_batting]
                                + [available_batting[0][1]],
                                fill="toself",
                                name=player,
                            )
                        )
                    figure.update_layout(
                        title="Batting profile · each metric scaled to the selected maximum",
                        polar={"radialaxis": {"visible": True, "range": [0, 1]}},
                    )
                    render_chart(figure)

                if "bowling_wickets" in selected.columns:
                    bowling_chart_data = selected.melt(
                        id_vars=["player", "season"],
                        value_vars=[
                            column
                            for column in [
                                "bowling_wickets",
                                "bowling_economy_rate",
                                "bowling_average",
                                "bowling_strike_rate",
                            ]
                            if column in selected.columns
                        ],
                        var_name="metric",
                        value_name="value",
                    )
                    render_chart(
                        px.bar(
                            bowling_chart_data,
                            x="player",
                            y="value",
                            color="metric",
                            barmode="group",
                            facet_col="metric",
                            facet_col_wrap=2,
                            title="Bowling metric comparison",
                            labels={"value": "Metric value", "player": "Player"},
                            color_discrete_sequence=PLOT_COLORS,
                        ),
                        key="comparison_bowling_chart",
                    )

            render_download(
                selected,
                "Download comparison CSV",
                "ipl_edge_player_comparison.csv",
                "comparison_download",
            )
