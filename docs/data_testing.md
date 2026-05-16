### Data Testing Conclusions

- The best results were obtained with a Triple Model Approach (Linear Regression + Random Forest + XGBoost)
- When all of them agree to bet, a bet is placed

# OVER 1.5
- While testing for OVER 1.5 goals, we understood consistency is key (EWM), duels rarely matter (or the fallback seems better) and a low recency bias window helps to achieve better results
- Meaning: Often would require odds > 1.16 to break-even

# OVER 2.5
- While testing for OVER 2.5 goals, we understood that a smaller window for AG is required (EWM), duels rarely matter (or the fallback seems better) and recency bias is inconclusive (although around 5-10 seems to be the best)

# Data Output (from backtest.py)

======== WAS_OVER15 (Ensemble) ========
 EWM  H2H  RB Win Rate % Correct Bets
 150    0  10     83.42%    468 / 561
 150    3   5     83.42%    503 / 603
 100    3  10     83.36%    491 / 589

=> Best Global Setting: {'EWM': 150, 'H2H': 0, 'RB': 10}

======== WAS_OVER25 (Ensemble) ========
 EWM  H2H  RB Win Rate % Correct Bets
  30    3   3     63.72%    360 / 565
 150    0   5     63.05%    343 / 544
  30    3   5     62.65%    354 / 565

=> Best Global Setting: {'EWM': 30, 'H2H': 3, 'RB': 3}

# Data Output (from hypertuning_backtest.py)

======== WAS_OVER15 ========
RF (Arvores/Prof) XGB (Prof/LR)  LR (C) Win Rate % Correct Bets
          500 / 3       7 / 0.5     0.1     85.83%    412 / 480
          300 / 2       7 / 0.3     0.1     85.81%    387 / 451
          750 / 3       7 / 0.5     0.1      85.8%    411 / 479
          300 / 2      10 / 0.5     0.1     85.77%    404 / 471
          500 / 2       7 / 0.3     0.1     85.65%    388 / 453

=> Best Neural Configuration:
{'Random Forest': {'n_estimators': 500, 'max_depth': 3}, 'XGBoost': {'max_depth': 7, 'learning_rate': 0.5}, 'Logistic Reg': {'C': 0.1}}


======== WAS_OVER25 ========
RF (Arvores/Prof) XGB (Prof/LR)  LR (C) Win Rate % Correct Bets
          300 / 3       4 / 0.5     0.1     63.11%    361 / 572
          500 / 2       4 / 0.5     0.1     62.99%    366 / 581
          750 / 2       4 / 0.5     0.1     62.93%    365 / 580
          300 / 2       4 / 0.5     0.1     62.85%    362 / 576
          750 / 3       4 / 0.5     0.1     62.61%    360 / 575

=> Best Neural Configuration:
{'Random Forest': {'n_estimators': 300, 'max_depth': 3}, 'XGBoost': {'max_depth': 4, 'learning_rate': 0.5}, 'Logistic Reg': {'C': 0.1}}

# Real Output (from train_model.py)

 --- WAS_OVER15 ---
Total Games Analised: 1792
Total Bets Made: 398
Total Bets WON (GREEN): 342
Total Bets LOST (RED): 56

WIN RATE: 85.93%
Minimum Odd: 1.16
--------------------------------------------------

 --- WAS_OVER25 ---
Total Games Analised: 1792
Total Bets Made: 340
Total Bets WON (GREEN): 220
Total Bets LOST (RED): 120

WIN RATE: 64.71%
Minimum Odd: 1.55
--------------------------------------------------