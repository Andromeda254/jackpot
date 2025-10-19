import os
import sys
from datetime import datetime
from typing import List, Dict

import pandas as pd

# Import all new builders
from Feature_Engineering.build_advanced_features import generate_advanced_features, generate_multiwindow_advanced_features
from Feature_Engineering.build_betting_odds_features import build_betting_odds_features_from_csv
from Feature_Engineering.build_form_features import generate_form_features, generate_multiwindow_form_features
from Feature_Engineering.build_h2h_features import generate_h2h_features
from Feature_Engineering.build_home_away_features import generate_home_away_features, generate_multiwindow_home_away_features
from Feature_Engineering.build_league_context_features import build_league_context_features
from Feature_Engineering.build_manager_features import build_manager_features
from Feature_Engineering.build_multi_timeframe_features import build_multi_timeframe_features
from Feature_Engineering.build_psych_features import build_psych_narrative_features
from Feature_Engineering.build_sentiment_features import build_social_sentiment_features
from Feature_Engineering.build_strength_features import build_strength_rating_features
from Feature_Engineering.build_temporal_features import build_temporal_features
from Feature_Engineering.build_travel_features import build_travel_features
from Feature_Engineering.build_rivalry_features import build_derby_rivalry_features
from Feature_Engineering.Injury_and_Squad_Features import generate_injury_features_with_auto_ids

# Import pipeline for any shared logic
PIPELINE_DIR = os.path.join(os.path.dirname(__file__), "..", "Data CollectionStrategy")
if PIPELINE_DIR not in sys.path:
    sys.path.insert(0, PIPELINE_DIR)
from data_collection_pipeline import DataCollector

