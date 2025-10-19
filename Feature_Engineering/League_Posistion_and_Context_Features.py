def create_context_features(standings_df, home_team, away_team, match_date):
    """
    League position and context
    """
    # Get current standings at match date
    current_standings = standings_df[standings_df['date'] <= match_date]
    
    home_standing = current_standings[current_standings['team'] == home_team].iloc[-1]
    away_standing = current_standings[current_standings['team'] == away_team].iloc[-1]
    
    features = {
        'home_position': home_standing['position'],
        'away_position': away_standing['position'],
        'position_difference': home_standing['position'] - away_standing['position'],
        
        'home_points': home_standing['points'],
        'away_points': away_standing['points'],
        'points_difference': home_standing['points'] - away_standing['points'],
        
        'home_goal_diff': home_standing['goal_difference'],
        'away_goal_diff': away_standing['goal_difference'],
        
        # Context flags
        'home_in_top_4': int(home_standing['position'] <= 4),
        'away_in_top_4': int(away_standing['position'] <= 4),
        'home_in_relegation': int(home_standing['position'] >= 18),  # Adjust for league
        'away_in_relegation': int(away_standing['position'] >= 18),
        
        # Motivation factors
        'relegation_battle': int(
            home_standing['position'] >= 15 or away_standing['position'] >= 15
        ),
        'top_4_battle': int(
            home_standing['position'] <= 6 or away_standing['position'] <= 6
        ),
    }
    
    return features