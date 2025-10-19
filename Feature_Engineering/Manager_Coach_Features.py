def create_manager_features(manager_df, team, opponent):
    """
    Manager experience and head-to-head
    """
    manager = manager_df[manager_df['team'] == team].iloc[0]
    opponent_manager = manager_df[manager_df['team'] == opponent].iloc[0]
    
    features = {
        'manager_experience_years': manager['years_experience'],
        'manager_win_rate': manager['career_win_rate'],
        'manager_vs_opponent': manager['record_vs_opponent_manager'],
        'new_manager': int(manager['games_in_charge'] < 10),  # Bounce effect
        'manager_under_pressure': int(manager['recent_form'] < 1.0),  # Likely sacking
    }
    
    return features