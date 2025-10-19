import os
import sys
from datetime import datetime
from typing import List

import pandas as pd

# Project paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PIPELINE_DIR = os.path.join(PROJECT_ROOT, "Data CollectionStrategy")
if PIPELINE_DIR not in sys.path:
    sys.path.insert(0, PIPELINE_DIR)

from data_collection_pipeline import DataCollector
from Feature_Engineering.Head_to_Head_Features import create_h2h_features
from Feature_Engineering.build_advanced_features import normalize_team_name


# ---------------------------------------------------------------------------------
# Load target matches from CSV (Matches_to_Predict/football_odds_table.csv)
# ---------------------------------------------------------------------------------

def load_target_matches_csv(path: str = "/home/dev/jackpot/Matches_to_Predict/football_odds_table.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    teams = df["Match"].str.split(" vs ", n=1, expand=True)
    df["home_team"] = teams[0].astype(str).str.strip().map(normalize_team_name)
    df["away_team"] = teams[1].astype(str).str.strip().map(normalize_team_name)
    current_year = datetime.now().year
    df["date"] = pd.to_datetime(df["Date/Time"].astype(str) + f"/{current_year}",
                                 format="%d/%m, %H:%M/%Y", errors="coerce")
    return df[["League", "home_team", "away_team", "date"]]


# ---------------------------------------------------------------------------------
# Build historical match dataframe from SportMonks via pipeline (leakage-safe later)
# ---------------------------------------------------------------------------------

def build_historical_matches_from_sportmonks(collector: DataCollector, league: str = "EPL") -> pd.DataFrame:
    """
    Returns match-level DataFrame with the minimal columns required by create_h2h_features:
    ['date','home_team','away_team','home_score','away_score','result']
    """
    fixtures = collector.get_sportmonks_fixtures(league=league, include_stats=False)
    if fixtures is None:
        return pd.DataFrame()

    if isinstance(fixtures, list):
        raw = fixtures
    elif isinstance(fixtures, pd.DataFrame):
        raw = fixtures.to_dict("records")
    else:
        return pd.DataFrame()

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
        home_score = goals.get("home", None)
        away_score = goals.get("away", None)

        # Result label
        if home_score is None or away_score is None:
            result = None
        else:
            if home_score > away_score:
                result = 'H'
            elif home_score < away_score:
                result = 'A'
            else:
                result = 'D'

        rows.append({
            'date': date,
            'home_team': home_team,
            'away_team': away_team,
            'home_score': home_score,
            'away_score': away_score,
            'result': result,
        })

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.sort_values('date').reset_index(drop=True)


# ---------------------------------------------------------------------------------
# Build H2H features for targets (leakage-safe: h2h before match date only)
# ---------------------------------------------------------------------------------

def build_h2h_features_for_targets(historical_df: pd.DataFrame, targets_df: pd.DataFrame, n_matches: int = 5) -> pd.DataFrame:
    rows: List[dict] = []

    for _, m in targets_df.iterrows():
        match_date = m['date']
        home = m['home_team']
        away = m['away_team']

        # Leakage-safe: restrict to prior matches
        past = historical_df[historical_df['date'] < match_date]
        if past.empty:
            continue

        feats = create_h2h_features(past, home, away, n_matches=n_matches)
        rows.append({
            'league': m['League'],
            'match_date': match_date,
            'home_team': home,
            'away_team': away,
            **feats,
        })

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------
# Orchestration: end-to-end and save
# ---------------------------------------------------------------------------------

def generate_h2h_features(league: str = "EPL", n_matches: int = 5) -> pd.DataFrame:
    collector = DataCollector()
    historical_df = build_historical_matches_from_sportmonks(collector, league=league)
    if historical_df.empty:
        return pd.DataFrame()

    targets_df = load_target_matches_csv()
    return build_h2h_features_for_targets(historical_df, targets_df, n_matches=n_matches)


def save_features(df: pd.DataFrame, prefix: str = "h2h_features") -> str:
    out_dir = os.path.join(PROJECT_ROOT, "Feature_Engineering", "outputs")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if df is not None and not df.empty:
        df.to_csv(out_path, index=False)
    return out_path


if __name__ == "__main__":
    df = generate_h2h_features(league="EPL", n_matches=5)
    path = save_features(df)
    if df is not None and not df.empty:
        print(f"✅ Saved H2H features to: {path}")
    else:
        print("⚠️ No H2H features generated. Check data availability or normalization mappings.")
