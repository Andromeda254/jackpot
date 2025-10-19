import os
import sys
from datetime import datetime
from typing import Dict, List

import pandas as pd

# 1) Import the pipeline and feature function (note the folder with a space)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PIPELINE_DIR = os.path.join(PROJECT_ROOT, "Data CollectionStrategy")
if PIPELINE_DIR not in sys.path:
    sys.path.insert(0, PIPELINE_DIR)

from data_collection_pipeline import DataCollector
import os
from Feature_Engineering.Advanced_Statistical_Features import create_advanced_features


# 7) Team name normalization
TEAM_NAME_MAP: Dict[str, str] = {
    # Common aliases to canonical names (extend as needed)
    "Inter Milano": "Inter Milan",
    "Como 1907": "Como",
    "Athletic Bilbao": "Athletic Club",
    "St. Pauli": "FC St. Pauli",
    "Hoffenheim": "TSG Hoffenheim",
    "Bayern Munich": "Bayern München",
    "PSG": "Paris Saint Germain",
}

def normalize_team_name(name: str) -> str:
    if not isinstance(name, str):
        return name
    return TEAM_NAME_MAP.get(name.strip(), name.strip())


# 2) Build team_stats_df from SportMonks fixtures with statistics

def build_team_stats_df_from_sportmonks(collector: DataCollector, league: str = "EPL") -> pd.DataFrame:
    """
    Create per-team per-match rows from SportMonks fixtures with included stats.
    Produces the columns required by create_advanced_features().
    Expected output columns: ['date','team','opponent','goals_scored','shots','shots_on_target',
                              'possession','yellow_cards','red_cards','xG','xGA']
    """
    fixtures = collector.get_sportmonks_fixtures(league=league, include_stats=True)
    if fixtures is None:
        return pd.DataFrame()

    if isinstance(fixtures, list):
        raw = fixtures
    elif isinstance(fixtures, pd.DataFrame):
        raw = fixtures.to_dict("records")
    else:
        return pd.DataFrame()

    def stat_value(statistics: List[dict], key: str):
        for item in statistics or []:
            if item.get("type") == key:
                val = item.get("value")
                if isinstance(val, str):
                    v = val.replace("%", "").strip()
                else:
                    v = val
                try:
                    return float(v)
                except Exception:
                    return None
        return None

    rows: List[dict] = []
    for fx in raw:
        fixture_info = fx.get("fixture", {}) or fx.get("fixture_info", {})
        date = pd.to_datetime(fixture_info.get("date"))

        teams = fx.get("teams", {})
        home_team = normalize_team_name(teams.get("home", {}).get("name"))
        away_team = normalize_team_name(teams.get("away", {}).get("name"))
        if not home_team or not away_team:
            continue

        goals = fx.get("goals", {})
        home_goals = goals.get("home", None)
        away_goals = goals.get("away", None)

        stats_list = fx.get("statistics", []) or []
        home_stats = stats_list[0].get("statistics", []) if len(stats_list) > 0 else []
        away_stats = stats_list[1].get("statistics", []) if len(stats_list) > 1 else []

        home_row = {
            "date": date,
            "team": home_team,
            "opponent": away_team,
            "goals_scored": home_goals,
            "shots": stat_value(home_stats, "Total Shots"),
            "shots_on_target": stat_value(home_stats, "Shots on Goal"),
            "possession": stat_value(home_stats, "Ball Possession"),
            "yellow_cards": stat_value(home_stats, "Yellow Cards"),
            "red_cards": stat_value(home_stats, "Red Cards"),
            "xG": stat_value(home_stats, "Expected goals (xG)"),  # may be None if not provided
            "xGA": stat_value(away_stats, "Expected goals (xG)"),
        }

        away_row = {
            "date": date,
            "team": away_team,
            "opponent": home_team,
            "goals_scored": away_goals,
            "shots": stat_value(away_stats, "Total Shots"),
            "shots_on_target": stat_value(away_stats, "Shots on Goal"),
            "possession": stat_value(away_stats, "Ball Possession"),
            "yellow_cards": stat_value(away_stats, "Yellow Cards"),
            "red_cards": stat_value(away_stats, "Red Cards"),
            "xG": stat_value(away_stats, "Expected goals (xG)"),
            "xGA": stat_value(home_stats, "Expected goals (xG)"),
        }

        rows.extend([home_row, away_row])

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    # Normalize possession to [0..100] if data is in [0..1]
    try:
        if df["possession"].dropna().max() is not None and df["possession"].dropna().max() <= 1.0:
            df["possession"] = df["possession"] * 100.0
    except Exception:
        pass

    # Ensure canonical names
    df["team"] = df["team"].map(normalize_team_name)
    df["opponent"] = df["opponent"].map(normalize_team_name)

    return df.sort_values(["team", "date"]).reset_index(drop=True)


