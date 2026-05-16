import os
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import requests
import pandas as pd
from dotenv import load_dotenv
from datetime import datetime
from utils.translate_league_names import LEAGUE_SPORT_MAP
load_dotenv()

ODDS_API_KEY = os.getenv("ODDS_API_KEY")
PORTUGUESE_ODD_BIAS = 1.0 # The Portuguese odds are usually between 2-8% lower than the actual EU odds (due to taxes and other factors)

SAVE_PATH = "data/odds/"
if not os.path.exists(SAVE_PATH):
    os.makedirs(SAVE_PATH)

def get_upcoming_odds(sport_key=''):
    ODDS_API_URL = f"https://api.the-odds-api.com/v4/sports/{sport_key}/odds"
    params = {
        'apiKey': ODDS_API_KEY,
        'regions': 'eu',
        'markets': 'totals',
        'oddsFormat': 'decimal',
    }

    try:
        response = requests.get(ODDS_API_URL, params=params)
        if response.status_code != 200:
            raise Exception(f"API request failed with status code {response.status_code}: {response.text}")
        
        data = response.json()
        if not data:
            print("No odds data available.")
            return pd.DataFrame()
        
        games = []
        for game in data:
            event_id = game['id']
            try:
                ODDS_API_EVENT_URL = f"https://api.the-odds-api.com/v4/sports/{sport_key}/events/{event_id}/odds"
                event_params = {
                    'apiKey': ODDS_API_KEY,
                    'regions': 'eu,uk',
                    'markets': 'totals,alternate_totals',
                    'oddsFormat': 'decimal',
                }

                event_response = requests.get(ODDS_API_EVENT_URL, params=event_params)
                if event_response.status_code != 200:
                    raise Exception(f"Event API request failed for {event_id} with status code {event_response.status_code}: {event_response.text}")
                
                event_data = event_response.json()
                if not event_data:
                    print(f"No odds data available for event {event_id}.")
                    continue
                
                home_team = event_data['home_team']
                away_team = event_data['away_team']
                commence_time = event_data['commence_time']
                over_15_odds = None
                over_25_odds = None
                for bookmaker in event_data['bookmakers']:
                    for market in bookmaker['markets']:
                        if market['key'] in ['totals', 'alternate_totals']:
                            for outcome in market['outcomes']:
                                if outcome['name'] == 'Over' and outcome.get('point') == 1.5:
                                    over_15_odds = max(1,min(over_15_odds,round(outcome['price']*PORTUGUESE_ODD_BIAS, 2))) if over_15_odds else round(outcome['price']*PORTUGUESE_ODD_BIAS, 2)
                                elif outcome['name'] == 'Over' and outcome.get('point') == 2.5:
                                    over_25_odds = max(1,min(over_25_odds,round(outcome['price']*PORTUGUESE_ODD_BIAS, 2))) if over_25_odds else round(outcome['price']*PORTUGUESE_ODD_BIAS, 2)

                if over_15_odds is None and over_25_odds is None:
                    print(f"Missing odds for event {event_id}. Skipping.")
                    continue

                games.append(
                {
                    'home_team': home_team,
                    'away_team': away_team,
                    'commence_time': commence_time,
                    'over_15_odds': over_15_odds,
                    'over_25_odds': over_25_odds,
                })
            except Exception as e:
                print(f"Error fetching event details for {event_id}: {e}")
                continue

        games_df = pd.DataFrame(games)
        games_df.to_csv(f"{SAVE_PATH}odds_{sport_key}_{datetime.now().strftime('%Y-%m-%d')}.csv", index=False)
        return games_df
        
    except Exception as e:
        print(f"Error fetching odds data: {e}")
        return pd.DataFrame()
    
if __name__ == "__main__":
    for league_code, sport_key in LEAGUE_SPORT_MAP.items():
        print(f"Fetching odds for {league_code}...")
        odds_df = get_upcoming_odds(sport_key)
        if not odds_df.empty:
            #print(odds_df.head())
            continue
        else:
            print(f"No odds data found for {league_code}.")