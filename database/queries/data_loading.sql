-- SQL*Plus normalization step. Run only after:
--   1) create_tables.sql
--   2) constraints.sql
--   3) staging_tables.sql
--   4) SQL*Loader has loaded all six STG_* tables.
--
-- SQL*Loader control files use TRUNCATE only on STG_* landing tables.
-- This script uses insert-only MERGE operations for normalized tables.

WHENEVER SQLERROR EXIT SQL.SQLCODE ROLLBACK
SET DEFINE OFF

MERGE INTO IPL_TEAMS target
USING (
    SELECT TEAM_NAME
    FROM (
        SELECT TRIM(TEAM1_NAME) AS TEAM_NAME FROM STG_MATCHES
        UNION
        SELECT TRIM(TEAM2_NAME) AS TEAM_NAME FROM STG_MATCHES
        UNION
        SELECT TRIM(BATTING_TEAM_NAME) AS TEAM_NAME FROM STG_DELIVERIES
        UNION
        SELECT TRIM(BOWLING_TEAM_NAME) AS TEAM_NAME FROM STG_DELIVERIES
    )
    WHERE TEAM_NAME IS NOT NULL
) source
ON (target.TEAM_NAME = source.TEAM_NAME)
WHEN NOT MATCHED THEN
    INSERT (TEAM_NAME) VALUES (source.TEAM_NAME);

MERGE INTO IPL_PLAYERS target
USING (
    SELECT PLAYER_NAME
    FROM (
        SELECT TRIM(PLAYER_OF_MATCH_NAME) AS PLAYER_NAME FROM STG_MATCHES
        UNION
        SELECT TRIM(BATSMAN_NAME) AS PLAYER_NAME FROM STG_DELIVERIES
        UNION
        SELECT TRIM(NON_STRIKER_NAME) AS PLAYER_NAME FROM STG_DELIVERIES
        UNION
        SELECT TRIM(BOWLER_NAME) AS PLAYER_NAME FROM STG_DELIVERIES
        UNION
        SELECT TRIM(PLAYER_DISMISSED_NAME) AS PLAYER_NAME FROM STG_DELIVERIES
        UNION
        SELECT TRIM(FIELDER_NAME) AS PLAYER_NAME FROM STG_DELIVERIES
    )
    WHERE PLAYER_NAME IS NOT NULL
) source
ON (target.PLAYER_NAME = source.PLAYER_NAME)
WHEN NOT MATCHED THEN
    INSERT (PLAYER_NAME) VALUES (source.PLAYER_NAME);

MERGE INTO IPL_VENUES target
USING (
    SELECT DISTINCT TRIM(VENUE_NAME) AS VENUE_NAME
    FROM STG_MATCHES
    WHERE TRIM(VENUE_NAME) IS NOT NULL
) source
ON (target.VENUE_NAME = source.VENUE_NAME)
WHEN NOT MATCHED THEN
    INSERT (VENUE_NAME) VALUES (source.VENUE_NAME);

MERGE INTO IPL_SEASONS target
USING (
    SELECT DISTINCT SEASON_YEAR
    FROM STG_MATCHES
    WHERE SEASON_YEAR IS NOT NULL
) source
ON (target.SEASON_YEAR = source.SEASON_YEAR)
WHEN NOT MATCHED THEN
    INSERT (SEASON_YEAR) VALUES (source.SEASON_YEAR);

-- Fail before fact loading if a stage label cannot be resolved to a dimension.
DECLARE
    missing_count NUMBER;
