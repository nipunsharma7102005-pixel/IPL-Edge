"""Pre-match IPL winner estimates using the trained chronological model."""

import plotly.express as px
import streamlit as st

from dashboard.components import (
    PLOT_COLORS,
    render_chart,
    render_kpis,
    require_page_tables,
    start_page,
)
from src.prediction.match_winner import (
    MODEL_ARTIFACT_DIR,
    ModelArtifactError,
    build_prediction_features,
    load_model_bundle,
    predict_match_winner,
)


start_page(
    "Match Winner Prediction",
    "An evidence-limited winner estimate using only information available before the first ball.",
    include_global_filters=False,
)
matches = require_page_tables("matches")["matches"]
teams = sorted(set(matches["team1"].dropna()) | set(matches["team2"].dropna()))
venues = sorted(matches["venue"].dropna().astype(str).unique())

st.info(
    "Prediction mode: **pre-match after the toss, before the first ball**. "
    "This page does not produce in-match predictions. Live score, wickets, "
    "overs, innings, and target are not part of this model or its inputs."
)

if not (MODEL_ARTIFACT_DIR / "pre_match_winner_model.joblib").is_file():
    st.warning(
        "The trained model is not available yet. From the project root, run "
        "`python -m src.prediction.train_match_winner` to generate it."
    )

if len(teams) < 2 or not venues:
    st.error("At least two known teams and one known venue are required.")
else:
    team1, team2_col = st.columns(2)
    with team1:
        selected_team1 = st.selectbox("Team 1", teams, key="prediction_team1")
    team2_options = [team for team in teams if team != selected_team1]
    team2_key = "prediction_team2"
    if st.session_state.get(team2_key) not in team2_options:
        st.session_state[team2_key] = team2_options[0]
    with team2_col:
        selected_team2 = st.selectbox(
            "Team 2",
            team2_options,
            key=team2_key,
        )

    selected_venue = st.selectbox("Venue", venues, key="prediction_venue")
    toss_winner_options = [selected_team1, selected_team2]
    toss_winner_key = "prediction_toss_winner"
    if st.session_state.get(toss_winner_key) not in toss_winner_options:
        st.session_state[toss_winner_key] = selected_team1
    toss_col, decision_col = st.columns(2)
    with toss_col:
        selected_toss_winner = st.selectbox(
            "Toss winner",
            toss_winner_options,
            key=toss_winner_key,
        )
    with decision_col:
        selected_toss_decision = st.selectbox(
            "Toss decision",
            ["bat", "field"],
            key="prediction_toss_decision",
        )

    predict_disabled = selected_team1 == selected_team2
    if predict_disabled:
        st.warning("Choose two different teams before requesting a prediction.")
    if st.button(
        "Estimate likely winner",
        type="primary",
        disabled=predict_disabled,
        key="run_match_prediction",
    ):
        try:
            feature_row, history_as_of = build_prediction_features(
                matches,
                team1=selected_team1,
                team2=selected_team2,
                venue=selected_venue,
                toss_winner=selected_toss_winner,
                toss_decision=selected_toss_decision,
            )
            bundle = load_model_bundle()
            prediction = predict_match_winner(
                bundle["pipeline"],
                feature_row,
                team1=selected_team1,
                team2=selected_team2,
            )
        except (FileNotFoundError, ModelArtifactError, ValueError) as error:
            st.error(f"Could not create this prediction: {error}")
        else:
            render_kpis(
                [
                    ("Estimated winner", prediction["predicted_winner"], None),
                    ("Model", bundle["model_name"], None),
                ]
            )
            probabilities = prediction["probabilities"]
            probability_data = {
                "team": list(probabilities),
                "estimated_probability": list(probabilities.values()),
            }
            render_chart(
                px.bar(
                    probability_data,
                    x="estimated_probability",
                    y="team",
                    orientation="h",
                    range_x=[0, 1],
                    text="estimated_probability",
                    title="Model probability estimates",
                    labels={
                        "estimated_probability": "Estimated probability",
                        "team": "Team",
                    },
                    color_discrete_sequence=PLOT_COLORS[:1],
                ).update_traces(
                    texttemplate="%{text:.1%}",
                    textposition="outside",
                )
            )
            st.caption(
                f"Historical features use completed matches through "
                f"{history_as_of.date().isoformat()}."
            )

st.caption(
    "Disclaimer: predictions are estimates from historical data, not guaranteed "
    "outcomes or betting advice. Model probabilities may not be calibrated."
)
