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


def _fixtures_to_team_results(raw: list) -> pd.DataFrame:
    rows: List[dict] = []
    for fx in raw:
        fixture = fx.get('fixture', {}) or fx.get('fixture_info', {})
        date = pd.to_datetime(fixture.get('date'))
        teams = fx.get('teams', {})
        home = normalize_team_name(teams.get('home', {}).get('name'))
        away = normalize_team_name(teams.get('away', {}).get('name'))
        if not home or not away:
            continue
        goals = fx.get('goals', {})
        hg, ag = goals.get('home'), goals.get('away')
        result = None
        if hg is not None and ag is not None:
            if hg > ag: result = 'H'
            elif hg < ag: result = 'A'
            else: result = 'D'
        rows.append({'date': date, 'team': home, 'opponent': away, 'goals_scored': hg, 'goals_conceded': ag, 'result': result})
        rows.append({'date': date, 'team': away, 'opponent': home, 'goals_scored': ag, 'goals_conceded': hg, 'result': result})
    return pd.DataFrame(rows).sort_values(['team','date']).reset_index(drop=True)


def build_team_results_multi_source(collector: DataCollector, league: str = "EPL") -> pd.DataFrame:
    """Try SportMonks first, then API-Football (if available)."""
    # 1) SportMonks
    try:
        fixtures = collector.get_sportmonks_fixtures(league=league, include_stats=False)
        if fixtures is not None:
            raw = fixtures if isinstance(fixtures, list) else fixtures.to_dict("records")
            return _fixtures_to_team_results(raw)
    except Exception:
        pass
    # 2) API-Football via pipeline, if a method exists
    try:
        if hasattr(collector, 'get_api_football_fixtures'):
            api_fx = collector.get_api_football_fixtures(league=league)
            if api_fx is not None:
                raw = api_fx if isinstance(api_fx, list) else api_fx.to_dict("records")
                return _fixtures_to_team_results(raw)
    except Exception:
        pass
    return pd.DataFrame()


def _rolling_points(series: pd.Series) -> pd.Series:
    pts = series.copy()
    return pts


def build_multi_timeframe_features(league: str = 'EPL', windows: List[int] = [3,6,15]) -> pd.DataFrame:
    collector = DataCollector()
    team_results = build_team_results_multi_source(collector, league=league)
    if team_results.empty:
        return pd.DataFrame()
    targets = load_target_matches_csv()

    # Precompute per-team rolling aggregates
    out_rows = []
    for _, m in targets.iterrows():
        hist = team_results[team_results['date'] < m['date']]
        home = m['home_team']; away = m['away_team']
        home_hist = hist[hist['team'] == home]
        away_hist = hist[hist['team'] == away]
        if home_hist.empty or away_hist.empty:
            continue
        row = {'league': m['League'], 'match_date': m['date'], 'home_team': home, 'away_team': away}
        for w in windows:
            h = home_hist.tail(w); a = away_hist.tail(w)
            row[f'short_w{w}_home_points'] = ((h['result'] == 'H')*3 + (h['result'] == 'D')*1).sum()
            row[f'short_w{w}_away_points'] = ((a['result'] == 'A')*3 + (a['result'] == 'D')*1).sum()
            row[f'short_w{w}_home_gf'] = h['goals_scored'].mean()
            row[f'short_w{w}_home_ga'] = h['goals_conceded'].mean()
            row[f'short_w{w}_away_gf'] = a['goals_scored'].mean()
            row[f'short_w{w}_away_ga'] = a['goals_conceded'].mean()
        out_rows.append(row)
    return pd.DataFrame(out_rows)


def save_features(df: pd.DataFrame, prefix: str = 'multi_timeframe_features') -> str:
    out_dir = os.path.join(PROJECT_ROOT, 'Feature_Engineering', 'outputs')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if not df.empty:
        df.to_csv(path, index=False)
    return path


if __name__ == '__main__':
    df = build_multi_timeframe_features(league='EPL')
    out = save_features(df)
    print(f"Saved multi-timeframe features to: {out}" if not df.empty else "No multi-timeframe features generated.")
