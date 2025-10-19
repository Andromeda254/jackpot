def create_temporal_features(matches_df, team, match_date):
    """
    Rest days and fixture congestion
    """
    team_matches = matches_df[
        ((matches_df['home_team'] == team) | (matches_df['away_team'] == team)) &
        (matches_df['date'] < match_date)
    ].sort_values('date')
    
    if len(team_matches) == 0:
        return {}
    
    last_match = team_matches.iloc[-1]
    days_since_last_match = (match_date - last_match['date']).days
    
    # Matches in last 7, 14, 21 days
    last_7_days = len(team_matches[team_matches['date'] >= match_date - timedelta(days=7)])
    last_14_days = len(team_matches[team_matches['date'] >= match_date - timedelta(days=14)])
    
    features = {
        'days_rest': days_since_last_match,
        'matches_last_7_days': last_7_days,
        'matches_last_14_days': last_14_days,
        'fixture_congestion': int(last_7_days >= 2),  # 2+ matches in week
        
        # Month/season features
        'month': match_date.month,
        'is_weekend': int(match_date.weekday() >= 5),
        'season_stage': calculate_season_stage(match_date),  # Early/Mid/Late
    }
    
    return features