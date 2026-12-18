"""Shared theme and CSS for IPL Edge."""

from __future__ import annotations

import streamlit as st


def apply_dashboard_theme() -> None:
    st.markdown(
        """
        <style>
        :root {
            --ipl-bg: #0a101a;
            --ipl-panel: #111b2b;
            --ipl-border: #26364d;
            --ipl-accent: #b8f34a;
            --ipl-text: #e6edf7;
            --ipl-muted: #91a0b7;
        }
        .stApp {
            background:
                radial-gradient(ellipse at 82% -10%, rgba(52, 94, 83, .20), transparent 34%),
                var(--ipl-bg);
            color: var(--ipl-text);
        }
        [data-testid="stSidebar"] {
            background: #0d1624;
            border-right: 1px solid var(--ipl-border);
        }
        [data-testid="stSidebar"] > div:first-child {
            padding-top: 1.1rem;
        }
        .brand-lockup {
            display: flex;
            align-items: center;
            gap: .7rem;
            padding: .3rem 0 .45rem;
            letter-spacing: .08em;
        }
        .brand-lockup b {
            display: block;
            color: var(--ipl-text);
            font-size: 1rem;
            letter-spacing: .14em;
        }
        .brand-lockup small {
            display: block;
            margin-top: .15rem;
            color: var(--ipl-muted);
            font-size: .58rem;
            letter-spacing: .13em;
        }
        .brand-mark {
            display: grid;
            place-items: center;
            width: 2.25rem;
            height: 2.25rem;
            border-radius: .65rem;
            background: var(--ipl-accent);
            color: #0b1118;
            font-size: .82rem;
            font-weight: 900;
            letter-spacing: -.04em;
        }
        .page-kicker {
            margin: .2rem 0 .35rem;
            color: var(--ipl-accent);
            font-size: .68rem;
            font-weight: 700;
            letter-spacing: .18em;
        }
        .page-subtitle {
            margin-top: -.6rem;
            margin-bottom: 1.15rem;
            color: var(--ipl-muted);
            font-size: .96rem;
        }
        [data-testid="stMetric"] {
            padding: .15rem .1rem;
        }
        [data-testid="stMetricLabel"] {
            color: var(--ipl-muted);
            white-space: normal;
            overflow-wrap: anywhere;
        }
        [data-testid="stMetricLabel"] p {
            white-space: normal;
            line-height: 1.2;
        }
        [data-testid="stMetricValue"] {
            color: var(--ipl-text);
            font-weight: 700;
            font-size: clamp(1.2rem, 2vw, 1.8rem);
            overflow-wrap: anywhere;
        }
        [data-testid="stDataFrame"] {
            border: 1px solid var(--ipl-border);
            border-radius: .7rem;
            overflow: hidden;
        }
        div[data-testid="stPlotlyChart"] {
            border: 1px solid rgba(38, 54, 77, .7);
            border-radius: .8rem;
            padding: .25rem;
            background: rgba(17, 27, 43, .55);
        }
        div.stButton > button, div.stDownloadButton > button {
            border-radius: .55rem;
            border: 1px solid var(--ipl-border);
        }
        a {
            color: var(--ipl-accent) !important;
        }
        @media (max-width: 720px) {
            .block-container {
                padding-left: 1rem;
                padding-right: 1rem;
            }
            .page-subtitle {
                font-size: .86rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )
