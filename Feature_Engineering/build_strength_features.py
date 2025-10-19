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


def build_strength_rating_features(league: str = 'EPL') -> pd.DataFrame:
    collector = DataCollector()
    elo_df = collector.get_clubelo_league_teams(league=league)
    if not isinstance(elo_df, pd.DataFrame) or elo_df.empty:
        return pd.DataFrame()

    idx = elo_df.set_index('team') if 'team' in elo_df.columns else elo_df
    targets = load_target_matches_csv()

    rows: List[dict] = []
    for _, m in targets.iterrows():
        home = m['home_team']; away = m['away_team']
        if home not in idx.index or away not in idx.index or 'elo_rating' not in idx.columns:
            continue
        home_elo = float(idx.loc[home, 'elo_rating'])
        away_elo = float(idx.loc[away, 'elo_rating'])
        rows.append({
            'league': m['League'], 'match_date': m['date'], 'home_team': home, 'away_team': away,
            'home_elo': home_elo, 'away_elo': away_elo, 'elo_diff': home_elo - away_elo,
        })
    return pd.DataFrame(rows)


def save_features(df: pd.DataFrame, prefix: str = 'strength_features') -> str:
    out_dir = os.path.join(PROJECT_ROOT, 'Feature_Engineering', 'outputs')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if not df.empty:
        df.to_csv(path, index=False)
    return path


if __name__ == '__main__':
    df = build_strength_rating_features(league='EPL')
    out = save_features(df)
    print(f"Saved strength features to: {out}" if not df.empty else "No strength features generated.")
