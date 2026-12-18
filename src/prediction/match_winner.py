"""Leakage-aware pre-match IPL winner features and model utilities."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
import pickle
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MATCHES_PATH = PROJECT_ROOT / "Data" / "processed" / "cleaned_matches.csv"
MODEL_ARTIFACT_DIR = PROJECT_ROOT / "Data" / "processed" / "model_artifacts"
EVALUATION_REPORT_PATH = PROJECT_ROOT / "reports" / "ml_evaluation_report.md"
RANDOM_STATE = 42

TARGET_COLUMN = "team1_won"
CATEGORICAL_FEATURES = ("team1", "team2", "venue", "toss_decision")
NUMERIC_FEATURES = (
    "toss_winner_is_team1",
    "team1_win_rate_before",
    "team2_win_rate_before",
    "team1_decided_matches_before",
    "team2_decided_matches_before",
    "head_to_head_matches_before",
    "team1_head_to_head_win_rate_before",
)
FEATURE_COLUMNS = CATEGORICAL_FEATURES + NUMERIC_FEATURES
REQUIRED_MATCH_COLUMNS = (
    "id",
    "date",
    "team1",
    "team2",
    "venue",
    "toss_winner",
    "toss_decision",
    "winner",
)
POST_MATCH_COLUMNS = frozenset(
    {
        "winner",
        "result",
        "player_of_match",
        "win_by_runs",
        "win_by_wickets",
        "final_score",
        "target_runs",
        "innings_runs",
    }
)


@dataclass
class HistoricalState:
    """Outcome counts strictly before a match date."""

    decided_matches: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    wins: dict[str, int] = field(default_factory=lambda: defaultdict(int))
    head_to_head_matches: dict[tuple[str, str], int] = field(
        default_factory=lambda: defaultdict(int)
    )
    head_to_head_wins: dict[tuple[str, str, str], int] = field(
        default_factory=lambda: defaultdict(int)
    )


@dataclass(frozen=True)
class ModelEvaluation:
    """Trained estimators and chronological holdout results."""

    comparison: pd.DataFrame
    estimators: dict[str, Pipeline]
    selected_model_name: str
    selected_pipeline: Pipeline
    deployment_pipeline: Pipeline
    confusion: np.ndarray
    train_rows: int
    test_rows: int
    cutoff_date: pd.Timestamp
    validation_cutoff_date: pd.Timestamp
    validation_rows: int
    train_start_date: pd.Timestamp
    train_end_date: pd.Timestamp
    test_end_date: pd.Timestamp
    train_target_counts: dict[int, int]
    test_target_counts: dict[int, int]
    deployment_rows: int
    deployment_end_date: pd.Timestamp
    test_features: pd.DataFrame
    test_target: pd.Series


class PredictionInputError(ValueError):
    """Raised when a pre-match prediction selection is invalid."""


class ModelArtifactError(RuntimeError):
    """Raised when the saved winner model cannot be used."""


def _validate_match_frame(matches: pd.DataFrame) -> pd.DataFrame:
    missing_columns = sorted(set(REQUIRED_MATCH_COLUMNS) - set(matches.columns))
    if missing_columns:
        raise ValueError(f"Cleaned matches are missing columns: {', '.join(missing_columns)}")
    if matches.empty:
        raise ValueError("The cleaned matches dataset is empty.")
    if matches.duplicated().any():
        duplicates = int(matches.duplicated().sum())
        raise ValueError(f"Cleaned matches contain {duplicates} exact duplicate row(s).")
    if matches["id"].isna().any() or matches["id"].duplicated().any():
        raise ValueError("Match IDs must be present and unique.")

    frame = matches.loc[:, REQUIRED_MATCH_COLUMNS].copy()
    frame["match_date"] = pd.to_datetime(frame["date"], errors="coerce")
    if frame["match_date"].isna().any():
        raise ValueError("Every match must have a valid date for chronological features.")
    for column in ("team1", "team2"):
        if frame[column].isna().any() or frame[column].astype(str).str.strip().eq("").any():
            raise ValueError(f"{column} must contain a team label for every match.")
    if frame["team1"].eq(frame["team2"]).any():
        raise ValueError("A match cannot list the same team in both team positions.")

    toss_winner_present = frame["toss_winner"].notna()
    valid_toss_winner = frame["toss_winner"].eq(frame["team1"]) | frame[
        "toss_winner"
    ].eq(frame["team2"])
    if (toss_winner_present & ~valid_toss_winner).any():
        raise ValueError("Every recorded toss winner must be one of the match teams.")

    winner_present = frame["winner"].notna()
    valid_winner = frame["winner"].eq(frame["team1"]) | frame["winner"].eq(
        frame["team2"]
    )
    if (winner_present & ~valid_winner).any():
        raise ValueError("Every recorded winner must be one of the match teams.")
    return frame


def _team_rate(state: HistoricalState, team: str) -> float:
    matches_played = state.decided_matches[team]
    if not matches_played:
        return np.nan
    return state.wins[team] / matches_played


def _head_to_head_rate(
    state: HistoricalState, team1: str, team2: str
) -> tuple[int, float]:
    pair = tuple(sorted((team1, team2)))
    meetings = state.head_to_head_matches[pair]
    if not meetings:
        return 0, np.nan
    team1_wins = state.head_to_head_wins[(pair[0], pair[1], team1)]
    return meetings, team1_wins / meetings


def _features_from_history(
    state: HistoricalState,
    team1: str,
    team2: str,
    venue: Any,
    toss_winner: Any,
    toss_decision: Any,
) -> dict[str, Any]:
    toss_winner_is_team1 = (
        np.nan if pd.isna(toss_winner) else float(toss_winner == team1)
    )
    h2h_matches, h2h_rate = _head_to_head_rate(state, team1, team2)
    return {
        "team1": team1,
        "team2": team2,
        "venue": venue,
        "toss_decision": toss_decision,
        "toss_winner_is_team1": toss_winner_is_team1,
        "team1_win_rate_before": _team_rate(state, team1),
        "team2_win_rate_before": _team_rate(state, team2),
        "team1_decided_matches_before": state.decided_matches[team1],
        "team2_decided_matches_before": state.decided_matches[team2],
        "head_to_head_matches_before": h2h_matches,
        "team1_head_to_head_win_rate_before": h2h_rate,
    }


def _update_history(state: HistoricalState, match: pd.Series) -> None:
    winner = match["winner"]
    if pd.isna(winner):
        return
    team1 = str(match["team1"])
    team2 = str(match["team2"])
    pair = tuple(sorted((team1, team2)))
    state.decided_matches[team1] += 1
    state.decided_matches[team2] += 1
    state.wins[str(winner)] += 1
    state.head_to_head_matches[pair] += 1
    state.head_to_head_wins[(pair[0], pair[1], str(winner))] += 1


def _build_training_data_and_state(
    matches: pd.DataFrame,
) -> tuple[pd.DataFrame, HistoricalState, pd.Timestamp]:
    frame = _validate_match_frame(matches)
    frame = frame.sort_values(["match_date", "id"], kind="stable")
    state = HistoricalState()
    feature_rows: list[dict[str, Any]] = []

    for match_date, same_day_matches in frame.groupby("match_date", sort=True):
        day_rows = list(same_day_matches.iterrows())
        for _, match in day_rows:
            if pd.isna(match["winner"]):
                continue
            features = _features_from_history(
                state,
                str(match["team1"]),
                str(match["team2"]),
                match["venue"],
                match["toss_winner"],
                match["toss_decision"],
            )
            feature_rows.append(
                {
                    "match_id": int(match["id"]),
                    "match_date": pd.Timestamp(match_date),
                    **features,
                    TARGET_COLUMN: int(match["winner"] == match["team1"]),
                }
            )
        for _, match in day_rows:
            _update_history(state, match)

    dataset = pd.DataFrame.from_records(feature_rows)
    if dataset.empty:
        raise ValueError("No matches with a recorded winner are available for training.")
    return dataset, state, pd.Timestamp(frame["match_date"].max())


def build_pre_match_dataset(matches: pd.DataFrame) -> pd.DataFrame:
    """Build one row per decided match using only earlier match-date outcomes."""
    dataset, _, _ = _build_training_data_and_state(matches)
    return dataset


def chronological_split(
    dataset: pd.DataFrame, test_fraction: float = 0.2
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Timestamp]:
    """Split by distinct match dates; test dates are strictly later than train."""
    if not 0 < test_fraction < 1:
        raise ValueError("test_fraction must be between 0 and 1.")
    if "match_date" not in dataset.columns:
        raise ValueError("The feature dataset must include match_date metadata.")
    dates = pd.DatetimeIndex(dataset["match_date"].dropna().unique()).sort_values()
    if len(dates) < 2:
        raise ValueError("At least two distinct match dates are required for a split.")
    split_index = int(np.floor((1 - test_fraction) * len(dates)))
    split_index = min(max(split_index, 1), len(dates) - 1)
    cutoff = pd.Timestamp(dates[split_index])
    train = dataset.loc[dataset["match_date"] < cutoff].copy()
    test = dataset.loc[dataset["match_date"] >= cutoff].copy()
    if train.empty or test.empty or train["match_date"].max() >= test["match_date"].min():
        raise ValueError("Chronological split did not produce strictly ordered partitions.")
    return train, test, cutoff


def build_preprocessor() -> ColumnTransformer:
    """Impute missing values, scale numeric fields, and one-hot encode labels."""
    numeric_pipeline = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_pipeline = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        [
            ("numeric", numeric_pipeline, list(NUMERIC_FEATURES)),
            ("categorical", categorical_pipeline, list(CATEGORICAL_FEATURES)),
        ],
        remainder="drop",
    )


def _model_estimators() -> dict[str, Any]:
    return {
        "Logistic Regression": LogisticRegression(
            max_iter=2000,
            class_weight="balanced",
            random_state=RANDOM_STATE,
        ),
        "Decision Tree": DecisionTreeClassifier(
            max_depth=5,
            min_samples_leaf=10,
            class_weight="balanced",
            random_state=RANDOM_STATE,
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=300,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
    }


def train_and_evaluate(dataset: pd.DataFrame) -> ModelEvaluation:
    """Select on a chronological validation window and report a later test window."""
    missing_features = sorted(set(FEATURE_COLUMNS) - set(dataset.columns))
    if missing_features or TARGET_COLUMN not in dataset.columns:
        missing = missing_features + (
            [TARGET_COLUMN] if TARGET_COLUMN not in dataset.columns else []
        )
        raise ValueError(f"Training data is missing columns: {', '.join(missing)}")
    if not set(FEATURE_COLUMNS).isdisjoint(POST_MATCH_COLUMNS):
        raise ValueError("Post-match columns must never be model input features.")

    train, test, cutoff = chronological_split(dataset)
    fit_train, validation, validation_cutoff = chronological_split(train)
    x_fit = fit_train.loc[:, FEATURE_COLUMNS]
    y_fit = fit_train[TARGET_COLUMN].astype(int)
    x_validation = validation.loc[:, FEATURE_COLUMNS]
    y_validation = validation[TARGET_COLUMN].astype(int)
    x_train = train.loc[:, FEATURE_COLUMNS]
    y_train = train[TARGET_COLUMN].astype(int)
    x_test = test.loc[:, FEATURE_COLUMNS]
    y_test = test[TARGET_COLUMN].astype(int)
    if any(
        target.nunique() != 2
        for target in (y_fit, y_validation, y_train, y_test)
    ):
        raise ValueError(
            "Each chronological train, validation, and test partition must contain "
            "both winner classes."
        )

    estimators: dict[str, Pipeline] = {}
    metric_rows: list[dict[str, float | str]] = []
    model_definitions = _model_estimators()
    for model_name, estimator in model_definitions.items():
        validation_pipeline = Pipeline(
            [
                ("preprocessor", build_preprocessor()),
                ("classifier", clone(estimator)),
            ]
        )
        validation_pipeline.fit(x_fit, y_fit)
        validation_prediction = validation_pipeline.predict(x_validation).astype(int)
        validation_f1 = float(
            f1_score(
                y_validation,
                validation_prediction,
                average="macro",
                zero_division=0,
            )
        )
        validation_accuracy = float(accuracy_score(y_validation, validation_prediction))
        final_pipeline = Pipeline(
            [
                ("preprocessor", build_preprocessor()),
                ("classifier", clone(estimator)),
            ]
        )
        final_pipeline.fit(x_train, y_train)
        test_prediction = final_pipeline.predict(x_test).astype(int)
        estimators[model_name] = final_pipeline
        metric_rows.append(
            {
                "model": model_name,
                "validation_accuracy": validation_accuracy,
                "validation_precision_macro": float(
                    precision_score(
                        y_validation,
                        validation_prediction,
                        average="macro",
                        zero_division=0,
                    )
                ),
                "validation_recall_macro": float(
                    recall_score(
                        y_validation,
                        validation_prediction,
                        average="macro",
                        zero_division=0,
                    )
                ),
                "validation_f1_macro": validation_f1,
                "test_accuracy": float(accuracy_score(y_test, test_prediction)),
                "test_precision_macro": float(
                    precision_score(
                        y_test, test_prediction, average="macro", zero_division=0
                    )
                ),
                "test_recall_macro": float(
                    recall_score(
                        y_test, test_prediction, average="macro", zero_division=0
                    )
                ),
                "test_f1_macro": float(
                    f1_score(y_test, test_prediction, average="macro", zero_division=0)
                ),
            }
        )
    comparison = pd.DataFrame(metric_rows).sort_values(
        ["validation_f1_macro", "validation_accuracy", "model"],
        ascending=[False, False, True],
        ignore_index=True,
    )
    selected_name = str(comparison.iloc[0]["model"])
    selected_pipeline = estimators[selected_name]
    selected_predictions = selected_pipeline.predict(x_test).astype(int)
    deployment_pipeline = Pipeline(
        [
            ("preprocessor", build_preprocessor()),
            ("classifier", clone(model_definitions[selected_name])),
        ]
    )
    deployment_pipeline.fit(
        dataset.loc[:, FEATURE_COLUMNS],
        dataset[TARGET_COLUMN].astype(int),
    )
    return ModelEvaluation(
        comparison=comparison,
        estimators=estimators,
        selected_model_name=selected_name,
        selected_pipeline=selected_pipeline,
        deployment_pipeline=deployment_pipeline,
        confusion=confusion_matrix(y_test, selected_predictions, labels=[0, 1]),
        train_rows=len(train),
        test_rows=len(test),
        cutoff_date=cutoff,
        validation_cutoff_date=validation_cutoff,
        validation_rows=len(validation),
        train_start_date=pd.Timestamp(train["match_date"].min()),
        train_end_date=pd.Timestamp(train["match_date"].max()),
        test_end_date=pd.Timestamp(test["match_date"].max()),
        train_target_counts=y_train.value_counts().sort_index().to_dict(),
        test_target_counts=y_test.value_counts().sort_index().to_dict(),
        deployment_rows=len(dataset),
        deployment_end_date=pd.Timestamp(dataset["match_date"].max()),
        test_features=x_test.copy(),
        test_target=y_test.copy(),
    )


def validate_prediction_selection(
    matches: pd.DataFrame,
    *,
    team1: str,
    team2: str,
    venue: str,
    toss_winner: str,
    toss_decision: str,
) -> None:
    """Reject unsupported labels and inconsistent pre-match selections."""
    frame = _validate_match_frame(matches)
    if not team1 or not team2 or team1 == team2:
        raise PredictionInputError("Select two different teams.")
    teams = set(frame["team1"].astype(str)) | set(frame["team2"].astype(str))
    if team1 not in teams or team2 not in teams:
        raise PredictionInputError("Select teams present in the verified match history.")
    if not venue or venue not in set(frame["venue"].dropna().astype(str)):
        raise PredictionInputError("Select a venue present in the verified match history.")
    if toss_winner not in {team1, team2}:
        raise PredictionInputError("The toss winner must be Team 1 or Team 2.")
    if toss_decision not in {"bat", "field"}:
        raise PredictionInputError("Toss decision must be 'bat' or 'field'.")


def build_prediction_features(
    matches: pd.DataFrame,
    *,
    team1: str,
    team2: str,
    venue: str,
    toss_winner: str,
    toss_decision: str,
) -> tuple[pd.DataFrame, pd.Timestamp]:
    """Create one prediction row from verified history through its latest date."""
    validate_prediction_selection(
        matches,
        team1=team1,
        team2=team2,
        venue=venue,
        toss_winner=toss_winner,
        toss_decision=toss_decision,
    )
    _, state, history_as_of = _build_training_data_and_state(matches)
    features = _features_from_history(
        state,
        team1,
        team2,
        venue,
        toss_winner,
        toss_decision,
    )
    return pd.DataFrame([features], columns=FEATURE_COLUMNS), history_as_of


def predict_match_winner(
    pipeline: Pipeline,
    features: pd.DataFrame,
    *,
    team1: str,
    team2: str,
) -> dict[str, Any]:
    """Return a predicted team and raw model probability estimates."""
    missing_features = sorted(set(FEATURE_COLUMNS) - set(features.columns))
    if missing_features or len(features) != 1:
        raise PredictionInputError(
            "Prediction requires exactly one row with the complete pre-match feature set."
        )
    if team1 == team2:
        raise PredictionInputError("Select two different teams.")
    if not hasattr(pipeline, "predict_proba"):
        raise ModelArtifactError("The selected model does not provide probabilities.")
    predicted_class = int(pipeline.predict(features.loc[:, FEATURE_COLUMNS])[0])
    classes = [int(value) for value in pipeline.classes_]
    probabilities = pipeline.predict_proba(features.loc[:, FEATURE_COLUMNS])[0]
    class_probabilities = {
        target: float(probability) for target, probability in zip(classes, probabilities)
    }
    if 0 not in class_probabilities or 1 not in class_probabilities:
        raise ModelArtifactError("The model is missing a required winner class.")
    return {
        "predicted_winner": team1 if predicted_class == 1 else team2,
        "probabilities": {
            team2: class_probabilities[0],
            team1: class_probabilities[1],
        },
    }


def load_model_bundle(path: Path | None = None) -> dict[str, Any]:
    """Load the trained model bundle and report an actionable artifact error."""
    model_path = path or MODEL_ARTIFACT_DIR / "pre_match_winner_model.joblib"
    if not model_path.is_file():
        raise FileNotFoundError(
            f"Trained model is unavailable at {model_path}. "
            "Run `python -m src.prediction.train_match_winner` first."
        )
    try:
        bundle = joblib.load(model_path)
    except (
        OSError,
        EOFError,
        ValueError,
        ImportError,
        pickle.UnpicklingError,
        AttributeError,
        TypeError,
    ) as error:
        raise ModelArtifactError(f"Could not load the trained model: {error}") from error
    if (
        not isinstance(bundle, dict)
        or not isinstance(bundle.get("pipeline"), Pipeline)
        or not isinstance(bundle.get("model_name"), str)
        or bundle.get("feature_columns") != list(FEATURE_COLUMNS)
    ):
        raise ModelArtifactError("The model artifact is not a valid winner-model bundle.")
    return bundle
