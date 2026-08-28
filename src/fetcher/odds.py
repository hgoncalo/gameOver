import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
from supabase import create_client
from dotenv import load_dotenv
import utils.utils_data as utils_data 

load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
ODDS_API_KEY = os.getenv("ODDS_API_KEY")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
PORTUGUESE_ODD_BIAS = 1.0

def kelly_criterion(prob, odd):
    if not odd or odd <= 1: return 0
    return (prob * (odd - 1) - (1 - prob)) / (odd - 1)

def fetch_specific_odds(sport_key, event_id):
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events/{event_id}/odds"
    params = {
        'apiKey': ODDS_API_KEY,
        'regions': 'eu,uk',
        'markets': 'totals,alternate_totals',
        'oddsFormat': 'decimal'
    }
    
    try:
        resp = requests.get(url, params=params)
        if resp.status_code != 200: return None, None
        
        data = resp.json()
        o15, o25 = None, None
        
        for bookmaker in data.get('bookmakers', []):
            for market in bookmaker.get('markets', []):
                for outcome in market.get('outcomes', []):
                    if outcome.get('name') == 'Over':
                        pt = outcome.get('point')
                        price = round(outcome['price'] * PORTUGUESE_ODD_BIAS, 2)
                        
                        if pt == 1.5:
                            o15 = max(1, min(o15, price)) if o15 else price
                        elif pt == 2.5:
                            o25 = max(1, min(o25, price)) if o25 else price
        return o15, o25
    except Exception:
        return None, None

def process_targets():
    try:
        response = supabase.table("ai_targets")\
            .select("*")\
            .eq("is_recommended", True)\
            .eq("status", "Pending")\
            .execute()
        targets = response.data
    except Exception as e:
        print(f"Error fetching targets from DB: {e}")
        return

    if not targets:
        print("No pending targets found in the database. Exiting.")
        return

    events_to_fetch = {}
    for t in targets:
        eid = t['api_event_id']
        if eid not in events_to_fetch:
            events_to_fetch[eid] = {
                'sport_key': t['sport_key'],
                'markets': []
            }
        events_to_fetch[eid]['markets'].append(t)

    for event_id, event_data in events_to_fetch.items():
        sport_key = event_data['sport_key']
        market_targets = event_data['markets']
        
        home_team = market_targets[0]['home_team']
        away_team = market_targets[0]['away_team']
        print(f"\nFetching live odds for {home_team} vs {away_team}...")
        
        o15, o25 = fetch_specific_odds(sport_key, event_id)

        for target in market_targets:
            market_name = target['market']
            raw_ai_prob = target['probability'] 
            target_id = target['id']
            
            odd_given = o15 if market_name == "Over 1.5" else o25
            min_odd = utils_data.MIN_ODD_15 if market_name == "Over 1.5" else utils_data.MIN_ODD_25
            true_prob = utils_data.REAL_WINRATE_O15 if market_name == "Over 1.5" else utils_data.REAL_WINRATE_O25

            if odd_given is None:
                print(f"-> SKIPPED {market_name} | Odd given: Missing from API")
                supabase.table("ai_targets").update({"status": "Odd Missing"}).eq("id", target_id).execute()
                continue

            if odd_given >= min_odd:
                kelly = kelly_criterion(true_prob, odd_given)
                fair_odd = round(1 / true_prob, 2)
                
                print(f"-> VALID BET {market_name} | Odd: {odd_given} (Fair: {fair_odd}) | Kelly: {kelly:.4f}")
                
                try:
                    supabase.table("daily_bets").insert({
                        "match_date": target['match_date'], "home_team": target['home_team'], "away_team": target['away_team'], 
                        "league": target['league'], "market": market_name, 
                        "probability": raw_ai_prob,
                        "expected_odd": fair_odd, "odd_given": odd_given, "kelly_fraction": round(kelly, 4), "status": "Pending"
                    }).execute()
                    
                    supabase.table("ai_targets").update({"status": "Processed"}).eq("id", target_id).execute()
                except Exception as e:
                    print(f"-> Error saving bet for {market_name}: {e}")
            else:
                print(f"-> DISCARDED {market_name} | Odd: {odd_given} (Below Minimum {min_odd})")
                supabase.table("ai_targets").update({"status": "Odd Too Low"}).eq("id", target_id).execute()

if __name__ == "__main__":
    process_targets()