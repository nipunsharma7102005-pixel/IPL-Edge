# IPL Edge Power BI Dashboard Blueprint

Build six report pages using the imported tables and measures from
[`dax_measures.dax`](dax_measures.dax). Keep the same dark navy, teal, and blue
visual identity used by the Streamlit dashboard, with high-contrast labels and
consistent number formats.

## Shared interactions

- Add slicers for `DimSeason[SeasonYear]`, `DimTeam[TeamName]`,
  `DimVenue[VenueName]`, and `DimPlayer[PlayerName]` where relevant.
- Use single-select for venue when presenting venue detail; allow multi-select
  for season/team comparisons.
- Use page-level filters for top-N leaderboards rather than filtering the
  underlying model.
- Keep slicer interactions consistent across pages. The player slicer affects
  batting/bowling facts; the team slicer affects team match/innings facts and
  team-aware match measures.
- Show blanks as unavailable rather than replacing undefined rates with zero.
- Use report-page tooltips for definitions and distinguish player runs from
  team runs.

## Page 1 — IPL Overview

**KPI cards:** `Total Matches`, `Total Seasons`, `Total Teams`,
`Total Match Runs`, `Total Wickets`.

**Visuals:**

- Line chart: season year vs total regular-innings runs and credited wickets.
- Clustered columns: season year vs matches and recorded wins.
- Cards or a small table for source coverage and no-result matches.

**Slicers:** season, team, venue. The team filter uses distinct match IDs, so a
match is not counted twice when both teams are selected.

## Page 2 — Batting Analytics

**Visuals:**

- Top 10 batters by `Total Runs`, horizontal bar chart.
- Scatter plot: `Average Strike Rate` vs `Average Batting Average`, with player
  on details and runs as bubble size.
- Clustered columns: player by `Total Sixes` and `Total Fours`.
- Detail table: runs, innings, dismissals, not-outs, highest individual score,
  fours, sixes, and rate measures.

**Slicers:** season and player. Exclude or label players with no defined
average/strike rate; do not coerce undefined ratios to zero.

## Page 3 — Bowling Analytics

**Visuals:**

- Top 10 bowlers by `Total Wickets`, horizontal bar chart.
- Scatter plot: `Average Economy` vs `Average Bowling Average`, with bowler on
  details and wickets as bubble size.
- Table/card for `Best Bowling Figures`, with current season/player context.
- Haul table for four- and five-wicket hauls by bowler and season.

**Slicers:** season and player. Format economy and averages consistently and
display bowling figures as wickets/runs conceded.

## Page 4 — Team Performance

**Visuals:**

- Clustered bars: total wins and losses by team.
- Bar chart: `Win Percentage` by team.
- Line chart: `Season-wise Wins` by season, with team as legend.
- Team comparison table: matches, decided matches, wins, losses, win
  percentage, and average team-innings score.

**Slicers:** team and season. No-result matches count as participation but are
excluded from win percentage.

## Page 5 — Venue Analysis

**Visuals:**

- Ranked bars: matches by venue.
- Bar chart: `Average Team Innings Score` by venue.
- Line chart: average innings score by season, legend by venue (limit venue
  count with a venue slicer or Top N).
- Detail table: venue, match count, average first-innings score, and total
  regular-innings runs.

**Slicers:** venue, season, team. Team score visuals use `FactTeamInnings`;
match counts use unique `FactMatches[MatchID]`.

## Page 6 — Season Analysis

**Visuals:**

- Season comparison: matches and total regular-innings runs.
- Two leaderboards: top batter runs and top bowler wickets by season.
- Line chart: runs and wickets by season.
- Matrix: season by team with wins and win percentage.

**Slicers:** season and team. Keep player leaders season-grain and avoid mixing
the career rows from source comparison exports into seasonal totals.