BEGIN
    SELECT COUNT(*)
    INTO missing_count
    FROM STG_MATCHES source
    LEFT JOIN IPL_TEAMS team1
        ON team1.TEAM_NAME = TRIM(source.TEAM1_NAME)
    LEFT JOIN IPL_TEAMS team2
        ON team2.TEAM_NAME = TRIM(source.TEAM2_NAME)
    LEFT JOIN IPL_TEAMS toss_team
        ON toss_team.TEAM_NAME = TRIM(source.TOSS_WINNER_NAME)
    LEFT JOIN IPL_TEAMS winner_team
        ON winner_team.TEAM_NAME = TRIM(source.WINNER_NAME)
    LEFT JOIN IPL_VENUES venue
        ON venue.VENUE_NAME = TRIM(source.VENUE_NAME)
    LEFT JOIN IPL_SEASONS season
        ON season.SEASON_YEAR = source.SEASON_YEAR
    LEFT JOIN IPL_PLAYERS player_of_match
        ON player_of_match.PLAYER_NAME = TRIM(source.PLAYER_OF_MATCH_NAME)
    WHERE team1.TEAM_ID IS NULL
       OR team2.TEAM_ID IS NULL
       OR toss_team.TEAM_ID IS NULL
       OR (source.WINNER_NAME IS NOT NULL AND winner_team.TEAM_ID IS NULL)
       OR venue.VENUE_ID IS NULL
       OR season.SEASON_YEAR IS NULL
       OR (
            source.PLAYER_OF_MATCH_NAME IS NOT NULL
            AND player_of_match.PLAYER_ID IS NULL
       );

    IF missing_count > 0 THEN
        RAISE_APPLICATION_ERROR(
            -20001,
            'Unresolved match dimensions in STG_MATCHES: ' || missing_count
        );
    END IF;

    SELECT COUNT(*)
    INTO missing_count
    FROM STG_DELIVERIES source
    LEFT JOIN STG_MATCHES match_row
        ON match_row.MATCH_ID = source.MATCH_ID
    LEFT JOIN IPL_TEAMS batting_team
        ON batting_team.TEAM_NAME = TRIM(source.BATTING_TEAM_NAME)
    LEFT JOIN IPL_TEAMS bowling_team
        ON bowling_team.TEAM_NAME = TRIM(source.BOWLING_TEAM_NAME)
    LEFT JOIN IPL_PLAYERS batsman
        ON batsman.PLAYER_NAME = TRIM(source.BATSMAN_NAME)
    LEFT JOIN IPL_PLAYERS non_striker
        ON non_striker.PLAYER_NAME = TRIM(source.NON_STRIKER_NAME)
    LEFT JOIN IPL_PLAYERS bowler
        ON bowler.PLAYER_NAME = TRIM(source.BOWLER_NAME)
    LEFT JOIN IPL_PLAYERS dismissed
        ON dismissed.PLAYER_NAME = TRIM(source.PLAYER_DISMISSED_NAME)
    LEFT JOIN IPL_PLAYERS fielder
        ON fielder.PLAYER_NAME = TRIM(source.FIELDER_NAME)
    WHERE match_row.MATCH_ID IS NULL
       OR batting_team.TEAM_ID IS NULL
       OR bowling_team.TEAM_ID IS NULL
       OR (
            TRIM(source.BATTING_TEAM_NAME) <> TRIM(match_row.TEAM1_NAME)
            AND TRIM(source.BATTING_TEAM_NAME) <> TRIM(match_row.TEAM2_NAME)
       )
       OR (
            TRIM(source.BOWLING_TEAM_NAME) <> TRIM(match_row.TEAM1_NAME)
            AND TRIM(source.BOWLING_TEAM_NAME) <> TRIM(match_row.TEAM2_NAME)
       )
       OR batsman.PLAYER_ID IS NULL
       OR non_striker.PLAYER_ID IS NULL
       OR bowler.PLAYER_ID IS NULL
       OR (
            source.PLAYER_DISMISSED_NAME IS NOT NULL
            AND dismissed.PLAYER_ID IS NULL
       )
       OR (
            source.FIELDER_NAME IS NOT NULL
            AND fielder.PLAYER_ID IS NULL
       );

    IF missing_count > 0 THEN
        RAISE_APPLICATION_ERROR(
            -20002,
            'Unresolved delivery dimensions/references in STG_DELIVERIES: '
            || missing_count
        );
    END IF;
END;
/

