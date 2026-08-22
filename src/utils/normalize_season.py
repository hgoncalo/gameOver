def normalize_season(season_str):
    s = str(season_str).strip()
    if '/' in s:
        parts = s.split('/')
        return f"{parts[0][-2:]}/{parts[1][-2:]}" # returns the last 2 digits of each year
    elif len(s) == 4 and s.isdigit():
        return s
    else:
        return None