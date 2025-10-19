import os
import sys
from datetime import datetime
from typing import List

import numpy as np
import pandas as pd

# Project paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PIPELINE_DIR = os.path.join(PROJECT_ROOT, "Data CollectionStrategy")
if PIPELINE_DIR not in sys.path:
    sys.path.insert(0, PIPELINE_DIR)

from data_collection_pipeline import DataCollector
from Feature_Engineering.build_advanced_features import normalize_team_name


# ---------------------------------------------------------------------------------
# Load target matches from CSV (football_odds_table.csv)
# ---------------------------------------------------------------------------------

def load_target_matches_csv(path: str = "/home/dev/jackpot/football_odds_table.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    teams = df["Match"].str.split(" vs ", n=1, expand=True)
    df["home_team"] = teams[0].astype(str).str.strip().map(normalize_team_name)
    df["away_team"] = teams[1].astype(str).str.strip().map(normalize_team_name)

    current_year = datetime.now().year
    df["date"] = pd.to_datetime(df["Date/Time"].astype(str) + f"/{current_year}",
                                 format="%d/%m, %H:%M/%Y", errors="coerce")
    return df[["League", "home_team", "away_team", "date"]]


# ---------------------------------------------------------------------------------
# Build historical match dataframe from SportMonks via pipeline
# ---------------------------------------------------------------------------------

def build_historical_matches_from_sportmonks(collector: DataCollector, league: str = "EPL") -> pd.DataFrame:
    """
    Returns match-level DataFrame with columns:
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
# Home/Away features for targets (leakage-safe)
# ---------------------------------------------------------------------------------

def _points_from_slice(slice_df: pd.DataFrame, as_home: bool) -> int:
    pts = 0
    for _, m in slice_df.iterrows():
        if as_home:
            if m['result'] == 'H':
                pts += 3
            elif m['result'] == 'D':
                pts += 1
        else:
            if m['result'] == 'A':
                pts += 3
            elif m['result'] == 'D':
                pts += 1
    return int(pts)


def build_home_away_features_for_targets(historical_df: pd.DataFrame,
                                         targets_df: pd.DataFrame,
                                         n_matches: int = 5) -> pd.DataFrame:
    rows: List[dict] = []

    for _, m in targets_df.iterrows():
        match_date = m['date']
        home = m['home_team']
        away = m['away_team']

        past = historical_df[historical_df['date'] < match_date]
        if past.empty:
            continue

        # Home team recent home matches
        home_slice = past[past['home_team'] == home].tail(n_matches)
        # Away team recent away matches
        away_slice = past[past['away_team'] == away].tail(n_matches)

        if home_slice.empty or away_slice.empty:
            # skip if insufficient context; alternative: impute league averages
            continue

        # Home metrics
        home_points = _points_from_slice(home_slice, as_home=True)
        home_goals_scored = float(home_slice['home_score'].mean())
        home_goals_conceded = float(home_slice['away_score'].mean())
        home_win_rate = float((home_slice['result'] == 'H').mean())

        # Away metrics
        away_points = _points_from_slice(away_slice, as_home=False)
        away_goals_scored = float(away_slice['away_score'].mean())
        away_goals_conceded = float(away_slice['home_score'].mean())
        away_win_rate = float((away_slice['result'] == 'A').mean())

        # Home advantage proxy
        home_advantage = home_win_rate - away_win_rate

        rows.append({
            'league': m['League'],
            'match_date': match_date,
            'home_team': home,
            'away_team': away,
            'home_points_last_n': home_points,
            'home_goals_scored_last_n': home_goals_scored,
            'home_goals_conceded_last_n': home_goals_conceded,
            'home_win_rate_last_n': home_win_rate,
            'away_points_last_n': away_points,
            'away_goals_scored_last_n': away_goals_scored,
            'away_goals_conceded_last_n': away_goals_conceded,
            'away_win_rate_last_n': away_win_rate,
            'home_advantage_last_n': home_advantage,
        })

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------
# Multi-window with simple caching
# ---------------------------------------------------------------------------------

def _cache_home_away(historical_df: pd.DataFrame, windows: List[int]) -> pd.DataFrame:
    df = historical_df.copy().sort_values('date')
    frames = []
    # For each team, precompute rolling stats separately for home and away contexts
    teams = pd.unique(df[['home_team', 'away_team']].values.ravel('K'))
    for team in teams:
        h = df[df['home_team'] == team].copy()
        a = df[df['away_team'] == team].copy()
        for w in windows:
            hp = (h['result'] == 'H').rolling(w, min_periods=1).sum() * 3 + (h['result'] == 'D').rolling(w, min_periods=1).sum()
            ap = (a['result'] == 'A').rolling(w, min_periods=1).sum() * 3 + (a['result'] == 'D').rolling(w, min_periods=1).sum()
            out_h = pd.DataFrame({
                'team': team,
                'context': 'home',
                'date': h['date'],
                f'w{w}_points': hp,
                f'w{w}_goals_scored': h['home_score'].rolling(w, min_periods=1).mean(),
                f'w{w}_goals_conceded': h['away_score'].rolling(w, min_periods=1).mean(),
                f'w{w}_win_rate': (h['result'] == 'H').rolling(w, min_periods=1).mean(),
            })
            out_a = pd.DataFrame({
                'team': team,
                'context': 'away',
                'date': a['date'],
                f'w{w}_points': ap,
                f'w{w}_goals_scored': a['away_score'].rolling(w, min_periods=1).mean(),
                f'w{w}_goals_conceded': a['home_score'].rolling(w, min_periods=1).mean(),
                f'w{w}_win_rate': (a['result'] == 'A').rolling(w, min_periods=1).mean(),
            })
            frames.extend([out_h, out_a])
    cache = pd.concat(frames, ignore_index=True)
    return cache.sort_values(['team', 'context', 'date']).reset_index(drop=True)


def _latest_context(cache: pd.DataFrame, team: str, context: str, date: pd.Timestamp) -> pd.Series:
    sub = cache[(cache['team'] == team) & (cache['context'] == context) & (cache['date'] < date)]
    if sub.empty:
        return pd.Series(dtype=float)
    return sub.iloc[-1]


def build_multiwindow_home_away_features_for_targets(historical_df: pd.DataFrame,
                                                     targets_df: pd.DataFrame,
                                                     windows: List[int] = [3, 5, 10]) -> pd.DataFrame:
    cache = _cache_home_away(historical_df, windows)
    rows: List[dict] = []

    for _, m in targets_df.iterrows():
        match_date = m['date']
        home = m['home_team']
        away = m['away_team']

        h_row = _latest_context(cache, home, 'home', match_date)
        a_row = _latest_context(cache, away, 'away', match_date)
        if h_row.empty or a_row.empty:
            continue

        out = {
            'league': m['League'],
            'match_date': match_date,
            'home_team': home,
            'away_team': away,
        }
        for w in windows:
            p = f'w{w}_'
            # Home
            out[f'home_{p}points'] = float(h_row.get(f'{p}points', np.nan))
            out[f'home_{p}goals_scored'] = float(h_row.get(f'{p}goals_scored', np.nan))
            out[f'home_{p}goals_conceded'] = float(h_row.get(f'{p}goals_conceded', np.nan))
            out[f'home_{p}win_rate'] = float(h_row.get(f'{p}win_rate', np.nan))
            # Away
            out[f'away_{p}points'] = float(a_row.get(f'{p}points', np.nan))
            out[f'away_{p}goals_scored'] = float(a_row.get(f'{p}goals_scored', np.nan))
            out[f'away_{p}goals_conceded'] = float(a_row.get(f'{p}goals_conceded', np.nan))
            out[f'away_{p}win_rate'] = float(a_row.get(f'{p}win_rate', np.nan))
            # Advantage
            out[f'home_advantage_{p}win_rate'] = out[f'home_{p}win_rate'] - out[f'away_{p}win_rate']
        rows.append(out)

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------
# Orchestration and save
# ---------------------------------------------------------------------------------

def generate_home_away_features(league: str = 'EPL', n_matches: int = 5) -> pd.DataFrame:
    collector = DataCollector()
    historical_df = build_historical_matches_from_sportmonks(collector, league=league)
    if historical_df.empty:
        return pd.DataFrame()
    targets_df = load_target_matches_csv()
    return build_home_away_features_for_targets(historical_df, targets_df, n_matches=n_matches)


def generate_multiwindow_home_away_features(league: str = 'EPL', windows: List[int] = [3, 5, 10]) -> pd.DataFrame:
    collector = DataCollector()
    historical_df = build_historical_matches_from_sportmonks(collector, league=league)
    if historical_df.empty:
        return pd.DataFrame()
    targets_df = load_target_matches_csv()
    return build_multiwindow_home_away_features_for_targets(historical_df, targets_df, windows=windows)


def save_features(df: pd.DataFrame, prefix: str = 'home_away_features') -> str:
    out_dir = os.path.join(PROJECT_ROOT, 'Feature_Engineering', 'outputs')
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if df is not None and not df.empty:
        df.to_csv(out_path, index=False)
    return out_path


if __name__ == '__main__':
    # Single-window
    df_single = generate_home_away_features(league='EPL', n_matches=5)
    path_single = save_features(df_single, prefix='home_away_features_w5')
    print(f"Saved single-window to: {path_single}" if df_single is not None and not df_single.empty else "No single-window features generated.")

    # Multi-window
    df_multi = generate_multiwindow_home_away_features(league='EPL', windows=[3, 5, 10])
    path_multi = save_features(df_multi, prefix='home_away_features_multi')
    print(f"Saved multi-window to: {path_multi}" if df_multi is not None and not df_multi.empty else "No multi-window features generated.")
