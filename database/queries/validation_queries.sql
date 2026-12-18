-- Oracle-side validation statements. These are prepared, not executed.
-- Run only after SQL*Loader staging and data_loading.sql.

-- A. Row counts: compare staged files with normalized fact/aggregate tables.
SELECT 'STG_MATCHES' AS TABLE_NAME, COUNT(*) AS ROW_COUNT FROM STG_MATCHES
UNION ALL
SELECT 'IPL_MATCHES', COUNT(*) FROM IPL_MATCHES
UNION ALL
SELECT 'STG_DELIVERIES', COUNT(*) FROM STG_DELIVERIES
UNION ALL
SELECT 'IPL_DELIVERIES', COUNT(*) FROM IPL_DELIVERIES
UNION ALL
SELECT 'STG_BATTING_STATS', COUNT(*) FROM STG_BATTING_STATS
UNION ALL
SELECT 'PLAYER_BATTING_STATS', COUNT(*) FROM PLAYER_BATTING_STATS
UNION ALL
SELECT 'STG_BOWLING_STATS', COUNT(*) FROM STG_BOWLING_STATS
UNION ALL
SELECT 'PLAYER_BOWLING_STATS', COUNT(*) FROM PLAYER_BOWLING_STATS;

-- B. Foreign-key and check-constraint definitions present in this schema.
SELECT TABLE_NAME, CONSTRAINT_NAME, CONSTRAINT_TYPE, STATUS
FROM USER_CONSTRAINTS
WHERE TABLE_NAME IN (
    'IPL_SEASONS', 'IPL_TEAMS', 'IPL_PLAYERS', 'IPL_VENUES',
    'IPL_MATCHES', 'IPL_DELIVERIES', 'PLAYER_BATTING_STATS',
    'PLAYER_BOWLING_STATS', 'TEAM_SEASON_STATS'
)
ORDER BY TABLE_NAME, CONSTRAINT_TYPE, CONSTRAINT_NAME;

-- C. Match winner and toss winner must belong to the two match participants.
SELECT m.MATCH_ID,
       m.TEAM1_ID,
       m.TEAM2_ID,
       m.TOSS_WINNER_TEAM_ID,
       m.WINNER_TEAM_ID
FROM IPL_MATCHES m
WHERE m.TOSS_WINNER_TEAM_ID NOT IN (m.TEAM1_ID, m.TEAM2_ID)
   OR (
       m.WINNER_TEAM_ID IS NOT NULL
       AND m.WINNER_TEAM_ID NOT IN (m.TEAM1_ID, m.TEAM2_ID)
   );

-- D. Delivery fact rows must point to an existing match and valid dimensions.
SELECT COUNT(*) AS ORPHAN_DELIVERY_ROWS
FROM IPL_DELIVERIES d
LEFT JOIN IPL_MATCHES m ON m.MATCH_ID = d.MATCH_ID
LEFT JOIN IPL_TEAMS batting ON batting.TEAM_ID = d.BATTING_TEAM_ID
LEFT JOIN IPL_TEAMS bowling ON bowling.TEAM_ID = d.BOWLING_TEAM_ID
LEFT JOIN IPL_PLAYERS batter ON batter.PLAYER_ID = d.BATSMAN_PLAYER_ID
LEFT JOIN IPL_PLAYERS bowler ON bowler.PLAYER_ID = d.BOWLER_PLAYER_ID
WHERE m.MATCH_ID IS NULL
   OR batting.TEAM_ID IS NULL
   OR bowling.TEAM_ID IS NULL
   OR batter.PLAYER_ID IS NULL
   OR bowler.PLAYER_ID IS NULL;

-- E. Repeated cricket coordinate advisory. The cleaned source has repeated
--    coordinates with distinct records; this is intentionally not a UNIQUE key.
SELECT MATCH_ID, IS_SUPER_OVER, INNING, OVER_NUMBER, BALL_NUMBER,
       COUNT(*) AS RECORDS_AT_COORDINATE
FROM IPL_DELIVERIES
GROUP BY MATCH_ID, IS_SUPER_OVER, INNING, OVER_NUMBER, BALL_NUMBER
HAVING COUNT(*) > 1
ORDER BY MATCH_ID, IS_SUPER_OVER, INNING, OVER_NUMBER, BALL_NUMBER;

