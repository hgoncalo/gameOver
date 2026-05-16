### Database Structure

# Tables:
- raw_historic_data: Data coming from 'football-data.co.uk'
Features: id, season, league, date, hometeam, awayteam, homegoals, awaygoals 

- daily_bets: Data coming from Odds-Api, and calculating the odds for both targets (1.5 and 2.5)
Features: id, season, league, date, hometeam, awayteam, odd_over15, odd_over25, probability, kelly_criterion, odd_given

- previsions: Where historic and future predictions are inserted and updated
Features: id, season, league, date, hometeam, awayteam, avg_homegoals, avg_awaygoals, avg_last5homegoals, avg_last5awaygoals, perc_h2h_over15, algorithm_probability, algorithm_recommended, bet_status, homegoals, awaygoals, algorithm_correct_prediction 