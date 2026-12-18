# IPL Edge Oracle SQL Design

## Status and scope

This phase prepares an Oracle 12c+ schema and SQL*Loader pipeline around the
verified Phase 2 and Phase 3 outputs. The scripts have **not** been executed in
Oracle: `sqlplus`, `sqlldr`, `tnsping`, Graphviz, and Oracle Python drivers are
not available in the current environment. Any SQLite checks in this phase are
supplementary logical checks against the real project CSVs; they are not Oracle
execution or Oracle syntax validation.

The database design uses:

- `Data/processed/cleaned_matches.csv`
- `Data/processed/cleaned_deliveries.csv`
- `Data/analytical/batting_stats.csv`
- `Data/analytical/bowling_stats.csv`
- `Data/analytical/team_stats.csv`
- `Data/analytical/season_stats.csv`

Original raw CSVs and all Phase 1–3 outputs are read-only inputs to the SQL
workflow.

## Schema overview

The schema has nine normalized tables: the seven requested entities and two
lookup dimensions for seasons and venues.

| Table | Purpose | Key design |
| --- | --- | --- |
| `IPL_SEASONS` | One row per season year | `SEASON_YEAR` primary key |
| `IPL_TEAMS` | Canonical source team labels | Identity primary key; unique team name |
| `IPL_PLAYERS` | Canonical source player labels | Identity primary key; unique player name |
| `IPL_VENUES` | Venue dimension | Identity primary key; unique venue name |
| `IPL_MATCHES` | One row per cleaned match | Source match ID primary key; season, team, venue, award-player foreign keys |
| `IPL_DELIVERIES` | One row per cleaned delivery record | Identity primary key; unique source-record number; match, team, and player foreign keys |
| `PLAYER_BATTING_STATS` | Phase 3 career batting aggregates | Player primary/foreign key |
| `PLAYER_BOWLING_STATS` | Phase 3 career bowling aggregates | Player primary/foreign key |
| `TEAM_SEASON_STATS` | Team results and scoring by season | Composite `(SEASON_YEAR, TEAM_ID)` primary key |

`IPL_DELIVERIES` deliberately does not have a unique constraint on
`(MATCH_ID, IS_SUPER_OVER, INNING, OVER_NUMBER, BALL_NUMBER)`. Inspection of the
cleaned source found 8 repeated coordinate groups (16 rows) with distinct
delivery details. The surrogate `DELIVERY_ID` identifies a stored row, while
`SOURCE_RECORD_NUMBER` preserves input order for ordered partnership analysis.

### Relationships

- One season has many matches and many team-season summary rows.
- A team can appear in either match-team role, as toss winner, match winner,
  batting team, or bowling team.
- A player can receive a match award, bat, bowl, be dismissed, field, or have
  career batting/bowling aggregates.
- A venue can host many matches.
- A match has many delivery records.
- `TEAM_SEASON_STATS` has one row per observed season/team pair.

The normalized schema avoids repeating team/player/venue strings on every
match or delivery. The career statistic tables are intentional aggregate facts
loaded from Phase 3, not copies of raw event rows. The comparison CSV combines
batting and bowling summaries and is therefore not stored as another duplicate
fact table.

See [assets/ER_Diagram.png](../assets/ER_Diagram.png) for the generated
entity-relationship diagram. PK, FK, and UQ markers are defined in the image.

### Constraints

`database/schema/constraints.sql` adds primary keys, foreign keys, unique
dimension labels, nonnegative score/count checks, delivery score/extras
equations, dismissal-field pairing, valid match participant/result rules,
and valid team-season totals. Delivery over/ball coordinates are not unique.
Oracle `NUMBER` columns use explicit precision; descriptive strings use
`VARCHAR2(... CHAR)`.

## Script map

| File | Contents |
| --- | --- |
| `database/schema/create_tables.sql` | Core and lookup table definitions |
| `database/schema/constraints.sql` | PK, FK, unique, and check constraints |
| `database/schema/staging_tables.sql` | CSV-shaped SQL*Loader landing tables |
| `database/loading/*.ctl` | Six SQL*Loader field maps |
| `database/queries/data_loading.sql` | Dimension resolution, source-reference checks, and insert-only normalized merges |
| `database/queries/analysis_queries.sql` | Queries 1–12 |
| `database/queries/advanced_queries.sql` | Queries 13–17 |
| `database/queries/views.sql` | Five reusable reporting views |
| `database/queries/validation_queries.sql` | Referential, cricket-formula, and source reconciliation checks |
| `database/generate_er_diagram.py` | Reproducible Matplotlib ER diagram generator |

## Analytical query guide

`analysis_queries.sql` prepares:

