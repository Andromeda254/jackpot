class JackpotPredictor:
    def __init__(self, models, feature_engineer):
        self.models = models
        self.feature_engineer = feature_engineer
        self.ensemble = EnsemblePredictor(models)
    
    def predict_match(self, home_team, away_team, match_date, match_id):
        """
        Predict single match with probabilities
        """
        # Create features
        features = self.feature_engineer.create_all_features(
            home_team, away_team, match_date, match_id
        )
        
        X = features.values.reshape(1, -1)
        
        # Get ensemble predictions
        probabilities = self.ensemble.weighted_average(X)
        
        # probabilities is shape (1, 3) -> [P(Home), P(Draw), P(Away)]
        result = {
            'home_win_prob': probabilities[0][0],
            'draw_prob': probabilities[0][1],
            'away_win_prob': probabilities[0][2],
            'prediction': ['H', 'D', 'A'][np.argmax(probabilities)],
            'confidence': np.max(probabilities)
        }
        
        return result
    
    def predict_jackpot(self, matches_df):
        """
        Predict all matches in a jackpot
        """
        predictions = []
        
        for _, match in matches_df.iterrows():
            pred = self.predict_match(
                match['home_team'],
                match['away_team'],
                match['date'],
                match['match_id']
            )
            
            pred['match_id'] = match['match_id']
            pred['home_team'] = match['home_team']
            pred['away_team'] = match['away_team']
            
            predictions.append(pred)
        
        return pd.DataFrame(predictions)
    
    def generate_tickets(self, predictions, max_tickets=20):
        """
        Generate multiple tickets based on confidence levels
        """
        tickets = []
        
        # Sort matches by confidence (ascending)
        predictions = predictions.sort_values('confidence')
        
        # Identify banker matches (high confidence)
        bankers = predictions[predictions['confidence'] > 0.75]
        
        # Medium confidence matches (double chance)
        doubles = predictions[
            (predictions['confidence'] > 0.55) & 
            (predictions['confidence'] <= 0.75)
        ]
        
        # Low confidence (cover all outcomes)
        triples = predictions[predictions['confidence'] <= 0.55]
        
        # Generate ticket combinations
        # ... (permutation logic based on budget)
        
        return tickets