MERGE INTO IPL_MATCHES target
USING (
    SELECT source.MATCH_ID,
           source.SEASON_YEAR,
           source.MATCH_DATE,
           source.CITY,
           team1.TEAM_ID AS TEAM1_ID,
           team2.TEAM_ID AS TEAM2_ID,
           toss_team.TEAM_ID AS TOSS_WINNER_TEAM_ID,
           source.TOSS_DECISION,
           source.MATCH_RESULT,
           source.DL_APPLIED,
           winner_team.TEAM_ID AS WINNER_TEAM_ID,
           source.WIN_BY_RUNS,
           source.WIN_BY_WICKETS,
           venue.VENUE_ID,
           player_of_match.PLAYER_ID AS PLAYER_OF_MATCH_ID,
           source.UMPIRE1_NAME,
           source.UMPIRE2_NAME
    FROM STG_MATCHES source
    JOIN IPL_TEAMS team1
        ON team1.TEAM_NAME = TRIM(source.TEAM1_NAME)
    JOIN IPL_TEAMS team2
        ON team2.TEAM_NAME = TRIM(source.TEAM2_NAME)
    JOIN IPL_TEAMS toss_team
        ON toss_team.TEAM_NAME = TRIM(source.TOSS_WINNER_NAME)
    LEFT JOIN IPL_TEAMS winner_team
        ON winner_team.TEAM_NAME = TRIM(source.WINNER_NAME)
    JOIN IPL_VENUES venue
        ON venue.VENUE_NAME = TRIM(source.VENUE_NAME)
    LEFT JOIN IPL_PLAYERS player_of_match
        ON player_of_match.PLAYER_NAME = TRIM(source.PLAYER_OF_MATCH_NAME)
) source
ON (target.MATCH_ID = source.MATCH_ID)
WHEN NOT MATCHED THEN
    INSERT (
        MATCH_ID, SEASON_YEAR, MATCH_DATE, CITY,
        TEAM1_ID, TEAM2_ID, TOSS_WINNER_TEAM_ID, TOSS_DECISION,
        MATCH_RESULT, DL_APPLIED, WINNER_TEAM_ID, WIN_BY_RUNS,
        WIN_BY_WICKETS, VENUE_ID, PLAYER_OF_MATCH_ID,
        UMPIRE1_NAME, UMPIRE2_NAME
    )
    VALUES (
        source.MATCH_ID, source.SEASON_YEAR, source.MATCH_DATE, source.CITY,
        source.TEAM1_ID, source.TEAM2_ID, source.TOSS_WINNER_TEAM_ID,
        source.TOSS_DECISION, source.MATCH_RESULT, source.DL_APPLIED,
        source.WINNER_TEAM_ID, source.WIN_BY_RUNS, source.WIN_BY_WICKETS,
        source.VENUE_ID, source.PLAYER_OF_MATCH_ID,
        source.UMPIRE1_NAME, source.UMPIRE2_NAME
    );