-- F. Delivery score formulas and dismissal-field pairing.
SELECT COUNT(*) AS SCORE_FORMULA_ERRORS
FROM IPL_DELIVERIES
WHERE TOTAL_RUNS <> BATSMAN_RUNS + EXTRA_RUNS
   OR EXTRA_RUNS <>
      WIDE_RUNS + BYE_RUNS + LEGBYE_RUNS + NOBALL_RUNS + PENALTY_RUNS;

SELECT COUNT(*) AS DISMISSAL_PAIR_ERRORS
FROM IPL_DELIVERIES
WHERE (PLAYER_DISMISSED_ID IS NULL AND DISMISSAL_KIND IS NOT NULL)
   OR (PLAYER_DISMISSED_ID IS NOT NULL AND DISMISSAL_KIND IS NULL);

-- G. Reconcile career batter totals, dismissals, and legal balls faced to the
--    SQL*Loader copy of the Phase 3 batting_stats.csv.
WITH BATTER_TOTALS AS (
    SELECT d.BATSMAN_PLAYER_ID AS PLAYER_ID,
           SUM(d.BATSMAN_RUNS) AS TOTAL_RUNS,
           SUM(CASE WHEN d.WIDE_RUNS = 0 THEN 1 ELSE 0 END) AS BALLS_FACED
    FROM IPL_DELIVERIES d
    WHERE d.IS_SUPER_OVER = 0
    GROUP BY d.BATSMAN_PLAYER_ID
),
DISMISSAL_COUNTS AS (
    SELECT d.PLAYER_DISMISSED_ID AS PLAYER_ID,
           COUNT(*) AS TIMES_DISMISSED
    FROM IPL_DELIVERIES d
    WHERE d.IS_SUPER_OVER = 0
      AND d.PLAYER_DISMISSED_ID IS NOT NULL
      AND d.DISMISSAL_KIND <> 'retired hurt'
    GROUP BY d.PLAYER_DISMISSED_ID
)
SELECT p.PLAYER_NAME,
       actual.TOTAL_RUNS AS CSV_RUNS,
       NVL(calculated.TOTAL_RUNS, 0) AS DELIVERY_RUNS,
       actual.BALLS_FACED AS CSV_BALLS,
       NVL(calculated.BALLS_FACED, 0) AS DELIVERY_BALLS,
       actual.TIMES_DISMISSED AS CSV_DISMISSALS,
       NVL(dismissals.TIMES_DISMISSED, 0) AS DELIVERY_DISMISSALS
FROM PLAYER_BATTING_STATS actual
JOIN IPL_PLAYERS p ON p.PLAYER_ID = actual.PLAYER_ID
LEFT JOIN BATTER_TOTALS calculated
    ON calculated.PLAYER_ID = actual.PLAYER_ID
LEFT JOIN DISMISSAL_COUNTS dismissals
    ON dismissals.PLAYER_ID = actual.PLAYER_ID
WHERE actual.TOTAL_RUNS <> NVL(calculated.TOTAL_RUNS, 0)
   OR actual.BALLS_FACED <> NVL(calculated.BALLS_FACED, 0)
   OR actual.TIMES_DISMISSED <> NVL(dismissals.TIMES_DISMISSED, 0);

-- H. Reconcile career credited wickets, bowler runs, and legal balls with the
--    SQL*Loader copy of Phase 3 bowling_stats.csv.
WITH RECALCULATED AS (
    SELECT d.BOWLER_PLAYER_ID AS PLAYER_ID,
           SUM(d.BATSMAN_RUNS + d.WIDE_RUNS + d.NOBALL_RUNS)
               AS RUNS_CONCEDED,
           SUM(
               CASE
                   WHEN d.WIDE_RUNS = 0 AND d.NOBALL_RUNS = 0 THEN 1
                   ELSE 0
               END
           ) AS LEGAL_BALLS_BOWLED,
           SUM(
               CASE
                   WHEN d.PLAYER_DISMISSED_ID IS NOT NULL
                    AND d.DISMISSAL_KIND IN (
                        'bowled', 'caught', 'caught and bowled',
                        'lbw', 'stumped', 'hit wicket'
                    )
                   THEN 1 ELSE 0
               END
           ) AS WICKETS
    FROM IPL_DELIVERIES d
    WHERE d.IS_SUPER_OVER = 0
    GROUP BY d.BOWLER_PLAYER_ID
)
SELECT p.PLAYER_NAME,
       actual.WICKETS AS CSV_WICKETS,
       calculated.WICKETS AS DELIVERY_WICKETS,
       actual.RUNS_CONCEDED AS CSV_RUNS_CONCEDED,
       calculated.RUNS_CONCEDED AS DELIVERY_RUNS_CONCEDED,
       actual.LEGAL_BALLS_BOWLED AS CSV_LEGAL_BALLS,
       calculated.LEGAL_BALLS_BOWLED AS DELIVERY_LEGAL_BALLS
