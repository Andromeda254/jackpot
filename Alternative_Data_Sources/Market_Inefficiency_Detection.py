class MarketAnalyzer:
    def __init__(self, model_predictions, betting_odds):
        self.model_predictions = model_predictions
        self.betting_odds = betting_odds
    
    def find_value_bets(self, edge_threshold=0.05):
        """
        Compare model predictions vs market (betting odds)
        """
        value_bets = []
        
        for match_id in self.model_predictions.index:
            model_probs = self.model_predictions.loc[match_id]
            odds = self.betting_odds.loc[match_id]
            
            # Convert odds to implied probabilities
            implied_probs = {
                'home': 1 / odds['home_odds'],
                'draw': 1 / odds['draw_odds'],
                'away': 1 / odds['away_odds']
            }
            
            # Normalize (remove bookmaker margin)
            total_prob = sum(implied_probs.values())
            implied_probs = {k: v/total_prob for k, v in implied_probs.items()}
            
            # Find disagreements
            for outcome in ['home', 'draw', 'away']:
                model_prob = model_probs[f'{outcome}_prob']
                market_prob = implied_probs[outcome]
                
                edge = model_prob - market_prob
                
                if edge > edge_threshold:
                    value_bets.append({
                        'match_id': match_id,
                        'outcome': outcome,
                        'model_prob': model_prob,
                        'market_prob': market_prob,
                        'edge': edge,
                        'value_rating': edge / market_prob  # Percentage edge
                    })
        
        return pd.DataFrame(value_bets).sort_values('edge', ascending=False)
    
    def track_closing_line_value(self):
        """
        Track how odds move before kickoff
        Sharp money moves markets
        """
        # If odds shorten (move from 2.5 to 2.0), sharp money is on that outcome
        # Your model should align with sharp movement
        pass