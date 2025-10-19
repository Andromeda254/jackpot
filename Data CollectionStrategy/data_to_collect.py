# Database structure example

# 1. Match-level data
matches = {
    'match_id': str,
    'date': datetime,
    'home_team': str,
    'away_team': str,
    'league': str,
    'season': str,
    'home_score': int,
    'away_score': int,
    'result': str,  # H, D, A
    'referee': str,
    'attendance': int,
    'weather': dict
}

# 2. Team statistics (per match)
team_stats = {
    'match_id': str,
    'team': str,
    'shots': int,
    'shots_on_target': int,
    'possession': float,
    'passes': int,
    'pass_accuracy': float,
    'corners': int,
    'fouls': int,
    'yellow_cards': int,
    'red_cards': int,
    'xG': float,  # Expected goals (very important!)
    'xGA': float,  # Expected goals against
}

# 3. Team information
teams = {
    'team_id': str,
    'team_name': str,
    'league': str,
    'stadium_capacity': int,
    'squad_value': float,  # From Transfermarkt
    'avg_age': float,
    'coach': str
}

# 4. Player data (if available)
players = {
    'player_id': str,
    'team': str,
    'position': str,
    'injured': bool,
    'suspended': bool,
    'market_value': float
}

# 5. Betting odds
odds = {
    'match_id': str,
    'bookmaker': str,
    'home_odds': float,
    'draw_odds': float,
    'away_odds': float,
    'timestamp': datetime  # Closing odds
}

# 6. League standings
standings = {
    'team': str,
    'league': str,
    'date': datetime,
    'position': int,
    'points': int,
    'goal_difference': int
}

# 7. Team Elo ratings (from ClubElo.com)
team_elo = {
    'team': str,
    'league': str,
    'country': str,
    'elo_rating': float,  # Current Elo strength rating
    'rank': int,  # Global ranking
    'level': int,  # Division level (1 = top division)
    'date_from': datetime,
    'date_to': datetime
}

# ClubElo provides team strength ratings for:
# - Match prediction (Elo difference → win probability)
# - Team comparison across leagues
# - Historical performance tracking
# - League strength assessment