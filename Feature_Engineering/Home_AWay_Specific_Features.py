def create_home_away_features(matches_df, n_matches=5):
    """
    Separate home and away form
    """
    features = {}
    
    for team in matches_df['team'].unique():
        # Home matches only
        home_matches = matches_df[matches_df['home_team'] == team].tail(n_matches)
        
        features[f'{team}_home_points'] = calculate_points(home_matches, team)
        features[f'{team}_home_goals_scored'] = home_matches['home_score'].mean()
        features[f'{team}_home_goals_conceded'] = home_matches['away_score'].mean()
        features[f'{team}_home_win_rate'] = (home_matches['result'] == 'H').mean()
        
        # Away matches only
        away_matches = matches_df[matches_df['away_team'] == team].tail(n_matches)
        
        features[f'{team}_away_points'] = calculate_points(away_matches, team)
        features[f'{team}_away_goals_scored'] = away_matches['away_score'].mean()
        features[f'{team}_away_goals_conceded'] = away_matches['home_score'].mean()
        features[f'{team}_away_win_rate'] = (away_matches['result'] == 'A').mean()
        
        # Home advantage factor
        features[f'{team}_home_advantage'] = (
            features[f'{team}_home_win_rate'] - features[f'{team}_away_win_rate']
        )
    
    return features