import os
import sys
from datetime import datetime
from typing import Dict, List

import numpy as np
import pandas as pd

# Project paths
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PIPELINE_DIR = os.path.join(PROJECT_ROOT, "Data CollectionStrategy")
if PIPELINE_DIR not in sys.path:
    sys.path.insert(0, PIPELINE_DIR)

# Pipeline and normalization
from data_collection_pipeline import DataCollector
from Feature_Engineering.build_advanced_features import normalize_team_name

# ---------------------------------------------------------------------------------
# CSV loader for target matches (Matches_to_Predict/football_odds_table.csv)
# ---------------------------------------------------------------------------------

def load_target_matches_csv(path: str = "/home/dev/jackpot/Matches_to_Predict/football_odds_table.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    # Split "Match" => home vs away
    teams = df["Match"].str.split(" vs ", n=1, expand=True)
    df["home_team"] = teams[0].astype(str).str.strip().map(normalize_team_name)
    df["away_team"] = teams[1].astype(str).str.strip().map(normalize_team_name)

    # Parse Date/Time (assume current year)
    current_year = datetime.now().year
    df["date"] = pd.to_datetime(df["Date/Time"].astype(str) + f"/{current_year}",
                                 format="%d/%m, %H:%M/%Y", errors="coerce")
    return df[["League", "home_team", "away_team", "date"]]


# ---------------------------------------------------------------------------------
# Build historical team results with xG/xGA from SportMonks via pipeline
# ---------------------------------------------------------------------------------

def build_team_results_from_sportmonks(collector: DataCollector, league: str = "EPL") -> pd.DataFrame:
    """
    Returns a per-team per-match DataFrame with required columns for form features:
    ['date','team','opponent','goals_scored','goals_conceded','result','winner','xG','xGA']
    """
    fixtures = collector.get_sportmonks_fixtures(league=league, include_stats=True)
    if fixtures is None:
        return pd.DataFrame()

    if isinstance(fixtures, list):
        raw = fixtures
    elif isinstance(fixtures, pd.DataFrame):
        raw = fixtures.to_dict("records")
    else:
        return pd.DataFrame()

    rows: List[dict] = []

    def stat_value(stats_list: List[dict], key: str):
        for item in stats_list or []:
            if item.get("type") == key:
                val = item.get("value")
                if isinstance(val, str):
                    v = val.replace("%", "").strip()
                else:
                    v = val
                try:
                    return float(v)
                except Exception:
                    return None
        return None

    for fx in raw:
        fixture_info = fx.get("fixture", {}) or fx.get("fixture_info", {})
        date = pd.to_datetime(fixture_info.get("date"))

        teams = fx.get("teams", {})
        home_team = normalize_team_name(teams.get("home", {}).get("name"))
        away_team = normalize_team_name(teams.get("away", {}).get("name"))
        if not home_team or not away_team:
            continue

        goals = fx.get("goals", {})
        hg = goals.get("home", None)
        ag = goals.get("away", None)

        # Determine winner/result label
        if hg is None or ag is None:
            result = None
            winner = None
        else:
            if hg > ag:
                result = 'H'; winner = home_team
            elif hg < ag:
                result = 'A'; winner = away_team
            else:
                result = 'D'; winner = None

        stats_list = fx.get("statistics", []) or []
        home_stats = stats_list[0].get("statistics", []) if len(stats_list) > 0 else []
        away_stats = stats_list[1].get("statistics", []) if len(stats_list) > 1 else []

        # xG may not be present in all plans; leave None if missing
        hxg = stat_value(home_stats, "Expected goals (xG)")
        axg = stat_value(away_stats, "Expected goals (xG)")

        # Build per-team rows
        rows.append({
            "date": date,
            "team": home_team,
            "opponent": away_team,
            "goals_scored": hg,
            "goals_conceded": ag,
            "result": result,
            "winner": winner,
            "xG": hxg,
            "xGA": axg,
        })
        rows.append({
            "date": date,
            "team": away_team,
            "opponent": home_team,
            "goals_scored": ag,
            "goals_conceded": hg,
            "result": result,
            "winner": winner,
            "xG": axg,
            "xGA": hxg,
        })

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    # Sort for rolling/last-N operations
    return df.sort_values(["team", "date"]).reset_index(drop=True)


# ---------------------------------------------------------------------------------
# Form feature helpers (pure, leakage-safe when given history < match date)
# ---------------------------------------------------------------------------------

def _calculate_points(matches: pd.DataFrame, team: str) -> int:
    pts = 0
    for _, m in matches.iterrows():
        if m.get('winner') == team:
            pts += 3
        elif m.get('result') == 'D':
            pts += 1
    return int(pts)


def _count_wins(matches: pd.DataFrame, team: str) -> int:
    return int(((matches['winner'] == team)).sum())


def _count_draws(matches: pd.DataFrame) -> int:
    return int((matches['result'] == 'D').sum())


def _count_losses(matches: pd.DataFrame, team: str) -> int:
    return int(((matches['result'] != 'D') & (matches['winner'] != team)).sum())


def _count_clean_sheets(matches: pd.DataFrame, team: str) -> int:
    # clean sheet => goals_conceded == 0 for that team rows
    return int((matches['team'] == team).where(True, True) and (matches['goals_conceded'] == 0).sum())


def _count_failed_to_score(matches: pd.DataFrame) -> int:
    return int((matches['goals_scored'] == 0).sum())


def _trend(points_series: pd.Series) -> float:
    # Simple linear trend over index (0..n-1) using least squares
    y = points_series.fillna(0).astype(float).values
    n = len(y)
    if n < 2:
        return 0.0
    x = np.arange(n)
    # slope = cov(x,y)/var(x)
    denom = (x - x.mean()).var()
    if denom == 0:
        return 0.0
    slope = ((x - x.mean()) * (y - y.mean())).sum() / (n * denom)
    return float(slope)


def _points_per_match(matches: pd.DataFrame, team: str) -> pd.Series:
    pts = []
    for _, m in matches.iterrows():
        if m.get('winner') == team:
            pts.append(3)
        elif m.get('result') == 'D':
            pts.append(1)
        else:
            pts.append(0)
    return pd.Series(pts, index=matches.index)


# ---------------------------------------------------------------------------------
# Build form features per target match (home/away prefixes), leakage-safe
# ---------------------------------------------------------------------------------

def build_form_features_for_targets(team_results_df: pd.DataFrame, targets_df: pd.DataFrame, n_matches: int = 5) -> pd.DataFrame:
    rows: List[dict] = []

    for _, m in targets_df.iterrows():
        match_date = m['date']
        home = m['home_team']
        away = m['away_team']

        # History strictly before match date (leakage prevention)
        hist = team_results_df[team_results_df['date'] < match_date]
        home_hist = hist[hist['team'] == home].tail(n_matches)
        away_hist = hist[hist['team'] == away].tail(n_matches)

        if home_hist.empty or away_hist.empty:
            # Skip or fill with NaNs; choosing skip for cleaner training set
            continue

        # Compute per-team blocks
        home_pts = _calculate_points(home_hist, home)
        away_pts = _calculate_points(away_hist, away)

        home_ppm = _points_per_match(home_hist, home)
        away_ppm = _points_per_match(away_hist, away)

        features = {
            # Identity
            'league': m['League'],
            'match_date': match_date,
            'home_team': home,
            'away_team': away,

            # Aggregate form (points and goals)
            'home_form_points': home_pts,
            'away_form_points': away_pts,
            'home_form_goals_scored': float(home_hist['goals_scored'].mean()),
            'home_form_goals_conceded': float(home_hist['goals_conceded'].mean()),
            'away_form_goals_scored': float(away_hist['goals_scored'].mean()),
            'away_form_goals_conceded': float(away_hist['goals_conceded'].mean()),

            # xG form
            'home_form_xG': float(home_hist['xG'].mean()) if 'xG' in home_hist else np.nan,
            'home_form_xGA': float(home_hist['xGA'].mean()) if 'xGA' in home_hist else np.nan,
            'away_form_xG': float(away_hist['xG'].mean()) if 'xG' in away_hist else np.nan,
            'away_form_xGA': float(away_hist['xGA'].mean()) if 'xGA' in away_hist else np.nan,

            # Trend (slope of points per match)
            'home_form_trend': _trend(home_ppm),
            'away_form_trend': _trend(away_ppm),

            # W/D/L counts
            f'home_wins_last_{n_matches}': _count_wins(home_hist, home),
            f'home_draws_last_{n_matches}': _count_draws(home_hist),
            f'home_losses_last_{n_matches}': _count_losses(home_hist, home),
            f'away_wins_last_{n_matches}': _count_wins(away_hist, away),
            f'away_draws_last_{n_matches}': _count_draws(away_hist),
            f'away_losses_last_{n_matches}': _count_losses(away_hist, away),

            # Clean sheets and failed to score
            f'home_clean_sheets_last_{n_matches}': int((home_hist['goals_conceded'] == 0).sum()),
            f'away_clean_sheets_last_{n_matches}': int((away_hist['goals_conceded'] == 0).sum()),
            f'home_failed_to_score_last_{n_matches}': int((home_hist['goals_scored'] == 0).sum()),
            f'away_failed_to_score_last_{n_matches}': int((away_hist['goals_scored'] == 0).sum()),
        }

        rows.append(features)

    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------
# Orchestration: build everything end-to-end and save
# ---------------------------------------------------------------------------------

def generate_form_features(league: str = "EPL", n_matches: int = 5) -> pd.DataFrame:
    collector = DataCollector()
    team_results_df = build_team_results_from_sportmonks(collector, league=league)
    if team_results_df.empty:
        return pd.DataFrame()

    targets_df = load_target_matches_csv()
    return build_form_features_for_targets(team_results_df, targets_df, n_matches=n_matches)


# ---------------------------------------------------------------------------------
# Multi-window variants with cached per-team rolling series
# ---------------------------------------------------------------------------------

def _prepare_team_rolling_cache(team_results_df: pd.DataFrame, windows: List[int]) -> pd.DataFrame:
    """
    Precompute rolling aggregates per team for the given windows to avoid recomputation
    for each target match. Returns a DataFrame with one row per team per past match date,
    including columns for each window with suffixes like w3_, w5_, w10_.
    """
    df = team_results_df.copy()
    df = df.sort_values(["team", "date"]).reset_index(drop=True)

    # Binary indicators for wins/draws/losses from the team perspective
    df["win_flag"] = (df["winner"] == df["team"]).astype(int)
    df["draw_flag"] = (df["result"] == "D").astype(int)
    df["loss_flag"] = ((df["result"] != "D") & (df["winner"] != df["team"]).astype(bool)).astype(int)
    df["cs_flag"] = (df["goals_conceded"] == 0).astype(int)
    df["fts_flag"] = (df["goals_scored"] == 0).astype(int)
    # Points per match
    df["ppm"] = df["win_flag"] * 3 + df["draw_flag"] * 1

    def rolling_trend(s: pd.Series, window: int) -> pd.Series:
        # slope via least squares over a moving window
        def slope(x):
            y = pd.Series(x).fillna(0).values
            n = len(y)
            if n < 2:
                return 0.0
            idx = np.arange(n)
            denom = (idx - idx.mean()).var()
            if denom == 0:
                return 0.0
            return float(((idx - idx.mean()) * (y - y.mean())).sum() / (n * denom))
        return s.rolling(window, min_periods=1).apply(lambda v: slope(v), raw=False)

    # Compute per-team rolling features for each window
    out_frames = []
    for team, g in df.groupby("team", sort=False):
        g = g.copy()
        for w in windows:
            prefix = f"w{w}_"
            # Means
            g[f"{prefix}form_goals_scored"] = g["goals_scored"].rolling(w, min_periods=1).mean()
            g[f"{prefix}form_goals_conceded"] = g["goals_conceded"].rolling(w, min_periods=1).mean()
            if "xG" in g and "xGA" in g:
                g[f"{prefix}form_xG"] = g["xG"].rolling(w, min_periods=1).mean()
                g[f"{prefix}form_xGA"] = g["xGA"].rolling(w, min_periods=1).mean()
            else:
                g[f"{prefix}form_xG"] = np.nan
                g[f"{prefix}form_xGA"] = np.nan
            # Sums / counts
            g[f"{prefix}form_points"] = g["ppm"].rolling(w, min_periods=1).sum()
            g[f"{prefix}wins_last"] = g["win_flag"].rolling(w, min_periods=1).sum()
            g[f"{prefix}draws_last"] = g["draw_flag"].rolling(w, min_periods=1).sum()
            g[f"{prefix}losses_last"] = g["loss_flag"].rolling(w, min_periods=1).sum()
            g[f"{prefix}clean_sheets_last"] = g["cs_flag"].rolling(w, min_periods=1).sum()
            g[f"{prefix}failed_to_score_last"] = g["fts_flag"].rolling(w, min_periods=1).sum()
            # Trend of points per match
            g[f"{prefix}form_trend"] = rolling_trend(g["ppm"], w)
        out_frames.append(g[["team", "date"] + [c for c in g.columns if c.startswith("w")]])
    cached = pd.concat(out_frames, ignore_index=True).sort_values(["team", "date"]).reset_index(drop=True)
    return cached


def _latest_before(cached_df: pd.DataFrame, team: str, date: pd.Timestamp) -> pd.Series:
    """Return the last cached row for team strictly before date; empty Series if none."""
    sub = cached_df[(cached_df["team"] == team) & (cached_df["date"] < date)]
    if sub.empty:
        return pd.Series(dtype=float)
    return sub.iloc[-1]


def build_multiwindow_form_features_for_targets(team_results_df: pd.DataFrame,
                                                targets_df: pd.DataFrame,
                                                windows: List[int] = [3, 5, 10]) -> pd.DataFrame:
    # Cache rolling features per team for all windows
    cache = _prepare_team_rolling_cache(team_results_df, windows)

    rows: List[dict] = []
    for _, m in targets_df.iterrows():
        match_date = m["date"]
        home = m["home_team"]
        away = m["away_team"]

        h_row = _latest_before(cache, home, match_date)
        a_row = _latest_before(cache, away, match_date)
        if h_row.empty or a_row.empty:
            continue

        out = {
            "league": m["League"],
            "match_date": match_date,
            "home_team": home,
            "away_team": away,
        }
        # For each window, copy features with home_/away_ prefixes
        for w in windows:
            prefix = f"w{w}_"
            # keys expected from cache
            keys = [
                f"{prefix}form_points",
                f"{prefix}form_goals_scored",
                f"{prefix}form_goals_conceded",
                f"{prefix}form_xG",
                f"{prefix}form_xGA",
                f"{prefix}form_trend",
                f"{prefix}wins_last",
                f"{prefix}draws_last",
                f"{prefix}losses_last",
                f"{prefix}clean_sheets_last",
                f"{prefix}failed_to_score_last",
            ]
            for k in keys:
                if k in h_row:
                    out[f"home_{k}"] = float(h_row[k]) if pd.notnull(h_row[k]) else np.nan
                if k in a_row:
                    out[f"away_{k}"] = float(a_row[k]) if pd.notnull(a_row[k]) else np.nan

        rows.append(out)

    return pd.DataFrame(rows)


def generate_multiwindow_form_features(league: str = "EPL", windows: List[int] = [3, 5, 10]) -> pd.DataFrame:
    collector = DataCollector()
    team_results_df = build_team_results_from_sportmonks(collector, league=league)
    if team_results_df.empty:
        return pd.DataFrame()

    targets_df = load_target_matches_csv()
    return build_multiwindow_form_features_for_targets(team_results_df, targets_df, windows=windows)


def save_features(df: pd.DataFrame, prefix: str = "form_features") -> str:
    out_dir = os.path.join(PROJECT_ROOT, "Feature_Engineering", "outputs")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if df is not None and not df.empty:
        df.to_csv(out_path, index=False)
    return out_path


if __name__ == "__main__":
    # Single-window run
    df_single = generate_form_features(league="EPL", n_matches=5)
    path_single = save_features(df_single, prefix="form_features_w5")
    if df_single is not None and not df_single.empty:
        print(f"✅ Saved single-window form features to: {path_single}")
    else:
        print("⚠️ No single-window form features generated.")

    # Multi-window run with caching
    df_multi = generate_multiwindow_form_features(league="EPL", windows=[3, 5, 10])
    path_multi = save_features(df_multi, prefix="form_features_multi")
    if df_multi is not None and not df_multi.empty:
        print(f"✅ Saved multi-window form features to: {path_multi}")
    else:
        print("⚠️ No multi-window form features generated.")
