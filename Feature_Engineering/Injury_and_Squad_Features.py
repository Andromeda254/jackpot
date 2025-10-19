import os
import sys
from datetime import datetime
from typing import Dict, List

import pandas as pd
import numpy as np


def create_injury_features(injuries_df, home_team, away_team, match_date):
    """
    Player availability impact
    """
    home_injuries = injuries_df[
        (injuries_df['team'] == home_team) &
        (injuries_df['date'] == match_date)
    ]
    away_injuries = injuries_df[
        (injuries_df['team'] == away_team) &
        (injuries_df['date'] == match_date)
    ]
    
    features = {
        'home_injured_count': int(len(home_injuries)),
        'away_injured_count': int(len(away_injuries)),
        'home_suspended_count': int(pd.to_numeric(home_injuries['suspended'], errors='coerce').fillna(0).sum()),
        'away_suspended_count': int(pd.to_numeric(away_injuries['suspended'], errors='coerce').fillna(0).sum()),
        
        # Value of missing players
        'home_missing_value': float(pd.to_numeric(home_injuries['market_value'], errors='coerce').fillna(0).sum()),
        'away_missing_value': float(pd.to_numeric(away_injuries['market_value'], errors='coerce').fillna(0).sum()),
        
        # Key player injuries (e.g., top scorer, goalkeeper)
        'home_key_players_out': int(count_key_players(home_injuries)),
        'away_key_players_out': int(count_key_players(away_injuries)),
    }
    
    return features


def count_key_players(injuries_slice: pd.DataFrame) -> int:
    """
    Heuristic: mark key players by role or contribution flags if available.
    Expected optional columns: ['is_key','position','goals','assists','starter_rate']
    Fallback: treat goalkeepers and top scorers as key when data present.
    """
    if injuries_slice is None or injuries_slice.empty:
        return 0
    df = injuries_slice.copy()
    # If explicit is_key provided
    if 'is_key' in df.columns:
        return int(pd.to_numeric(df['is_key'], errors='coerce').fillna(0).sum())
    # Heuristics
    key_mask = pd.Series(False, index=df.index)
    if 'position' in df.columns:
        key_mask |= df['position'].astype(str).str.upper().str.contains('GK')
    if 'goals' in df.columns:
        # top scorers in squad snapshot (threshold >= 5)
        key_mask |= pd.to_numeric(df['goals'], errors='coerce').fillna(0) >= 5
    if 'starter_rate' in df.columns:
        key_mask |= pd.to_numeric(df['starter_rate'], errors='coerce').fillna(0) >= 0.7
    return int(key_mask.sum())


# --------------------------- In-module builder helpers (no separate orchestrator) ---------------------------

# Import pipeline (note folder with space)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PIPELINE_DIR = os.path.join(PROJECT_ROOT, 'Data CollectionStrategy')
if PIPELINE_DIR not in sys.path:
    sys.path.insert(0, PIPELINE_DIR)

try:
    from data_collection_pipeline import DataCollector
except Exception:
    DataCollector = None  # Safe import fallback

# Normalize team names consistently with other feature builders
try:
    from Feature_Engineering.build_advanced_features import normalize_team_name
except Exception:
    def normalize_team_name(name: str) -> str:
        return str(name).strip() if isinstance(name, str) else name