def build_team_stats_df_from_api_football(collector: DataCollector, league: str = "EPL", season: str = "2023") -> pd.DataFrame:
    """
    Build team-level stats DataFrame using API-Football fallback.
    Expected output columns match SportMonks-derived builder: ['date','team','opponent','goals_scored',
    'shots','shots_on_target','possession','yellow_cards','red_cards','xG','xGA'] (xG may be None).
    """
    try:
        data = collector.load_api_football_fixtures(league=league, season=season, status='FT')
    except Exception:
        data = None
    if not data or 'matches' not in data or 'team_stats' not in data:
        return pd.DataFrame()

    matches = data['matches']
    stats = data['team_stats']
    if matches is None or stats is None or len(stats) == 0:
        return pd.DataFrame()

    # Ensure required fields exist with safe defaults
    # stats is expected to have per-team-per-match rows with keys like team, opponent or fixture id join
    # We will attempt to reconstruct using available columns.
    # Normalize date
    if 'date' in matches.columns:
        matches['date'] = pd.to_datetime(matches['date'], errors='coerce')

    # Try to detect linkage key
    link_cols = [c for c in ['fixture_id','match_id','id'] if c in stats.columns and c in matches.columns]
    if link_cols:
        key = link_cols[0]
        merged = stats.merge(matches[[key,'date','home_team','away_team']], on=key, how='left')
    else:
        # Fallback on team+date merge if present
        merged = stats.copy()
        if 'date' not in merged.columns and 'date' in matches.columns:
            merged = merged.merge(matches[['date','home_team','away_team']], left_on=['team'], right_on=['home_team'], how='left')

    # Column mapping with safe get
    def col(df, name, alts=None):
        alts = alts or []
        for n in [name] + alts:
            if n in df.columns:
                return df[n]
        return pd.Series([None]*len(df))

    rows: List[dict] = []
    for _, r in merged.iterrows():
        date = pd.to_datetime(r.get('date')) if 'date' in merged.columns else None
        team = normalize_team_name(str(r.get('team')) if 'team' in merged.columns else None)

        # Determine opponent using home/away if available
        home = normalize_team_name(r.get('home_team')) if 'home_team' in merged.columns else None
        away = normalize_team_name(r.get('away_team')) if 'away_team' in merged.columns else None
        is_home = bool(r.get('is_home')) if 'is_home' in merged.columns else (team == home if team and home else None)
        opponent = away if is_home and away else (home if (is_home is False) and home else None)

        goals_scored = r.get('goals_scored') if 'goals_scored' in merged.columns else (r.get('home_score') if is_home else r.get('away_score'))
        shots = r.get('shots') if 'shots' in merged.columns else None
        shots_on_target = r.get('shots_on_target') if 'shots_on_target' in merged.columns else None
        possession = r.get('possession') if 'possession' in merged.columns else None
        yc = r.get('yellow_cards') if 'yellow_cards' in merged.columns else r.get('yellow') if 'yellow' in merged.columns else None
        rc = r.get('red_cards') if 'red_cards' in merged.columns else r.get('red') if 'red' in merged.columns else None

        rows.append({
            'date': date,
            'team': team,
            'opponent': opponent,
            'goals_scored': goals_scored,
            'shots': shots,
            'shots_on_target': shots_on_target,
            'possession': possession,
            'yellow_cards': yc,
            'red_cards': rc,
            'xG': r.get('xG') if 'xG' in merged.columns else None,
            'xGA': None,
        })

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    # Normalize possession scale if likely [0..1]
    try:
        if df['possession'].dropna().max() is not None and df['possession'].dropna().max() <= 1.0:
            df['possession'] = df['possession'] * 100.0
    except Exception:
        pass
    df['team'] = df['team'].map(normalize_team_name)
    df['opponent'] = df['opponent'].map(normalize_team_name)
    return df.sort_values(["team","date"]).reset_index(drop=True)


# 3) Load target matches from your odds table

def load_target_matches_csv(path: str = "/home/dev/jackpot/Matches_to_Predict/football_odds_table.csv") -> pd.DataFrame:
    df = pd.read_csv(path)

    # Split "Match" => home vs away
    teams = df["Match"].str.split(" vs ", n=1, expand=True)
    df["home_team"] = teams[0].astype(str).str.strip().map(normalize_team_name)
    df["away_team"] = teams[1].astype(str).str.strip().map(normalize_team_name)

    # Parse Date/Time like "18/10, 17:00" (assume current year)
    current_year = datetime.now().year
    df["date"] = pd.to_datetime(df["Date/Time"].astype(str) + f"/{current_year}",
                                 format="%d/%m, %H:%M/%Y", errors="coerce")

    # Optional: implied probabilities from odds columns '1','X','2'
    for col in ["1", "X", "2"]:
        df[f"implied_{col}"] = 1.0 / pd.to_numeric(df[col], errors="coerce")

    return df[["League", "home_team", "away_team", "date", "1", "X", "2", "implied_1", "implied_X", "implied_2"]]


