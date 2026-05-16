# gameOver

- A Machine Learning approach to predict fan favourite football betting markets: **Over 1.5 and Over 2.5 goals!**

- Currently yields: 
    - **85.93%** win-rate for 'Over 1.5 goals' market, following a conservative approach (betting in approx. 23% of games);
    - **64.71%** win-rate for 'Over 2.5 goals' market, following a conservative approach (betting in approx. 19% of games)

- Mostly Python-based approach: used for scraping data (from Football-Data and OddsAPI), the basis for the algorithm (pandas), backtesting model parameters, model selection and training (scikit-learn); PostgreSQL was used for the database and dbt for data transforming, while it is currently being deployed in the cloud (Supabase)
- The 'v1.0.0' model uses an 'Ensemble Model', mixing Random Forest, XGBoost and Linear Regression with different weights in order to give the most accurate prediction possible with our data.
## Documentation

- [Data-Testing](https://github.com/hgoncalo/gameOver/blob/main/docs/data_testing.md)
- [Database Structure](https://github.com/hgoncalo/gameOver/blob/main/docs/database.md)
- [Divs/Leagues Analysis](https://github.com/hgoncalo/gameOver/blob/main/docs/divs.md)
- [General Flow](https://github.com/hgoncalo/gameOver/blob/main/docs/flow.md)
- [Algorithm Logic](https://github.com/hgoncalo/gameOver/blob/main/docs/logic.md)

## Authors

- [@hgoncalo](https://www.github.com/hgoncalo)


## Support

Feel free to open an issue if any feature is lacking or is desired.

