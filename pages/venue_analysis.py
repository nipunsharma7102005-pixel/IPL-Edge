"""Venue, team-at-venue, and outcome trends."""

import plotly.express as px
import streamlit as st

from dashboard.analytics import filter_matches, venue_summaries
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
    "Venue Analysis",
    "Explore match volume, innings scoring, venue teams, and recorded wins.",
)
tables = require_page_tables("matches", "deliveries")
matches = filter_matches(tables["matches"], filters)

if matches.empty:
    show_empty_state("No matches match the selected season and team filters.")
else:
    venue_summary, venue_teams = venue_summaries(matches, tables["deliveries"])
    if venue_summary.empty:
        show_empty_state("No venue records are available for this selection.")
    else:
        busiest = venue_summary.sort_values(
            ["matches", "venue"], ascending=[False, True]
        ).iloc[0]
        render_kpis(
            [
                ("Venues", f"{venue_summary['venue'].nunique():,}", None),
                ("Matches", f"{int(matches['id'].nunique()):,}", None),
                ("Busiest venue", str(busiest["venue"]), None),
                ("Matches there", f"{int(busiest['matches']):,}", None),
            ]
        )

        top_venues = venue_summary.head(15).sort_values("matches")
        left, right = st.columns(2)
        with left:
            render_chart(
                px.bar(
                    top_venues,
                    x="matches",
                    y="venue",
                    orientation="h",
                    title="Matches by venue · top 15",
                    labels={"matches": "Matches", "venue": "Venue"},
                    color="matches",
                    color_continuous_scale=["#29415b", PLOT_COLORS[1]],
                )
            )
        with right:
            render_chart(
                px.scatter(
                    venue_summary,
                    x="matches",
                    y="average_innings_score",
                    size="innings",
                    color="venue",
                    hover_name="venue",
                    title="Match count versus average innings score",
                    labels={
                        "matches": "Matches",
                        "average_innings_score": "Average team innings score",
                        "innings": "Innings with delivery data",
                    },
                    color_discrete_sequence=PLOT_COLORS,
                )
            )

        selected_venue = st.selectbox(
            "Venue team performance",
            venue_summary["venue"].sort_values().tolist(),
            key="venue_selector",
        )
        venue_team_rows = venue_teams.loc[
            venue_teams["venue"].eq(selected_venue)
        ].sort_values(["wins", "matches", "team"], ascending=[False, False, True])
        st.subheader(f"Recorded team results · {selected_venue}")
        if venue_team_rows.empty:
            show_empty_state("No team results are available for this venue.")
        else:
            render_chart(
                px.bar(
                    venue_team_rows,
                    x="team",
                    y=["matches", "wins"],
                    barmode="group",
                    title="Matches and recorded wins",
                    labels={"team": "Team", "value": "Matches"},
                    color_discrete_sequence=PLOT_COLORS[:2],
                )
            )
            st.dataframe(venue_team_rows, hide_index=True, width="stretch")

        st.subheader("Venue summary")
        st.dataframe(venue_summary, hide_index=True, width="stretch")
        render_download(
            venue_summary,
            "Download venue CSV",
            "ipl_edge_venue_analytics.csv",
            "venue_download",
        )
