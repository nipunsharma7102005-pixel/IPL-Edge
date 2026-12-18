-- Advanced Oracle analytical queries for IPL Edge.

-- 13. Head-to-head results for each unordered pair of teams.
WITH MATCH_PAIRS AS (
    SELECT LEAST(TEAM1_ID, TEAM2_ID) AS TEAM_LOW_ID,
           GREATEST(TEAM1_ID, TEAM2_ID) AS TEAM_HIGH_ID,
           WINNER_TEAM_ID,
           MATCH_RESULT
    FROM IPL_MATCHES
)
SELECT low_team.TEAM_NAME AS TEAM_ONE,
       high_team.TEAM_NAME AS TEAM_TWO,
       COUNT(*) AS MATCHES_PLAYED,
       SUM(CASE WHEN p.WINNER_TEAM_ID = p.TEAM_LOW_ID THEN 1 ELSE 0 END)
           AS TEAM_ONE_WINS,
       SUM(CASE WHEN p.WINNER_TEAM_ID = p.TEAM_HIGH_ID THEN 1 ELSE 0 END)
           AS TEAM_TWO_WINS,
       SUM(CASE WHEN p.MATCH_RESULT = 'tie' THEN 1 ELSE 0 END) AS TIED_RESULTS,
       SUM(CASE WHEN p.MATCH_RESULT = 'no result' THEN 1 ELSE 0 END)
           AS NO_RESULTS
FROM MATCH_PAIRS p
JOIN IPL_TEAMS low_team ON low_team.TEAM_ID = p.TEAM_LOW_ID
JOIN IPL_TEAMS high_team ON high_team.TEAM_ID = p.TEAM_HIGH_ID
GROUP BY low_team.TEAM_NAME, high_team.TEAM_NAME
ORDER BY MATCHES_PLAYED DESC, TEAM_ONE, TEAM_TWO;

-- 14. Combined batting and bowling performance by player and season.
WITH SEASON_BATTING AS (
    SELECT m.SEASON_YEAR,
           d.BATSMAN_PLAYER_ID AS PLAYER_ID,
           SUM(d.BATSMAN_RUNS) AS RUNS,
           SUM(CASE WHEN d.WIDE_RUNS = 0 THEN 1 ELSE 0 END) AS BALLS_FACED
    FROM IPL_DELIVERIES d
    JOIN IPL_MATCHES m ON m.MATCH_ID = d.MATCH_ID
    WHERE d.IS_SUPER_OVER = 0
    GROUP BY m.SEASON_YEAR, d.BATSMAN_PLAYER_ID
),
SEASON_BOWLING AS (
    SELECT m.SEASON_YEAR,
           d.BOWLER_PLAYER_ID AS PLAYER_ID,
           COUNT(*) AS WICKETS
    FROM IPL_DELIVERIES d
    JOIN IPL_MATCHES m ON m.MATCH_ID = d.MATCH_ID
    WHERE d.IS_SUPER_OVER = 0
      AND d.PLAYER_DISMISSED_ID IS NOT NULL
      AND d.DISMISSAL_KIND IN (
          'bowled', 'caught', 'caught and bowled',
          'lbw', 'stumped', 'hit wicket'
      )
    GROUP BY m.SEASON_YEAR, d.BOWLER_PLAYER_ID
)
SELECT COALESCE(bat.SEASON_YEAR, bowl.SEASON_YEAR) AS SEASON_YEAR,
       p.PLAYER_NAME,
       NVL(bat.RUNS, 0) AS RUNS,
       NVL(bat.BALLS_FACED, 0) AS BALLS_FACED,
       NVL(bowl.WICKETS, 0) AS CREDITED_WICKETS
FROM SEASON_BATTING bat
FULL OUTER JOIN SEASON_BOWLING bowl
    ON bowl.SEASON_YEAR = bat.SEASON_YEAR
   AND bowl.PLAYER_ID = bat.PLAYER_ID
JOIN IPL_PLAYERS p
    ON p.PLAYER_ID = COALESCE(bat.PLAYER_ID, bowl.PLAYER_ID)
ORDER BY SEASON_YEAR, PLAYER_NAME;

