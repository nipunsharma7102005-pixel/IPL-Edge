from pathlib import Path

import pandas as pd

from src.analysis.eda import analyze
from src.transformation.clean_data import (
    DELIVERY_FILE,
    MATCH_FILE,
    RAW_DIR,
    run_cleaning,
    sha256_file,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_cleaning_outputs_preserve_sources_and_cricket_records(tmp_path: Path) -> None:
    source_matches = RAW_DIR / MATCH_FILE
    source_deliveries = RAW_DIR / DELIVERY_FILE
    hashes_before = {
        source_matches.name: sha256_file(source_matches),
        source_deliveries.name: sha256_file(source_deliveries),
    }

    output_dir = tmp_path / "processed"
    report_path = tmp_path / "reports" / "data_quality_report.md"
    audit = run_cleaning(RAW_DIR, output_dir, report_path)
    matches = pd.read_csv(output_dir / "cleaned_matches.csv")
    deliveries = pd.read_csv(output_dir / "cleaned_deliveries.csv")
    raw_matches = pd.read_csv(source_matches)
    raw_deliveries = pd.read_csv(source_deliveries)

    assert len(matches) == len(raw_matches)
    assert len(deliveries) == len(raw_deliveries.drop_duplicates())
    assert audit["duplicate_rows"]["deliveries"] == 1
    assert not matches.duplicated().any()
    assert not deliveries.duplicated().any()
    assert "umpire3" not in matches.columns
    assert set(deliveries["match_id"]) == set(matches["id"])
    assert deliveries["match_id"].isin(matches["id"]).all()
    assert matches[
        [
            "id",
            "season",
            "date",
            "team1",
            "team2",
            "toss_winner",
            "toss_decision",
            "venue",
        ]
    ].notna().all().all()
    assert deliveries[
        [
            "match_id",
            "inning",
            "batting_team",
            "bowling_team",
            "batsman",
            "bowler",
            "batsman_runs",
            "extra_runs",
            "total_runs",
        ]
    ].notna().all().all()
    assert (deliveries["total_runs"] == deliveries["batsman_runs"] + deliveries["extra_runs"]).all()
    assert (
        deliveries["extra_runs"]
        == deliveries[
            ["wide_runs", "bye_runs", "legbye_runs", "noball_runs", "penalty_runs"]
        ].sum(axis=1)
    ).all()
    assert deliveries["wide_runs"].sum() == raw_deliveries["wide_runs"].sum()
    assert deliveries["noball_runs"].sum() == raw_deliveries["noball_runs"].sum()
    assert deliveries["player_dismissed"].notna().sum() == raw_deliveries[
        "player_dismissed"
    ].notna().sum()
    assert hashes_before == {
        source_matches.name: sha256_file(source_matches),
        source_deliveries.name: sha256_file(source_deliveries),
    }
    assert report_path.is_file()
    assert audit["validation"]["unknown_delivery_match_references"] == 0


def test_eda_generates_all_requested_analysis_assets(tmp_path: Path) -> None:
    output_dir = tmp_path / "processed"
    run_cleaning(RAW_DIR, output_dir, tmp_path / "data_quality_report.md")
    figures_dir = tmp_path / "figures"
    report_path = tmp_path / "eda_report.md"

    result = analyze(
        output_dir / "cleaned_matches.csv",
        output_dir / "cleaned_deliveries.csv",
        figures_dir,
        report_path,
    )

    assert result["matches"] == 636
    assert result["deliveries"] == 150459
    assert result["legal_delivery_records"] > 0
    assert result["team_innings"].iloc[0]["total_runs"] == 263
    assert result["toss_denominator"] == 633
    assert len(result["charts"]) == 10
    assert report_path.is_file()
    assert all((figures_dir / filename).is_file() for _, filename in result["charts"])
    assert (figures_dir / "plotly.min.js").is_file()
    report = report_path.read_text(encoding="utf-8")
    assert "2008–2017" in report
    assert "No player-ranking" in report
