"""Toss, innings scoring, and over-phase insights."""

import plotly.express as px
import streamlit as st

from dashboard.analytics import (
    filter_matches,
    innings_scores,
    over_scoring,
    phase_scoring,
    regular_deliveries,
    toss_outcomes,
    toss_summary,
)
from dashboard.components import (
    PLOT_COLORS,
    render_chart,
    render_download,
    render_kpis,
    require_page_tables,
    start_page,
    show_empty_state,
)


filters = start_page(
    "Match Insights",
    "Investigate toss results, innings scoring, and delivery phases in filtered matches.",
)
tables = require_page_tables("matches", "deliveries")
matches = filter_matches(tables["matches"], filters)

if matches.empty:
    show_empty_state("No matches match the selected season and team filters.")
else:
    match_deliveries = regular_deliveries(tables["deliveries"], matches)
    innings = innings_scores(matches, tables["deliveries"])
    toss = toss_summary(matches)
    outcomes = toss_outcomes(matches)
    phases = phase_scoring(match_deliveries)
    over_trend = over_scoring(match_deliveries)

    total_runs = int(match_deliveries["total_runs"].sum())
    total_dismissals = int(
        (
            match_deliveries["player_dismissed"].notna()
            & match_deliveries["dismissal_kind"].ne("retired hurt")
        ).sum()
    )
    render_kpis(
        [
            ("Matches", f"{int(matches['id'].nunique()):,}", None),
            ("Regular-innings runs", f"{total_runs:,}", None),
            ("Dismissals (excl. retired hurt)", f"{total_dismissals:,}", None),
            ("No-result matches", f"{int(matches['winner'].isna().sum()):,}", None),
        ]
    )

    st.subheader("Toss impact")
    left, right = st.columns(2)
    with left:
        if toss.empty:
            show_empty_state("No toss-decision records are available.")
        else:
            render_chart(
                px.bar(
                    toss,
                    x="toss_decision",
                    y="win_percentage",
                    color="toss_decision",
                    text="win_percentage",
                    title="Toss winner also won · decided matches only",
                    labels={
                        "toss_decision": "Toss decision",
                        "win_percentage": "Win percentage",
                    },
                    color_discrete_sequence=PLOT_COLORS,
                ).update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            )
    with right:
        if outcomes.empty:
            show_empty_state("No toss outcomes are available.")
        else:
            render_chart(
                px.pie(
                    outcomes,
                    names="outcome",
                    values="matches",
                    hole=0.55,
                    title="Toss winner versus match winner",
                    color_discrete_sequence=PLOT_COLORS,
                )
            )
    if not toss.empty:
        st.dataframe(toss, hide_index=True, width="stretch")

    st.subheader("Innings scoring")
    if innings.empty:
        show_empty_state("No regular-innings scores are available.")
    else:
        left, right = st.columns(2)
        with left:
            render_chart(
                px.box(
                    innings,
                    x="inning",
                    y="total_runs",
                    color="inning",
                    title="Team innings score distribution",
                    labels={"inning": "Innings", "total_runs": "Team score"},
                    color_discrete_sequence=PLOT_COLORS,
                )
            )
        with right:
            render_chart(
                px.line(
                    over_trend,
                    x="over",
                    y="average_runs",
                    markers=True,
                    title="Average runs by over number",
                    labels={"over": "Over number", "average_runs": "Runs per innings-over"},
                    color_discrete_sequence=[PLOT_COLORS[1]],
                )
            )

    st.subheader("Powerplay, middle overs, and death overs")
    st.caption(
        "Dashboard segmentation: overs 1–6, 7–15, and 16 onward. "
        "Run rate is total runs per six legal deliveries; Super Overs are excluded."
    )
    if phases.empty:
        show_empty_state("No regular deliveries are available for phase analysis.")
    else:
        left, right = st.columns(2)
        with left:
            render_chart(
                px.bar(
                    phases,
                    x="phase",
                    y="total_runs",
                    title="Runs by innings phase",
                    labels={"phase": "Phase", "total_runs": "Runs"},
                    color="phase",
                    color_discrete_sequence=PLOT_COLORS,
                )
            )
        with right:
            render_chart(
                px.bar(
                    phases,
                    x="phase",
                    y="run_rate",
                    title="Runs per six legal deliveries",
                    labels={"phase": "Phase", "run_rate": "Runs per six legal balls"},
                    color="phase",
                    color_discrete_sequence=PLOT_COLORS,
                )
            )
        st.dataframe(phases, hide_index=True, width="stretch")
        render_download(
            phases,
            "Download phase summary",
            "ipl_edge_match_phase_insights.csv",
            "match_insights_download",
        )
