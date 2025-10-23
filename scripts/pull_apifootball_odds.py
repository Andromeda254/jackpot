import os
import time
import argparse
from datetime import datetime
from typing import Dict, Any, List, Optional

import pandas as pd
import numpy as np
import requests

MATCHES_PATH = os.path.join("Matches_to_Predict", "soccer_matches.csv")
OUT_PATH = os.path.join("Feature_Engineering", "outputs", "odds_apifootball_features.csv")
DEBUG_PATH = os.path.join("Feature_Engineering", "outputs", "odds_apifootball_events_debug.csv")

API_BASE = "https://v3.football.api-sports.io"

# Map user's league strings to API-Football league IDs (top 5 + Portugal)
LEAGUE_ID_MAP: Dict[str, int] = {
    "Premier League - England": 39,
    "LaLiga - Spain": 140,
    "Serie A - Italy": 135,
    "Bundesliga - Germany": 78,
    "Ligue 1 - France": 61,
    "Liga Portugal - Portugal": 94,
}

# Expected output columns (align to odds_api_features.csv schema)
FEATURE_COLS = [
    "timestamp","league","home_team","away_team",
    "cons_pH_mean","cons_pD_mean","cons_pA_mean",
    "cons_pH_std","cons_pD_std","cons_pA_std",
    "cons_overround_mean","cons_overround_min","cons_overround_max",
    "cons_entropy","best_home_odds","best_draw_odds","best_away_odds",
    "best_pH","best_pD","best_pA","fav_side","fav_prob","runner_prob","prob_margin"
]

ALIASES = {
    # England
    "man utd": "manchester united",
    "manchester utd": "manchester united",
    "brighton": "brighton hove albion",
    "brighton and hove albion": "brighton hove albion",
    "tottenham hotspur": "tottenham",
    # Italy
    "inter milano": "inter",
    "acf fiorentina": "fiorentina",
    "bologna fc": "bologna",
    "torino fc": "torino",
    # Spain
    "ath bilbao": "athletic bilbao",
    "celta vigo": "celta vigo",
    # Portugal
    "rio ave fc": "rio ave",
}


def norm_name(s: str) -> str:
    if s is None:
        return ""
    n = s.strip().lower()
    for a, b in [(". ", " "), (".", ""), ("&", " "), ("-", " ")]:
        n = n.replace(a, b)
    return ALIASES.get(n, n)


def implied_prob(od: Optional[float]) -> float:
    if od is None:
        return np.nan
    try:
        if float(od) > 0:
            return 1.0 / float(od)
    except Exception:
        pass
    return np.nan


def entropy(vals: List[float]) -> float:
    p = np.array([v for v in vals if pd.notna(v)], dtype=float)
    if p.size == 0:
        return np.nan
    s = p.sum()
    if s <= 0:
        return np.nan
    p = np.clip(p / s, 1e-12, 1.0)
    return float(-(p * np.log(p)).sum())


def api_headers(api_key: str) -> Dict[str, str]:
    return {
        "x-rapidapi-key": api_key,
        "x-rapidapi-host": "v3.football.api-sports.io",
    }


def parse_date_with_current_year(dmy: str) -> Optional[str]:
    # Input like '25/10', return 'YYYY-10-25' using current year
    if not isinstance(dmy, str):
        return None
    dmy = dmy.strip()
    parts = dmy.split("/")
    if len(parts) != 2:
        return None
    day, month = parts
    year = datetime.utcnow().year
    try:
        dt = datetime(year=year, month=int(month), day=int(day))
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return None


def find_fixture_id(session: requests.Session, api_key: str, league: str, date_iso: str, home: str, away: str) -> Optional[int]:
    league_id = LEAGUE_ID_MAP.get(league)
    if not league_id or not date_iso:
        return None
    url = f"{API_BASE}/fixtures"
    params = {"league": league_id, "date": date_iso, "timezone": "UTC"}
    r = session.get(url, headers=api_headers(api_key), params=params, timeout=20)
    r.raise_for_status()
    data = r.json()
    best_id = None
    best_score = 0.0
    target_h = set(norm_name(home).split())
    target_a = set(norm_name(away).split())
    for item in data.get("response", []):
        teams = item.get("teams", {})
        hname = teams.get("home", {}).get("name", "")
        aname = teams.get("away", {}).get("name", "")
        hs = set(norm_name(hname).split())
        as_ = set(norm_name(aname).split())
        # jaccard on both sides, consider swapped
        def j(a: set, b: set) -> float:
            if not a or not b:
                return 0.0
            return len(a & b) / len(a | b)
        score = min(j(target_h, hs), j(target_a, as_))
        score_swapped = min(j(target_h, as_), j(target_a, hs))
        score = max(score, score_swapped)
        if score > best_score:
            best_score = score
            best_id = item.get("fixture", {}).get("id")
    if best_score >= 0.4:
        return best_id
    return None