1. Career top 10 run scorers.
2. Career top 10 credited wicket takers.
3. Highest individual innings scores, retaining ties.
4. Qualified career batting averages (20+ innings).
5. Qualified career strike rates (500+ balls faced).
6. Qualified career bowling economy rates (120+ legal balls).
7. Season leading run scorers.
8. Season leading credited wicket takers.
9. All-season team win percentages.
10. Venue match and regular-innings run totals.
11. Toss decision and toss-winner match-win rates.
12. All-season team results and scoring.

`advanced_queries.sql` prepares:

13. Head-to-head results for unordered team pairs.
14. Player batting and bowling performance by season.
15. Top partnerships reconstructed in cleaned source-record order.
16. Team win-percentage and cumulative-win trends by recorded season.
17. Best bowling spell per player and season.

The scripts use CTEs and analytical functions such as `RANK`,
`DENSE_RANK`, `ROW_NUMBER`, `LAG`, and windowed cumulative sums. Standard
player/run leader queries exclude Super Overs, consistent with the Phase 3
statistics. Partnerships use the original delivery-row order because distinct
source records may share over/ball coordinates.

## Views

- `VW_BATTING_LEADERBOARD` and `VW_BOWLING_LEADERBOARD` join career statistics
  to player names.
- `VW_TEAM_PERFORMANCE` provides season-by-season team outcome and scoring
  measures.
- `VW_SEASON_SUMMARY` derives match/run totals, highest team score, leading
  batter, leading bowler, and most successful team from normalized facts.
- `VW_MATCH_SUMMARY` adds team, venue, player-of-match labels and separates
  regular from Super Over runs.

## Loading instructions (Windows)

Run commands from the project root so each control file's relative `INFILE`
path resolves. Use an Oracle account authorized to create tables and load the
schema. Do not put a password directly in a shared script or command history;
allow SQL*Loader/SQL*Plus to prompt for it.

1. Create the tables, constraints, and staging tables in this order:

   ```text
   sqlplus username@service
   @database\schema\create_tables.sql
   @database\schema\constraints.sql
   @database\schema\staging_tables.sql
   ```

2. Exit SQL*Plus, then load each CSV into its staging table. Example:

   ```text
   sqlldr username@service control=database\loading\matches.ctl log=matches_load.log bad=matches_load.bad
   sqlldr username@service control=database\loading\deliveries.ctl log=deliveries_load.log bad=deliveries_load.bad
   sqlldr username@service control=database\loading\batting_stats.ctl log=batting_load.log bad=batting_load.bad
   sqlldr username@service control=database\loading\bowling_stats.ctl log=bowling_load.log bad=bowling_load.bad
   sqlldr username@service control=database\loading\team_stats.ctl log=team_stats_load.log bad=team_stats_load.bad
   sqlldr username@service control=database\loading\season_stats.ctl log=season_load.log bad=season_load.bad
   ```

   Each control file skips the CSV header and uses `TRUNCATE INTO TABLE` only
   for its `STG_*` table. It does not truncate or alter a CSV file. The delivery
   control maps SQL*Loader's `RECNUM` to `SOURCE_RECORD_NUMBER`.

3. Review all SQL*Loader log files for rejected rows and confirm staged row
   counts before proceeding.

4. In SQL*Plus, run the normalized loads and create the reporting views:

   ```text
   @database\queries\data_loading.sql
   @database\queries\views.sql
   ```

5. Run validation queries and inspect their results:

   ```text
   @database\queries\validation_queries.sql
   ```

6. Run analytical queries as needed:

   ```text
   @database\queries\analysis_queries.sql
   @database\queries\advanced_queries.sql
   ```

`data_loading.sql` resolves source names to dimension IDs, checks match and
delivery references (including each delivery's match team pair), and uses
insert-only `MERGE` statements. It is designed for the supplied snapshot; a
changed source snapshot requires a deliberate data refresh strategy rather
than assuming existing normalized rows are updated automatically.

## Validation and execution boundary

`validation_queries.sql` checks source/staging/fact row counts, declared Oracle
constraints, match participant consistency, delivery dimension references,
the known repeated-coordinate groups, score/extras equations, dismissals,
career batter and bowler totals, team-season totals, and season summary totals.
For reconciliation, empty mismatch/orphan/error result sets indicate success;
the repeated-coordinate query is informational and is expected to return
groups for this dataset.

The SQL is authored for Oracle Database 12c or newer, but has **not** been
parsed or executed by Oracle in this workspace. The available environment did
not contain Oracle command-line clients or drivers. A passing local SQLite
comparison only checks equivalent analytical logic against actual Phase 2/3
CSV values; it does not certify Oracle SQL syntax, SQL*Loader behavior, or
database constraints. Those checks remain to be run against an Oracle instance.
