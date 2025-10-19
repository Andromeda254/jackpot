import os
import sys
from datetime import datetime, timedelta
from typing import List

import numpy as np
import pandas as pd

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Optional dependency: a configured Twitter API client should be passed in at runtime.
# This builder will fall back gracefully if not provided.

from Feature_Engineering.build_advanced_features import normalize_team_name


def load_target_matches_csv(path: str = "/home/dev/jackpot/Matches_to_Predict/football_odds_table.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    teams = df["Match"].str.split(" vs ", n=1, expand=True)
    df["home_team"] = teams[0].astype(str).str.strip().map(normalize_team_name)
    df["away_team"] = teams[1].astype(str).str.strip().map(normalize_team_name)
    current_year = datetime.now().year
    df["date"] = pd.to_datetime(df["Date/Time"].astype(str) + f"/{current_year}", format="%d/%m, %H:%M/%Y", errors="coerce")
    return df[["League","home_team","away_team","date"]]


def build_social_sentiment_features(twitter_client=None, hours_before_match: int = 24) -> pd.DataFrame:
    """
    If a Twitter client (tweepy-like) is provided, compute sentiment features per team in the
    specified window. Otherwise, return empty DataFrame.
    """
    targets = load_target_matches_csv()
    if twitter_client is None or targets.empty:
        return pd.DataFrame()

    try:
        from textblob import TextBlob  # local import to avoid hard dependency
    except Exception:
        return pd.DataFrame()

    rows: List[dict] = []
    now = datetime.utcnow()

    for _, m in targets.iterrows():
        window_start = m['date'] - timedelta(hours=hours_before_match)
        features = {}
        for side in ['home_team', 'away_team']:
            team = m[side]
            # Query recent tweets (placeholder: refine query operators/geo if needed)
            try:
                tweets = twitter_client.search_tweets(q=f"{team} -filter:retweets", lang="en", count=100, result_type="recent")
                sentiments = []
                for tw in tweets:
                    analysis = TextBlob(getattr(tw, 'text', ''))
                    sentiments.append(analysis.sentiment.polarity)
                if sentiments:
                    sentiments = np.array(sentiments, dtype=float)
                    features[f"{side}_sentiment_score"] = float(sentiments.mean())
                    features[f"{side}_sentiment_volatility"] = float(sentiments.std())
                    features[f"{side}_tweet_volume"] = int(len(sentiments))
                else:
                    features[f"{side}_sentiment_score"] = 0.0
                    features[f"{side}_sentiment_volatility"] = 0.0
                    features[f"{side}_tweet_volume"] = 0
            except Exception:
                features[f"{side}_sentiment_score"] = 0.0
                features[f"{side}_sentiment_volatility"] = 0.0
                features[f"{side}_tweet_volume"] = 0

        rows.append({
            'league': m['League'], 'match_date': m['date'], 'home_team': m['home_team'], 'away_team': m['away_team'],
            **features
        })

    return pd.DataFrame(rows)


def save_features(df: pd.DataFrame, prefix: str = 'sentiment_features') -> str:
    out_dir = os.path.join(PROJECT_ROOT, 'Feature_Engineering', 'outputs')
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    if not df.empty:
        df.to_csv(path, index=False)
    return path


if __name__ == '__main__':
    df = build_social_sentiment_features(twitter_client=None)
    out = save_features(df)
    print(f"Saved sentiment features to: {out}" if not df.empty else "No sentiment features generated (no client provided).")
