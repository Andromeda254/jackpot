import os
import time
import argparse
import json
from datetime import datetime
from typing import Dict, List, Any

import pandas as pd
import numpy as np
import requests

MATCHES_PATH = os.path.join("Matches_to_Predict", "soccer_matches.csv")
OUT_PATH = os.path.join("Feature_Engineering", "outputs", "odds_api_features.csv")

SPORT_KEY_MAP = {
    # Top tiers only
    "Premier League - England": "soccer_epl",
    "LaLiga - Spain": "soccer_spain_la_liga",
    "Serie A - Italy": "soccer_italy_serie_a",
    "Bundesliga - Germany": "soccer_germany_bundesliga",
    "Ligue 1 - France": "soccer_france_ligue_one",
    "Liga Portugal - Portugal": "soccer_portugal_primeira_liga",
}

REGIONS = "all"
MARKETS = "h2h"
BOOKMAKERS = "bet365,pinnacle,williamhill,unibet,marathonbet,betfair,bwin,betvictor,10bet"
ODDS_FORMAT = "decimal"
DATE_FORMAT = "iso"


def implied_prob(odds: float) -> float:
    if odds and odds > 0:
        return 1.0 / odds
    return np.nan


def safe_div(a: float, b: float) -> float:
    if b is None or b == 0 or pd.isna(b):
        return np.nan
    return a / b


def entropy(probs: List[float]) -> float:
    p = np.array([x for x in probs if pd.notna(x)], dtype=float)
    if len(p) == 0:
        return np.nan
    p = p / p.sum() if p.sum() > 0 else p
    p = np.clip(p, 1e-12, 1.0)
    return float(-(p * np.log(p)).sum())


def normalize_name(name: str) -> str:
    n = (name or "").strip().lower()
    for a, b in [(". ", " "), (".", ""), ("&", " "), ("-", " ")]:
        n = n.replace(a, b)
    return n


ALIAS_MAP = {
    # Germany
    "m'gladbach": "borussia monchengladbach",
    "monchengladbach": "borussia monchengladbach",
    "ein frankfurt": "eintracht frankfurt",
    "fc koln": "fc koln",
    "koln": "fc koln",
    "bayern munich": "bayern munich",
    "hamburg": "hamburger sv",
    "st pauli": "fc st pauli",
    "leverkusen": "bayer leverkusen",
    "mainz": "mainz 05",
    "augsburg": "augsburg",
    "wolfsburg": "wolfsburg",
    "rb leipzig": "rb leipzig",
    "freiburg": "freiburg",
    "heidenheim": "heidenheim",
    "union berlin": "union berlin",
    "stuttgart": "stuttgart",
    "hoffenheim": "hoffenheim",
    # Spain
    "ath bilbao": "athletic bilbao",
    "vallecano": "rayo vallecano",
    "real madrid": "real madrid",
    "barcelona": "barcelona",
    "celta vigo": "celta vigo",
    "villarreal": "villarreal",
    "valencia": "valencia",
    "osasuna": "osasuna",
    "girona": "girona",
    "espanyol": "espanyol",
    "elche": "elche",
    # Italy
    "inter milano": "inter",
    "inter milan": "inter",
    "torino fc": "torino",
    "acf fiorentina": "fiorentina",
    "bologna fc": "bologna",
    "hellas verona": "hellas verona",
    "napoli": "napoli",
    "lazio": "lazio",
    "juventus": "juventus",
    "cagliari": "cagliari",
    "genoa": "genoa",
    # England
    "man utd": "manchester united",
    "manchester utd": "manchester united",
    "brighton": "brighton hove albion",
    "brighton and hove albion": "brighton hove albion",
    "manchester united": "manchester united",
    "tottenham hotspur": "tottenham",
    "everton": "everton",
    "tottenham": "tottenham",
    # France
    "angers": "angers",
    "rennes": "rennes",
    "lorient": "lorient",
    "nice": "nice",
    # Portugal
    "estrela amadora": "estrela amadora",
    "rio ave fc": "rio ave",
}


def alias(name: str) -> str:
    n = normalize_name(name)
    return ALIAS_MAP.get(n, n)


def token_set(name: str) -> set:
    return set(alias(name).split())


def jaccard(a: set, b: set) -> float:
    if not a or not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


def pick_event(events: List[Dict[str, Any]], home: str, away: str) -> Dict[str, Any] | None:
    h_set = token_set(home)
    a_set = token_set(away)
    best = None
    best_score = 0.0
    for ev in events:
        try:
            # Prefer Odds API home/away fields (v4)
            ev_home = ev.get("home_team") or ""
            ev_away = ev.get("away_team") or ""
            eh = token_set(ev_home)
            ea = token_set(ev_away)
            score = min(jaccard(h_set, eh), jaccard(a_set, ea))
            # Also consider swapped just in case
            score_swapped = min(jaccard(h_set, ea), jaccard(a_set, eh))
            score = max(score, score_swapped)
            if score > best_score:
                best_score = score
                best = ev
        except Exception:
            continue
    return best if best_score >= 0.4 else None


