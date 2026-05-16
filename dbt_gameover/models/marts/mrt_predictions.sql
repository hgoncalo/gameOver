WITH

team_features AS
(
    SELECT *
    FROM {{ ref('mrt_historical_features') }}
),

matches AS
(
    SELECT *
    FROM {{ ref('stg_historical_data') }}
)

SELECT
    m.id,
    m.league,
    m.season,
    m.match_date,
    m.home_team,
    m.away_team,
    tf_home.AG_100 as hometeam_AG_100,
    tf_home.AGC_100 as hometeam_AGC_100,
    tf_home.RB_3 as hometeam_RB_3,
    tf_home.AG_10 as hometeam_AG_10,
    tf_home.AGC_10 as hometeam_AGC_10,
    tf_home.RB_10 as hometeam_RB_10,
    tf_away.AG_100 as awayteam_AG_100,
    tf_away.AGC_100 as awayteam_AGC_100,
    tf_away.RB_3 as awayteam_RB_3,
    tf_away.AG_10 as awayteam_AG_10,
    tf_away.AGC_10 as awayteam_AGC_10,
    tf_away.RB_10 as awayteam_RB_10,
    COALESCE((tf_home.RB_3 + tf_away.RB_3) / 2, 0.5) as DB_3,
    COALESCE((tf_home.RB_10 + tf_away.RB_10) / 2, 0.5) as DB_10,
    m.was_over15,
    m.was_over25
FROM matches m
LEFT JOIN team_features tf_home ON m.home_team = tf_home.team AND m.match_date = tf_home.match_date
LEFT JOIN team_features tf_away ON m.away_team = tf_away.team AND m.match_date = tf_away.match_date