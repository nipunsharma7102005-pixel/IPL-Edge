import streamlit as st

from dashboard.theme import apply_dashboard_theme


st.set_page_config(
    page_title="IPL Edge | Performance Intelligence",
    page_icon="🏏",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_dashboard_theme()

navigation = st.navigation(
    [
        st.Page("pages/overview.py", title="IPL Overview", icon="🏏", default=True),
        st.Page("pages/batting.py", title="Batting Analytics", icon="🏏"),
        st.Page("pages/bowling.py", title="Bowling Analytics", icon="🎯"),
        st.Page("pages/player_comparison.py", title="Player Comparison", icon="⚖️"),
        st.Page("pages/team_analysis.py", title="Team Analysis", icon="🛡️"),
        st.Page("pages/season_analysis.py", title="Season Analysis", icon="📈"),
        st.Page("pages/venue_analysis.py", title="Venue Analysis", icon="🏟️"),
        st.Page("pages/match_insights.py", title="Match Insights", icon="🔎"),
        st.Page(
            "pages/match_winner_prediction.py",
            title="Match Winner Prediction",
            icon="🏆",
        ),
    ],
    position="sidebar",
    expanded=True,
)

navigation.run()