def compute_h2h_features(bookmakers: List[Dict[str, Any]]) -> Dict[str, Any]:
    rows = []
    for bm in bookmakers:
        mkts = bm.get("markets", [])
        for m in mkts:
            if m.get("key") != "h2h":
                continue
            outcomes = m.get("outcomes", [])
            label_map = {}
            for o in outcomes:
                label_map[o.get("name")] = o.get("price")
            home_odds = label_map.get("Home")
            draw_odds = label_map.get("Draw")
            away_odds = label_map.get("Away")
            if home_odds is None or draw_odds is None or away_odds is None:
                continue
            pH = implied_prob(home_odds)
            pD = implied_prob(draw_odds)
            pA = implied_prob(away_odds)
            over = (pH + pD + pA) - 1.0
            rows.append({
                "bookmaker": bm.get("title"),
                "home_odds": home_odds,
                "draw_odds": draw_odds,
                "away_odds": away_odds,
                "pH": pH,
                "pD": pD,
                "pA": pA,
                "overround": over,
            })
    if not rows:
        return {}
    df = pd.DataFrame(rows)
    agg = {
        "home_odds": ["mean", "min", "max"],
        "draw_odds": ["mean", "min", "max"],
        "away_odds": ["mean", "min", "max"],
        "pH": ["mean", "min", "max", "std"],
        "pD": ["mean", "min", "max", "std"],
        "pA": ["mean", "min", "max", "std"],
        "overround": ["mean", "min", "max"],
    }
    s = df.agg(agg)
    s = s.droplevel(0, axis=0).T if isinstance(s.index, pd.MultiIndex) else s
    out = {
        "cons_pH_mean": float(df["pH"].mean()),
        "cons_pD_mean": float(df["pD"].mean()),
        "cons_pA_mean": float(df["pA"].mean()),
        "cons_pH_std": float(df["pH"].std(ddof=0)) if len(df) > 1 else 0.0,
        "cons_pD_std": float(df["pD"].std(ddof=0)) if len(df) > 1 else 0.0,
        "cons_pA_std": float(df["pA"].std(ddof=0)) if len(df) > 1 else 0.0,
        "cons_overround_mean": float(df["overround"].mean()),
        "cons_overround_min": float(df["overround"].min()),
        "cons_overround_max": float(df["overround"].max()),
    }
    out["cons_entropy"] = entropy([out["cons_pH_mean"], out["cons_pD_mean"], out["cons_pA_mean"]])
    best_home = float(df["home_odds"].max())
    best_draw = float(df["draw_odds"].max())
    best_away = float(df["away_odds"].max())
    out["best_home_odds"] = best_home
    out["best_draw_odds"] = best_draw
    out["best_away_odds"] = best_away
    out["best_pH"] = implied_prob(best_home)
    out["best_pD"] = implied_prob(best_draw)
    out["best_pA"] = implied_prob(best_away)
    probs = np.array([out["cons_pH_mean"], out["cons_pD_mean"], out["cons_pA_mean"]])
    fav_idx = int(np.argmax(probs)) if np.isfinite(probs).all() else -1
    fav_labels = ["H", "D", "A"]
    out["fav_side"] = fav_labels[fav_idx] if 0 <= fav_idx < 3 else ""
    out["fav_prob"] = float(np.nanmax(probs)) if len(probs) == 3 else np.nan
    out["runner_prob"] = float(np.partition(probs, -2)[-2]) if len(probs) == 3 else np.nan
    out["prob_margin"] = float(out["fav_prob"] - out["runner_prob"]) if pd.notna(out.get("fav_prob")) and pd.notna(out.get("runner_prob")) else np.nan
    return out


