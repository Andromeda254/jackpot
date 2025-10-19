import os
import sys
from datetime import datetime
from typing import List

import pandas as pd

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PIPELINE_DIR = os.path.join(PROJECT_ROOT, "Data CollectionStrategy")
if PIPELINE_DIR not in sys.path:
    sys.path.insert(0, PIPELINE_DIR)

from data_collection_pipeline import DataCollector
from Feature_Engineering.build_advanced_features import normalize_team_name


def load_target_matches_csv(path: str = "/home/dev/jackpot/Matches_to_Predict/football_odds_table.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    teams = df["Match"].str.split(" vs ", n=1, expand=True)
    df["home_team"] = teams[0].astype(str).str.strip().map(normalize_team_name)
    df["away_team"] = teams[1].astype(str).str.strip().map(normalize_team_name)
    current_year = datetime.now().year
    df["date"] = pd.to_datetime(df["Date/Time"].astype(str) + f"/{current_year}", format="%d/%m, %H:%M/%Y", errors="coerce")
    return df[["League","home_team","away_team","date"]]


def _get_team_elo_features(collector: DataCollector, team_name: str, league: str = "EPL") -> dict:
    """Multi-source Elo: try full team history; fallback to league snapshot for current Elo.
    When falling back, change_5/10 and trend become None/0.
    """
    # 1) Full history
    try:
        hist = collector.get_clubelo_team_history(team_name)
        if isinstance(hist, pd.DataFrame) and not hist.empty:
            hist = hist.sort_values("date")
            if 'elo' in hist.columns:
                hist["elo_change_5"] = hist["elo"].diff(5)
                hist["elo_change_10"] = hist["elo"].diff(10)
                latest = hist.iloc[-1]
                return {
                    "elo_current": float(latest.get("elo")),
                    "elo_change_5": float(latest.get("elo_change_5", 0) or 0),
                    "elo_change_10": float(latest.get("elo_change_10", 0) or 0),
                    "elo_trend_positive": int((latest.get("elo_change_5", 0) or 0) > 0),
                }
    except Exception:
        pass

    # 2) League snapshot
    try:
        league_df = collector.get_clubelo_league_teams(league=league)
        if isinstance(league_df, pd.DataFrame) and not league_df.empty and 'team' in league_df.columns:
            idx = league_df.set_index('team')
            if team_name in idx.index and 'elo_rating' in idx.columns:
                return {
                    "elo_current": float(idx.loc[team_name, 'elo_rating']),
                    "elo_change_5": None,
                    "elo_change_10": None,
                    "elo_trend_positive": 0,
                }
    except Exception:
        pass

    return {"elo_current": None, "elo_change_5": None, "elo_change_10": None, "elo_trend_positive": 0}


def build_manager_features(league: str = 'EPL') -> pd.DataFrame:
    collector = DataCollector()
    targets = load_target_matches_csv()
    rows: List[dict] = []
    for _, m in targets.iterrows():
        home = m['home_team']; away = m['away_team']
        home_elo = _get_team_elo_features(collector, home, league=league)
        away_elo = _get_team_elo_features(collector, away, league=league)
        rows.append({
            'league': m['League'], 'match_date': m['date'], 'home_team': home, 'away_team': away,
            'home_elo_current': home_elo['elo_current'], 'away_elo_current': away_elo['elo_current'],
            'home_elo_change_5': home_elo['elo_change_5'], 'away_elo_change_5': away_elo['elo_change_5'],
            'home_elo_change_10': home_elo['elo_change_10'], 'away_elo_change_10': away_elo['elo_change_10'],
            'home_elo_trend_positive': home_elo['elo_trend_positive'], 'away_elo_trend_positive': away_elo['elo_trend_positive'],
            'elo_gap': (float(home_elo['elo_current']) - float(away_elo['elo_current'])) if home_elo['elo_current'] is not None and away_elo['elo_current'] is not None else None,
        })
    return pd.DataFrame(rows)


def save_features(df: pd.DataFrame, prefix: str = 'manager_features') -> str:
    out_dir = os.path.join(PROJECT_ROOT, 'Feature_Engineering', 'outputs')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if not df.empty:
        df.to_csv(path, index=False)
    return path


if __name__ == '__main__':
    df = build_manager_features(league='EPL')
    out = save_features(df)
    print(f"Saved manager features to: {out}" if not df.empty else "No manager features generated.")
