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


def build_league_context(collector: DataCollector, league: str = "EPL") -> pd.DataFrame:
    """Fetch standings/context with multi-source fallback.
    Order: SportMonks standings -> API-Football standings (if available) -> ClubElo rank proxy.
    """
    # 1) SportMonks
    try:
        data = collector.get_sportmonks_league_data(league=league, include_standings=True, include_topscorers=False)
        table = data.get("standings") if isinstance(data, dict) else None
        if isinstance(table, pd.DataFrame) and not table.empty:
            df = table.copy()
            rename_map = {
                'team_name': 'team', 'team': 'team',
                'rank': 'position', 'position': 'position',
                'points': 'points', 'gd': 'goal_difference', 'goal_diff': 'goal_difference'
            }
            df = df.rename(columns=rename_map)
            keep = [c for c in ['team','position','points','goal_difference'] if c in df.columns]
            return df[keep].rename(columns={'team':'Team'}).assign(Team=lambda x: x['Team'].map(normalize_team_name))
    except Exception:
        pass

    # 2) API-Football (if exposed by pipeline)
    try:
        if hasattr(collector, 'get_api_football_league_standings'):
            api_df = collector.get_api_football_league_standings(league=league)
            if isinstance(api_df, pd.DataFrame) and not api_df.empty:
                df = api_df.copy()
                rename_map = {
                    'team_name': 'team', 'team': 'team',
                    'rank': 'position', 'position': 'position',
                    'points': 'points', 'goalDiff': 'goal_difference', 'gd': 'goal_difference'
                }
                df = df.rename(columns=rename_map)
                keep = [c for c in ['team','position','points','goal_difference'] if c in df.columns]
                return df[keep].rename(columns={'team':'Team'}).assign(Team=lambda x: x['Team'].map(normalize_team_name))
    except Exception:
        pass

    # 3) ClubElo proxy (no points/GD; only position via rank ordering)
    try:
        elo = collector.get_clubelo_league_teams(league=league)
        if isinstance(elo, pd.DataFrame) and not elo.empty:
            df = elo.copy()
            # Expect columns: team, elo_rating, rank (optional)
            if 'team' not in df.columns:
                return pd.DataFrame()
            df = df.rename(columns={'team': 'Team'})
            df['Team'] = df['Team'].map(normalize_team_name)
            if 'rank' not in df.columns:
                # derive rank by Elo descending
                df = df.sort_values('elo_rating', ascending=False).reset_index(drop=True)
                df['position'] = df.index + 1
            else:
                df = df.rename(columns={'rank': 'position'})
            # points/GD unknown in this proxy
            return df[['Team', 'position']]
    except Exception:
        pass

    return pd.DataFrame()


def build_league_context_features(league: str = 'EPL') -> pd.DataFrame:
    collector = DataCollector()
    context_df = build_league_context(collector, league=league)
    if context_df.empty:
        return pd.DataFrame()

    targets = load_target_matches_csv()
    rows: List[dict] = []
    ctx = context_df.set_index('Team')

    for _, m in targets.iterrows():
        home = m['home_team']; away = m['away_team']
        home_ctx = ctx.loc[home] if home in ctx.index else None
        away_ctx = ctx.loc[away] if away in ctx.index else None
        if home_ctx is None or away_ctx is None:
            continue
        rows.append({
            'league': m['League'], 'match_date': m['date'], 'home_team': home, 'away_team': away,
            'home_position': int(home_ctx.get('position')) if 'position' in ctx.columns else None,
            'away_position': int(away_ctx.get('position')) if 'position' in ctx.columns else None,
            'home_points': int(home_ctx.get('points')) if 'points' in ctx.columns else None,
            'away_points': int(away_ctx.get('points')) if 'points' in ctx.columns else None,
            'home_goal_difference': int(home_ctx.get('goal_difference')) if 'goal_difference' in ctx.columns else None,
            'away_goal_difference': int(away_ctx.get('goal_difference')) if 'goal_difference' in ctx.columns else None,
            'position_gap': (int(away_ctx.get('position')) - int(home_ctx.get('position'))) if 'position' in ctx.columns else None,
            'points_gap': (int(home_ctx.get('points')) - int(away_ctx.get('points'))) if 'points' in ctx.columns else None,
        })
    return pd.DataFrame(rows)


def save_features(df: pd.DataFrame, prefix: str = 'league_context_features') -> str:
    out_dir = os.path.join(PROJECT_ROOT, 'Feature_Engineering', 'outputs')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if not df.empty:
        df.to_csv(path, index=False)
    return path


if __name__ == '__main__':
    df = build_league_context_features(league='EPL')
    out = save_features(df)
    print(f"Saved league context features to: {out}" if not df.empty else "No league context features generated.")