def fetch_odds_for_fixture(session: requests.Session, api_key: str, fixture_id: int) -> List[Dict[str, Any]]:
    url = f"{API_BASE}/odds"
    params = {"fixture": fixture_id}
    r = session.get(url, headers=api_headers(api_key), params=params, timeout=25)
    r.raise_for_status()
    return r.json().get("response", [])


def extract_h2h_from_odds(odds_response: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return list of per-bookmaker dicts with home/draw/away odds if present."""
    out = []
    for resp in odds_response:
        for book in resp.get("bookmakers", []):
            book_name = book.get("name") or book.get("id")
            for bet in book.get("bets", []):
                # Match Winner market labels differ; check common names
                label = (bet.get("name") or bet.get("label_name") or "").strip().lower()
                if label in ("match winner", "1x2", "winner", "win-draw-win"):
                    vals = bet.get("values", [])
                    names = { (v.get("value") or "").strip().lower(): v for v in vals }
                    def get_price(key: str) -> Optional[float]:
                        v = names.get(key)
                        if not v:
                            return None
                        try:
                            return float(v.get("odd"))
                        except Exception:
                            return None
                    home_odds = get_price("home")
                    draw_odds = get_price("draw")
                    away_odds = get_price("away")
                    if home_odds and draw_odds and away_odds:
                        out.append({
                            "bookmaker": str(book_name),
                            "home_odds": home_odds,
                            "draw_odds": draw_odds,
                            "away_odds": away_odds,
                        })
    return out


def aggregate_h2h(panel: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not panel:
        return None
    df = pd.DataFrame(panel)
    pH = df["home_odds"].apply(implied_prob)
    pD = df["draw_odds"].apply(implied_prob)
    pA = df["away_odds"].apply(implied_prob)
    over = pH + pD + pA - 1.0
    cons = {
        "cons_pH_mean": float(pH.mean()),
        "cons_pD_mean": float(pD.mean()),
        "cons_pA_mean": float(pA.mean()),
        "cons_pH_std": float(pH.std(ddof=0)) if len(df) > 1 else 0.0,
        "cons_pD_std": float(pD.std(ddof=0)) if len(df) > 1 else 0.0,
        "cons_pA_std": float(pA.std(ddof=0)) if len(df) > 1 else 0.0,
        "cons_overround_mean": float(over.mean()),
        "cons_overround_min": float(over.min()),
        "cons_overround_max": float(over.max()),
    }
    cons["cons_entropy"] = entropy([cons["cons_pH_mean"], cons["cons_pD_mean"], cons["cons_pA_mean"]])
    best_home = float(df["home_odds"].max())
    best_draw = float(df["draw_odds"].max())
    best_away = float(df["away_odds"].max())
    cons.update({
        "best_home_odds": best_home,
        "best_draw_odds": best_draw,
        "best_away_odds": best_away,
        "best_pH": implied_prob(best_home),
        "best_pD": implied_prob(best_draw),
        "best_pA": implied_prob(best_away),
    })
    probs = np.array([cons["cons_pH_mean"], cons["cons_pD_mean"], cons["cons_pA_mean"]])
    if np.isfinite(probs).all():
        fav_idx = int(np.argmax(probs))
        fav_labels = ["H", "D", "A"]
        cons["fav_side"] = fav_labels[fav_idx]
        fav = float(probs[fav_idx])
        runner = float(np.partition(probs, -2)[-2])
        cons["fav_prob"] = fav
        cons["runner_prob"] = runner
        cons["prob_margin"] = fav - runner
    else:
        cons["fav_side"] = ""
        cons["fav_prob"] = np.nan
        cons["runner_prob"] = np.nan
        cons["prob_margin"] = np.nan
    return cons


def ensure_file(path: str, cols: List[str]) -> None:
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    if not os.path.exists(path):
        pd.DataFrame(columns=cols).to_csv(path, index=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--matches-csv", default=MATCHES_PATH)
    parser.add_argument("--out", default=OUT_PATH)
    parser.add_argument("--debug-out", default=DEBUG_PATH)
    parser.add_argument("--api-key", default=os.getenv("API_FOOTBALL_KEY", ""))
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    # Try to read key from data_collection_pipeline.py env if not provided
    if not args.api_key:
        # fallback to the hardcoded key in pipeline (user configured). Not importing to avoid side effects.
        args.api_key = "c5f0ae1a80bb3a48c0ee5f544ddd4d70"

    if not args.api_key:
        raise SystemExit("Missing API-Football key. Provide --api-key or set API_FOOTBALL_KEY env.")

    ensure_file(args.out, FEATURE_COLS)
    ensure_file(args.debug_out, ["timestamp","league","home_team","away_team","date","fixture_id","bookmakers","has_h2h"]) 

    matches = pd.read_csv(args.matches_csv)
    matches = matches.rename(columns={"Home_Team": "HomeTeam", "Away_Team": "AwayTeam"})

    session = requests.Session()

    ts = datetime.utcnow().isoformat()
    out_rows = []
    dbg_rows = []

    for _, row in matches.iterrows():
        league = str(row.get("League", ""))
        home = str(row.get("HomeTeam", ""))
        away = str(row.get("AwayTeam", ""))
        date_iso = parse_date_with_current_year(str(row.get("Date", "")))
        if args.verbose:
            print(f"[info] Resolving fixture for {league}: {home} vs {away} on {date_iso}")
        try:
            fix_id = find_fixture_id(session, args.api_key, league, date_iso, home, away)
        except Exception as e:
            if args.verbose:
                print(f"[warn] fixtures query failed for {league}: {home} vs {away}: {e}")
            fix_id = None
        if not fix_id:
            dbg_rows.append({
                "timestamp": ts,
                "league": league,
                "home_team": home,
                "away_team": away,
                "date": date_iso,
                "fixture_id": "",
                "bookmakers": 0,
                "has_h2h": 0,
            })
            continue
        if args.verbose:
            print(f"[info] Fixture resolved id={fix_id}")
        try:
            odds_resp = fetch_odds_for_fixture(session, args.api_key, fix_id)
        except Exception as e:
            if args.verbose:
                print(f"[warn] odds query failed for fixture {fix_id}: {e}")
            odds_resp = []
        # Count bookmakers and presence of H2H
        bm_count = 0
        has_h2h = 0
        panel = []
        for item in odds_resp:
            bks = item.get("bookmakers", [])
            bm_count += len(bks)
            ex = extract_h2h_from_odds([item])
            if ex:
                has_h2h = 1
                panel.extend(ex)
        dbg_rows.append({
            "timestamp": ts,
            "league": league,
            "home_team": home,
            "away_team": away,
            "date": date_iso,
            "fixture_id": fix_id,
            "bookmakers": bm_count,
            "has_h2h": has_h2h,
        })
        if not panel:
            continue
        cons = aggregate_h2h(panel)
        if not cons:
            continue
        rec = {"timestamp": ts, "league": league, "home_team": home, "away_team": away}
        rec.update(cons)
        out_rows.append(rec)
        # be nice to API
        time.sleep(0.25)

    # Append results
    if out_rows:
        df_out = pd.DataFrame(out_rows)
        # Ensure all expected cols are present
        for c in FEATURE_COLS:
            if c not in df_out.columns:
                df_out[c] = np.nan
        df_out = df_out[FEATURE_COLS]
        prev = pd.read_csv(args.out)
        pd.concat([prev, df_out], ignore_index=True).to_csv(args.out, index=False)

    # Append debug
    if dbg_rows:
        df_dbg = pd.DataFrame(dbg_rows)
        prev = pd.read_csv(args.debug_out)
        pd.concat([prev, df_dbg], ignore_index=True).to_csv(args.debug_out, index=False)

    # Simple test report
    found = len(out_rows)
    print(f"[report] API-Football H2H features rows: {found}")
    missing = matches.shape[0] - found
    print(f"[report] Missing rows: {missing}")
    if found:
        print("[report] Sample columns present:", ", ".join(FEATURE_COLS[:8]), "...")


if __name__ == "__main__":
    main()
