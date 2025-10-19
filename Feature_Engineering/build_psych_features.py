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


def build_psych_narrative_features(league: str = 'EPL') -> pd.DataFrame:
    """
    Lightweight, proxy-based psychological/narrative features:
    - must_win flags from standings position (<= 17th danger zone in EPL) and points to safety
    - david_vs_goliath from Elo gap
    Extend later with external sources (controversies, milestones) if available.
    """
    collector = DataCollector()

    # Standings proxy (multi-source)
    standings = pd.DataFrame()
    try:
        league_data = collector.get_sportmonks_league_data(league=league, include_standings=True, include_topscorers=False)
        st = league_data.get('standings') if isinstance(league_data, dict) else None
        if isinstance(st, pd.DataFrame) and not st.empty:
            standings = st.rename(columns={'team_name':'team'})
    except Exception:
        pass
    if standings.empty:
        try:
            if hasattr(collector, 'get_api_football_league_standings'):
                st = collector.get_api_football_league_standings(league=league)
                if isinstance(st, pd.DataFrame) and not st.empty:
                    standings = st.rename(columns={'team_name':'team'})
        except Exception:
            pass

    # Elo proxy
    elo_all = collector.get_clubelo_league_teams(league=league)  # returns DataFrame with team and elo

    targets = load_target_matches_csv()
    rows: List[dict] = []

    for _, m in targets.iterrows():
        home = m['home_team']; away = m['away_team']
        # must_win: bottom 4 in table (proxy)
        must_win_home = must_win_away = 0
        if not standings.empty and 'team' in standings.columns and 'position' in standings.columns:
            sidx = standings.set_index('team')
            if home in sidx.index: must_win_home = int(int(sidx.loc[home, 'position']) >= 17)
            if away in sidx.index: must_win_away = int(int(sidx.loc[away, 'position']) >= 17)
        # david_vs_goliath via Elo gap
        elo_gap = None
        if isinstance(elo_all, pd.DataFrame) and not elo_all.empty:
            eidx = elo_all.set_index('team') if 'team' in elo_all.columns else elo_all
            if home in eidx.index and away in eidx.index and 'elo_rating' in eidx.columns:
                elo_gap = float(eidx.loc[home, 'elo_rating'] - eidx.loc[away, 'elo_rating'])
        rows.append({
            'league': m['League'], 'match_date': m['date'], 'home_team': home, 'away_team': away,
            'must_win_home': must_win_home, 'must_win_away': must_win_away,
            'david_vs_goliath': int(elo_gap is not None and abs(elo_gap) >= 75),
        })
    return pd.DataFrame(rows)


def save_features(df: pd.DataFrame, prefix: str = 'psych_features') -> str:
    out_dir = os.path.join(PROJECT_ROOT, 'Feature_Engineering', 'outputs')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if not df.empty:
        df.to_csv(path, index=False)
    return path


if __name__ == '__main__':
    df = build_psych_narrative_features(league='EPL')
    out = save_features(df)
    print(f"Saved psych features to: {out}" if not df.empty else "No psych features generated.")
