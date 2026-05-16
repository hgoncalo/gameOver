WITH 

team_events AS 
(
    SELECT match_date, home_team as team, home_goals as goals_scored, away_goals as goals_conceded, was_over15, was_over25
    FROM {{ ref('stg_historical_data') }}
    UNION ALL
    SELECT match_date, away_team as team, away_goals as goals_scored, home_goals as goals_conceded, was_over15, was_over25
    FROM {{ ref('stg_historical_data') }}
), 

match_stats AS
(
    SELECT 
        team,
        match_date,

        -- training
        AVG(goals_scored) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 100 PRECEDING AND 1 PRECEDING) as AG_100,
        AVG(goals_conceded) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 100 PRECEDING AND 1 PRECEDING) as AGC_100,
        AVG(was_over15) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) as RB_3,
        AVG(goals_scored) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 10 PRECEDING AND 1 PRECEDING) as AG_10,
        AVG(goals_conceded) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 10 PRECEDING AND 1 PRECEDING) as AGC_10,
        AVG(was_over25) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 10 PRECEDING AND 1 PRECEDING) as RB_10,

        -- predicting 
        AVG(goals_scored) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 99 PRECEDING AND CURRENT ROW) as next_AG_100,
        AVG(goals_conceded) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 99 PRECEDING AND CURRENT ROW) as next_AGC_100,
        AVG(was_over15) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) as next_RB_3,
        AVG(goals_scored) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) as next_AG_10,
        AVG(goals_conceded) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) as next_AGC_10,
        AVG(was_over25) OVER (PARTITION BY team ORDER BY match_date ROWS BETWEEN 9 PRECEDING AND CURRENT ROW) as next_RB_10
    FROM team_events
)

SELECT * FROM match_stats