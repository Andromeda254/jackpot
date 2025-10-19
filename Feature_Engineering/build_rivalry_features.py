import os
import sys
from datetime import datetime
from typing import Dict, List, Tuple

import pandas as pd

# Reuse normalize_team_name from advanced features builder to keep names consistent across modules
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from Feature_Engineering.build_advanced_features import normalize_team_name

# Access stadium coordinates from the weather collector (98 stadiums)
ALT_DIR = os.path.join(PROJECT_ROOT, "Alternative_Data_Sources")
if ALT_DIR not in sys.path:
    sys.path.insert(0, ALT_DIR)

# WeatherDataCollector provides stadium lat/lon for same-city (distance) checks
try:
    from weather_data import WeatherDataCollector  # noqa: E402
except Exception:
    WeatherDataCollector = None  # Fallback handled below

# --------------------------------------------------------------------------------------
# Rivalries knowledge base (curated, extend over time). Intensity scale: 1..3
# --------------------------------------------------------------------------------------
RIVALRIES: Dict[Tuple[str, str], int] = {
    # Premier League
    ("Tottenham Hotspur", "Arsenal"): 3,
    ("Manchester United", "Manchester City"): 3,
    ("Liverpool", "Everton"): 3,
    ("Newcastle United", "Sunderland"): 3,
    ("Chelsea", "Tottenham Hotspur"): 2,
    # La Liga
    ("Real Madrid", "Atletico Madrid"): 3,
    ("Barcelona", "Espanyol"): 3,
    # Serie A
    ("Inter Milan", "AC Milan"): 3,
    ("AS Roma", "Lazio"): 3,
    # Ligue 1
    ("Paris Saint Germain", "Marseille"): 3,
    # Bundesliga
    ("Borussia Dortmund", "Schalke 04"): 3,
}
# Symmetric entries
RIVALRIES.update({(b, a): v for (a, b), v in list(RIVALRIES.items())})

# --------------------------------------------------------------------------------------
# Fallback city map (only used if stadium coordinates unavailable). Extend as needed.
# --------------------------------------------------------------------------------------
TEAM_CITY_MAP: Dict[str, str] = {
    # England
    "Crystal Palace": "London",
    "Bournemouth": "Bournemouth",
    "Burnley": "Burnley",
    "Leeds": "Leeds",
    "Brighton": "Brighton",
    "Newcastle United": "Newcastle",
    "Sunderland": "Sunderland",
    "Tottenham Hotspur": "London",
    "Aston Villa": "Birmingham",
    # France
    "Nice": "Nice",
    "Lyon": "Lyon",
    "Lorient": "Lorient",
    "Brest": "Brest",
    # Italy
    "AS Roma": "Rome",
    "Inter Milan": "Milan",
    "Juventus": "Turin",
    "Como": "Como",
    "Bologna FC": "Bologna",
    "Cagliari": "Cagliari",
    # Spain
    "Elche": "Elche",
    "Athletic Club": "Bilbao",
    "Celta Vigo": "Vigo",
    "Real Sociedad": "San Sebastian",
    "Levante": "Valencia",
    "Rayo Vallecano": "Madrid",
    # Germany
    "Freiburg": "Freiburg",
    "Eintracht Frankfurt": "Frankfurt",
    "FC St. Pauli": "Hamburg",
    "TSG Hoffenheim": "Sinsheim",
}


def _load_matches_csv(path: str = "/home/dev/jackpot/Matches_to_Predict/football_odds_table.csv") -> pd.DataFrame:
    """Load target matches and normalize team names. No leakage risk (static context)."""
    df = pd.read_csv(path)
    teams = df["Match"].str.split(" vs ", n=1, expand=True)
    df["home_team"] = teams[0].astype(str).str.strip().map(normalize_team_name)
    df["away_team"] = teams[1].astype(str).str.strip().map(normalize_team_name)

    current_year = datetime.now().year
    df["date"] = pd.to_datetime(
        df["Date/Time"].astype(str) + f"/{current_year}",
        format="%d/%m, %H:%M/%Y",
        errors="coerce",
    )
    return df[["League", "home_team", "away_team", "date"]]


def _build_stadium_map() -> Dict[str, Dict[str, float]]:
    """Return {team: {lat, lon, stadium}} from weather collector, with normalized names."""
    stadium_map: Dict[str, Dict[str, float]] = {}
    if WeatherDataCollector is not None:
        try:
            coll = WeatherDataCollector()
            for k, v in (coll.stadium_locations or {}).items():
                stadium_map[normalize_team_name(k)] = v
        except Exception:
            pass
    return stadium_map


def _same_city_by_distance(home_team: str, away_team: str, stadium_map: Dict[str, Dict[str, float]], km_threshold: float = 15.0) -> bool:
    """Use geodesic distance if both teams have coordinates; else fallback to city map."""
    # Lazy import to avoid heavy dependency if not used
    try:
        from geopy.distance import geodesic  # noqa: WPS433
    except Exception:
        geodesic = None

    a = stadium_map.get(home_team)
    b = stadium_map.get(away_team)
    if geodesic and a and b and all(k in a for k in ("lat", "lon")) and all(k in b for k in ("lat", "lon")):
        try:
            d_km = geodesic((a["lat"], a["lon"]), (b["lat"], b["lon"])).kilometers
            return d_km <= km_threshold
        except Exception:
            pass

    # Fallback to city names if coordinates unavailable
    city_a = TEAM_CITY_MAP.get(home_team)
    city_b = TEAM_CITY_MAP.get(away_team)
    return bool(city_a and city_b and city_a.lower() == city_b.lower())


def create_rivalry_features_row(home_team: str, away_team: str, stadium_map: Dict[str, Dict[str, float]]):
    """Pure per-match rivalry features using curated dict and distance-based same-city."""
    key = (home_team, away_team)
    is_derby = key in RIVALRIES
    intensity = RIVALRIES.get(key, 0)

    same_city = _same_city_by_distance(home_team, away_team, stadium_map)

    # If same city detected but not in curated list, set baseline intensity 1
    if same_city and not is_derby:
        intensity = max(intensity, 1)

    return {
        "home_team": home_team,
        "away_team": away_team,
        "is_derby": int(is_derby or same_city),
        "derby_intensity": int(intensity if (is_derby or same_city) else 0),
        "same_city": int(same_city),
    }


def build_derby_rivalry_features(matches_csv: str = "/home/dev/jackpot/Matches_to_Predict/football_odds_table.csv") -> pd.DataFrame:
    """
    Orchestrator: loads target matches, normalizes team names, builds stadium map,
    and computes rivalry features per match. No time-based leakage (static context).
    """
    matches = _load_matches_csv(matches_csv)
    if matches.empty:
        return pd.DataFrame()

    stadium_map = _build_stadium_map()

    rows: List[dict] = []
    for _, m in matches.iterrows():
        home = m["home_team"]
        away = m["away_team"]
        feats = create_rivalry_features_row(home, away, stadium_map)
        rows.append({**m.to_dict(), **feats})

    return pd.DataFrame(rows)


def save_features(df: pd.DataFrame, prefix: str = "derby_features") -> str:
    out_dir = os.path.join(PROJECT_ROOT, "Feature_Engineering", "outputs")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if df is not None and not df.empty:
        df.to_csv(out_path, index=False)
    return out_path


if __name__ == "__main__":
    df = build_derby_rivalry_features()
    path = save_features(df)
    if df is not None and not df.empty:
        print(f"✅ Saved rivalry features to: {path}")
    else:
        print("⚠️ No rivalry features generated. Check input CSV or normalization mappings.")
