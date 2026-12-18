"""Generate the Oracle schema ER diagram as a PNG using Matplotlib."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets" / "ER_Diagram.png"


TABLES = {
    "IPL_SEASONS": {
        "xy": (0.02, 0.71),
        "size": (0.14, 0.18),
        "fields": ["PK  SEASON_YEAR"],
    },
    "IPL_TEAMS": {
        "xy": (0.18, 0.71),
        "size": (0.14, 0.18),
        "fields": ["PK  TEAM_ID", "UQ  TEAM_NAME"],
    },
    "IPL_PLAYERS": {
        "xy": (0.34, 0.71),
        "size": (0.14, 0.18),
        "fields": ["PK  PLAYER_ID", "UQ  PLAYER_NAME"],
    },
    "IPL_VENUES": {
        "xy": (0.50, 0.71),
        "size": (0.15, 0.18),
        "fields": ["PK  VENUE_ID", "UQ  VENUE_NAME"],
    },
    "TEAM_SEASON_STATS": {
        "xy": (0.02, 0.38),
        "size": (0.20, 0.23),
        "fields": [
            "PK, FK  SEASON_YEAR",
            "PK, FK  TEAM_ID",
            "MATCHES_PLAYED, WINS, LOSSES",
            "TOTAL_RUNS_SCORED, HIGHEST_SCORE",
        ],
    },
    "IPL_MATCHES": {
        "xy": (0.24, 0.36),
        "size": (0.20, 0.25),
        "fields": [
            "PK  MATCH_ID",
            "FK  SEASON_YEAR, VENUE_ID",
            "FK  TEAM1_ID, TEAM2_ID",
            "FK  TOSS_WINNER, WINNER TEAM_ID",
            "FK  PLAYER_OF_MATCH_ID",
        ],
    },
    "IPL_DELIVERIES": {
        "xy": (0.46, 0.32),
        "size": (0.20, 0.35),
        "fields": [
            "PK  DELIVERY_ID",
            "UQ  SOURCE_RECORD_NUMBER",
            "FK  MATCH_ID",
            "FK  BATTING_TEAM_ID",
            "FK  BOWLING_TEAM_ID",
            "FK  BATTER / NON_STRIKER",
            "FK  BOWLER / DISMISSED / FIELDER",
            "Runs, extras, dismissal, innings",
        ],
    },
    "PLAYER_BATTING_STATS": {
        "xy": (0.02, 0.07),
        "size": (0.20, 0.22),
        "fields": [
            "PK, FK  PLAYER_ID",
            "Runs, innings, dismissals, not-outs",
            "Average, balls faced, strike rate",
            "Fours, sixes, highest score, 50s / 100s",
        ],
    },
    "PLAYER_BOWLING_STATS": {
        "xy": (0.24, 0.07),
        "size": (0.20, 0.22),
        "fields": [
            "PK, FK  PLAYER_ID",
            "Wickets, conceded runs, legal balls",
            "Economy, average, strike rate",
            "Best figures and wicket hauls",
        ],
    },
}


def main() -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    figure, axis = plt.subplots(figsize=(19, 11), dpi=180)
    figure.patch.set_facecolor("#f8fafc")
    axis.set_facecolor("#f8fafc")
    axis.set_xlim(0, 1)
    axis.set_ylim(0, 1)
    axis.axis("off")
    figure.suptitle(
        "IPL EDGE  /  ORACLE RELATIONAL MODEL",
        fontsize=19,
        fontweight="bold",
        color="#0f172a",
        ha="left",
        x=0.04,
        y=0.99,
    )
    figure.text(
        0.04,
        0.94,
        "Normalized dimensions, match and delivery facts, and career / season aggregates",
        fontsize=10,
        color="#475569",
        ha="left",
        va="center",
    )

    for name, table in TABLES.items():
        x, y = table["xy"]
        width, height = table["size"]
        box = FancyBboxPatch(
            (x, y),
            width,
            height,
            boxstyle="round,pad=0.005,rounding_size=0.008",
            linewidth=1.1,
            edgecolor="#2563eb",
            facecolor="white",
            zorder=3,
        )
        axis.add_patch(box)
        header_height = 0.045
        header = FancyBboxPatch(
            (x, y + height - header_height),
            width,
            header_height,
            boxstyle="round,pad=0.005,rounding_size=0.008",
            linewidth=0,
            facecolor="#1e3a8a",
            zorder=4,
        )
        axis.add_patch(header)
        axis.text(
            x + 0.012,
            y + height - header_height / 2,
            name,
            color="white",
            fontsize=8.3,
            fontweight="bold",
            ha="left",
            va="center",
            zorder=5,
        )
        field_y = y + height - header_height - 0.025
        line_gap = min(0.034, (height - header_height - 0.025) / max(1, len(table["fields"])))
        for field in table["fields"]:
            axis.text(
                x + 0.012,
                field_y,
                field,
                color="#334155",
                fontsize=7.1,
                ha="left",
                va="center",
                zorder=5,
            )
            field_y -= line_gap

    panel = FancyBboxPatch(
        (0.69, 0.08),
        0.29,
        0.78,
        boxstyle="round,pad=0.008,rounding_size=0.01",
        linewidth=1.1,
        edgecolor="#cbd5e1",
        facecolor="white",
        zorder=2,
    )
    axis.add_patch(panel)
    axis.text(
        0.71,
        0.825,
        "RELATIONSHIPS / CARDINALITY",
        fontsize=8.5,
        fontweight="bold",
        color="#1e3a8a",
        ha="left",
        va="center",
        zorder=3,
    )
    relation_rows = [
        "IPL_SEASONS     1 : N   IPL_MATCHES",
        "IPL_VENUES       1 : N   IPL_MATCHES",
        "IPL_TEAMS        1 : N   IPL_MATCHES*",
        "IPL_PLAYERS      1 : N   IPL_MATCHES (award)",
        "IPL_MATCHES      1 : N   IPL_DELIVERIES",
        "IPL_TEAMS        1 : N   IPL_DELIVERIES*",
        "IPL_PLAYERS      1 : N   IPL_DELIVERIES*",
        "IPL_SEASONS     1 : N   TEAM_SEASON_STATS",
        "IPL_TEAMS        1 : N   TEAM_SEASON_STATS",
        "IPL_PLAYERS      1 : 0..1 PLAYER_BATTING_STATS",
        "IPL_PLAYERS      1 : 0..1 PLAYER_BOWLING_STATS",
    ]
    for index, relation in enumerate(relation_rows):
        axis.text(
            0.71,
            0.78 - index * 0.055,
            relation,
            fontsize=6.9,
            family="monospace",
            color="#334155",
            ha="left",
            va="center",
            zorder=3,
        )
    axis.text(
        0.71,
        0.12,
        "* Multiple role-specific foreign keys; see the table fields.",
        fontsize=6.6,
        color="#475569",
        ha="left",
        va="center",
        zorder=3,
    )

    axis.text(
        0.03,
        0.012,
        "PK = primary key   UQ = unique   FK = foreign key   |   IPL_DELIVERIES uses a surrogate PK; source coordinates are intentionally not unique.",
        fontsize=8,
        color="#475569",
        ha="left",
        va="bottom",
    )
    figure.savefig(OUTPUT, bbox_inches="tight", facecolor=figure.get_facecolor())
    plt.close(figure)
    print(f"Generated {OUTPUT}")


if __name__ == "__main__":
    main()
