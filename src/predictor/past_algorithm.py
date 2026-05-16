import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd
from supabase import create_client
from dotenv import load_dotenv    
from utils.translate_league_names import LEAGUE_SPORT_MAP

load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Credenciais do Supabase não encontradas!")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
TABLE_NAME = "raw_historic_data"
CODES = list(LEAGUE_SPORT_MAP.keys())

def get_teams_df(global_df, target='over15', ewm_span=10, h2h_window=5, rb_window=5):
    limit = 1.5 if target == 'over15' else 2.5
    global_df['target_stat'] = ((global_df['homegoals'] + global_df['awaygoals']) > limit).astype(int)
    
    global_df['matchup'] = global_df.apply(lambda row: '-'.join(sorted([row['hometeam'], row['awayteam']])), axis=1)
    global_df['DB'] = global_df.groupby('matchup')['target_stat'].transform(lambda x: x.shift(1).rolling(window=h2h_window, min_periods=0).mean())
    
    df_home = global_df[['date', 'hometeam', 'homegoals', 'awaygoals', 'target_stat']].rename(
        columns={'hometeam': 'team', 'homegoals': 'goals_scored', 'awaygoals': 'goals_conceded'}
    )
    df_away = global_df[['date', 'awayteam', 'awaygoals', 'homegoals', 'target_stat']].rename(
        columns={'awayteam': 'team', 'awaygoals': 'goals_scored', 'homegoals': 'goals_conceded'}
    )
    df_all_games = pd.concat([df_home, df_away]).sort_values(by=['team', 'date']).reset_index(drop=True)
    
    df_all_games['team_AG'] = df_all_games.groupby('team')['goals_scored'].transform(lambda x: x.shift(1).rolling(window=ewm_span, min_periods=1).mean()).fillna(0)
    df_all_games['team_AGC'] = df_all_games.groupby('team')['goals_conceded'].transform(lambda x: x.shift(1).rolling(window=ewm_span, min_periods=1).mean()).fillna(0)

    df_all_games['team_RB'] = df_all_games.groupby('team')['target_stat'].transform(lambda x: x.shift(1).rolling(window=rb_window, min_periods=0).mean()).fillna(0)

    global_df = global_df.merge(
        df_all_games[['date', 'team', 'team_AG', 'team_AGC', 'team_RB']],
        left_on=['date', 'hometeam'], right_on=['date', 'team'], how='left'
    ).rename(columns={'team_AG': 'hometeam_AG', 'team_AGC': 'hometeam_AGC', 'team_RB': 'hometeam_RB'}).drop(columns=['team'])
    
    global_df = global_df.merge(
        df_all_games[['date', 'team', 'team_AG', 'team_AGC', 'team_RB']],
        left_on=['date', 'awayteam'], right_on=['date', 'team'], how='left'
    ).rename(columns={'team_AG': 'awayteam_AG', 'team_AGC': 'awayteam_AGC', 'team_RB': 'awayteam_RB'}).drop(columns=['team'])

    global_df['DB'] = global_df['DB'].fillna((global_df['hometeam_RB'] + global_df['awayteam_RB']) / 2).fillna(0.5)
    global_df['label'] = global_df['target_stat']
    
    return global_df

def fetch_raw_data():
    dfs = []
    for code in CODES:
        try:
            data = supabase.table(TABLE_NAME).select("*").eq("league", code).execute()
            temp_df = pd.DataFrame(data.data)
            
            temp_df['date'] = pd.to_datetime(temp_df['date'], format='mixed', dayfirst=True)
            
            dfs.append(temp_df)
        except Exception as e:
            print(f"Error in League {code}: {e}")
    return pd.concat(dfs).sort_values(by='date').reset_index(drop=True) if dfs else pd.DataFrame()

def formula(target='over15', ewm_span=10, h2h_window=5, rb_window=5):
    df = fetch_raw_data()
    return generate_ml_dataset(df, target, ewm_span, h2h_window, rb_window)

def generate_ml_dataset(raw_df, target, ewm_span, h2h_window, rb_window):
    ml_data = get_teams_df(raw_df.copy(), target, ewm_span, h2h_window, rb_window) 
    cols = ['league', 'season', 'date', 'hometeam', 'awayteam', 
            'hometeam_AG', 'awayteam_AG', 'hometeam_AGC', 'awayteam_AGC',
            'hometeam_RB', 'awayteam_RB', 'DB', 'label']
            
    return ml_data[cols].dropna()

if __name__ == "__main__":
    df_15 = formula(target='over15', ewm_span=100, rb_window=3)
    df_25 = formula(target='over25', ewm_span=10, rb_window=10)