# 4) Generate features leakage-safe for single window

def build_advanced_features_for_targets(team_stats_df: pd.DataFrame, targets_df: pd.DataFrame, n_matches: int = 5) -> pd.DataFrame:
    rows: List[dict] = []
    for _, m in targets_df.iterrows():
        # Leakage control: only past data
        hist = team_stats_df[team_stats_df["date"] < m["date"]]

        # Ensure both teams have at least one past row
        if hist[hist["team"] == m["home_team"].strip()].empty or hist[hist["team"] == m["away_team"].strip()].empty:
            continue

        feats = create_advanced_features(
            team_stats_df=hist,
            home_team=m["home_team"].strip(),
            away_team=m["away_team"].strip(),
            n_matches=n_matches,
        )

        rows.append({
            "league": m["League"],
            "match_date": m["date"],
            "home_team": m["home_team"],
            "away_team": m["away_team"],
            "home_odds": pd.to_numeric(m["1"], errors="coerce"),
            "draw_odds": pd.to_numeric(m["X"], errors="coerce"),
            "away_odds": pd.to_numeric(m["2"], errors="coerce"),
            **feats,
        })

    return pd.DataFrame(rows)


# 6) Multi-window support

def with_prefix(d: Dict, p: str) -> Dict:
    return {f"{p}{k}": v for k, v in d.items()}


def build_multiwindow_features_for_targets(team_stats_df: pd.DataFrame, targets_df: pd.DataFrame,
                                           windows: List[int] = [3, 5, 10]) -> pd.DataFrame:
    rows: List[dict] = []
    for _, m in targets_df.iterrows():
        hist = team_stats_df[team_stats_df["date"] < m["date"]]
        home = m["home_team"].strip()
        away = m["away_team"].strip()
        if hist[hist["team"] == home].empty or hist[hist["team"] == away].empty:
            continue

        merged: Dict = {
            "league": m["League"],
            "match_date": m["date"],
            "home_team": home,
            "away_team": away,
        }
        for w in windows:
            feats = create_advanced_features(hist, home, away, n_matches=w)
            merged.update(with_prefix(feats, f"w{w}_"))

        rows.append(merged)

    return pd.DataFrame(rows)


# 5) Orchestrator tying everything together

def generate_advanced_features(league: str = "EPL", n_matches: int = 5) -> pd.DataFrame:
    collector = DataCollector()
    # Try SportMonks unless disabled
    team_stats_df = pd.DataFrame()
    if os.getenv("DISABLE_SPORTMONKS", "0") != "1":
        team_stats_df = build_team_stats_df_from_sportmonks(collector, league=league)
    if team_stats_df.empty:
        # Fallback to API-Football historical
        team_stats_df = build_team_stats_df_from_api_football(collector, league=league, season='2023')
    if team_stats_df.empty:
        return pd.DataFrame()
    targets_df = load_target_matches_csv()
    return build_advanced_features_for_targets(team_stats_df, targets_df, n_matches=n_matches)


def generate_multiwindow_advanced_features(league: str = "EPL", windows: List[int] = [3, 5, 10]) -> pd.DataFrame:
    collector = DataCollector()
    team_stats_df = pd.DataFrame()
    if os.getenv("DISABLE_SPORTMONKS", "0") != "1":
        team_stats_df = build_team_stats_df_from_sportmonks(collector, league=league)
    if team_stats_df.empty:
        team_stats_df = build_team_stats_df_from_api_football(collector, league=league, season='2023')
    if team_stats_df.empty:
        return pd.DataFrame()
    targets_df = load_target_matches_csv()
    return build_multiwindow_features_for_targets(team_stats_df, targets_df, windows=windows)


if __name__ == "__main__":
    # Example run: generate multi-window features and save
    df_features = generate_multiwindow_advanced_features(league="EPL", windows=[3, 5, 10])
    out_dir = os.path.join(PROJECT_ROOT, "Feature_Engineering", "outputs")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"advanced_features_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")

    if df_features is not None and not df_features.empty:
        df_features.to_csv(out_path, index=False)
        print(f"✅ Saved features to: {out_path}")
    else:
        print("⚠️ No features generated. Check data sources or mappings.")
