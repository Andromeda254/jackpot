class MultiTimeframeAnalyzer:
    def create_features_multiple_windows(self, team):
        """
        Analyze form across different time windows
        """
        features = {}
        
        # Short-term (last 3 matches) - current form
        features.update(calculate_form(team, n=3, prefix='short_'))
        
        # Medium-term (last 6 matches) - recent trend
        features.update(calculate_form(team, n=6, prefix='medium_'))
        
        # Long-term (last 15 matches) - season form
        features.update(calculate_form(team, n=15, prefix='long_'))
        
        # Form trajectory (improving/declining)
        features['form_trajectory'] = (
            features['short_term_points'] - features['long_term_points']
        )
        
        # Consistency score
        features['consistency'] = calculate_consistency(team)
        
        return features