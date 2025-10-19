def calculate_travel_burden(away_team, stadium_location, previous_match_location):
    """
    Long travel affects performance
    """
    from geopy.distance import geodesic
    
    distance = geodesic(previous_match_location, stadium_location).kilometers
    
    features = {
        'travel_distance_km': distance,
        'long_travel': int(distance > 500),  # Significant burden
        'international_travel': int(distance > 2000),  # Cross-continent
    }
    
    return features