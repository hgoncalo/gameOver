import os
import sys
import time
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import pandas as pd
import requests
from io import StringIO
from supabase import create_client
from dotenv import load_dotenv
from utils.translate_league_names import LEAGUE_SPORT_MAP

load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Supabase credentials not found!")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

TABLE_NAME = "raw_historic_data"
CODES = list(LEAGUE_SPORT_MAP.keys())

MAIN_FORMAT_CODES = ['P1', 'N1', 'D2']
NEW_FORMAT_CODES = ['USA', 'SWZ', 'NOR', 'DNK', 'SWE', 'POL']

SEASONS = ["2021","2122","2223","2324","2425","2526"]
URL_MAIN = "https://www.football-data.co.uk/mmz4281/{season}/{code}.csv"
URL_NEW = "https://www.football-data.co.uk/new/{code}.csv"

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36'
}

INSERT_BATCH_SIZE = 100
INSERT_RETRIES = 3
REQUEST_RETRIES = 3
REQUEST_TIMEOUT = (10, 90)

def fetch_csv(url):
    for attempt in range(1, REQUEST_RETRIES + 1):
        try:
            response = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            if response.status_code == 404:
                return None, 404
            response.raise_for_status()
            return response, None
        except requests.exceptions.RequestException as e:
            if attempt == REQUEST_RETRIES:
                raise
            print(f" -> Erro de rede ao descarregar {url} (tentativa {attempt}/{REQUEST_RETRIES}) | {type(e).__name__}: {e}")
            time.sleep(2 * attempt)

def insert_rows(table_name, rows, batch_size=INSERT_BATCH_SIZE):
    for i in range(0, len(rows), batch_size):
        batch = rows[i:i + batch_size]
        for attempt in range(1, INSERT_RETRIES + 1):
            try:
                supabase.table(table_name).insert(batch).execute()
                break
            except Exception as e:
                if attempt == INSERT_RETRIES:
                    raise
                print(f" -> Retry {attempt}/{INSERT_RETRIES} no insert Supabase: {e}")
                time.sleep(2)

def complete_league_data():
    print("Limpando dados antigos da tabela (Truncate)...")
    try:
        supabase.table(TABLE_NAME).delete().neq("league", "0").execute()
    except Exception as e:
        print(f"Erro ao limpar tabela: {e}")

    for code in CODES:
        # --- LÓGICA DAS LIGAS CLÁSSICAS ---
        if code in MAIN_FORMAT_CODES:
            for season in SEASONS:
                print(f"A descarregar Liga {code} - Época {season}...")
                url = URL_MAIN.format(season=season, code=code)
                try:
                    response, status_code = fetch_csv(url)
                    if status_code == 404:
                        print(f" -> Ignorado: URL devolveu 404 ({url})")
                        continue
                    if response is None:
                        continue
                    df = pd.read_csv(StringIO(response.text))
                    df = df.dropna(subset=['Date', 'HomeTeam', 'AwayTeam', 'FTHG', 'FTAG'])
                except Exception as e:
                    print(f" -> Ignorado: erro ao descarregar/parsing {url} | {type(e).__name__}: {e}")
                    continue
                
                mapped_df = pd.DataFrame()
                # 1º Lemos as listas cheias (Isto define que a tabela tem 300 linhas)
                mapped_df['date'] = pd.to_datetime(df['Date'], format='mixed', dayfirst=True).dt.strftime('%Y-%m-%d')
                mapped_df['hometeam'] = df['HomeTeam']
                mapped_df['awayteam'] = df['AwayTeam']
                mapped_df['homegoals'] = df['FTHG'].astype(int)
                mapped_df['awaygoals'] = df['FTAG'].astype(int)
                
                # 2º Preenchemos as colunas fixas (Agora elas copiam-se para as 300 linhas certinho!)
                mapped_df['league'] = code
                mapped_df['season'] = season

                mapped_df = mapped_df.dropna()
                output = mapped_df.to_dict(orient="records")
                
                if output:
                    try:
                        insert_rows(TABLE_NAME, output, batch_size=INSERT_BATCH_SIZE)
                    except Exception as e:
                        print(f" -> Erro no insert Supabase: {e}")
                
                time.sleep(1) # Compassos de espera para não travar a net

        # --- LÓGICA DAS LIGAS NOVAS ---
        elif code in NEW_FORMAT_CODES:
            print(f"A descarregar Liga {code} (Formato Novo)...")
            url = URL_NEW.format(code=code)
            try:
                response, status_code = fetch_csv(url)
                if status_code == 404:
                    print(f" -> Ignorado: URL devolveu 404 ({url})")
                    continue
                if response is None:
                    continue
                df = pd.read_csv(StringIO(response.text))
                
                df['Year_Int'] = df['Season'].astype(str).str[:4].astype(int)
                df = df[df['Year_Int'] >= 2021].copy()
                df = df.dropna(subset=['Date', 'Home', 'Away', 'HG', 'AG'])
            except Exception as e:
                print(f" -> Erro ao ler dados da Liga {code}: {e}")
                continue
            
            mapped_df = pd.DataFrame()
            mapped_df['date'] = pd.to_datetime(df['Date'], format='mixed', dayfirst=True).dt.strftime('%Y-%m-%d')
            mapped_df['hometeam'] = df['Home']
            mapped_df['awayteam'] = df['Away']
            mapped_df['homegoals'] = df['HG'].astype(int)
            mapped_df['awaygoals'] = df['AG'].astype(int)
            mapped_df['season'] = df['Season'].astype(str)
            mapped_df['league'] = code

            mapped_df = mapped_df.dropna()
            output = mapped_df.to_dict(orient="records")
            
            if output:
                try:
                    insert_rows(TABLE_NAME, output, batch_size=INSERT_BATCH_SIZE)
                except Exception as e:
                    print(f" -> Erro no insert Supabase: {e}")
            
            time.sleep(1)

if __name__ == "__main__":
    complete_league_data()