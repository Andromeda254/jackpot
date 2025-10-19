class Backtester:
    def __init__(self, historical_data):
        self.data = historical_data
    
    def backtest_strategy(self, start_date, end_date, starting_bankroll=10000):
        """
        Test your system on historical jackpots
        """
        bankroll = starting_bankroll
        results = []
        
        for jackpot in self.get_historical_jackpots(start_date, end_date):
            # Generate predictions as if you were predicting in the past
            predictions = self.predict_with_past_data(jackpot)
            
            # Generate tickets
            tickets = self.generate_tickets(predictions)
            
            # Calculate cost
            cost = len(tickets) * 50
            bankroll -= cost
            
            # Check results
            winning_tickets = self.check_winning_tickets(tickets, jackpot['results'])
            
            if winning_tickets:
                payout = calculate_payout(winning_tickets, jackpot['prize_pool'])
                bankroll += payout
            
            results.append({
                'date': jackpot['date'],
                'cost': cost,
                'payout': payout if winning_tickets else 0,
                'profit': payout - cost if winning_tickets else -cost,
                'bankroll': bankroll
            })
        
        return pd.DataFrame(results)
    
    def calculate_roi(self, results):
        """
        Return on Investment
        """
        total_spent = results['cost'].sum()
        total_won = results['payout'].sum()
        
        roi = (total_won - total_spent) / total_spent * 100
        
        return {
            'roi_percent': roi,
            'total_profit': total_won - total_spent,
            'win_rate': (results['payout'] > 0).mean(),
            'average_return': results['profit'].mean()
        }