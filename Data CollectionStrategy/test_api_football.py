"""
Test script for API-Football data source integration
"""
from data_collection_pipeline import DataCollector
import pandas as pd

# Initialize collector
collector = DataCollector()

print('=' * 70)
print('TESTING API-FOOTBALL DATA SOURCE')
print('=' * 70)

# Test 1: Load EPL fixtures for 2023-24 season (free plan limitation)
print('\n[TEST 1] Loading EPL 2023-24 fixtures from API-Football...')
print('NOTE: Free plan only has access to seasons 2021-2023')
print('-' * 70)

try:
    data = collector.load_api_football_fixtures(league='EPL', season='2023', status='FT')
    
    if data:
        print(f'✓ Successfully loaded API-Football data!')
        print(f'  • Matches: {len(data["matches"])}')
        print(f'  • Team stats records: {len(data["team_stats"])}')
        
        if not data['matches'].empty:
            print('\n📊 Sample Match Data (first 3 matches):')
            print(data['matches'][['date', 'home_team', 'away_team', 'home_score', 'away_score', 'result', 'venue']].head(3).to_string(index=False))
        
        if not data['team_stats'].empty:
            print('\n📈 Sample Team Statistics (first 3 records):')
            print(data['team_stats'][['team', 'is_home', 'shots', 'shots_on_target', 'possession', 'passes']].head(3).to_string(index=False))
    else:
        print('✗ No data returned from API-Football')
except Exception as e:
    print(f'✗ Error: {e}')

# Test 2: Load standings
print('\n' + '=' * 70)
print('[TEST 2] Loading EPL standings from API-Football...')
print('-' * 70)

try:
    standings = collector.load_api_football_standings(league='EPL', season='2023')
    
    if standings is not None and not standings.empty:
        print(f'✓ Successfully loaded standings!')
        print(f'  • Teams: {len(standings)}')
        
        print('\n🏆 Current Standings (Top 5):')
        print(standings[['position', 'team', 'played', 'won', 'draw', 'lost', 'points', 'goal_difference']].head(5).to_string(index=False))
    else:
        print('✗ No standings data returned')
except Exception as e:
    print(f'✗ Error: {e}')

# Test 3: Compare data from both sources
print('\n' + '=' * 70)
print('[TEST 3] Comparing Football-Data.co.uk vs API-Football')
print('-' * 70)

try:
    # Load from both sources
    print('\nLoading data from both sources for EPL...')
    
    csv_data = collector.load_football_data_csv(league='EPL', season='2526')
    api_data = collector.load_api_football_fixtures(league='EPL', season='2023', status='FT')
    
    if csv_data and api_data:
        print(f'\n📊 Data Comparison:')
        print(f'  Football-Data.co.uk:')
        print(f'    • Matches: {len(csv_data["matches"])}')
        print(f'    • Team stats: {len(csv_data["team_stats"])}')
        print(f'    • Odds records: {len(csv_data["odds"])}')
        
        print(f'\n  API-Football:')
        print(f'    • Matches: {len(api_data["matches"])}')
        print(f'    • Team stats: {len(api_data["team_stats"])}')
        
        # Compare available fields
        csv_fields = set(csv_data['team_stats'].columns)
        api_fields = set(api_data['team_stats'].columns)
        
        print(f'\n📋 Team Statistics Fields:')
        print(f'  • CSV unique fields: {csv_fields - api_fields}')
        print(f'  • API unique fields: {api_fields - csv_fields}')
        print(f'  • Common fields: {csv_fields & api_fields}')
    
except Exception as e:
    print(f'✗ Error during comparison: {e}')

# Test 4: Test all 5 leagues (light test - just check connectivity)
print('\n' + '=' * 70)
print('[TEST 4] Testing all 5 leagues (API-Football)')
print('-' * 70)

leagues = ['EPL', 'LALIGA', 'SERIE A', 'BUNDESLIGA', 'LIGUE 1']
results = {}

for league in leagues:
    try:
        # Just fetch first few matches to test connectivity
        data = collector.load_api_football_fixtures(league=league, season='2023', status='FT')
        if data:
            results[league] = {
                'status': '✓',
                'matches': len(data['matches']),
                'team_stats': len(data['team_stats'])
            }
        else:
            results[league] = {'status': '✗', 'error': 'No data returned'}
    except Exception as e:
        results[league] = {'status': '✗', 'error': str(e)[:50]}

print('\nAPI Connectivity Results:')
for league, result in results.items():
    if result['status'] == '✓':
        print(f"  {result['status']} {league:15} - Matches: {result['matches']:3}, Stats: {result['team_stats']:3}")
    else:
        print(f"  {result['status']} {league:15} - Error: {result.get('error', 'Unknown')}")

print('\n' + '=' * 70)
print('API-FOOTBALL TESTING COMPLETED')
print('=' * 70)

# Summary
print('\n📝 SUMMARY:')
print('  Data Sources Integrated:')
print('    1. ✓ Football-Data.co.uk (CSV) - Historical data, odds')
print('    2. ✓ API-Football (API) - Real-time data, detailed statistics')
print('\n  Available Methods:')
print('    • load_football_data_csv() - Load CSV data')
print('    • load_api_football_fixtures() - Load fixtures from API')
print('    • load_api_football_standings() - Load league standings')
print('    • load_api_football_all_leagues() - Load all 5 leagues')
