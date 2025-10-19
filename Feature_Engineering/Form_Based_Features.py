def create_form_features(matches_df, n_matches=5):
    """
    Calculate rolling form features
    """
    features = {}
    
    # Sort by date
    matches_df = matches_df.sort_values('date')
    
    for team in matches_df['home_team'].unique():
        team_matches = get_team_matches(matches_df, team)
        
        # Last N matches
        last_n = team_matches.tail(n_matches)
        
        features[f'{team}_form_points'] = calculate_points(last_n, team)
        features[f'{team}_form_goals_scored'] = last_n['goals_scored'].mean()
        features[f'{team}_form_goals_conceded'] = last_n['goals_conceded'].mean()
        features[f'{team}_form_xG'] = last_n['xG'].mean()
        features[f'{team}_form_xGA'] = last_n['xGA'].mean()
        
        # Form trend (improving/declining)
        features[f'{team}_form_trend'] = calculate_trend(last_n, team)
        
        # Win/Draw/Loss in last N
        features[f'{team}_wins_last_{n}'] = count_wins(last_n, team)
        features[f'{team}_draws_last_{n}'] = count_draws(last_n, team)
        features[f'{team}_losses_last_{n}'] = count_losses(last_n, team)
        
        # Clean sheets
        features[f'{team}_clean_sheets_last_{n}'] = count_clean_sheets(last_n, team)
        
        # Failed to score
        features[f'{team}_failed_to_score_last_{n}'] = count_blanks(last_n, team)
    
    return features

def calculate_points(matches, team):
    """Calculate points from recent matches"""
    points = 0
    for _, match in matches.iterrows():
        if match['winner'] == team:
            points += 3
        elif match['result'] == 'D':
            points += 1
    return points

def calculate_trend(matches, team):
    """Calculate if form is improving or declining"""
    # Weight recent matches more heavily
    weights = [1, 1.2, 1.4, 1.6, 2.0]  # Last match weighted 2x
    weighted_points = []
    
    for i, (_, match) in enumerate(matches.iterrows()):
        if match['winner'] == team:
            weighted_points.append(3 * weights[i])
        elif match['result'] == 'D':
            weighted_points.append(1 * weights[i])
        else:
            weighted_points.append(0)
    
    # Return slope of weighted points
    return np.polyfit(range(len(weighted_points)), weighted_points, 1)[0]