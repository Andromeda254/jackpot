def create_advanced_features(team_stats_df, home_team, away_team, n_matches=5):
    """
    Advanced metrics like xG
    """
    home_recent = team_stats_df[team_stats_df['team'] == home_team].tail(n_matches)
    away_recent = team_stats_df[team_stats_df['team'] == away_team].tail(n_matches)
    
    features = {
        # Expected goals
        'home_xG_avg': home_recent['xG'].mean(),
        'home_xGA_avg': home_recent['xGA'].mean(),
        'away_xG_avg': away_recent['xG'].mean(),
        'away_xGA_avg': away_recent['xGA'].mean(),
        
        # Performance vs expectation
        'home_xG_overperformance': (
            home_recent['goals_scored'].mean() - home_recent['xG'].mean()
        ),
        'away_xG_overperformance': (
            away_recent['goals_scored'].mean() - away_recent['xG'].mean()
        ),
        
        # Shot metrics
        'home_shots_per_game': home_recent['shots'].mean(),
        'home_shots_on_target_pct': home_recent['shots_on_target'].mean() / 
                                     (home_recent['shots'].mean() + 1),
        'away_shots_per_game': away_recent['shots'].mean(),
        'away_shots_on_target_pct': away_recent['shots_on_target'].mean() / 
                                     (away_recent['shots'].mean() + 1),
        
        # Possession
        'home_possession_avg': home_recent['possession'].mean(),
        'away_possession_avg': away_recent['possession'].mean(),
        
        # Discipline
        'home_cards_per_game': (home_recent['yellow_cards'].mean() + 
                                home_recent['red_cards'].mean() * 2),
        'away_cards_per_game': (away_recent['yellow_cards'].mean() + 
                                away_recent['red_cards'].mean() * 2),
    }
    
    return features