class FeatureEngineer:
    def __init__(self, league: str = "EPL", twitter_client=None):
        self.league = league
        self.twitter_client = twitter_client  # For sentiment features
        self.collector = DataCollector()
        self.matches_df = pd.read_csv('Matches_to_Predict/football_odds_table.csv')
    
    def create_all_features(self, match_date, home_team, away_team):
        """
        Create all features for a single match using new builders.
        Features are computed leakage-safely based on data before match_date.
        """
        all_features = {}
        
        # 1. Form features (multi-window for robustness)
        try:
            form_df = generate_multiwindow_form_features(league=self.league, windows=[3, 5, 10])
            form_row = form_df[(form_df['match_date'] == match_date) & (form_df['home_team'] == home_team) & (form_df['away_team'] == away_team)]
            if not form_row.empty:
                all_features.update(form_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 2. Home/Away specific features (multi-window)
        try:
            home_away_df = generate_multiwindow_home_away_features(league=self.league, windows=[3, 5, 10])
            ha_row = home_away_df[(home_away_df['match_date'] == match_date) & (home_away_df['home_team'] == home_team) & (home_away_df['away_team'] == away_team)]
            if not ha_row.empty:
                all_features.update(ha_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 3. Head-to-head features
        try:
            h2h_df = generate_h2h_features(league=self.league)
            h2h_row = h2h_df[(h2h_df['match_date'] == match_date) & (h2h_df['home_team'] == home_team) & (h2h_df['away_team'] == away_team)]
            if not h2h_row.empty:
                all_features.update(h2h_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 4. League context features
        try:
            context_df = build_league_context_features(league=self.league)
            context_row = context_df[(context_df['match_date'] == match_date) & (context_df['home_team'] == home_team) & (context_df['away_team'] == away_team)]
            if not context_row.empty:
                all_features.update(context_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 5. Manager/Elo features
        try:
            manager_df = build_manager_features(league=self.league)
            manager_row = manager_df[(manager_df['match_date'] == match_date) & (manager_df['home_team'] == home_team) & (manager_df['away_team'] == away_team)]
            if not manager_row.empty:
                all_features.update(manager_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 6. Strength rating features
        try:
            strength_df = build_strength_rating_features(league=self.league)
            strength_row = strength_df[(strength_df['match_date'] == match_date) & (strength_df['home_team'] == home_team) & (strength_df['away_team'] == away_team)]
            if not strength_row.empty:
                all_features.update(strength_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 7. Betting odds features
        try:
            odds_df = build_betting_odds_features_from_csv()
            if {'home_team','away_team'}.issubset(odds_df.columns):
                odds_row = odds_df[(odds_df['home_team'] == home_team) & (odds_df['away_team'] == away_team)]
                if not odds_row.empty:
                    all_features.update(odds_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 8. Advanced stats features (multi-window)
        try:
            advanced_df = generate_multiwindow_advanced_features(league=self.league, windows=[3, 5, 10])
            adv_row = advanced_df[(advanced_df['match_date'] == match_date) & (advanced_df['home_team'] == home_team) & (advanced_df['away_team'] == away_team)]
            if not adv_row.empty:
                all_features.update(adv_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 9. Injuries features (with auto ID resolver)
        try:
            injury_df = generate_injury_features_with_auto_ids(league=self.league)
            injury_row = injury_df[(injury_df['match_date'] == match_date) & (injury_df['home_team'] == home_team) & (injury_df['away_team'] == away_team)]
            if not injury_row.empty:
                all_features.update(injury_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 10. Temporal features
        try:
            temporal_df = build_temporal_features(league=self.league)
            temporal_row = temporal_df[(temporal_df['match_date'] == match_date) & (temporal_df['home_team'] == home_team) & (temporal_df['away_team'] == away_team)]
            if not temporal_row.empty:
                all_features.update(temporal_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 11. Rivalry features
        try:
            rivalry_df = build_derby_rivalry_features()
            if {'home_team','away_team'}.issubset(rivalry_df.columns):
                rivalry_row = rivalry_df[(rivalry_df['home_team'] == home_team) & (rivalry_df['away_team'] == away_team)]
                if not rivalry_row.empty:
                    all_features.update(rivalry_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 12. Psychological features
        try:
            psych_df = build_psych_narrative_features(league=self.league)
            psych_row = psych_df[(psych_df['match_date'] == match_date) & (psych_df['home_team'] == home_team) & (psych_df['away_team'] == away_team)]
            if not psych_row.empty:
                all_features.update(psych_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 13. Social sentiment features (requires twitter_client)
        try:
            sentiment_df = build_social_sentiment_features(twitter_client=self.twitter_client)
            sentiment_row = sentiment_df[(sentiment_df['match_date'] == match_date) & (sentiment_df['home_team'] == home_team) & (sentiment_df['away_team'] == away_team)]
            if not sentiment_row.empty:
                all_features.update(sentiment_row.iloc[0].to_dict())
        except Exception:
            pass
        
        # 14. Travel features
        try:
            travel_df = build_travel_features(league=self.league)
            travel_row = travel_df[(travel_df['match_date'] == match_date) & (travel_df['home_team'] == home_team) & (travel_df['away_team'] == away_team)]
            if not travel_row.empty:
                all_features.update(travel_row.iloc[0].to_dict())
        except Exception:
            pass
        
        return pd.Series(all_features)
    
    def create_training_dataset(self):
        """
        Create full dataset for model training
        """
        feature_rows = []
        
        for _, match in self.matches_df.iterrows():
            features = self.create_all_features(
                match_date=match['date'],
                home_team=match['home_team'],
                away_team=match['away_team']
            )
            
            # Add target variable (assume 'result' in matches_df)
            features['target'] = match.get('result')  # H, D, or A
            
            feature_rows.append(features)
        
        return pd.DataFrame(feature_rows)


# --------------------------- CLI: run all builders and save outputs ---------------------------
def _save_df(df: pd.DataFrame, outdir: str, name: str):
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, f"{name}.csv")
    if df is not None and not df.empty:
        df.to_csv(path, index=False)
        print(f"Saved {name}: {len(df)} rows -> {path}")
    else:
        print(f"Skipped {name}: empty or None")


def run_all_builders(league: str = "EPL", twitter_client=None, outdir: str = None):
    outdir = outdir or os.path.join(os.path.dirname(__file__), "outputs")
    # Core feature families (each wrapped to skip on failure)
    try:
        _save_df(generate_multiwindow_form_features(league, windows=[3, 5, 10]), outdir, "form_multiwindow")
    except Exception:
        print("Skipped form_multiwindow due to error")
    try:
        _save_df(generate_multiwindow_home_away_features(league, windows=[3, 5, 10]), outdir, "home_away_multiwindow")
    except Exception:
        print("Skipped home_away_multiwindow due to error")
    try:
        _save_df(generate_h2h_features(league), outdir, "h2h")
    except Exception:
        print("Skipped h2h due to error")
    try:
        _save_df(build_league_context_features(league), outdir, "league_context")
    except Exception:
        print("Skipped league_context due to error")
    try:
        _save_df(build_manager_features(league), outdir, "manager_features")
    except Exception:
        print("Skipped manager_features due to error")
    try:
        _save_df(build_strength_rating_features(league), outdir, "strength_rating")
    except Exception:
        print("Skipped strength_rating due to error")
    try:
        _save_df(build_betting_odds_features_from_csv(), outdir, "odds")
    except Exception:
        print("Skipped odds due to error")
    try:
        _save_df(generate_multiwindow_advanced_features(league, windows=[3, 5, 10]), outdir, "advanced_multiwindow")
    except Exception:
        print("Skipped advanced_multiwindow due to error")
    try:
        _save_df(generate_injury_features_with_auto_ids(league=league), outdir, "injuries")
    except Exception:
        print("Skipped injuries due to error")
    try:
        _save_df(build_temporal_features(league), outdir, "temporal")
    except Exception:
        print("Skipped temporal due to error")
    try:
        _save_df(build_derby_rivalry_features(), outdir, "rivalry")
    except Exception:
        print("Skipped rivalry due to error")
    try:
        _save_df(build_psych_narrative_features(league), outdir, "psych")
    except Exception:
        print("Skipped psych due to error")
    try:
        _save_df(build_social_sentiment_features(twitter_client=twitter_client), outdir, "sentiment")
    except Exception:
        print("Sentiment skipped (no twitter client or API issue).")
    try:
        _save_df(build_travel_features(league), outdir, "travel")
    except Exception:
        print("Skipped travel due to error")


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--league", default="EPL")
    ap.add_argument("--outdir", default=None)
    args = ap.parse_args()
    run_all_builders(league=args.league, twitter_client=None, outdir=args.outdir)