def _load_target_matches_csv(path: str = "/home/dev/jackpot/football_odds_table.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    teams = df["Match"].str.split(" vs ", n=1, expand=True)
    df["home_team"] = teams[0].astype(str).str.strip().map(normalize_team_name)
    df["away_team"] = teams[1].astype(str).str.strip().map(normalize_team_name)
    current_year = datetime.now().year
    df["date"] = pd.to_datetime(df["Date/Time"].astype(str) + f"/{current_year}",
                                 format="%d/%m, %H:%M/%Y", errors="coerce")
    return df[["League", "home_team", "away_team", "date"]]


def _build_injuries_snapshot(collector: "DataCollector",
                             team: str,
                             team_id_map: Dict[str, int],
                             snapshot_date: pd.Timestamp) -> pd.DataFrame:
    """
    Build an injuries/suspensions snapshot for a single team at a given date using SportMonks players endpoint.
    Requires a mapping from normalized team name -> SportMonks team_id.
    Returns DataFrame columns: ['team','date','player','suspended','injured','market_value','position','is_key']
    """
    team_norm = normalize_team_name(team)
    team_id = team_id_map.get(team_norm)
    if DataCollector is None or collector is None or team_id is None:
        return pd.DataFrame(columns=['team','date','player','suspended','injured','market_value','position','is_key'])
    try:
        players_df = collector.get_sportmonks_players_by_team(team_id, include_injuries=True)
        if not isinstance(players_df, pd.DataFrame) or players_df.empty:
            return pd.DataFrame(columns=['team','date','player','suspended','injured','market_value','position','is_key'])

        df = players_df.copy()
        # Harmonize expected fields
        df['team'] = team_norm
        df['date'] = pd.to_datetime(snapshot_date).normalize()
        # Typical columns that might exist: 'injured','sidelined','suspension','market_value','position','name'
        if 'player_name' in df.columns:
            df['player'] = df['player_name']
        elif 'name' in df.columns:
            df['player'] = df['name']
        else:
            df['player'] = np.nan

        # Suspended / Injured flags
        df['injured'] = df.get('injured', df.get('sidelined', 0)).fillna(0).astype(int)
        df['suspended'] = df.get('suspension', df.get('suspended', 0))
        df['suspended'] = pd.to_numeric(df['suspended'], errors='coerce').fillna(0).astype(int)

        # Market value -> numeric
        df['market_value'] = pd.to_numeric(df.get('market_value', 0), errors='coerce').fillna(0.0)
        df['position'] = df.get('position')

        # Basic key player heuristic (starter rate/goals if available)
        if 'starter_rate' not in df.columns:
            df['starter_rate'] = np.nan
        if 'goals' not in df.columns:
            df['goals'] = np.nan
        df['is_key'] = ((pd.to_numeric(df['starter_rate'], errors='coerce').fillna(0) >= 0.7) |
                        (pd.to_numeric(df['goals'], errors='coerce').fillna(0) >= 5)).astype(int)

        # Keep only injured/suspended players for the snapshot
        df = df[(df['injured'] == 1) | (df['suspended'] == 1)]
        return df[['team','date','player','suspended','injured','market_value','position','is_key']]
    except Exception:
        return pd.DataFrame(columns=['team','date','player','suspended','injured','market_value','position','is_key'])


def generate_injury_features_for_csv(team_id_map: Dict[str, int],
                                     csv_path: str = "/home/dev/jackpot/football_odds_table.csv",
                                     league: str = "EPL") -> pd.DataFrame:
    """
    In-module end-to-end: loads target matches, fetches injuries snapshots via DataCollector,
    caches per-team snapshots per date, and returns injury features per match.
    No separate orchestrator file is created.
    """
    targets = _load_target_matches_csv(csv_path)
    if targets.empty:
        return pd.DataFrame()

    collector = DataCollector() if DataCollector is not None else None
    cache: Dict[tuple, pd.DataFrame] = {}
    rows: List[dict] = []

    for _, m in targets.iterrows():
        match_date = pd.to_datetime(m['date']).normalize()
        home = m['home_team']
        away = m['away_team']

        key_home = (home, match_date)
        key_away = (away, match_date)
        if key_home not in cache:
            cache[key_home] = _build_injuries_snapshot(collector, home, team_id_map, match_date)
        if key_away not in cache:
            cache[key_away] = _build_injuries_snapshot(collector, away, team_id_map, match_date)

        injuries_df = pd.concat([cache[key_home], cache[key_away]], ignore_index=True) if not cache[key_home].empty or not cache[key_away].empty else pd.DataFrame(columns=['team','date','player','suspended','injured','market_value','position','is_key'])

        feats = create_injury_features(injuries_df, home, away, match_date)
        rows.append({
            'league': m['League'],
            'match_date': match_date,
            'home_team': home,
            'away_team': away,
            **feats
        })

    return pd.DataFrame(rows)


# Updated with team ID resolver and auto-ID wrapper
def _resolve_team_ids_multi_source(collector: "DataCollector", league: str = "EPL") -> Dict[str, int]:
    """
    Attempt to resolve SportMonks team IDs by normalized team name using pipeline endpoints.
    Strategy:
      1) SportMonks league data (standings) if it carries team IDs
      2) Any available teams/standings DF exposed in the collector
    Returns {normalized_team_name: team_id}
    """
    id_map: Dict[str, int] = {}
    if collector is None:
        return id_map
    # 1) SportMonks standings
    try:
        league_data = collector.get_sportmonks_league_data(league=league, include_standings=True, include_topscorers=False)
        standings = league_data.get('standings') if isinstance(league_data, dict) else None
        if isinstance(standings, pd.DataFrame) and not standings.empty:
            df = standings.copy()
            cand_id_cols = [c for c in ['team_id', 'id', 'teamId', 'teamID'] if c in df.columns]
            cand_name_cols = [c for c in ['team_name', 'team'] if c in df.columns]
            if cand_id_cols and cand_name_cols:
                id_col = cand_id_cols[0]; name_col = cand_name_cols[0]
                for _, r in df[[name_col, id_col]].dropna().iterrows():
                    name = normalize_team_name(str(r[name_col]))
                    try:
                        team_id = int(r[id_col])
                        id_map[name] = team_id
                    except Exception:
                        continue
                if id_map:
                    return id_map
    except Exception:
        pass
    # 2) Fallback hooks (add more when pipeline exposes them)
    return id_map

def generate_injury_features_with_auto_ids(csv_path: str = "/home/dev/jackpot/football_odds_table.csv", league: str = "EPL") -> pd.DataFrame:
    """
    Convenience wrapper: resolves team IDs via pipeline and then calls the CSV generator.
    """
    collector = DataCollector() if DataCollector is not None else None
    team_id_map = _resolve_team_ids_multi_source(collector, league=league)
    return generate_injury_features_for_csv(team_id_map=team_id_map, csv_path=csv_path, league=league)