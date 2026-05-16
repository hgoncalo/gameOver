import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.translate_league_names import LEAGUE_SPORT_MAP
import json
import joblib
import pandas as pd
from supabase import create_client
from dotenv import load_dotenv
from datetime import datetime
import utils.utils_data as utils_data
from utils.translate_team_names import translate_team_names

load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

ODDS_PATH = "data/odds/"
LEAGUES = list(LEAGUE_SPORT_MAP.values())

def load_model(target):
    MODEL_PATH = f"models/{target}"
    with open(f"models/{target}/config.json", 'r') as f:
        config = json.load(f)
    
    rf = joblib.load(f"{MODEL_PATH}/rf_model.joblib")
    xgb = joblib.load(f"{MODEL_PATH}/xgb_model.joblib")
    lr = joblib.load(f"{MODEL_PATH}/lr_model.joblib")
    scaler = joblib.load(f"{MODEL_PATH}/scaler.joblib")
    return rf, xgb, lr, scaler, config

def get_team_stats(team_name):
    try:
        data = supabase.table("mrt_historical_features").select("*").eq("team", team_name).order("match_date", desc=True).limit(1).execute()
        if data.data:
            return data.data[0]
    except Exception as e:
        print(f"Error fetching stats for team {team_name}: {e}")
    return None

def calculate_prob(target, home_stats, away_stats, model):
    if (target not in ['was_over15', 'was_over25']):
        print(f"Invalid target: {target}")
        return None
    
    if not home_stats or not away_stats:
        print("Missing stats for home or away team.")
        return None

    scaled_features = features = None
    rf_model, xgb_model, lr_model, scaler, config = model
    if (target == 'was_over15'):
        db_15 = (home_stats['next_rb_3'] + away_stats['next_rb_3']) / 2
        features = pd.DataFrame({
            'hometeam_AG': [home_stats['next_ag_100']],
            'awayteam_AG': [away_stats['next_ag_100']],
            'hometeam_AGC': [home_stats['next_agc_100']],
            'awayteam_AGC': [away_stats['next_agc_100']],
            'hometeam_RB': [home_stats['next_rb_3']],
            'awayteam_RB': [away_stats['next_rb_3']],
            'DB': [db_15]
        })

    elif (target == 'was_over25'):
        db_25 = (home_stats['next_rb_10'] + away_stats['next_rb_10']) / 2
        features = pd.DataFrame({
            'hometeam_AG': [home_stats['next_ag_10']],
            'awayteam_AG': [away_stats['next_ag_10']],
            'hometeam_AGC': [home_stats['next_agc_10']],
            'awayteam_AGC': [away_stats['next_agc_10']],
            'hometeam_RB': [home_stats['next_rb_10']],
            'awayteam_RB': [away_stats['next_rb_10']],
            'DB': [db_25]
        })
    
    scaled_features = scaler.transform(features)
    rf_proba = rf_model.predict_proba(scaled_features)[:, 1][0]
    xgb_proba = xgb_model.predict_proba(scaled_features)[:, 1][0]
    lr_proba = lr_model.predict_proba(scaled_features)[:, 1][0]
    prob = (rf_proba * config['w_rf']) + (xgb_proba * config['w_xgb']) + (lr_proba * config['w_lr'])
    return prob

def kelly_criterion(prob, odd):
    if not odd or odd <= 1:
        print(f"Invalid odd: {odd}. Must be greater than 1.")
        return 0
    
    s = (prob * (odd - 1) - (1 - prob)) / (odd - 1)
    return s

