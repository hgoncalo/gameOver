### Algorithm's Logic

# Definition:
- H for Home, A for Away
- _GS: Goals Scored
- _GP: Games Played
- AGH: Average Home Team Goals Scored Per Game (so far in the league) = HGS/HGP
- AGA: Average Away Team Goals Scored Per Game (so far in the league) = AGS/AGP
- RBH: Percentage of games in which the Home Team scored in the LAST 5 matches = L5HGS/5
- RBA: Percentage of games in which the Away Team scored in the LAST 5 matches = L5AGS/5
- POL5H2H: Percentage of games, in the last 5 matches, that went OVER 1.5 between the 2 teams (head to head) = OL5H2H/5

# Formula:
- 1) Average Goals (AG) -> (AGH >= 1) and (AGA >= 1): If both teams score at least one goal per match, the current match will, most likely, have at least 2 goals
- 2) Recency Bias (RB) -> (RBH >= 0.8) and (RBA >= 0.8): If both teams scored, at least, one goal in 4 out of 5 last matches, they're consistent and have recent momentum, meaning that it is likely to continue
- 3) Duel Bias (DB) -> (POL5H2H >= 0.8): When applicable, if in their H2H duels, the games consistently score over 1.5 games, this current game might also be over 1.5 goals

# Edit:
- Formula: (wAG * AG) + (wRB * RB) + (wDB * DB)
where wAG, wRB and wDB stand for the weights for their respective variables
- Currently DB seems irrelevant (and therefore only the heuristic is used)

# Edge Cases:
- Low DB data: if H2H_NUM < 3: use Heuristic, else %OVER_H2H/NUM_H2H
- Heuristic: (%OVER15_HOME + %OVER15_AWAY) / 2

- Low RB data: if GAMES_PLAYED < 6: ignore, else CALCULATE