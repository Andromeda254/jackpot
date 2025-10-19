def create_psychological_features(team, opponent, match_context):
    """
    Human elements that models often miss
    """
    features = {
        # Revenge factor
        'revenge_game': check_recent_humiliating_loss(team, opponent),
        
        # Must-win situation
        'must_win_home': int(team_needs_points_for_survival(team)),
        'must_win_away': int(team_needs_points_for_survival(opponent)),
        
        # Dead rubber (nothing to play for)
        'dead_rubber': int(both_teams_safe_mid_table(team, opponent)),
        
        # Manager under pressure
        'manager_sacking_watch': int(manager_likely_sacked_if_lose(team)),
        
        # Recent controversy
        'team_distracted': check_recent_controversy(team),  # Scandal, internal conflict
        
        # Player milestones
        'player_milestone_game': check_milestone(team),  # 100th appearance, etc.
        
        # Newly promoted team
        'david_vs_goliath': int(check_promotion_status(team, opponent)),
    }
    
    return features