def fetch_odds(api_key: str, sport_key: str) -> List[Dict[str, Any]]:
    url = f"https://api.the-odds-api.com/v4/sports/{sport_key}/odds"
    params = {
        "apiKey": api_key,
        "regions": REGIONS,
        "markets": MARKETS,
        "bookmakers": BOOKMAKERS,
        "oddsFormat": ODDS_FORMAT,
        "dateFormat": DATE_FORMAT,
    }
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    return r.json()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--poll-interval", type=int, default=0)
    parser.add_argument("--iterations", type=int, default=1)
    parser.add_argument(
        "--api-key",
        type=str,
        default=os.getenv("THE_ODDS_API_KEY", "413b6dc7af5a9391d334cfa7b218e7df"),
    )
    parser.add_argument("--matches-csv", type=str, default=MATCHES_PATH)
    parser.add_argument("--out", type=str, default=OUT_PATH)
    parser.add_argument("--debug-out", type=str, default=os.path.join("Feature_Engineering", "outputs", "odds_api_events_debug.csv"))
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    if not args.api_key:
        raise SystemExit("Missing The Odds API key. Provide --api-key or set THE_ODDS_API_KEY environment variable.")

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    matches = pd.read_csv(args.matches_csv)
    matches = matches.rename(columns={"Home_Team": "HomeTeam", "Away_Team": "AwayTeam", "League": "League"})

    for it in range(args.iterations):
        ts = datetime.utcnow().isoformat()
        out_rows = []
        debug_rows = []
        leagues = matches["League"].dropna().unique().tolist()
        league_events: Dict[str, List[Dict[str, Any]]] = {}
        for lg in leagues:
            sport_key = SPORT_KEY_MAP.get(lg)
            if not sport_key:
                if args.verbose:
                    print(f"[warn] No sport key mapping for league: {lg}")
                continue
            try:
                evs = fetch_odds(args.api_key, sport_key)
                league_events[lg] = evs
                # accumulate debug info
                for ev in evs:
                    # Count bookmakers and aggregate market keys
                    bms = ev.get("bookmakers", [])
                    bm_cnt = len(bms)
                    keys = []
                    h2h_books = 0
                    for bm in bms:
                        for m in bm.get("markets", []):
                            k = m.get("key", "")
                            keys.append(k)
                            if k == "h2h" and m.get("outcomes"):
                                h2h_books += 1
                    mk = ",".join(sorted(set(keys)))
                    debug_rows.append({
                        "timestamp": ts,
                        "league": lg,
                        "home_team": ev.get("home_team"),
                        "away_team": ev.get("away_team"),
                        "commence_time": ev.get("commence_time"),
                        "bookmaker_count": bm_cnt,
                        "markets": mk,
                        "h2h_bookmakers": h2h_books,
                    })
            except Exception:
                if args.verbose:
                    print(f"[warn] Failed to fetch odds for {lg} ({sport_key})")
                league_events[lg] = []
        for _, row in matches.iterrows():
            lg = row.get("League", "")
            home = row.get("HomeTeam", "")
            away = row.get("AwayTeam", "")
            events = league_events.get(lg, [])
            ev = pick_event(events, home, away)
            if not ev:
                if args.verbose:
                    print(f"[info] No match found for {lg}: {home} vs {away}")
                continue
            features = compute_h2h_features(ev.get("bookmakers", []))
            if not features:
                if args.verbose:
                    print(f"[info] No H2H market for {lg}: {home} vs {away}")
                continue
            rec = {
                "timestamp": ts,
                "league": lg,
                "home_team": row.get("HomeTeam"),
                "away_team": row.get("AwayTeam"),
            }
            rec.update(features)
            out_rows.append(rec)
        df_out = pd.DataFrame(out_rows)
        df_debug = pd.DataFrame(debug_rows)
        # Ensure file exists even if no rows fetched, to make downstream steps predictable
        if os.path.exists(args.out):
            if not df_out.empty:
                df_prev = pd.read_csv(args.out)
                df_cat = pd.concat([df_prev, df_out], ignore_index=True)
                df_cat.to_csv(args.out, index=False)
            else:
                # keep existing file
                pass
        else:
            # Write new file (possibly empty with headers)
            if df_out.empty:
                cols = [
                    "timestamp","league","home_team","away_team",
                    "cons_pH_mean","cons_pD_mean","cons_pA_mean",
                    "cons_pH_std","cons_pD_std","cons_pA_std",
                    "cons_overround_mean","cons_overround_min","cons_overround_max",
                    "cons_entropy","best_home_odds","best_draw_odds","best_away_odds",
                    "best_pH","best_pD","best_pA","fav_side","fav_prob","runner_prob","prob_margin"
                ]
                pd.DataFrame(columns=cols).to_csv(args.out, index=False)
            else:
                df_out.to_csv(args.out, index=False)
        # Write/append debug events file
        if os.path.exists(args.debug_out):
            if not df_debug.empty:
                prev = pd.read_csv(args.debug_out)
                pd.concat([prev, df_debug], ignore_index=True).to_csv(args.debug_out, index=False)
        else:
            if df_debug.empty:
                pd.DataFrame(columns=["timestamp","league","home_team","away_team","commence_time","markets"]).to_csv(args.debug_out, index=False)
            else:
                df_debug.to_csv(args.debug_out, index=False)
        if args.iterations > 1 and it < args.iterations - 1 and args.poll_interval > 0:
            time.sleep(args.poll_interval)


if __name__ == "__main__":
    main()
