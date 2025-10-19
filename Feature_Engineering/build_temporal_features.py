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


def _fixtures_to_dates(raw: list) -> pd.DataFrame:
    rows: List[dict] = []
    for fx in raw:
        fixture = fx.get('fixture', {}) or fx.get('fixture_info', {})
        date = pd.to_datetime(fixture.get('date'))
        teams = fx.get('teams', {})
        home = normalize_team_name(teams.get('home', {}).get('name'))
        away = normalize_team_name(teams.get('away', {}).get('name'))
        if not home or not away:
            continue
        rows.append({'team': home, 'date': date})
        rows.append({'team': away, 'date': date})
    return pd.DataFrame(rows).dropna().sort_values(['team','date']).reset_index(drop=True)


def build_team_last_match_dates_multi_source(collector: DataCollector, league: str = 'EPL') -> pd.DataFrame:
    """Try SportMonks first, then API-Football (if available)."""
    import os
    # SportMonks path
    if os.getenv("DISABLE_SPORTMONKS", "0") != "1":
        try:
            fixtures = collector.get_sportmonks_fixtures(league=league, include_stats=False)
            if fixtures is not None:
                raw = fixtures if isinstance(fixtures, list) else fixtures.to_dict("records")
                return _fixtures_to_dates(raw)
        except Exception:
            pass
    # API-Football fallback
    try:
        if hasattr(collector, 'load_api_football_fixtures'):
            data = collector.load_api_football_fixtures(league=league, season='2023', status='FT')
            if data and 'matches' in data and isinstance(data['matches'], pd.DataFrame) and not data['matches'].empty:
                m = data['matches'].copy()
                if 'date' in m.columns:
                    m['date'] = pd.to_datetime(m['date'], errors='coerce')
                rows = []
                for _, r in m.iterrows():
                    home = normalize_team_name(r.get('home_team'))
                    away = normalize_team_name(r.get('away_team'))
                    d = r.get('date')
                    if home and away and pd.notna(d):
                        rows.append({'team': home, 'date': d})
                        rows.append({'team': away, 'date': d})
                df = pd.DataFrame(rows)
                if not df.empty:
                    return df.dropna().sort_values(['team','date']).reset_index(drop=True)
    except Exception:
        pass
    return pd.DataFrame()


def build_temporal_features(league: str = 'EPL') -> pd.DataFrame:
    collector = DataCollector()
    last_dates = build_team_last_match_dates_multi_source(collector, league)
    targets = load_target_matches_csv()
    if last_dates.empty or targets.empty:
        return pd.DataFrame()

    rows: List[dict] = []
    for _, m in targets.iterrows():
        md = m['date']; home = m['home_team']; away = m['away_team']
        h_hist = last_dates[(last_dates['team'] == home) & (last_dates['date'] < md)]
        a_hist = last_dates[(last_dates['team'] == away) & (last_dates['date'] < md)]
        if h_hist.empty or a_hist.empty:
            continue
        h_last = h_hist['date'].iloc[-1]; a_last = a_hist['date'].iloc[-1]
        rows.append({
            'league': m['League'], 'match_date': md, 'home_team': home, 'away_team': away,
            'home_days_rest': (md - h_last).days, 'away_days_rest': (md - a_last).days,
            'rest_diff': (md - h_last).days - (md - a_last).days,
        })
    return pd.DataFrame(rows)


def save_features(df: pd.DataFrame, prefix: str = 'temporal_features') -> str:
    out_dir = os.path.join(PROJECT_ROOT, 'Feature_Engineering', 'outputs')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if not df.empty:
        df.to_csv(path, index=False)
    return path


if __name__ == '__main__':
    df = build_temporal_features(league='EPL')
    out = save_features(df)
    print(f"Saved temporal features to: {out}" if not df.empty else "No temporal features generated.")
