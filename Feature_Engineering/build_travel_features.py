import os
import sys
from datetime import datetime
from typing import List, Dict

import pandas as pd

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PIPELINE_DIR = os.path.join(PROJECT_ROOT, "Data CollectionStrategy")
if PIPELINE_DIR not in sys.path:
    sys.path.insert(0, PIPELINE_DIR)

from data_collection_pipeline import DataCollector
from Feature_Engineering.build_advanced_features import normalize_team_name

ALT_DIR = os.path.join(PROJECT_ROOT, "Alternative_Data_Sources")
if ALT_DIR not in sys.path:
    sys.path.insert(0, ALT_DIR)

try:
    from weather_data import WeatherDataCollector
except Exception:
    WeatherDataCollector = None


def load_target_matches_csv(path: str = "/home/dev/jackpot/Matches_to_Predict/football_odds_table.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    teams = df["Match"].str.split(" vs ", n=1, expand=True)
    df["home_team"] = teams[0].astype(str).str.strip().map(normalize_team_name)
    df["away_team"] = teams[1].astype(str).str.strip().map(normalize_team_name)
    current_year = datetime.now().year
    df["date"] = pd.to_datetime(df["Date/Time"].astype(str) + f"/{current_year}", format="%d/%m, %H:%M/%Y", errors="coerce")
    return df[["League","home_team","away_team","date"]]


def build_previous_match_locations(collector: DataCollector, league: str = 'EPL') -> pd.DataFrame:
    """Build simple history of team last matches (home/away indicator) from available sources.
    Tries SportMonks first; falls back to API-Football (matches DataFrame) if needed.
    """
    import os
    raw = None
    # Try SportMonks if not disabled
    if os.getenv("DISABLE_SPORTMONKS", "0") != "1":
        try:
            fixtures = collector.get_sportmonks_fixtures(league=league, include_stats=False)
            if fixtures is not None:
                raw = fixtures if isinstance(fixtures, list) else fixtures.to_dict("records")
        except Exception:
            raw = None
    # Fallback to API-Football
    if raw is None:
        try:
            if hasattr(collector, 'load_api_football_fixtures'):
                data = collector.load_api_football_fixtures(league=league, season='2023', status='FT')
                if data and 'matches' in data and isinstance(data['matches'], pd.DataFrame) and not data['matches'].empty:
                    rows: List[dict] = []
                    m = data['matches'].copy()
                    if 'date' in m.columns:
                        m['date'] = pd.to_datetime(m['date'], errors='coerce')
                    for _, r in m.iterrows():
                        d = r.get('date')
                        home = normalize_team_name(r.get('home_team'))
                        away = normalize_team_name(r.get('away_team'))
                        if pd.notna(d) and home and away:
                            rows.append({'team': home, 'date': d, 'venue': 'home'})
                            rows.append({'team': away, 'date': d, 'venue': 'away', 'opponent': home})
                    return pd.DataFrame(rows).sort_values(['team','date']).reset_index(drop=True)
        except Exception:
            pass
    if raw is None:
        return pd.DataFrame()

    rows: List[dict] = []
    for fx in raw:
        fixture = fx.get('fixture', {}) or fx.get('fixture_info', {})
        date = pd.to_datetime(fixture.get('date'))
        teams = fx.get('teams', {})
        home = normalize_team_name(teams.get('home', {}).get('name'))
        away = normalize_team_name(teams.get('away', {}).get('name'))
        rows.append({'team': home, 'date': date, 'venue': 'home'})
        rows.append({'team': away, 'date': date, 'venue': 'away', 'opponent': home})
    return pd.DataFrame(rows).sort_values(['team','date']).reset_index(drop=True)


def geodesic_km(a, b) -> float:
    try:
        from geopy.distance import geodesic
        return float(geodesic(a, b).kilometers)
    except Exception:
        return None


def _get_stadium_map_multi_source(collector: DataCollector) -> Dict[str, tuple]:
    """Multi-source stadium map: try pipeline method first, then WeatherDataCollector."""
    # 1) Pipeline method (if exposed)
    if hasattr(collector, 'get_stadium_map'):
        try:
            map_data = collector.get_stadium_map()
            if isinstance(map_data, dict):
                return {normalize_team_name(k): (v['lat'], v['lon']) for k, v in map_data.items() if isinstance(v, dict) and 'lat' in v and 'lon' in v}
        except Exception:
            pass
    # 2) WeatherDataCollector fallback
    if WeatherDataCollector is not None:
        try:
            wc = WeatherDataCollector()
            return {normalize_team_name(k): (v['lat'], v['lon']) for k, v in wc.stadium_locations.items()}
        except Exception:
            pass
    return {}  # Empty if no sources available


def build_travel_features(league: str = 'EPL') -> pd.DataFrame:
    collector = DataCollector()
    prev = build_previous_match_locations(collector, league)
    targets = load_target_matches_csv()
    if prev.empty or targets.empty:
        return pd.DataFrame()
    stadium_map = _get_stadium_map_multi_source(collector)

    rows: List[dict] = []
    for _, m in targets.iterrows():
        md = m['date']; home = m['home_team']; away = m['away_team']
        a_hist = prev[(prev['team'] == away) & (prev['date'] < md)]
        if a_hist.empty:
            continue
        last_away = a_hist.iloc[-1]
        # Previous coordinate
        if last_away.get('venue') == 'home':
            prev_team = away
        else:
            prev_team = last_away.get('opponent') or home
        prev_coord = stadium_map.get(prev_team)
        target_coord = stadium_map.get(home)
        distance = geodesic_km(prev_coord, target_coord) if prev_coord and target_coord else None
        rows.append({
            'league': m['League'], 'match_date': md, 'home_team': home, 'away_team': away,
            'travel_distance_km': distance,
            'long_travel': int(distance is not None and distance > 500),
            'international_travel': int(distance is not None and distance > 2000),
        })
    return pd.DataFrame(rows)


def save_features(df: pd.DataFrame, prefix: str = 'travel_features') -> str:
    out_dir = os.path.join(PROJECT_ROOT, 'Feature_Engineering', 'outputs')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if not df.empty:
        df.to_csv(path, index=False)
    return path


if __name__ == '__main__':
    df = build_travel_features(league='EPL')
    out = save_features(df)
    print(f"Saved travel features to: {out}" if not df.empty else "No travel features generated.")