MERGE INTO IPL_DELIVERIES target
USING (
    SELECT source.SOURCE_RECORD_NUMBER,
           source.MATCH_ID,
           source.INNING,
           batting_team.TEAM_ID AS BATTING_TEAM_ID,
           bowling_team.TEAM_ID AS BOWLING_TEAM_ID,
           source.OVER_NUMBER,
           source.BALL_NUMBER,
           batsman.PLAYER_ID AS BATSMAN_PLAYER_ID,
           non_striker.PLAYER_ID AS NON_STRIKER_PLAYER_ID,
           bowler.PLAYER_ID AS BOWLER_PLAYER_ID,
           source.IS_SUPER_OVER,
           source.WIDE_RUNS,
           source.BYE_RUNS,
           source.LEGBYE_RUNS,
           source.NOBALL_RUNS,
           source.PENALTY_RUNS,
           source.BATSMAN_RUNS,
           source.EXTRA_RUNS,
           source.TOTAL_RUNS,
           dismissed.PLAYER_ID AS PLAYER_DISMISSED_ID,
           source.DISMISSAL_KIND,
           fielder.PLAYER_ID AS FIELDER_PLAYER_ID
    FROM STG_DELIVERIES source
    JOIN IPL_TEAMS batting_team
        ON batting_team.TEAM_NAME = TRIM(source.BATTING_TEAM_NAME)
    JOIN IPL_TEAMS bowling_team
        ON bowling_team.TEAM_NAME = TRIM(source.BOWLING_TEAM_NAME)
    JOIN IPL_PLAYERS batsman
        ON batsman.PLAYER_NAME = TRIM(source.BATSMAN_NAME)
    JOIN IPL_PLAYERS non_striker
        ON non_striker.PLAYER_NAME = TRIM(source.NON_STRIKER_NAME)
    JOIN IPL_PLAYERS bowler
        ON bowler.PLAYER_NAME = TRIM(source.BOWLER_NAME)
    LEFT JOIN IPL_PLAYERS dismissed
        ON dismissed.PLAYER_NAME = TRIM(source.PLAYER_DISMISSED_NAME)
    LEFT JOIN IPL_PLAYERS fielder
        ON fielder.PLAYER_NAME = TRIM(source.FIELDER_NAME)
) source
ON (target.SOURCE_RECORD_NUMBER = source.SOURCE_RECORD_NUMBER)
WHEN NOT MATCHED THEN
    INSERT (
        SOURCE_RECORD_NUMBER, MATCH_ID, INNING,
        BATTING_TEAM_ID, BOWLING_TEAM_ID, OVER_NUMBER, BALL_NUMBER,
        BATSMAN_PLAYER_ID, NON_STRIKER_PLAYER_ID, BOWLER_PLAYER_ID,
        IS_SUPER_OVER, WIDE_RUNS, BYE_RUNS, LEGBYE_RUNS, NOBALL_RUNS,
        PENALTY_RUNS, BATSMAN_RUNS, EXTRA_RUNS, TOTAL_RUNS,
        PLAYER_DISMISSED_ID, DISMISSAL_KIND, FIELDER_PLAYER_ID
    )
    VALUES (
        source.SOURCE_RECORD_NUMBER, source.MATCH_ID, source.INNING,
        source.BATTING_TEAM_ID, source.BOWLING_TEAM_ID, source.OVER_NUMBER,
        source.BALL_NUMBER, source.BATSMAN_PLAYER_ID,
        source.NON_STRIKER_PLAYER_ID, source.BOWLER_PLAYER_ID,
        source.IS_SUPER_OVER, source.WIDE_RUNS, source.BYE_RUNS,
        source.LEGBYE_RUNS, source.NOBALL_RUNS, source.PENALTY_RUNS,
        source.BATSMAN_RUNS, source.EXTRA_RUNS, source.TOTAL_RUNS,
        source.PLAYER_DISMISSED_ID, source.DISMISSAL_KIND,
        source.FIELDER_PLAYER_ID
    );

MERGE INTO PLAYER_BATTING_STATS target
USING (
    SELECT player.PLAYER_ID,
           source.TOTAL_RUNS,
           source.INNINGS_PLAYED,
           source.TIMES_DISMISSED,
           source.NOT_OUTS,
           source.BATTING_AVERAGE,
           source.BALLS_FACED,
           source.STRIKE_RATE,
           source.FOURS,
           source.SIXES,
           source.HIGHEST_SCORE,
           source.FIFTIES,
           source.HUNDREDS
    FROM STG_BATTING_STATS source
    JOIN IPL_PLAYERS player
        ON player.PLAYER_NAME = TRIM(source.PLAYER_NAME)
) source
ON (target.PLAYER_ID = source.PLAYER_ID)
WHEN NOT MATCHED THEN
    INSERT (
        PLAYER_ID, TOTAL_RUNS, INNINGS_PLAYED, TIMES_DISMISSED, NOT_OUTS,
        BATTING_AVERAGE, BALLS_FACED, STRIKE_RATE, FOURS, SIXES,
        HIGHEST_SCORE, FIFTIES, HUNDREDS
    )
    VALUES (
        source.PLAYER_ID, source.TOTAL_RUNS, source.INNINGS_PLAYED,
        source.TIMES_DISMISSED, source.NOT_OUTS, source.BATTING_AVERAGE,
        source.BALLS_FACED, source.STRIKE_RATE, source.FOURS, source.SIXES,
        source.HIGHEST_SCORE, source.FIFTIES, source.HUNDREDS
    );

