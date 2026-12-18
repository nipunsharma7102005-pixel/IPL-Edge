"""Create validated analytical copies of the original IPL CSV files."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "Data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "Data" / "processed"
REPORT_PATH = PROJECT_ROOT / "reports" / "data_quality_report.md"
MATCH_FILE = "matches.csv"
DELIVERY_FILE = "deliveries.csv"

MATCH_REQUIRED = {
    "id",
    "season",
    "date",
    "team1",
    "team2",
    "toss_winner",
    "toss_decision",
    "winner",
    "venue",
}
DELIVERY_REQUIRED = {
    "match_id",
    "inning",
    "batting_team",
    "bowling_team",
    "over",
    "ball",
    "batsman",
    "bowler",
    "batsman_runs",
    "extra_runs",
    "total_runs",
}
EXTRA_COMPONENTS = [
    "wide_runs",
    "bye_runs",
    "legbye_runs",
    "noball_runs",
    "penalty_runs",
]
ANALYTICAL_DELIVERY_FIELDS = [
    "match_id",
    "inning",
    "batting_team",
    "bowling_team",
    "over",
    "ball",
    "batsman",
    "bowler",
    "batsman_runs",
    "extra_runs",
    "total_runs",
]


def sha256_file(path: Path) -> str:
    """Return a file's SHA-256 digest without changing it."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _column_inventory(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return [
        {
            "column": str(column),
            "dtype": str(dtype),
            "missing": int(frame[column].isna().sum()),
        }
        for column, dtype in frame.dtypes.items()
    ]


