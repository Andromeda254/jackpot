def create_h2h_features(matches_df, home_team, away_team, n_matches=5):
    """
    Historical head-to-head record
    """
    h2h = matches_df[
        ((matches_df['home_team'] == home_team) & (matches_df['away_team'] == away_team)) |
        ((matches_df['home_team'] == away_team) & (matches_df['away_team'] == home_team))
    ].tail(n_matches)
    
    features = {
        'h2h_matches': len(h2h),
        'h2h_home_wins': sum((h2h['home_team'] == home_team) & (h2h['result'] == 'H')),
        'h2h_draws': sum(h2h['result'] == 'D'),
        'h2h_away_wins': sum((h2h['away_team'] == away_team) & (h2h['result'] == 'A')),
        'h2h_avg_goals': h2h[['home_score', 'away_score']].sum(axis=1).mean(),
        'h2h_home_goals_avg': h2h[h2h['home_team'] == home_team]['home_score'].mean(),
        'h2h_away_goals_avg': h2h[h2h['away_team'] == away_team]['away_score'].mean(),
    }
    
    return features