MERGE INTO PLAYER_BOWLING_STATS target
USING (
    SELECT player.PLAYER_ID,
           source.WICKETS,
           source.RUNS_CONCEDED,
           source.LEGAL_BALLS_BOWLED,
           source.OVERS_NOTATION,
           source.OVERS_DECIMAL,
           source.ECONOMY_RATE,
           source.BOWLING_AVERAGE,
           source.BOWLING_STRIKE_RATE,
           source.BEST_FIGURES,
           source.BEST_WICKETS,
           source.BEST_RUNS_CONCEDED,
           source.INNINGS_BOWLED,
           source.FOUR_WICKET_HAULS,
           source.FIVE_WICKET_HAULS
    FROM STG_BOWLING_STATS source
    JOIN IPL_PLAYERS player
        ON player.PLAYER_NAME = TRIM(source.PLAYER_NAME)
) source
ON (target.PLAYER_ID = source.PLAYER_ID)
WHEN NOT MATCHED THEN
    INSERT (
        PLAYER_ID, WICKETS, RUNS_CONCEDED, LEGAL_BALLS_BOWLED,
        OVERS_NOTATION, OVERS_DECIMAL, ECONOMY_RATE, BOWLING_AVERAGE,
        BOWLING_STRIKE_RATE, BEST_FIGURES, BEST_WICKETS,
        BEST_RUNS_CONCEDED, INNINGS_BOWLED, FOUR_WICKET_HAULS,
        FIVE_WICKET_HAULS
    )
    VALUES (
        source.PLAYER_ID, source.WICKETS, source.RUNS_CONCEDED,
        source.LEGAL_BALLS_BOWLED, source.OVERS_NOTATION,
        source.OVERS_DECIMAL, source.ECONOMY_RATE, source.BOWLING_AVERAGE,
        source.BOWLING_STRIKE_RATE, source.BEST_FIGURES,
        source.BEST_WICKETS, source.BEST_RUNS_CONCEDED,
        source.INNINGS_BOWLED, source.FOUR_WICKET_HAULS,
        source.FIVE_WICKET_HAULS
    );

MERGE INTO TEAM_SEASON_STATS target
USING (
    SELECT source.SEASON_YEAR,
           team.TEAM_ID,
           source.MATCHES_PLAYED,
           source.WINS,
           source.LOSSES,
           source.DECIDED_MATCHES,
           source.WIN_PERCENTAGE,
           source.INNINGS_PLAYED,
           source.TOTAL_RUNS_SCORED,
           source.AVERAGE_SCORE,
           source.HIGHEST_SCORE
    FROM STG_TEAM_STATS source
    JOIN IPL_TEAMS team
        ON team.TEAM_NAME = TRIM(source.TEAM_NAME)
    WHERE source.PERIOD_NAME = 'season'
) source
ON (
    target.SEASON_YEAR = source.SEASON_YEAR
    AND target.TEAM_ID = source.TEAM_ID
)
WHEN NOT MATCHED THEN
    INSERT (
        SEASON_YEAR, TEAM_ID, MATCHES_PLAYED, WINS, LOSSES,
        DECIDED_MATCHES, WIN_PERCENTAGE, INNINGS_PLAYED,
        TOTAL_RUNS_SCORED, AVERAGE_SCORE, HIGHEST_SCORE
    )
    VALUES (
        source.SEASON_YEAR, source.TEAM_ID, source.MATCHES_PLAYED,
        source.WINS, source.LOSSES, source.DECIDED_MATCHES,
        source.WIN_PERCENTAGE, source.INNINGS_PLAYED,
        source.TOTAL_RUNS_SCORED, source.AVERAGE_SCORE, source.HIGHEST_SCORE
    );

-- STG_SEASON_STATS is retained for reconciliation; season views recompute
-- summaries from the normalized match, delivery, and team-season tables.
COMMIT;
SET DEFINE ON
PROMPT IPL Edge staging data merged into normalized tables.