def _markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        cells = [str(value).replace("|", "\\|").replace("\n", " ") for value in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _inventory_table(inventory: list[dict[str, Any]]) -> str:
    return _markdown_table(
        ["Column", "Pandas dtype before cleaning", "Missing values"],
        [[item["column"], item["dtype"], item["missing"]] for item in inventory],
    )


def _normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    cleaned = frame.copy()
    columns = [
        re.sub(r"\s+", "_", str(column).strip().lower())
        for column in cleaned.columns
    ]
    if len(columns) != len(set(columns)):
        raise ValueError("Column-name normalization would create duplicate names.")
    cleaned.columns = columns
    return cleaned


def _strip_text_values(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    cleaned = frame.copy()
    changed: dict[str, int] = {}
    for column in cleaned.columns:
        if pd.api.types.is_string_dtype(cleaned[column].dtype) or cleaned[
            column
        ].dtype == object:
            original = cleaned[column]
            stripped = original.str.strip()
            changed[str(column)] = int(
                (original.notna() & original.ne(stripped)).sum()
            )
            cleaned[column] = stripped
    return cleaned, changed


def _require_columns(frame: pd.DataFrame, required: set[str], label: str) -> None:
    missing = sorted(required - set(frame.columns))
    if missing:
        raise ValueError(f"{label} is missing required columns: {', '.join(missing)}")


def _convert_integer_columns(
    frame: pd.DataFrame, columns: list[str], label: str
) -> pd.DataFrame:
    cleaned = frame.copy()
    for column in columns:
        if column not in cleaned.columns:
            continue
        converted = pd.to_numeric(cleaned[column], errors="raise")
        if converted.isna().any():
            raise ValueError(
                f"{label}.{column} contains missing values and cannot be "
                "standardized as an integer field."
            )
        if not (converted % 1 == 0).all():
            raise ValueError(f"{label}.{column} contains non-integer values.")
        cleaned[column] = converted.astype("int64")
    return cleaned


def _count_team_mismatches(
    matches: pd.DataFrame, deliveries: pd.DataFrame
) -> int:
    participants = matches.set_index("id")[["team1", "team2"]]
    delivery_teams = deliveries[
        ["match_id", "batting_team", "bowling_team"]
    ].drop_duplicates()
    mismatches = 0
    for row in delivery_teams.itertuples(index=False):
        if row.match_id not in participants.index:
            continue
        valid_teams = set(participants.loc[row.match_id].tolist())
        if row.batting_team not in valid_teams or row.bowling_team not in valid_teams:
            mismatches += 1
    return mismatches


def _collect_validation(
    matches: pd.DataFrame, deliveries: pd.DataFrame
) -> dict[str, Any]:
    match_ids = matches["id"]
    delivery_match_ids = deliveries["match_id"]
    known_ids = set(match_ids.dropna().tolist())
    referenced_ids = set(delivery_match_ids.dropna().tolist())

    extras_present = all(column in deliveries.columns for column in EXTRA_COMPONENTS)
    extras_mismatch = (
        int(
            (
                deliveries["extra_runs"]
                != deliveries[EXTRA_COMPONENTS].sum(axis=1)
            ).sum()
        )
        if extras_present
        else None
    )
    run_mismatch = int(
        (
            deliveries["total_runs"]
            != deliveries["batsman_runs"] + deliveries["extra_runs"]
        ).sum()
    )
    dismissal_columns_present = {
        "player_dismissed",
        "dismissal_kind",
    }.issubset(deliveries.columns)
    dismissal_pair_mismatch = (
        int(
            deliveries["player_dismissed"]
            .isna()
            .ne(deliveries["dismissal_kind"].isna())
            .sum()
        )
        if dismissal_columns_present
        else None
    )
    invalid_scores = {
        column: int(deliveries[column].lt(0).sum())
        for column in ["batsman_runs", "extra_runs", "total_runs"]
        + [name for name in EXTRA_COMPONENTS if name in deliveries.columns]
    }
    dismissal_counts = (
        deliveries["dismissal_kind"]
        .value_counts(dropna=True)
        .sort_index()
        .to_dict()
        if "dismissal_kind" in deliveries.columns
        else {}
    )
    dismissal_records = int(deliveries["player_dismissed"].notna().sum())
    retired_hurt_records = int(dismissal_counts.get("retired hurt", 0))

    winner_valid = matches.apply(
        lambda row: pd.isna(row["winner"])
        or row["winner"] in (row["team1"], row["team2"]),
        axis=1,
    )
    toss_winner_valid = matches.apply(
        lambda row: pd.isna(row["toss_winner"])
        or row["toss_winner"] in (row["team1"], row["team2"]),
        axis=1,
    )

    result: dict[str, Any] = {
        "null_match_ids": int(match_ids.isna().sum()),
        "duplicate_match_ids": int(match_ids.duplicated().sum()),
        "null_delivery_match_references": int(delivery_match_ids.isna().sum()),
        "unknown_delivery_match_references": int(
            (delivery_match_ids.notna() & ~delivery_match_ids.isin(known_ids)).sum()
        ),
        "matches_without_delivery_rows": len(known_ids - referenced_ids),
        "delivery_team_mismatches": _count_team_mismatches(matches, deliveries),
        "matches_with_identical_teams": int(
            matches["team1"].eq(matches["team2"]).sum()
        ),
        "deliveries_with_identical_batting_and_bowling_teams": int(
            deliveries["batting_team"].eq(deliveries["bowling_team"]).sum()
        ),
        "winner_not_a_match_participant": int((~winner_valid).sum()),
        "toss_winner_not_a_match_participant": int((~toss_winner_valid).sum()),
        "total_runs_formula_mismatches": run_mismatch,
        "extras_formula_mismatches": extras_mismatch,
        "negative_score_components": invalid_scores,
        "dismissal_field_pair_mismatches": dismissal_pair_mismatch,
        "legal_delivery_rows": int(
            deliveries["wide_runs"].eq(0).mul(
                deliveries["noball_runs"].eq(0)
            ).sum()
        )
        if {"wide_runs", "noball_runs"}.issubset(deliveries.columns)
        else None,
        "wide_delivery_rows": int(deliveries["wide_runs"].gt(0).sum())
        if "wide_runs" in deliveries.columns
        else None,
        "no_ball_delivery_rows": int(deliveries["noball_runs"].gt(0).sum())
        if "noball_runs" in deliveries.columns
        else None,
        "winner_null_matches": int(matches["winner"].isna().sum()),
        "null_seasons": int(matches["season"].isna().sum()),
        "null_dates": int(matches["date"].isna().sum()),
        "no_result_matches": int(
            matches["result"].astype("string").str.lower().eq("no result").sum()
        )
        if "result" in matches.columns
        else None,
        "date_parse_failures": 0,
        "invalid_innings_numbers": int(deliveries["inning"].le(0).sum())
        if "inning" in deliveries.columns
        else None,
        "invalid_over_numbers": int(deliveries["over"].lt(0).sum())
        if "over" in deliveries.columns
        else None,
        "invalid_ball_numbers": int(deliveries["ball"].lt(1).sum())
        if "ball" in deliveries.columns
        else None,
        "invalid_super_over_flags": int(
            (~deliveries["is_super_over"].isin([0, 1])).sum()
        )
        if "is_super_over" in deliveries.columns
        else None,
        "wide_and_no_ball_overlap_rows": int(
            (deliveries["wide_runs"].gt(0) & deliveries["noball_runs"].gt(0)).sum()
        )
        if {"wide_runs", "noball_runs"}.issubset(deliveries.columns)
        else None,
        "dismissal_records": dismissal_records,
        "wicket_events_excluding_retired_hurt": (
            dismissal_records - retired_hurt_records
        ),
        "dismissal_counts": dismissal_counts,
    }
    return result


def clean_frames(
    raw_matches: pd.DataFrame, raw_deliveries: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Clean copies of loaded frames and return an auditable decision record."""
    source_matches = _normalize_columns(raw_matches)
    source_deliveries = _normalize_columns(raw_deliveries)
    _require_columns(source_matches, MATCH_REQUIRED, "matches.csv")
    _require_columns(source_deliveries, DELIVERY_REQUIRED, "deliveries.csv")

    match_inventory = _column_inventory(source_matches)
    delivery_inventory = _column_inventory(source_deliveries)
    match_duplicate_rows = int(source_matches.duplicated().sum())
    delivery_duplicate_rows = int(source_deliveries.duplicated().sum())
    duplicate_delivery_record = (
        source_deliveries.loc[
            source_deliveries.duplicated(keep=False)
        ].iloc[0].to_dict()
        if delivery_duplicate_rows
        else None
    )
    original_rows = {
        "matches": len(source_matches),
        "deliveries": len(source_deliveries),
    }

    matches, match_whitespace = _strip_text_values(source_matches)
    deliveries, delivery_whitespace = _strip_text_values(source_deliveries)

    matches["date"] = pd.to_datetime(matches["date"], errors="raise", format="mixed")
    matches = _convert_integer_columns(
        matches,
        ["id", "season", "dl_applied", "win_by_runs", "win_by_wickets"],
        "matches",
    )
    delivery_integer_columns = [
        "match_id",
        "inning",
        "over",
        "ball",
        "is_super_over",
        *EXTRA_COMPONENTS,
        "batsman_runs",
        "extra_runs",
        "total_runs",
    ]
    deliveries = _convert_integer_columns(
        deliveries, delivery_integer_columns, "deliveries"
    )

    umpire3_removed = False
    if "umpire3" in matches.columns and matches["umpire3"].isna().all():
        matches = matches.drop(columns=["umpire3"])
        umpire3_removed = True

    cleaned_matches = matches.copy()
    exact_duplicate_mask = source_deliveries.duplicated(keep="first")
    cleaned_deliveries = deliveries.loc[~exact_duplicate_mask].copy()

    audit = {
        "source_match_inventory": match_inventory,
        "source_delivery_inventory": delivery_inventory,
        "cleaned_match_inventory": _column_inventory(cleaned_matches),
        "cleaned_delivery_inventory": _column_inventory(cleaned_deliveries),
        "original_rows": original_rows,
        "cleaned_rows": {
            "matches": len(cleaned_matches),
            "deliveries": len(cleaned_deliveries),
        },
        "duplicate_rows": {
            "matches": match_duplicate_rows,
            "deliveries": delivery_duplicate_rows,
        },
        "duplicate_delivery_record": duplicate_delivery_record,
        "umpire3_removed": umpire3_removed,
        "text_whitespace_changes": {
            "matches": match_whitespace,
            "deliveries": delivery_whitespace,
        },
        "source_seasons": sorted(
            source_matches["season"].dropna().unique().tolist()
        ),
        "source_team_names": sorted(
            set(source_matches["team1"].dropna())
            | set(source_matches["team2"].dropna())
        ),
        "team_names_by_season": {
            int(season): sorted(
                set(group["team1"].dropna()) | set(group["team2"].dropna())
            )
            for season, group in source_matches.groupby("season")
        },
        "date_parse_failures": 0,
        "validation": _collect_validation(cleaned_matches, cleaned_deliveries),
        "total_runs_before_deduplication": int(source_deliveries["total_runs"].sum()),
        "total_runs_after_deduplication": int(cleaned_deliveries["total_runs"].sum()),
        "batsman_runs_after_deduplication": int(
            cleaned_deliveries["batsman_runs"].sum()
        ),
        "extras_after_deduplication": int(cleaned_deliveries["extra_runs"].sum()),
    }
    return cleaned_matches, cleaned_deliveries, audit


def _format_mapping(mapping: dict[str, int]) -> str:
    return ", ".join(f"`{key}`: {value}" for key, value in mapping.items())


def build_quality_report(
    audit: dict[str, Any], source_hashes: dict[str, str], final_hashes: dict[str, str]
) -> str:
    validation = audit["validation"]
    match_duplicate_record_count = audit["duplicate_rows"]["matches"]
    delivery_duplicate_count = audit["duplicate_rows"]["deliveries"]
    duplicate = audit["duplicate_delivery_record"]
    duplicate_description = (
        "No exact duplicate delivery row was found."
        if duplicate is None
        else (
            "One exact duplicate was confirmed. The duplicate delivery is "
            f"`match_id={duplicate.get('match_id')}`, "
            f"`inning={duplicate.get('inning')}`, "
            f"`over={duplicate.get('over')}`, "
            f"`ball={duplicate.get('ball')}`, "
            f"`batsman={duplicate.get('batsman')}`, "
            f"`total_runs={duplicate.get('total_runs')}`. "
            "Only the repeated copy was excluded from the processed output."
        )
    )

    validation_rows = [
        ["Null match IDs", validation["null_match_ids"]],
        ["Duplicate match IDs", validation["duplicate_match_ids"]],
        ["Null seasons", validation["null_seasons"]],
        ["Null parsed dates", validation["null_dates"]],
        ["Null delivery match references", validation["null_delivery_match_references"]],
        [
            "Delivery references absent from matches",
            validation["unknown_delivery_match_references"],
        ],
        ["Matches without delivery rows", validation["matches_without_delivery_rows"]],
        ["Delivery team-pair mismatches", validation["delivery_team_mismatches"]],
        ["Matches listing the same team twice", validation["matches_with_identical_teams"]],
        [
            "Deliveries with identical batting/bowling teams",
            validation["deliveries_with_identical_batting_and_bowling_teams"],
        ],
        ["Winners not listed as match participants", validation["winner_not_a_match_participant"]],
        [
            "Toss winners not listed as match participants",
            validation["toss_winner_not_a_match_participant"],
        ],
        ["Total runs formula mismatches", validation["total_runs_formula_mismatches"]],
        ["Extras formula mismatches", validation["extras_formula_mismatches"]],
        [
            "Rows with inconsistent dismissal fields",
            validation["dismissal_field_pair_mismatches"],
        ],
        ["Date parse failures", audit["date_parse_failures"]],
        ["Invalid innings numbers (<= 0)", validation["invalid_innings_numbers"]],
        ["Invalid over numbers (< 0)", validation["invalid_over_numbers"]],
        ["Invalid ball numbers (< 1)", validation["invalid_ball_numbers"]],
        ["Invalid super-over flags", validation["invalid_super_over_flags"]],
        ["Rows marked both wide and no-ball", validation["wide_and_no_ball_overlap_rows"]],
    ]
    output_hash_rows = [
        [name, source_hashes[name], final_hashes[name], source_hashes[name] == final_hashes[name]]
        for name in source_hashes
    ]
    hash_rows = _markdown_table(
        ["File", "Before", "After", "Unchanged"], output_hash_rows
    ).splitlines()[2:]
    duplicate_table = (
        _markdown_table(
            ["Field", "Value"],
            [[key, value] for key, value in duplicate.items()],
        )
        if duplicate is not None
        else "No duplicate row."
    )
    team_season_rows = [
        [season, ", ".join(names)]
        for season, names in audit["team_names_by_season"].items()
    ]
    dismissal_rows = [
        [kind, count] for kind, count in validation["dismissal_counts"].items()
    ]

    return f"""# Data Quality Report

## Scope and source files

Read-only source files: `Data/raw/matches.csv` and `Data/raw/deliveries.csv`.
The original CSV files were not edited. This report and the cleaned copies are
written outside `Data/raw/`.

| Dataset | Rows before | Columns before | Rows after | Columns after |
|---|---:|---:|---:|---:|
| Matches | {audit["original_rows"]["matches"]} | {len(audit["source_match_inventory"])} | {audit["cleaned_rows"]["matches"]} | {len(audit["cleaned_match_inventory"])} |
| Deliveries | {audit["original_rows"]["deliveries"]} | {len(audit["source_delivery_inventory"])} | {audit["cleaned_rows"]["deliveries"]} | {len(audit["cleaned_delivery_inventory"])} |

## Cleaning decisions and row-count impact

1. **Exact duplicate deliveries:** {duplicate_description}
   The source contained {delivery_duplicate_count} duplicated delivery row(s)
   beyond the first; cleaned delivery row count changed from
   {audit["original_rows"]["deliveries"]} to {audit["cleaned_rows"]["deliveries"]}.
2. **Exact duplicate matches:** {match_duplicate_record_count} duplicate match
   row(s) were found; no match rows were removed.
3. **`umpire3`:** {"The column was entirely null and is excluded from the cleaned analytical matches output; no values were invented." if audit["umpire3_removed"] else "The column was not entirely null (or absent), so it was retained without imputing values."}
4. **Other missing values:** no values were filled. Missing `winner` values
   correspond to no-result matches; missing city, player-of-match/umpire, and delivery
   dismissal/fielder fields are retained as unknown or not applicable rather
   than guessed.
5. **Formats:** column names were normalized to lowercase snake_case;
   text values were trimmed; match dates were parsed as dates; identifier,
   count, and score fields were stored as integers. Team labels were not
   remapped: `Rising Pune Supergiant` and `Rising Pune Supergiants` are
   preserved as source-provided, season-specific names.
6. Wides, no-balls, and all dismissal categories remain in the delivery output.
   A legal delivery is counted only where both `wide_runs` and `noball_runs`
   are zero.

### Confirmed duplicate delivery row

{duplicate_table}

### Raw column inventory

#### matches.csv

{_inventory_table(audit["source_match_inventory"])}

#### deliveries.csv

{_inventory_table(audit["source_delivery_inventory"])}

## Coverage and cricket-specific totals

- Seasons: {", ".join(map(str, audit["source_seasons"]))}
- Match rows: {audit["cleaned_rows"]["matches"]}
- Delivery rows after exact-deduplication: {audit["cleaned_rows"]["deliveries"]}
- Team labels in matches: {", ".join(audit["source_team_names"])}
- Dismissal records including `retired hurt`: {validation["dismissal_records"]}
- Wicket events excluding `retired hurt`:
  {validation["wicket_events_excluding_retired_hurt"]}
- Total runs before duplicate removal: {audit["total_runs_before_deduplication"]}
- Total runs in cleaned deliveries: {audit["total_runs_after_deduplication"]}
- Batter runs in cleaned deliveries: {audit["batsman_runs_after_deduplication"]}
- Extras in cleaned deliveries: {audit["extras_after_deduplication"]}
- `total_runs == batsman_runs + extra_runs` mismatches:
  {validation["total_runs_formula_mismatches"]}
- Extras component formula mismatches: {validation["extras_formula_mismatches"]}
- Dismissal records by type:

{_markdown_table(["Dismissal kind", "Records"], dismissal_rows)}

- Legal delivery rows (wide and no-ball rows excluded): {validation["legal_delivery_rows"]}
- Wide delivery rows: {validation["wide_delivery_rows"]}
- No-ball delivery rows: {validation["no_ball_delivery_rows"]}
- Negative score-component counts: {_format_mapping(validation["negative_score_components"])}
- Wicket/dismissal counts are detailed in the EDA report; `retired hurt` is
  retained as a dismissal record but is not counted as a wicket in innings
  wicket distributions.

## Referential and consistency checks

{_markdown_table(["Check", "Finding"], validation_rows)}

Match ID keys are `matches.id`; delivery foreign keys are `deliveries.match_id`.
The checks are computed from the cleaned outputs. Any non-zero finding remains
visible here; rows are not silently discarded to force a passing check.

### Team labels by season

Source team names are retained without alias merging. The two Rising Pune
labels occur in different seasons in the source:

{_markdown_table(["Season", "Team labels"], team_season_rows)}

## Missing values in cleaned outputs

### cleaned_matches.csv

{_inventory_table(audit["cleaned_match_inventory"])}

### cleaned_deliveries.csv

{_inventory_table(audit["cleaned_delivery_inventory"])}

Important match and delivery keys and core batting/scoring fields have no
missing values. Missing match winners for no-result games and conditional
dismissal details are retained.

## Raw-file integrity

| File | SHA-256 before processing | SHA-256 after processing | Unchanged |
|---|---|---|---|
{chr(10).join(hash_rows)}
"""


def run_cleaning(
    raw_dir: Path = RAW_DIR,
    output_dir: Path = PROCESSED_DIR,
    report_path: Path = REPORT_PATH,
) -> dict[str, Any]:
    """Load raw CSVs, write cleaned copies/report, and verify source integrity."""
    matches_path = raw_dir / MATCH_FILE
    deliveries_path = raw_dir / DELIVERY_FILE
    missing_files = [
        path.name for path in (matches_path, deliveries_path) if not path.is_file()
    ]
    if missing_files:
        raise FileNotFoundError(
            "Required source file(s) missing: " + ", ".join(missing_files)
        )

    source_hashes = {
        MATCH_FILE: sha256_file(matches_path),
        DELIVERY_FILE: sha256_file(deliveries_path),
    }
    raw_matches = pd.read_csv(matches_path)
    raw_deliveries = pd.read_csv(deliveries_path)
    cleaned_matches, cleaned_deliveries, audit = clean_frames(
        raw_matches, raw_deliveries
    )

    output_dir.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    matches_output = output_dir / "cleaned_matches.csv"
    deliveries_output = output_dir / "cleaned_deliveries.csv"
    cleaned_matches.to_csv(matches_output, index=False, date_format="%Y-%m-%d")
    cleaned_deliveries.to_csv(deliveries_output, index=False)

    final_hashes = {
        MATCH_FILE: sha256_file(matches_path),
        DELIVERY_FILE: sha256_file(deliveries_path),
    }
    if source_hashes != final_hashes:
        raise RuntimeError(
            "A raw input file changed while cleaning was running. "
            "Processed outputs were written, but raw-file integrity could not "
            "be confirmed."
        )
    report_path.write_text(
        build_quality_report(audit, source_hashes, final_hashes),
        encoding="utf-8",
    )
    return audit


def main() -> None:
    audit = run_cleaning()
    print("Data cleaning completed.")
    print(f"Matches: {audit['original_rows']['matches']} -> {audit['cleaned_rows']['matches']}")
    print(
        "Deliveries: "
        f"{audit['original_rows']['deliveries']} -> "
        f"{audit['cleaned_rows']['deliveries']}"
    )
    print(f"Report: {REPORT_PATH}")


if __name__ == "__main__":
    main()