def predict_matchweek():
    today = datetime.now().strftime("%Y-%m-%d")
    model_15 = load_model('was_over15')
    model_25 = load_model('was_over25')
    config15 = model_15[4]
    config25 = model_25[4]

    for league in LEAGUES:
        odds_file = f"{ODDS_PATH}odds_{league}_{today}.csv"
        if not os.path.exists(odds_file):
            print(f"No odds data found for {league} on {today}. Skipping.")
            continue

        odds_df = pd.read_csv(odds_file)
        for _, row in odds_df.iterrows():

            home_team = translate_team_names(row['home_team'])
            away_team = translate_team_names(row['away_team'])

            home_stats = get_team_stats(home_team)
            away_stats = get_team_stats(away_team)

            odd_over15 = row['over_15_odds'] if pd.notna(row['over_15_odds']) else None
            odd_over25 = row['over_25_odds'] if pd.notna(row['over_25_odds']) else None

            if not home_stats or not away_stats:
                print(f"Missing stats for {home_team} or {away_team}. Skipping match.")
                continue

            prob_over15 = calculate_prob('was_over15', home_stats, away_stats, model_15)
            prob_over25 = calculate_prob('was_over25', home_stats, away_stats, model_25)

            odd_prob_over15 = round(1 / prob_over15, 2) if prob_over15 > 0 else None
            odd_prob_over25 = round(1 / prob_over25, 2) if prob_over25 > 0 else None
            print(f"Processing match: {home_team} vs {away_team} in {league}... With ODDS GIVEN/BASE: Over 1.5 ({odd_over15}/{utils_data.MIN_ODD_15}), Over 2.5 ({odd_over25}/{utils_data.MIN_ODD_25})")

            if (odd_over15 is not None and prob_over15 is not None):
                if (odd_over15 >= utils_data.MIN_ODD_15 and prob_over15 >= config15['threshold']):
                    kelly_over15 = kelly_criterion(prob_over15, odd_over15)

                    if (kelly_over15 <= -0.25):
                        print(f"Warning: Given odd for Over 1.5 ({odd_over15}) is less than expected odd based on model probability ({odd_prob_over15}). Consider reviewing this bet.")

                    print("-" * 50)
                    print(f"Bet on Over 1.5 Goals for {home_team} vs {away_team} - Prob: {prob_over15:.2%}, Odd Given: {odd_over15}, Expected Odd: {odd_prob_over15}, Kelly Fraction: {kelly_over15:.4f}")
                    print("-" * 50)
                    bet_data = {
                        "match_date": row['commence_time'],
                        "home_team": home_team,
                        "away_team": away_team,
                        "league": league,
                        "market": "Over 1.5",
                        "probability": round(prob_over15, 4),
                        "expected_odd": round(odd_prob_over15, 2),
                        "odd_given": odd_over15,
                        "kelly_fraction": round(kelly_over15, 4),
                        "status": "Pending"
                    }
                    try:
                        supabase.table("daily_bets").insert(bet_data).execute()
                    except Exception as e:
                        print(f"Error inserting bet data for {home_team} vs {away_team}: {e}")

            if (odd_over25 is not None and prob_over25 is not None):
                if (odd_over25 >= utils_data.MIN_ODD_25 and prob_over25 >= config25['threshold']):
                    kelly_over25 = kelly_criterion(prob_over25, odd_over25)
                    if (kelly_over25 <= -0.25):
                        print(f"Warning: Given odd for Over 2.5 ({odd_over25}) is less than expected odd based on model probability ({odd_prob_over25}). Consider reviewing this bet.")
    
                    print("-" * 50)
                    print(f"Bet on Over 2.5 Goals for {home_team} vs {away_team} - Prob: {prob_over25:.2%}, Odd Given: {odd_over25}, Expected Odd: {odd_prob_over25}, Kelly Fraction: {kelly_over25:.4f}")
                    print("-" * 50)
                    bet_data = {
                        "match_date": row['commence_time'],
                        "home_team": home_team,
                        "away_team": away_team,
                        "league": league,
                        "market": "Over 2.5",
                        "probability": round(prob_over25, 4),
                        "expected_odd": round(odd_prob_over25, 2),
                        "odd_given": odd_over25,
                        "kelly_fraction": round(kelly_over25, 4),
                        "status": "Pending"
                    }
                    try:
                        supabase.table("daily_bets").insert(bet_data).execute()
                    except Exception as e:
                        print(f"Error inserting bet data for {home_team} vs {away_team}: {e}")
    return

if __name__ == "__main__":
    predict_matchweek()