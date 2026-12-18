"""Shared visual elements, filters, and exports for dashboard pages."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard.data import DashboardDataError, load_page_tables, load_table


ACCENT = "#b8f34a"
MUTED = "#91a0b7"
PANEL = "#111b2b"
GRID = "#26364d"
PLOT_COLORS = ["#b8f34a", "#42d3c4", "#70a7ff", "#ffae57", "#d18cff"]


@dataclass(frozen=True)
class DashboardFilters:
    season: int | None
    team: str | None


def render_page_header(title: str, subtitle: str) -> None:
    st.markdown(
        '<div class="page-kicker">IPL EDGE / ANALYTICS</div>',
        unsafe_allow_html=True,
    )
    st.title(title)
    st.markdown(f'<p class="page-subtitle">{subtitle}</p>', unsafe_allow_html=True)


def start_page(
    title: str, subtitle: str, *, include_global_filters: bool = True
) -> DashboardFilters:
    if include_global_filters:
        filters = render_sidebar_filters()
    else:
        render_sidebar_brand()
        filters = DashboardFilters(season=None, team=None)
    render_page_header(title, subtitle)
    return filters


def require_page_tables(*table_names: str) -> dict[str, pd.DataFrame]:
    tables = load_page_tables(*table_names)
    if tables is None:
        st.stop()
    return tables


def render_sidebar_filters() -> DashboardFilters:
    """Render shared season and team controls based on Phase 3 data."""
    render_sidebar_brand()
    with st.sidebar:
        st.markdown("---")
        try:
            seasons_frame = load_table("season_stats")
            teams_frame = load_table("team_stats")
        except DashboardDataError as error:
            st.error("Filter data is unavailable.")
            st.caption(str(error))
            return DashboardFilters(season=None, team=None)

        seasons = sorted(
            int(value) for value in seasons_frame["season"].dropna().unique()
        )
        season_options = ["All seasons", *[str(season) for season in seasons]]
        selected_season = st.selectbox(
            "Season",
            season_options,
            key="dashboard_season",
        )
        team_names = sorted(teams_frame["team"].dropna().astype(str).unique())
        selected_team = st.selectbox(
            "Team",
            ["All teams", *team_names],
            key="dashboard_team",
        )
        st.caption("Filters apply where the selected data supports them.")
        st.markdown("---")

    season = None if selected_season == "All seasons" else int(selected_season)
    team = None if selected_team == "All teams" else selected_team
    return DashboardFilters(season=season, team=team)


def render_sidebar_brand() -> None:
    with st.sidebar:
        st.markdown(
            '<div class="brand-lockup"><span class="brand-mark">IE</span>'
            '<span><b>IPL EDGE</b><small>PERFORMANCE INTELLIGENCE</small></span></div>',
            unsafe_allow_html=True,
        )


def render_kpis(items: list[tuple[str, Any, str | None]]) -> None:
    if not items:
        return
    for offset in range(0, len(items), 2):
        row_items = items[offset : offset + 2]
        columns = st.columns(len(row_items))
        for column, (label, value, delta) in zip(columns, row_items):
            with column:
                with st.container(border=True):
                    st.metric(label, value, delta=delta)


def show_empty_state(message: str) -> None:
    st.info(message, icon="ℹ️")


def style_figure(figure: go.Figure, height: int = 390) -> go.Figure:
    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor=PANEL,
        plot_bgcolor=PANEL,
        font={"family": "Inter, Segoe UI, sans-serif", "color": "#e6edf7"},
        height=height,
        margin={"l": 22, "r": 18, "t": 55, "b": 30},
        legend={"bgcolor": "rgba(17, 27, 43, 0.75)"},
        hoverlabel={"bgcolor": "#18263a", "font_color": "#f2f6fc"},
    )
    figure.update_xaxes(gridcolor=GRID, zerolinecolor=GRID)
    figure.update_yaxes(gridcolor=GRID, zerolinecolor=GRID)
    return figure


def render_chart(figure: go.Figure, key: str | None = None) -> None:
    st.plotly_chart(
        style_figure(figure),
        width="stretch",
        theme=None,
        key=key,
    )


def dataframe_csv_bytes(frame: pd.DataFrame) -> bytes:
    """Return UTF-8 CSV bytes for a Streamlit download and direct testing."""
    return frame.to_csv(index=False).encode("utf-8-sig")


def render_download(
    frame: pd.DataFrame,
    label: str,
    file_name: str,
    key: str,
) -> None:
    st.download_button(
        label=label,
        data=dataframe_csv_bytes(frame),
        file_name=file_name,
        mime="text/csv",
        key=key,
    )


def apply_season_filter(
    frame: pd.DataFrame, filters: DashboardFilters, column: str = "season"
) -> pd.DataFrame:
    if filters.season is None or column not in frame.columns:
        return frame.copy()
    return frame.loc[frame[column].eq(filters.season)].copy()


def apply_team_filter(
    frame: pd.DataFrame, filters: DashboardFilters, column: str = "team"
) -> pd.DataFrame:
    if filters.team is None or column not in frame.columns:
        return frame.copy()
    return frame.loc[frame[column].eq(filters.team)].copy()