FROM PLAYER_BOWLING_STATS actual
JOIN IPL_PLAYERS p ON p.PLAYER_ID = actual.PLAYER_ID
JOIN RECALCULATED calculated ON calculated.PLAYER_ID = actual.PLAYER_ID
WHERE actual.WICKETS <> calculated.WICKETS
   OR actual.RUNS_CONCEDED <> calculated.RUNS_CONCEDED
   OR actual.LEGAL_BALLS_BOWLED <> calculated.LEGAL_BALLS_BOWLED;

-- I. Reconcile normalized team-season rows to the staged Phase 3 team stats.
SELECT source.SEASON_YEAR,
       source.TEAM_NAME,
       source.MATCHES_PLAYED AS CSV_MATCHES,
       actual.MATCHES_PLAYED AS DB_MATCHES,
       source.WINS AS CSV_WINS,
       actual.WINS AS DB_WINS,
       source.TOTAL_RUNS_SCORED AS CSV_RUNS,
       actual.TOTAL_RUNS_SCORED AS DB_RUNS
FROM STG_TEAM_STATS source
JOIN IPL_TEAMS team ON team.TEAM_NAME = source.TEAM_NAME
JOIN TEAM_SEASON_STATS actual
    ON actual.SEASON_YEAR = source.SEASON_YEAR
   AND actual.TEAM_ID = team.TEAM_ID
WHERE source.PERIOD_NAME = 'season'
  AND (
       source.MATCHES_PLAYED <> actual.MATCHES_PLAYED
       OR source.WINS <> actual.WINS
       OR source.LOSSES <> actual.LOSSES
       OR source.TOTAL_RUNS_SCORED <> actual.TOTAL_RUNS_SCORED
  );

-- J. Compare loaded season totals with the Phase 3 season_stats.csv staging
--    table. These aggregates intentionally exclude Super Overs.
SELECT source.SEASON_YEAR,
       source.TOTAL_MATCHES AS CSV_MATCHES,
       summary.TOTAL_MATCHES AS DB_MATCHES,
       source.TOTAL_RUNS AS CSV_RUNS,
       summary.TOTAL_RUNS AS DB_RUNS,
       source.HIGHEST_TEAM_SCORE AS CSV_HIGHEST,
       summary.HIGHEST_TEAM_SCORE AS DB_HIGHEST
FROM STG_SEASON_STATS source
JOIN VW_SEASON_SUMMARY summary
    ON summary.SEASON_YEAR = source.SEASON_YEAR
WHERE source.TOTAL_MATCHES <> summary.TOTAL_MATCHES
   OR source.TOTAL_RUNS <> summary.TOTAL_RUNS
   OR source.HIGHEST_TEAM_SCORE <> summary.HIGHEST_TEAM_SCORE;

-- K. Confirm meaningful rates are not stored as infinities or invalid ranges.
SELECT PLAYER_ID, BATTING_AVERAGE, STRIKE_RATE
FROM PLAYER_BATTING_STATS
WHERE BATTING_AVERAGE < 0 OR STRIKE_RATE < 0;

SELECT PLAYER_ID, ECONOMY_RATE, BOWLING_AVERAGE, BOWLING_STRIKE_RATE
FROM PLAYER_BOWLING_STATS
WHERE ECONOMY_RATE < 0
   OR BOWLING_AVERAGE < 0
   OR BOWLING_STRIKE_RATE < 0;
