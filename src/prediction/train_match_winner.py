"""Train, evaluate, and persist the IPL pre-match winner model."""

from __future__ import annotations

import json
from numbers import Integral, Real
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

from src.prediction.match_winner import (
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    MATCHES_PATH,
    MODEL_ARTIFACT_DIR,
    NUMERIC_FEATURES,
    POST_MATCH_COLUMNS,
    RANDOM_STATE,
    EVALUATION_REPORT_PATH,
    ModelEvaluation,
    PROJECT_ROOT,
    build_pre_match_dataset,
    train_and_evaluate,
)


MODEL_FILENAME = "pre_match_winner_model.joblib"
PREPROCESSOR_FILENAME = "pre_match_preprocessing_pipeline.joblib"
COMPARISON_FILENAME = "model_comparison.csv"
CONFUSION_FILENAME = "confusion_matrix.png"
IMPORTANCE_FILENAME = "feature_importance.png"
IMPORTANCE_CSV_FILENAME = "feature_importance.csv"
METADATA_FILENAME = "evaluation_metadata.json"


def _format_metric(value: float) -> str:
    return f"{value:.4f}"


def _target_counts_markdown(counts: dict[int, int]) -> str:
    return (
        f"- Team 2 wins (class 0): {counts.get(0, 0)}\n"
        f"- Team 1 wins (class 1): {counts.get(1, 0)}"
    )


def _markdown_table(frame: pd.DataFrame, digits: int = 4) -> str:
    columns = [str(column) for column in frame.columns]
    rows = [[str(value) for value in row] for row in frame.fillna("").to_numpy()]
    for row_index, (_, source_row) in enumerate(frame.iterrows()):
        for column_index, value in enumerate(source_row):
            if isinstance(value, Integral) and not isinstance(value, bool):
                rows[row_index][column_index] = str(int(value))
            elif isinstance(value, Real) and not isinstance(value, bool):
                rows[row_index][column_index] = f"{value:.{digits}f}"
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join("---" for _ in columns) + " |"
    body = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([header, separator, *body])


