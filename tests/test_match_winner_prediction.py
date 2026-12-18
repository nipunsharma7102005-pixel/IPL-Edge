"""Tests for pre-match winner features, evaluation, and dashboard integration."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from pandas.testing import assert_frame_equal
from streamlit.testing.v1 import AppTest

from src.prediction.match_winner import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    MATCHES_PATH,
    MODEL_ARTIFACT_DIR,
    NUMERIC_FEATURES,
    POST_MATCH_COLUMNS,
    TARGET_COLUMN,
    PredictionInputError,
    build_pre_match_dataset,
    build_preprocessor,
    build_prediction_features,
    chronological_split,
    load_model_bundle,
    predict_match_winner,
    train_and_evaluate,
    validate_prediction_selection,
)
from src.prediction.train_match_winner import save_model_artifacts


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def matches() -> pd.DataFrame:
    return pd.read_csv(MATCHES_PATH)


@pytest.fixture(scope="module")
def evaluation(matches: pd.DataFrame):
    dataset = build_pre_match_dataset(matches)
    return train_and_evaluate(dataset)


def test_preprocessing_excludes_unlabeled_matches_and_post_match_features(
    matches: pd.DataFrame,
) -> None:
    dataset = build_pre_match_dataset(matches)

    assert len(dataset) == int(matches["winner"].notna().sum())
    assert not dataset.duplicated(subset=["match_id"]).any()
    assert set(dataset[TARGET_COLUMN].unique()) == {0, 1}
    assert set(FEATURE_COLUMNS).isdisjoint(POST_MATCH_COLUMNS)
    assert set(CATEGORICAL_FEATURES).union(NUMERIC_FEATURES) == set(FEATURE_COLUMNS)
    assert dataset["match_date"].is_monotonic_increasing


def test_future_results_do_not_change_earlier_match_history(
    matches: pd.DataFrame,
) -> None:
    original = build_pre_match_dataset(matches)
    cutoff = original["match_date"].drop_duplicates().sort_values().iloc[300]
    changed = matches.copy()
    changed_dates = pd.to_datetime(changed["date"])
    future_rows = changed_dates.ge(cutoff) & changed["winner"].notna()
    for row_index in changed.index[future_rows]:
        current_winner = changed.at[row_index, "winner"]
        team1 = changed.at[row_index, "team1"]
        changed.at[row_index, "winner"] = (
            changed.at[row_index, "team2"] if current_winner == team1 else team1
        )
    after_change = build_pre_match_dataset(changed)

    before_features = (
        original.loc[original["match_date"] < cutoff]
        .set_index("match_id")
        .loc[:, FEATURE_COLUMNS]
    )
    changed_features = (
        after_change.loc[after_change["match_date"] < cutoff]
        .set_index("match_id")
        .loc[:, FEATURE_COLUMNS]
    )
    assert_frame_equal(before_features, changed_features, check_dtype=False)


def test_historical_rates_use_only_earlier_decided_matches(
    matches: pd.DataFrame,
) -> None:
    dataset = build_pre_match_dataset(matches)
    candidate = next(
        row
        for row in dataset.itertuples(index=False)
        if pd.notna(row.team1_win_rate_before)
        and pd.notna(row.team2_win_rate_before)
        and pd.notna(row.team1_head_to_head_win_rate_before)
    )
    prior = matches.loc[pd.to_datetime(matches["date"]).lt(candidate.match_date)]
    decided = prior.loc[prior["winner"].notna()]
    team1_prior = decided.loc[
        decided["team1"].eq(candidate.team1) | decided["team2"].eq(candidate.team1)
    ]
    team2_prior = decided.loc[
        decided["team1"].eq(candidate.team2) | decided["team2"].eq(candidate.team2)
    ]
    head_to_head = decided.loc[
        (
            decided["team1"].eq(candidate.team1)
            & decided["team2"].eq(candidate.team2)
        )
        | (
            decided["team1"].eq(candidate.team2)
            & decided["team2"].eq(candidate.team1)
        )
    ]
    row = dataset.loc[dataset["match_id"].eq(candidate.match_id)].iloc[0]

    assert row["team1_decided_matches_before"] == len(team1_prior)
    assert row["team2_decided_matches_before"] == len(team2_prior)
    assert row["team1_win_rate_before"] == pytest.approx(
        team1_prior["winner"].eq(candidate.team1).sum() / len(team1_prior)
    )
    assert row["team2_win_rate_before"] == pytest.approx(
        team2_prior["winner"].eq(candidate.team2).sum() / len(team2_prior)
    )
    assert row["head_to_head_matches_before"] == len(head_to_head)
    assert row["team1_head_to_head_win_rate_before"] == pytest.approx(
        head_to_head["winner"].eq(candidate.team1).sum() / len(head_to_head)
    )


def test_preprocessor_imputes_missing_categorical_and_history_values(
    matches: pd.DataFrame,
) -> None:
    dataset = build_pre_match_dataset(matches)
    features = dataset.loc[:, FEATURE_COLUMNS].copy()
    features.loc[features.index[0], "venue"] = np.nan
    transformed = build_preprocessor().fit_transform(features)
    dense = transformed.toarray() if hasattr(transformed, "toarray") else transformed

    assert dense.shape[0] == len(features)
    assert np.isfinite(dense).all()


def test_same_day_match_outcomes_do_not_enter_each_others_features(
    matches: pd.DataFrame,
) -> None:
    parsed_dates = pd.to_datetime(matches["date"])
    decided = matches.loc[matches["winner"].notna()].copy()
    counts = decided.groupby("date").size()
    same_day = str(counts.loc[counts.gt(1)].index[0])
    match_ids = set(decided.loc[decided["date"].eq(same_day), "id"])
    changed = matches.copy()
    for row_index in changed.index[changed["id"].isin(match_ids)]:
        winner = changed.at[row_index, "winner"]
        team1 = changed.at[row_index, "team1"]
        changed.at[row_index, "winner"] = (
            changed.at[row_index, "team2"] if winner == team1 else team1
        )

    original_features = build_pre_match_dataset(matches)
    changed_features = build_pre_match_dataset(changed)
    original_day = (
        original_features.loc[original_features["match_id"].isin(match_ids)]
        .set_index("match_id")
        .loc[:, FEATURE_COLUMNS]
    )
    changed_day = (
        changed_features.loc[changed_features["match_id"].isin(match_ids)]
        .set_index("match_id")
        .loc[:, FEATURE_COLUMNS]
    )
    assert parsed_dates.notna().all()
    assert_frame_equal(original_day, changed_day, check_dtype=False)


def test_invalid_match_rows_and_prediction_selections_are_rejected(
    matches: pd.DataFrame,
) -> None:
    duplicate = pd.concat([matches, matches.iloc[[0]]], ignore_index=True)
    with pytest.raises(ValueError, match="exact duplicate"):
        build_pre_match_dataset(duplicate)

    teams = sorted(set(matches["team1"]) | set(matches["team2"]))
    venue = str(matches["venue"].dropna().iloc[0])
    with pytest.raises(PredictionInputError, match="different teams"):
        validate_prediction_selection(
            matches,
            team1=teams[0],
            team2=teams[0],
            venue=venue,
            toss_winner=teams[0],
            toss_decision="bat",
        )
    with pytest.raises(PredictionInputError, match="toss winner"):
        validate_prediction_selection(
            matches,
            team1=teams[0],
            team2=teams[1],
            venue=venue,
            toss_winner=teams[2],
            toss_decision="bat",
        )
    with pytest.raises(PredictionInputError, match="Toss decision"):
        validate_prediction_selection(
            matches,
            team1=teams[0],
            team2=teams[1],
            venue=venue,
            toss_winner=teams[0],
            toss_decision="unknown",
        )


def test_chronological_model_comparison_and_test_metrics(
    evaluation,
) -> None:
    train, test, cutoff = chronological_split(build_pre_match_dataset(pd.read_csv(MATCHES_PATH)))
    assert train["match_date"].max() < test["match_date"].min()
    assert cutoff == evaluation.cutoff_date
    assert evaluation.validation_cutoff_date < evaluation.cutoff_date
    assert evaluation.train_rows + evaluation.test_rows == 633
    assert set(evaluation.comparison["model"]) == {
        "Logistic Regression",
        "Decision Tree",
        "Random Forest",
    }
    assert {
        "validation_accuracy",
        "validation_precision_macro",
        "validation_recall_macro",
        "validation_f1_macro",
        "test_accuracy",
        "test_precision_macro",
        "test_recall_macro",
        "test_f1_macro",
    }.issubset(evaluation.comparison.columns)
    assert evaluation.selected_model_name == evaluation.comparison.iloc[0]["model"]
    assert int(evaluation.confusion.sum()) == evaluation.test_rows
    assert evaluation.comparison.filter(regex="accuracy|precision|recall|f1").apply(
        lambda column: column.between(0, 1).all()
    ).all()


def test_prediction_probabilities_and_saved_model_artifacts(
    matches: pd.DataFrame,
    evaluation,
    tmp_path: Path,
) -> None:
    teams = sorted(set(matches["team1"]) | set(matches["team2"]))
    venue = str(matches["venue"].dropna().iloc[0])
    features, history_as_of = build_prediction_features(
        matches,
        team1=teams[0],
        team2=teams[1],
        venue=venue,
        toss_winner=teams[0],
        toss_decision="field",
    )
    prediction = predict_match_winner(
        evaluation.selected_pipeline,
        features,
        team1=teams[0],
        team2=teams[1],
    )
    assert history_as_of == pd.to_datetime(matches["date"]).max()
    assert prediction["predicted_winner"] in {teams[0], teams[1]}
    assert set(prediction["probabilities"]) == {teams[0], teams[1]}
    assert sum(prediction["probabilities"].values()) == pytest.approx(1.0)

    paths = save_model_artifacts(evaluation, tmp_path)
    assert {
        "model",
        "preprocessor",
        "comparison",
        "confusion_matrix",
        "feature_importance",
        "feature_importance_csv",
        "metadata",
    }.issubset(paths)
    assert all(path.is_file() for path in paths.values())
    loaded_comparison = pd.read_csv(paths["comparison"])
    assert len(loaded_comparison) == 3
    loaded_bundle = load_model_bundle(paths["model"])
    loaded_prediction = predict_match_winner(
        loaded_bundle["pipeline"],
        features,
        team1=teams[0],
        team2=teams[1],
    )
    assert loaded_prediction["predicted_winner"] in {teams[0], teams[1]}
    repeated_prediction = predict_match_winner(
        loaded_bundle["pipeline"],
        features,
        team1=teams[0],
        team2=teams[1],
    )
    assert (
        repeated_prediction["predicted_winner"]
        == loaded_prediction["predicted_winner"]
    )
    assert repeated_prediction["probabilities"] == pytest.approx(
        loaded_prediction["probabilities"],
        abs=1e-12,
    )


def test_prediction_page_renders_and_runs_with_saved_artifact() -> None:
    model_path = MODEL_ARTIFACT_DIR / "pre_match_winner_model.joblib"
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=90).run()
    app.switch_page("pages/match_winner_prediction.py").run()

    assert not app.exception, [error.message for error in app.exception]
    assert [element.value for element in app.title] == ["Match Winner Prediction"]
    assert len(app.selectbox(key="prediction_team2").options) == len(
        app.selectbox(key="prediction_team1").options
    ) - 1
    selected_team2 = app.selectbox(key="prediction_team2").value
    app.selectbox(key="prediction_team1").select(selected_team2).run()
    assert (
        app.selectbox(key="prediction_team1").value
        != app.selectbox(key="prediction_team2").value
    )
    assert app.selectbox(key="prediction_venue")
    assert app.selectbox(key="prediction_toss_winner")
    assert app.selectbox(key="prediction_toss_decision")
    if not model_path.is_file():
        assert any("not available yet" in warning.value for warning in app.warning)
        return
    app.button(key="run_match_prediction").click().run()
    assert not app.exception, [error.message for error in app.exception]
    assert app.get("plotly_chart")
    assert {metric.label for metric in app.metric} == {"Estimated winner", "Model"}
    assert any("not guaranteed" in element.value for element in app.caption)
