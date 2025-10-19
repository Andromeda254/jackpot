def create_elo_features(elo_df, home_team, away_team, match_date):
    """
    Elo ratings and strength metrics
    """
    home_elo = elo_df[(elo_df['team'] == home_team) & 
                      (elo_df['date'] <= match_date)].iloc[-1]['elo']
    away_elo = elo_df[(elo_df['team'] == away_team) & 
                      (elo_df['date'] <= match_date)].iloc[-1]['elo']
    
    features = {
        'home_elo': home_elo,
        'away_elo': away_elo,
        'elo_difference': home_elo - away_elo,
        
        # Win probability based on Elo
        'elo_home_win_prob': 1 / (1 + 10**((away_elo - home_elo) / 400)),
    }
    
    return features

def create_value_features(team_values_df, home_team, away_team):
    """
    Squad value features from Transfermarkt
    """
    home_value = team_values_df[team_values_df['team'] == home_team]['squad_value'].values[0]
    away_value = team_values_df[team_values_df['team'] == away_team]['squad_value'].values[0]
    
    features = {
        'home_squad_value': home_value,
        'away_squad_value': away_value,
        'value_ratio': home_value / (away_value + 1),  # Avoid division by zero
        'value_difference': home_value - away_value,
    }
    
    return features