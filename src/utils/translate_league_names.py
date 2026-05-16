LEAGUE_SPORT_MAP = {
    # Ligas Formato Clássico
    'P1': 'soccer_portugal_primeira_liga',
    'N1': 'soccer_netherlands_eredivisie',
    'D2': 'soccer_germany_bundesliga2',
    
    # Novas Ligas (Mercados Periféricos com +EV)
    'USA': 'soccer_usa_mls',
    'NOR': 'soccer_norway_eliteserien',
    'SWE': 'soccer_sweden_allsvenskan',
    'DNK': 'soccer_denmark_superliga',
    'POL': 'soccer_poland_ekstraklasa',
    'SWZ': 'soccer_switzerland_superleague'
}

def translate_league_names(league_code):
    return LEAGUE_SPORT_MAP.get(league_code, league_code)