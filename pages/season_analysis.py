"""Season comparison and leaderboard analysis."""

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
    "Season Analysis",
    "Compare run environments, match volumes, top performers, and team outcomes.",
)
tables = require_page_tables("season_stats")
seasons = apply_season_filter(tables["season_stats"], filters)

if seasons.empty:
    show_empty_state("No season records match the current filters.")
else:
    row = seasons.iloc[0] if filters.season is not None else None
    render_kpis(
        [
            (
                "Seasons in view",
                f"{len(seasons):,}",
                None,
            ),
            (
                "Matches",
                f"{int(seasons['total_matches'].sum()):,}",
                None,
            ),
            (
                "Runs",
                f"{int(seasons['total_runs'].sum()):,}",
                None,
            ),
            (
                "Selected season leader",
                str(row["most_successful_team"]) if row is not None else "Compare below",
                None,
            ),
        ]
    )

    left, right = st.columns(2)
    with left:
        render_chart(
            px.bar(
                seasons.sort_values("season"),
                x="season",
                y="average_runs_per_match",
                title="Average runs per match",
                labels={"season": "Season", "average_runs_per_match": "Runs per match"},
                color="average_runs_per_match",
                color_continuous_scale=["#29415b", PLOT_COLORS[0]],
            )
        )
    with right:
        render_chart(
            px.scatter(
                seasons,
                x="total_matches",
                y="total_runs",
                size="highest_team_score",
                color="season",
                hover_data=["leading_run_scorer", "leading_wicket_taker"],
                title="Season match volume and scoring",
                labels={
                    "total_matches": "Matches",
                    "total_runs": "Regular-innings runs",
                    "season": "Season",
                },
                color_continuous_scale="Viridis",
            )
        )

    st.subheader("Season leaders and statistics")
    display = seasons.sort_values("season").reset_index(drop=True)
    st.dataframe(display, hide_index=True, width="stretch")
    render_download(
        display,
        "Download season CSV",
        "ipl_edge_season_analytics.csv",
        "season_download",
    )

    leaders = display.melt(
        id_vars="season",
        value_vars=[
            "leading_run_scorer_runs",
            "leading_wicket_taker_wickets",
            "most_successful_team_wins",
        ],
        var_name="leader_metric",
        value_name="value",
    )
    render_chart(
        px.bar(
            leaders,
            x="season",
            y="value",
            color="leader_metric",
            barmode="group",
            title="Season leader totals",
            labels={"season": "Season", "value": "Recorded total"},
            color_discrete_sequence=PLOT_COLORS,
        )
    )
