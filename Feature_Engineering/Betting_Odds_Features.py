import numpy as np
import pandas as pd


def _winsorize(series: pd.Series, lower_q: float = 0.05, upper_q: float = 0.95) -> pd.Series:
    """
    Simple winsorization to handle outliers across bookmakers.
    """
    s = pd.to_numeric(series, errors="coerce").dropna()
    if s.empty:
        return series
    lo = s.quantile(lower_q)
    hi = s.quantile(upper_q)
    return series.clip(lower=lo, upper=hi)


def _implied_probs_from_odds(home_odds: float, draw_odds: float, away_odds: float):
    hp = 1.0 / float(home_odds)
    dp = 1.0 / float(draw_odds)
    ap = 1.0 / float(away_odds)
    return hp, dp, ap


def _normalize_probs(hp: float, dp: float, ap: float):
    total = hp + dp + ap
    if not np.isfinite(total) or total <= 0:
        return None, None, None, None
    return hp / total, dp / total, ap / total, total


def create_odds_features(odds_df, match_id):
    """
    Compute robust odds features for a single match_id across bookmakers and timestamps.
    Expects columns: ['match_id','bookmaker','home_odds','draw_odds','away_odds']
    Optional columns for leakage-safe and movement features: ['timestamp','commence_time']
    """
    match_odds = odds_df[odds_df['match_id'] == match_id].copy()
    if match_odds.empty:
        return {}

    # Ensure numeric
    for c in ['home_odds', 'draw_odds', 'away_odds']:
        match_odds[c] = pd.to_numeric(match_odds[c], errors='coerce')

    # Filter to pre-kickoff data if timestamps exist
    if 'timestamp' in match_odds.columns and 'commence_time' in match_odds.columns:
        mask = match_odds['timestamp'] <= match_odds['commence_time']
        match_odds = match_odds[mask]
        if match_odds.empty:
            return {}

    # Keep opening (earliest) and closing (latest) per bookmaker for movement features
    opening = None
    closing = None
    if 'timestamp' in match_odds.columns:
        opening = (
            match_odds.sort_values('timestamp')
            .groupby('bookmaker', as_index=False)
            .first()
        )
        closing = (
            match_odds.sort_values('timestamp')
            .groupby('bookmaker', as_index=False)
            .last()
        )
    else:
        # Fallback: treat full set as "closing"
        closing = match_odds.copy()

    # Outlier handling: winsorize odds across bookmakers for closing snapshot
    for c in ['home_odds', 'draw_odds', 'away_odds']:
        if c in closing.columns:
            closing[c] = _winsorize(closing[c])

    # Simple average across bookmakers (closing)
    avg_home_odds = closing['home_odds'].mean()
    avg_draw_odds = closing['draw_odds'].mean()
    avg_away_odds = closing['away_odds'].mean()

    # Sharp-weighted average (assign higher weights to sharp books)
    # Customize this mapping as needed
    sharp_weights = {
        'pinnacle': 1.0,
        'pinn': 1.0,
        'betfair': 0.8,
        'bet365': 0.7,
        'williamhill': 0.6,
        'unibet': 0.6,
    }
    def _weight_for_book(book):
        b = str(book).lower()
        for k, w in sharp_weights.items():
            if k in b:
                return w
        return 0.5  # default weight for others

    if 'bookmaker' in closing.columns:
        closing['weight'] = closing['bookmaker'].map(_weight_for_book)
        sw_home = np.average(closing['home_odds'], weights=closing['weight']) if closing['weight'].sum() > 0 else avg_home_odds
        sw_draw = np.average(closing['draw_odds'], weights=closing['weight']) if closing['weight'].sum() > 0 else avg_draw_odds
        sw_away = np.average(closing['away_odds'], weights=closing['weight']) if closing['weight'].sum() > 0 else avg_away_odds
    else:
        sw_home, sw_draw, sw_away = avg_home_odds, avg_draw_odds, avg_away_odds

    # Overround (market margin) on closing snapshot averaged across books
    def _avg_overround(df: pd.DataFrame) -> float:
        if df is None or df.empty:
            return np.nan
        probs = 1.0 / df[['home_odds','draw_odds','away_odds']]
        sums = probs.sum(axis=1)
        return float((sums - 1.0).mean())

    market_overround = _avg_overround(closing[['home_odds','draw_odds','away_odds']] if isinstance(closing, pd.DataFrame) else closing)

    # Implied probabilities (normalized) from simple average and from sharp-weighted average
    hp, dp, ap = _implied_probs_from_odds(avg_home_odds, avg_draw_odds, avg_away_odds)
    nh, nd, na, _ = _normalize_probs(hp, dp, ap)
    shp, sdp, sap = _implied_probs_from_odds(sw_home, sw_draw, sw_away)
    snh, snd, sna, _ = _normalize_probs(shp, sdp, sap)

    # Dispersion across bookmakers (consistency)
    std_home_odds = closing['home_odds'].std() if 'home_odds' in closing else np.nan
    std_draw_odds = closing['draw_odds'].std() if 'draw_odds' in closing else np.nan
    std_away_odds = closing['away_odds'].std() if 'away_odds' in closing else np.nan

    # Line movement (opening -> closing) in normalized implied probabilities
    home_prob_move = draw_prob_move = away_prob_move = np.nan
    if opening is not None and not opening.empty and closing is not None and not closing.empty:
        # Align by bookmaker
        merged = pd.merge(opening[['bookmaker','home_odds','draw_odds','away_odds']],
                          closing[['bookmaker','home_odds','draw_odds','away_odds']],
                          on='bookmaker', suffixes=('_open','_close'))
        if not merged.empty:
            def _row_move(r):
                ohp, odp, oap = _implied_probs_from_odds(r['home_odds_open'], r['draw_odds_open'], r['away_odds_open'])
                chp, cdp, cap = _implied_probs_from_odds(r['home_odds_close'], r['draw_odds_close'], r['away_odds_close'])
                onh, ond, ona, _ = _normalize_probs(ohp, odp, oap)
                cnh, cnd, cna, _ = _normalize_probs(chp, cdp, cap)
                return pd.Series({
                    'home_move': cnh - onh,
                    'draw_move': cnd - ond,
                    'away_move': cna - ona,
                })
            moves = merged.apply(_row_move, axis=1)
            home_prob_move = float(moves['home_move'].mean())
            draw_prob_move = float(moves['draw_move'].mean())
            away_prob_move = float(moves['away_move'].mean())

    # Favorite/underdog prices and ratios
    odds_favorite = min(avg_home_odds, avg_away_odds)
    odds_underdog = max(avg_home_odds, avg_away_odds)
    price_ratio = odds_underdog / odds_favorite if odds_favorite and np.isfinite(odds_favorite) else np.nan
    fav_side_home = int(avg_home_odds <= avg_away_odds)

    # Entropy of raw implied probs (pre-normalization also ok)
    odds_entropy = calculate_entropy([hp, dp, ap])

    features = {
        # Simple averages (closing)
        'odds_home': avg_home_odds,
        'odds_draw': avg_draw_odds,
        'odds_away': avg_away_odds,
        # Sharp-weighted averages
        'sw_odds_home': sw_home,
        'sw_odds_draw': sw_draw,
        'sw_odds_away': sw_away,
        # Normalized implied probabilities
        'implied_home_prob': nh,
        'implied_draw_prob': nd,
        'implied_away_prob': na,
        'sw_implied_home_prob': snh,
        'sw_implied_draw_prob': snd,
        'sw_implied_away_prob': sna,
        # Market margin
        'market_overround': market_overround,
        # Favorite/underdog and ratios
        'odds_favorite': odds_favorite,
        'odds_underdog': odds_underdog,
        'price_ratio_fav_underdog': price_ratio,
        'fav_side_home': fav_side_home,
        # Dispersion across books
        'std_home_odds': std_home_odds,
        'std_draw_odds': std_draw_odds,
        'std_away_odds': std_away_odds,
        # Line movement (opening -> closing)
        'home_prob_move': home_prob_move,
        'draw_prob_move': draw_prob_move,
        'away_prob_move': away_prob_move,
        # Market uncertainty
        'odds_entropy': odds_entropy,
        # Prior proxies
        'home_edge_proxy': (nh - na) if nh is not None and na is not None else np.nan,
        'draw_edge_proxy': (nd - 1/3.0) if nd is not None else np.nan,
    }

    return features

def calculate_entropy(probs):
    """Shannon entropy - measures uncertainty"""
    try:
        p = np.array(probs, dtype=float)
        p = np.clip(p, 1e-12, None)
        s = p.sum()
        if not np.isfinite(s) or s <= 0:
            return 0.0
        p = p / s
        return float(-(p * np.log(p)).sum())
    except Exception:
        return 0.0
    return -sum(p * np.log2(p) for p in probs if p > 0)