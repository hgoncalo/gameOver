import os
import sys
from dotenv import load_dotenv
from supabase import create_client

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Supabase credentials not found!")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def update_pending_results():
    response = supabase.table("daily_bets").select("*").eq("status", "pending").execute()
    pending_bets = response.data

    if not pending_bets:
        print("No pending bets to update.")
        return
    
    for bet in pending_bets:
        home_team = bet['home_team']
        away_team = bet['away_team']
        match_date = bet['match_date']
        market = bet['market']

        result_response = supabase.table("raw_historic_data").select("homegoals", "awaygoals").eq("hometeam", home_team).eq("awayteam", away_team).eq("date", match_date).execute()
        if result_response.data:
            home_goals = result_response.data[0]['homegoals']
            away_goals = result_response.data[0]['awaygoals']
            total_goals = home_goals + away_goals

            if market == 'over15':
                supabase.table("daily_bets").update({"status": "win" if total_goals > 1.5 else "lose"}).eq("id", bet['id']).execute()
            elif market == 'over25':
                supabase.table("daily_bets").update({"status": "win" if total_goals > 2.5 else "lose"}).eq("id", bet['id']).execute()
            else:
                print(f"Unknown market type: {market} for bet ID {bet['id']}")
                continue

            print(f"Updated bet ID {bet['id']} with result: {'win' if (market == 'over15' and total_goals > 1.5) or (market == 'over25' and total_goals > 2.5) else 'lose'}")
        else:
            print(f"No result found for match {home_team} vs {away_team} on {match_date}. Bet ID {bet['id']} remains pending.")
    return

if __name__ == "__main__":
    update_pending_results()