def save_model_artifacts(
    evaluation: ModelEvaluation,
    output_dir: Path = MODEL_ARTIFACT_DIR,
) -> dict[str, Path]:
    """Write the selected pipeline, fitted preprocessing, metrics, and figures."""
    import joblib

    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / MODEL_FILENAME
    preprocessor_path = output_dir / PREPROCESSOR_FILENAME
    comparison_path = output_dir / COMPARISON_FILENAME
    confusion_path = output_dir / CONFUSION_FILENAME
    importance_path = output_dir / IMPORTANCE_FILENAME
    importance_csv_path = output_dir / IMPORTANCE_CSV_FILENAME
    metadata_path = output_dir / METADATA_FILENAME

    bundle = {
        "pipeline": evaluation.deployment_pipeline,
        "model_name": evaluation.selected_model_name,
        "target_classes": {0: "team2_won", 1: "team1_won"},
        "feature_columns": list(FEATURE_COLUMNS),
        "prediction_scope": "pre-match after toss, before first ball",
        "historical_data_through": evaluation.deployment_end_date.isoformat(),
        "deployment_training_rows": evaluation.deployment_rows,
    }
    joblib.dump(bundle, model_path, compress=3)
    joblib.dump(
        evaluation.deployment_pipeline.named_steps["preprocessor"],
        preprocessor_path,
        compress=3,
    )
    evaluation.comparison.to_csv(comparison_path, index=False)

    figure, axis = plt.subplots(figsize=(6.8, 5.2))
    image = axis.imshow(evaluation.confusion, cmap="Blues")
    figure.colorbar(image, ax=axis, fraction=0.046, pad=0.04)
    axis.set(
        xticks=[0, 1],
        yticks=[0, 1],
        xticklabels=["Team 2 won", "Team 1 won"],
        yticklabels=["Team 2 won", "Team 1 won"],
        xlabel="Predicted outcome",
        ylabel="Actual outcome",
        title=f"Chronological test confusion matrix — {evaluation.selected_model_name}",
    )
    axis.tick_params(axis="x", labelrotation=15)
    threshold = evaluation.confusion.max() / 2 if evaluation.confusion.size else 0
    for row in range(2):
        for column in range(2):
            axis.text(
                column,
                row,
                str(int(evaluation.confusion[row, column])),
                ha="center",
                va="center",
                color="white" if evaluation.confusion[row, column] > threshold else "#172033",
                fontsize=12,
                fontweight="bold",
            )
    figure.tight_layout()
    figure.savefig(confusion_path, dpi=160, bbox_inches="tight")
    plt.close(figure)

    importance_result = permutation_importance(
        evaluation.selected_pipeline,
        evaluation.test_features,
        evaluation.test_target,
        scoring="f1_macro",
        n_repeats=5,
        random_state=RANDOM_STATE,
        n_jobs=1,
    )
    importance = pd.DataFrame(
        {
            "feature": FEATURE_COLUMNS,
            "mean_macro_f1_decrease": importance_result.importances_mean,
            "std_macro_f1_decrease": importance_result.importances_std,
        }
    ).sort_values("mean_macro_f1_decrease", ascending=False, ignore_index=True)
    importance.to_csv(importance_csv_path, index=False)

    chart_data = importance.sort_values("mean_macro_f1_decrease", ascending=True)
    figure, axis = plt.subplots(figsize=(9, 6))
    axis.barh(
        chart_data["feature"].str.replace("_", " ", regex=False),
        chart_data["mean_macro_f1_decrease"],
        xerr=chart_data["std_macro_f1_decrease"],
        color="#3679a8",
        alpha=0.9,
        capsize=3,
    )
    axis.axvline(0, color="#555555", linewidth=0.8)
    axis.set(
        xlabel="Mean decrease in chronological test macro-F1",
        title="Permutation importance — selected model",
    )
    figure.tight_layout()
    figure.savefig(importance_path, dpi=160, bbox_inches="tight")
    plt.close(figure)

    metrics = evaluation.comparison.set_index("model")
    selected_metrics = metrics.loc[evaluation.selected_model_name]
    metadata: dict[str, Any] = {
        "prediction_scope": "pre-match after toss, before first ball",
        "selected_model": evaluation.selected_model_name,
        "selected_on": "chronological validation macro-F1, then validation accuracy",
        "outer_test_cutoff_date": evaluation.cutoff_date.date().isoformat(),
        "validation_cutoff_date": evaluation.validation_cutoff_date.date().isoformat(),
        "train_start_date": evaluation.train_start_date.date().isoformat(),
        "train_end_date": evaluation.train_end_date.date().isoformat(),
        "test_end_date": evaluation.test_end_date.date().isoformat(),
        "train_rows": evaluation.train_rows,
        "validation_rows": evaluation.validation_rows,
        "test_rows": evaluation.test_rows,
        "deployment_training_rows": evaluation.deployment_rows,
        "deployment_training_through": evaluation.deployment_end_date.date().isoformat(),
        "train_class_counts": {
            str(key): value for key, value in evaluation.train_target_counts.items()
        },
        "test_class_counts": {
            str(key): value for key, value in evaluation.test_target_counts.items()
        },
        "selected_model_test_metrics": {
            key: float(selected_metrics[key])
            for key in (
                "test_accuracy",
                "test_precision_macro",
                "test_recall_macro",
                "test_f1_macro",
            )
        },
        "confusion_matrix_labels": ["team2_won", "team1_won"],
        "confusion_matrix": evaluation.confusion.tolist(),
        "feature_columns": list(FEATURE_COLUMNS),
        "categorical_features": list(CATEGORICAL_FEATURES),
        "numeric_features": list(NUMERIC_FEATURES),
        "forbidden_post_match_columns": sorted(POST_MATCH_COLUMNS),
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return {
        "model": model_path,
        "preprocessor": preprocessor_path,
        "comparison": comparison_path,
        "confusion_matrix": confusion_path,
        "feature_importance": importance_path,
        "feature_importance_csv": importance_csv_path,
        "metadata": metadata_path,
    }


def write_evaluation_report(
    matches: pd.DataFrame,
    dataset: pd.DataFrame,
    evaluation: ModelEvaluation,
    artifacts: dict[str, Path],
    report_path: Path = EVALUATION_REPORT_PATH,
) -> None:
    """Write measured dataset, split, score, and confusion-matrix results."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    source_feature_columns = [
        "team1",
        "team2",
        "venue",
        "toss_winner",
        "toss_decision",
    ]
    source_missing = matches[source_feature_columns].isna().sum()
    metrics_table = _markdown_table(evaluation.comparison)
    importance = pd.read_csv(artifacts["feature_importance_csv"]).head(10)
    importance_table = _markdown_table(importance, digits=5)
    feature_list = "\n".join(f"- `{name}`" for name in FEATURE_COLUMNS)

    def artifact_reference(path: Path) -> str:
        try:
            return path.relative_to(PROJECT_ROOT).as_posix()
        except ValueError:
            return path.name

    confusion_table = pd.DataFrame(
        evaluation.confusion,
        index=["Actual: Team 2 won", "Actual: Team 1 won"],
        columns=["Predicted: Team 2 won", "Predicted: Team 1 won"],
    ).reset_index(names="actual").pipe(_markdown_table)
    selected_validation = evaluation.comparison.loc[
        evaluation.comparison["model"].eq(evaluation.selected_model_name)
    ].iloc[0]
    majority_class = max(
        evaluation.test_target_counts,
        key=evaluation.test_target_counts.get,
    )
    majority_predictions = pd.Series(
        majority_class,
        index=evaluation.test_target.index,
    )
    baseline_metrics = {
        "accuracy": accuracy_score(evaluation.test_target, majority_predictions),
        "precision_macro": precision_score(
            evaluation.test_target,
            majority_predictions,
            average="macro",
            zero_division=0,
        ),
        "recall_macro": recall_score(
            evaluation.test_target,
            majority_predictions,
            average="macro",
            zero_division=0,
        ),
        "f1_macro": f1_score(
            evaluation.test_target,
            majority_predictions,
            average="macro",
            zero_division=0,
        ),
    }
    best_test_model = evaluation.comparison.sort_values(
        "test_f1_macro", ascending=False
    ).iloc[0]
    if float(evaluation.comparison["test_accuracy"].max()) < float(
        baseline_metrics["accuracy"]
    ) and float(evaluation.comparison["test_f1_macro"].min()) > float(
        baseline_metrics["f1_macro"]
    ):
        baseline_note = (
            "All trained models have lower accuracy than the majority baseline "
            "but higher macro-F1. They improve balanced-class performance at "
            "an accuracy cost; the single holdout does not establish a robust "
            "future advantage."
        )
    elif float(evaluation.comparison["test_accuracy"].max()) < float(
        baseline_metrics["accuracy"]
    ):
        baseline_note = (
            "All three trained models scored below the majority-class accuracy "
            "baseline on the final test set."
        )
    else:
        baseline_note = (
            "At least one trained model exceeded the majority-class accuracy "
            "baseline on the final test set."
        )
    report = f"""# IPL Match Winner Model Evaluation

## Result status

This report was generated by running
`python -m src.prediction.train_match_winner` against the existing cleaned
match file. Metrics below are measured on chronological validation/test rows,
not training accuracy. The selected model is **{evaluation.selected_model_name}**,
chosen on validation macro-F1 ({_format_metric(selected_validation['validation_f1_macro'])})
and then validation accuracy ({_format_metric(selected_validation['validation_accuracy'])}).
The final-test macro-F1 leader is {best_test_model['model']}
({_format_metric(best_test_model['test_f1_macro'])}); the final test was not used
for model selection.

## Data preparation

- Source: `Data/processed/cleaned_matches.csv`; source rows: {len(matches)}.
- Exact duplicate rows: {int(matches.duplicated().sum())}; duplicate match IDs:
  {int(matches['id'].duplicated().sum())}. No duplicate rows are silently removed.
- Matches with a recorded participant winner and used as labeled examples:
  {len(dataset)}.
- Unlabeled/no-result matches excluded from supervised training:
  {int(matches['winner'].isna().sum())}; they do not increment historical
  outcome counts.
- Source missing values for prediction-time categorical inputs:
  {', '.join(f'{name}={int(count)}' for name, count in source_missing.items())}.
- The three no-result rows have no target and are excluded. Categorical and
  numeric imputers are fitted within each training pipeline; unavailable
  historical win rates are imputed from that training partition.
- Team labels remain source-exact; no aliases or external data were used.

## Prediction boundary and leakage controls

The model estimates the winner **after the toss and before the first ball**.
The label is `team1_won` (1 when Team 1 won, 0 when Team 2 won). The label is
never included in `FEATURE_COLUMNS`.

Feature columns:
{feature_list}
`winner`, `result`, `player_of_match`, run margins, final scores, delivery
aggregates, and post-match player/team statistics are not model inputs. Match
date is used for ordering and splitting only, not as a feature. Historical
team and head-to-head counts are computed before each match date. Matches on
the same date do not use one another's outcomes.

## Chronological methodology

- Outer final test begins **{evaluation.cutoff_date.date().isoformat()}**.
- Outer model-training history: {evaluation.train_rows} matches,
  {evaluation.train_start_date.date().isoformat()} through
  {evaluation.train_end_date.date().isoformat()}.
- Chronological validation window begins
  {evaluation.validation_cutoff_date.date().isoformat()} and contains
  {evaluation.validation_rows} matches from the outer training period.
- Final chronological test: {evaluation.test_rows} matches through
  {evaluation.test_end_date.date().isoformat()}.
- All three models are ranked on validation macro-F1 (tie-break: validation
  accuracy); the selected model is refit on the full outer training period.
  Final reported test metrics are from the later, untouched test period.
- After final holdout evaluation, the chosen model is refit on all
  {evaluation.deployment_rows} labeled historical rows through
  {evaluation.deployment_end_date.date().isoformat()} for the saved
  prediction bundle. This final refit does not change the reported test scores;
  the holdout metrics above remain from the model fit only through the outer
  training end date.
- The test period advances chronologically. For a test match, historical
  features may use completed outcomes of earlier test-period matches, but
  never the current or a later match's outcome.

### Class distribution

Outer training:
{_target_counts_markdown(evaluation.train_target_counts)}

Final test:
{_target_counts_markdown(evaluation.test_target_counts)}

Class weights are enabled in the classifiers. Macro precision, recall, and
F1 give both winner classes equal weight; accuracy is included as a secondary
measure. The outer training distribution is
{evaluation.train_target_counts.get(0, 0)}/{evaluation.train_target_counts.get(1, 0)}
(Team 2/Team 1), while the final-test distribution is
{evaluation.test_target_counts.get(0, 0)}/{evaluation.test_target_counts.get(1, 0)}.
The test set has a larger Team 2 share; a majority-class baseline is important
context:

- Always predict class {majority_class} ({'Team 2' if majority_class == 0 else 'Team 1'}):
  accuracy {_format_metric(float(baseline_metrics['accuracy']))}, macro precision
  {_format_metric(float(baseline_metrics['precision_macro']))}, macro recall
  {_format_metric(float(baseline_metrics['recall_macro']))}, macro F1
  {_format_metric(float(baseline_metrics['f1_macro']))}.
- {baseline_note}

## Model comparison

The validation columns determine selection. The final test columns are
reported for comparison only and are not used to select the model.

{metrics_table}

### Selected model final test metrics

- Accuracy: {_format_metric(selected_validation['test_accuracy'])}
- Macro precision: {_format_metric(selected_validation['test_precision_macro'])}
- Macro recall: {_format_metric(selected_validation['test_recall_macro'])}
- Macro F1: {_format_metric(selected_validation['test_f1_macro'])}

## Confusion matrix

Rows are actual classes; columns are predicted classes. Class 0 is Team 2 win;
class 1 is Team 1 win.

{confusion_table}

![Chronological test confusion matrix](../Data/processed/model_artifacts/confusion_matrix.png)

## Feature importance

Permutation importance is computed on the final chronological test set for
macro-F1 interpretation only; it is not used to choose or fit the model.
Values can be negative and are not causal effects.

{importance_table}

![Permutation importance](../Data/processed/model_artifacts/feature_importance.png)

## Artifacts

- Model bundle: `{artifact_reference(artifacts['model'])}`
- Fitted preprocessing pipeline: `{artifact_reference(artifacts['preprocessor'])}`
- Model comparison CSV: `{artifact_reference(artifacts['comparison'])}`
- Confusion matrix image: `{artifact_reference(artifacts['confusion_matrix'])}`
- Feature importance image and CSV: `{artifact_reference(artifacts['feature_importance'])}`,
  `{artifact_reference(artifacts['feature_importance_csv'])}`
- Evaluation metadata: `{artifact_reference(artifacts['metadata'])}`

## Interpretation limits

The test set is small and drawn from later seasons; historical team labels and
venues may be unseen in training. Imputation and one-hot encoding support
missing and previously unseen category values but do not create evidence for
them. Team label variants are deliberately not merged. The input describes a
pre-match estimate after the toss; it is not a live/in-match forecast.
Probabilities are model estimates, not guaranteed or necessarily calibrated
outcome chances. The default classifier decision threshold is retained; no
threshold tuning was performed. Historical performance, venue, toss, and
source coverage do not capture current squads, injuries, weather, rule
changes, or live match state. The model should not be used as betting advice.
"""
    report_path.write_text(report, encoding="utf-8")


def train_and_save(
    matches_path: Path = MATCHES_PATH,
    artifact_dir: Path = MODEL_ARTIFACT_DIR,
    report_path: Path = EVALUATION_REPORT_PATH,
) -> ModelEvaluation:
    """Execute the full reproducible training and reporting workflow."""
    matches = pd.read_csv(matches_path)
    dataset = build_pre_match_dataset(matches)
    evaluation = train_and_evaluate(dataset)
    artifacts = save_model_artifacts(evaluation, artifact_dir)
    write_evaluation_report(matches, dataset, evaluation, artifacts, report_path)
    return evaluation


def main() -> None:
    evaluation = train_and_save()
    print(f"Selected model: {evaluation.selected_model_name}")
    print(f"Validation cutoff: {evaluation.validation_cutoff_date.date()}")
    print(f"Final test cutoff: {evaluation.cutoff_date.date()}")
    print(evaluation.comparison.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    print(f"Artifacts: {MODEL_ARTIFACT_DIR}")
    print(f"Evaluation report: {EVALUATION_REPORT_PATH}")


if __name__ == "__main__":
    main()
