import os
import sys
from datetime import datetime, timezone
import hashlib
from typing import Dict, List

import pandas as pd

# Allow importing the pipeline (note the space in folder name)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PIPELINE_DIR = os.path.join(PROJECT_ROOT, "Data CollectionStrategy")
if PIPELINE_DIR not in sys.path:
    sys.path.insert(0, PIPELINE_DIR)

from data_collection_pipeline import DataCollector
from Feature_Engineering.Betting_Odds_Features import create_odds_features
from Feature_Engineering.build_advanced_features import normalize_team_name

# Expanded bookmaker weight map (used implicitly inside feature function if you pass weights there).
# Here we just keep a reference for orchestration or future use.
BOOKMAKER_WEIGHTS: Dict[str, float] = {
    "pinnacle": 1.0,
    "pinn": 1.0,
    "betfair": 0.85,
    "bet365": 0.75,
    "williamhill": 0.65,
    "unibet": 0.65,
    "sbobet": 0.8,
    "marathon": 0.7,
    "bwin": 0.6,
    "ladbrokes": 0.6,
}


def _hash_match(home: str, away: str, dt: pd.Timestamp) -> str:
    key = f"{home}|{away}|{dt.isoformat() if pd.notnull(dt) else ''}"
    return hashlib.md5(key.encode()).hexdigest()[:16]


def fetch_event_odds_rows(league: str = 'EPL') -> pd.DataFrame:
    """
    Use DataCollector to fetch upcoming events and per-event odds from The Odds API.
    Returns a long DataFrame with rows per bookmaker snapshot.
    Columns: ['match_id','bookmaker','home_team','away_team','home_odds','draw_odds','away_odds','timestamp','commence_time','league']
    """
    collector = DataCollector()
    events = collector.get_odds_api_events(league=league)
    if not isinstance(events, pd.DataFrame) or events.empty:
        return pd.DataFrame()

    rows: List[dict] = []
    for _, ev in events.iterrows():
        event_id = ev.get('id') or ev.get('event_id') or ev.get('api_event_id') or _hash_match(ev.get('home_team'), ev.get('away_team'), pd.to_datetime(ev.get('commence_time')))
        details = collector.get_odds_api_event_odds(event_id) or {}

        commence_time = pd.to_datetime(ev.get('commence_time') or details.get('commence_time')).tz_localize(None)
        home = normalize_team_name(ev.get('home_team'))
        away = normalize_team_name(ev.get('away_team'))

        for bm in (details.get('bookmakers') or []):
            bm_name = (bm.get('title') or bm.get('key') or 'unknown').strip()
            for mkt in (bm.get('markets') or []):
                if mkt.get('key') not in ('h2h', 'match_odds', '1x2'):
                    continue
                ts = pd.to_datetime(mkt.get('last_update') or mkt.get('timestamp') or datetime.now(timezone.utc)).tz_localize(None)
                outcomes = mkt.get('outcomes') or []

                h = d = a = None
                for o in outcomes:
                    nm = (o.get('name') or o.get('label') or '').lower().strip()
                    price = o.get('price') or o.get('odds') or o.get('point')
                    try:
                        price = float(price)
                    except Exception:
                        price = None
                    if price is None:
                        continue
                    if 'home' in nm or nm == '1':
                        h = price
                    elif 'draw' in nm or nm == 'x':
                        d = price
                    elif 'away' in nm or nm == '2':
                        a = price
                if h and d and a:
                    rows.append({
                        'match_id': event_id,
                        'bookmaker': bm_name,
                        'home_team': home,
                        'away_team': away,
                        'home_odds': h,
                        'draw_odds': d,
                        'away_odds': a,
                        'timestamp': ts,
                        'commence_time': commence_time,
                        'league': league,
                    })

    return pd.DataFrame(rows)


