### Application's flow

# Tools used:
- GitHub Actions to orchestrate and automate jobs
- Python extracts data from: Football-Data.co.uk (historic data) / API-Football (next matchweek fixtures) / Odds-API (next matchweek odds)
- Supabase (with PostgreSQL) stores and loads data
- dbt applies the 'Over 1.5/2.5' algorithm and yields filtered games
- scikit-learn applies ML models to calculate weights for each variable in the algorithm
- Google Data Studio to output the results into flexible dashboards

# Flow:
- Initially, the program is ran with historical data to adjust the variable weights for future uses of the algorithm
- Thursday/Friday, the program is ran to fetch the next matchweek fixtures and previous matchweek results (checking whether the prediction was correct)