import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import json
import joblib
import pandas as pd
import requests
from supabase import create_client
from dotenv import load_dotenv

from utils.translate_league_names import LEAGUE_SPORT_MAP
from utils.translate_team_names import translate_team_names

load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
ODDS_API_KEY = os.getenv("ODDS_API_KEY")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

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
        if data.data: return data.data[0]
    except Exception:
        pass
    return None

def calculate_prob(target, home_stats, away_stats, model):
    if target not in ['was_over15', 'was_over25']: return None
    if not home_stats or not away_stats: return None

    rf_model, xgb_model, lr_model, scaler, config = model
    if target == 'was_over15':
        db_15 = (home_stats['next_rb_3'] + away_stats['next_rb_3']) / 2
        features = pd.DataFrame({
            'hometeam_AG': [home_stats['next_ag_100']], 'awayteam_AG': [away_stats['next_ag_100']],
            'hometeam_AGC': [home_stats['next_agc_100']], 'awayteam_AGC': [away_stats['next_agc_100']],
            'hometeam_RB': [home_stats['next_rb_3']], 'awayteam_RB': [away_stats['next_rb_3']], 'DB': [db_15]
        })
    elif target == 'was_over25':
        db_25 = (home_stats['next_rb_10'] + away_stats['next_rb_10']) / 2
        features = pd.DataFrame({
            'hometeam_AG': [home_stats['next_ag_10']], 'awayteam_AG': [away_stats['next_ag_10']],
            'hometeam_AGC': [home_stats['next_agc_10']], 'awayteam_AGC': [away_stats['next_agc_10']],
            'hometeam_RB': [home_stats['next_rb_10']], 'awayteam_RB': [away_stats['next_rb_10']], 'DB': [db_25]
        })
    
    scaled_features = scaler.transform(features)
    prob = (rf_model.predict_proba(scaled_features)[:, 1][0] * config['w_rf']) + \
           (xgb_model.predict_proba(scaled_features)[:, 1][0] * config['w_xgb']) + \
           (lr_model.predict_proba(scaled_features)[:, 1][0] * config['w_lr'])
    return prob

def predict_matchweek():
    model_15 = load_model('was_over15')
    model_25 = load_model('was_over25')
    config15 = model_15[4]
    config25 = model_25[4]

    for league_code, sport_key in LEAGUE_SPORT_MAP.items():
        print(f"\n--- AI Predicting {league_code} ---")
        url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events"
        resp = requests.get(url, params={'apiKey': ODDS_API_KEY})
        if resp.status_code != 200: continue
            
        league_predictions = []
        for event in resp.json():
            home_team = translate_team_names(event.get('home_team'))
            away_team = translate_team_names(event.get('away_team'))
            home_stats = get_team_stats(home_team)
            away_stats = get_team_stats(away_team)
            
            if not home_stats: 
                print(f"[ALERTA] Faltam estatísticas ou falhou tradução: {home_team} (Casa)")
                continue
            if not away_stats:
                print(f"[ALERTA] Faltam estatísticas ou falhou tradução: {away_team} (Fora)")
                continue

            prob_15 = calculate_prob('was_over15', home_stats, away_stats, model_15)
            prob_25 = calculate_prob('was_over25', home_stats, away_stats, model_25)
            pass_15 = bool(prob_15 >= config15['threshold']) if prob_15 is not None else False
            pass_25 = bool(prob_25 >= config25['threshold']) if prob_25 is not None else False

            match_date = event['commence_time']
            if prob_15 is not None:
                league_predictions.append({
                    "api_event_id": event['id'],
                    "sport_key": sport_key,
                    "league": league_code,
                    "match_date": match_date,
                    "home_team": home_team,
                    "away_team": away_team,
                    "market": "Over 1.5",
                    "probability": round(prob_15, 4),
                    "is_recommended": pass_15,
                    "status": "Pending"
                })

            if prob_25 is not None:
                league_predictions.append({
                    "api_event_id": event['id'],
                    "sport_key": sport_key,
                    "league": league_code,
                    "match_date": match_date,
                    "home_team": home_team,
                    "away_team": away_team,
                    "market": "Over 2.5",
                    "probability": round(prob_25, 4),
                    "is_recommended": pass_25,
                    "status": "Pending"
                })
            
            if pass_15 or pass_25:
                print(f"Target Acquired: {home_team} vs {away_team} (O1.5: {prob_15:.2%} | O2.5: {prob_25:.2%})")

        if league_predictions:
            try:
                supabase.table("ai_targets").insert(league_predictions).execute()
                print(f"-> Saved {len(league_predictions)} predictions to database.")
            except Exception as e:
                print(f"-> DB Insert Error for {league_code}: {e}")

if __name__ == "__main__":
    predict_matchweek()