-- 15. Top batting partnerships reconstructed from the source delivery order.
-- Repeated (match, innings, over, ball) coordinates exist in the source;
-- SOURCE_RECORD_NUMBER preserves the original cleaned-file row sequence.
WITH ORDERED_DELIVERIES AS (
    SELECT d.MATCH_ID,
           d.INNING,
           d.SOURCE_RECORD_NUMBER,
           d.BATSMAN_PLAYER_ID,
           d.NON_STRIKER_PLAYER_ID,
           d.TOTAL_RUNS,
           NVL(
               SUM(
                   CASE
                       WHEN d.PLAYER_DISMISSED_ID IS NOT NULL THEN 1
                       ELSE 0
                   END
               ) OVER (
                   PARTITION BY d.MATCH_ID, d.INNING
                   ORDER BY d.SOURCE_RECORD_NUMBER
                   ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
               ),
               0
           ) AS PARTNERSHIP_NUMBER
    FROM IPL_DELIVERIES d
    WHERE d.IS_SUPER_OVER = 0
),
PARTNERSHIP_DELIVERIES AS (
    SELECT MATCH_ID,
           INNING,
           PARTNERSHIP_NUMBER,
           LEAST(BATSMAN_PLAYER_ID, NON_STRIKER_PLAYER_ID) AS PLAYER_LOW_ID,
           GREATEST(BATSMAN_PLAYER_ID, NON_STRIKER_PLAYER_ID) AS PLAYER_HIGH_ID,
           TOTAL_RUNS
    FROM ORDERED_DELIVERIES
),
PARTNERSHIP_TOTALS AS (
    SELECT MATCH_ID,
           INNING,
           PARTNERSHIP_NUMBER,
           PLAYER_LOW_ID,
           PLAYER_HIGH_ID,
           SUM(TOTAL_RUNS) AS PARTNERSHIP_RUNS
    FROM PARTNERSHIP_DELIVERIES
    GROUP BY MATCH_ID, INNING, PARTNERSHIP_NUMBER,
             PLAYER_LOW_ID, PLAYER_HIGH_ID
),
RANKED_PARTNERSHIPS AS (
    SELECT p.*,
           ROW_NUMBER() OVER (
               ORDER BY p.PARTNERSHIP_RUNS DESC,
                        p.MATCH_ID,
                        p.INNING,
                        p.PARTNERSHIP_NUMBER
           ) AS PARTNERSHIP_RANK
    FROM PARTNERSHIP_TOTALS p
)
SELECT r.PARTNERSHIP_RANK,
       low_player.PLAYER_NAME AS BATTER_ONE,
       high_player.PLAYER_NAME AS BATTER_TWO,
       r.PARTNERSHIP_RUNS,
       r.MATCH_ID,
       r.INNING
FROM RANKED_PARTNERSHIPS r
JOIN IPL_PLAYERS low_player ON low_player.PLAYER_ID = r.PLAYER_LOW_ID
JOIN IPL_PLAYERS high_player ON high_player.PLAYER_ID = r.PLAYER_HIGH_ID
WHERE r.PARTNERSHIP_RANK <= 20
ORDER BY r.PARTNERSHIP_RANK;

-- 16. Team win-percentage trend, prior-season comparison, and cumulative wins.
SELECT season.SEASON_YEAR,
       team.TEAM_NAME,
       season.WINS,
       season.LOSSES,
       season.WIN_PERCENTAGE,
       LAG(season.WIN_PERCENTAGE) OVER (
           PARTITION BY season.TEAM_ID
           ORDER BY season.SEASON_YEAR
       ) AS PRIOR_RECORDED_SEASON_WIN_PCT,
       SUM(season.WINS) OVER (
           PARTITION BY season.TEAM_ID
           ORDER BY season.SEASON_YEAR
           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS CUMULATIVE_WINS
FROM TEAM_SEASON_STATS season
JOIN IPL_TEAMS team ON team.TEAM_ID = season.TEAM_ID
ORDER BY team.TEAM_NAME, season.SEASON_YEAR;

-- 17. Bowling spell records ranked within each season.
WITH SPELLS AS (
    SELECT m.SEASON_YEAR,
           d.BOWLER_PLAYER_ID AS PLAYER_ID,
           d.MATCH_ID,
           d.INNING,
           SUM(
               CASE
                   WHEN d.PLAYER_DISMISSED_ID IS NOT NULL
                    AND d.DISMISSAL_KIND IN (
                        'bowled', 'caught', 'caught and bowled',
                        'lbw', 'stumped', 'hit wicket'
                    )
                   THEN 1 ELSE 0
               END
           ) AS WICKETS,
           SUM(d.BATSMAN_RUNS + d.WIDE_RUNS + d.NOBALL_RUNS)
               AS RUNS_CONCEDED
    FROM IPL_DELIVERIES d
    JOIN IPL_MATCHES m ON m.MATCH_ID = d.MATCH_ID
    WHERE d.IS_SUPER_OVER = 0
    GROUP BY m.SEASON_YEAR, d.BOWLER_PLAYER_ID, d.MATCH_ID, d.INNING
),
RANKED_SPELLS AS (
    SELECT s.*,
           ROW_NUMBER() OVER (
               PARTITION BY s.SEASON_YEAR, s.PLAYER_ID
               ORDER BY s.WICKETS DESC, s.RUNS_CONCEDED,
                        s.MATCH_ID, s.INNING
           ) AS SPELL_RANK
    FROM SPELLS s
)
SELECT r.SEASON_YEAR,
       p.PLAYER_NAME,
       r.WICKETS,
       r.RUNS_CONCEDED,
       r.MATCH_ID,
       r.INNING
FROM RANKED_SPELLS r
JOIN IPL_PLAYERS p ON p.PLAYER_ID = r.PLAYER_ID
WHERE r.SPELL_RANK = 1
ORDER BY r.SEASON_YEAR, p.PLAYER_NAME;