def load_matches_csv(path: str = "/home/dev/jackpot/Matches_to_Predict/football_odds_table.csv") -> pd.DataFrame:
    """
    Load user-provided matches CSV and produce a synthetic odds long-format DataFrame with one "bookmaker" row
    per match (consensus table). This enables the feature function to run even without API snapshots.
    """
    df = pd.read_csv(path)
    # Split teams
    parts = df["Match"].str.split(" vs ", n=1, expand=True)
    df["home_team"] = parts[0].astype(str).str.strip().map(normalize_team_name)
    df["away_team"] = parts[1].astype(str).str.strip().map(normalize_team_name)

    # Parse date/time (assume current year)
    current_year = datetime.now().year
    df["date"] = pd.to_datetime(df["Date/Time"].astype(str) + f"/{current_year}", format="%d/%m, %H:%M/%Y", errors="coerce")

    # Build synthetic odds rows
    rows: List[dict] = []
    for _, r in df.iterrows():
        match_id = _hash_match(r['home_team'], r['away_team'], r['date'])
        try:
            h = float(r['1']); d = float(r['X']); a = float(r['2'])
        except Exception:
            continue
        rows.append({
            'match_id': match_id,
            'bookmaker': 'consensus_table',
            'home_team': r['home_team'],
            'away_team': r['away_team'],
            'home_odds': h,
            'draw_odds': d,
            'away_odds': a,
            'timestamp': pd.Timestamp.utcnow().tz_localize(None),
            'commence_time': r['date'],
            'league': r.get('League'),
        })

    return pd.DataFrame(rows)


def build_betting_odds_features_from_api(league: str = 'EPL') -> pd.DataFrame:
    """Training/Inference with API snapshots (supports movement/dispersion features)."""
    odds_raw = fetch_event_odds_rows(league)
    if odds_raw.empty:
        return pd.DataFrame()

    rows: List[dict] = []
    for match_id, grp in odds_raw.groupby('match_id'):
        feats = create_odds_features(grp, match_id)
        if feats:
            rows.append({
                'match_id': match_id,
                'home_team': grp['home_team'].iloc[0],
                'away_team': grp['away_team'].iloc[0],
                'league': grp['league'].iloc[0],
                **feats,
            })
    return pd.DataFrame(rows)


def build_betting_odds_features_from_csv(path: str = "/home/dev/jackpot/Matches_to_Predict/football_odds_table.csv") -> pd.DataFrame:
    """Training/Inference from local CSV (no movement or dispersion across books)."""
    odds_long = load_matches_csv(path)
    if odds_long.empty:
        return pd.DataFrame()

    rows: List[dict] = []
    for match_id, grp in odds_long.groupby('match_id'):
        feats = create_odds_features(grp, match_id)
        if feats:
            rows.append({
                'match_id': match_id,
                'home_team': grp['home_team'].iloc[0],
                'away_team': grp['away_team'].iloc[0],
                'league': grp.get('league', pd.Series([None])).iloc[0] if 'league' in grp.columns else None,
                **feats,
            })
    return pd.DataFrame(rows)


def save_features(df: pd.DataFrame, prefix: str = "odds_features") -> str:
    out_dir = os.path.join(PROJECT_ROOT, "Feature_Engineering", "outputs")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if df is not None and not df.empty:
        df.to_csv(out_path, index=False)
    return out_path


if __name__ == "__main__":
    # Usage patterns:
    # Training (historical/backtest): prefer API snapshots with true pre-kickoff timestamps
    # Inference (future matches): use the latest snapshot available or local CSV if API not available

    # Example 1: From API (supports line movement and dispersion)
    api_df = build_betting_odds_features_from_api(league='EPL')
    api_path = save_features(api_df, prefix="odds_features_api") if not api_df.empty else None
    if api_path:
        print(f"✅ Saved API-based odds features to: {api_path}")
    else:
        print("⚠️ No API-based odds features generated.")

    # Example 2: From local CSV (your Matches_to_Predict/football_odds_table.csv)
    csv_df = build_betting_odds_features_from_csv()
    csv_path = save_features(csv_df, prefix="odds_features_csv") if not csv_df.empty else None
    if csv_path:
        print(f"✅ Saved CSV-based odds features to: {csv_path}")
    else:
        print("⚠️ No CSV-based odds features generated.")
