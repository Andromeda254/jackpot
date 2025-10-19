def create_rivalry_features(home_team, away_team, rivalries_dict):
    """
    Derby matches are more unpredictable
    """
    is_derby = (home_team, away_team) in rivalries_dict or \
               (away_team, home_team) in rivalries_dict
    
    # Derby intensity (local derby vs traditional rivalry)
    derby_intensity = rivalries_dict.get((home_team, away_team), 0)
    
    features = {
        'is_derby': int(is_derby),
        'derby_intensity': derby_intensity,
        'same_city': int(check_same_city(home_team, away_team)),
    }
    
    return features