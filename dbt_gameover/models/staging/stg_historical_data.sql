SELECT
    id,
    league,
    season,
    date::DATE as match_date,
    hometeam as home_team,
    awayteam as away_team,
    homegoals::INT as home_goals,
    awaygoals::INT as away_goals,
    (homegoals + awaygoals) as total_goals,
    CASE WHEN (homegoals + awaygoals) > 1.5 THEN 1 ELSE 0 END as was_over15,
    CASE WHEN (homegoals + awaygoals) > 2.5 THEN 1 ELSE 0 END as was_over25
FROM {{ source('supabase_raw', 'raw_historic_data') }}