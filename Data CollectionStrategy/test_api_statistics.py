"""
Test script to verify statistics fetching from API-Football
"""
from data_collection_pipeline import DataCollector
import pandas as pd

# Initialize collector
collector = DataCollector()

print('=' * 70)
print('TESTING API-FOOTBALL STATISTICS FETCHING')
print('=' * 70)

# Test 1: Fetch fixtures WITHOUT statistics (default old behavior)
print('\n[TEST 1] Fetching EPL fixtures WITHOUT statistics...')
print('-' * 70)

try:
    data_no_stats = collector.load_api_football_fixtures(
        league='EPL', 
        season='2023', 
        status='FT',
        include_statistics=False  # Don't fetch detailed statistics
    )
    
    if data_no_stats:
        print(f'✓ Successfully loaded fixtures!')
        print(f'  • Matches: {len(data_no_stats["matches"])}')
        print(f'  • Team stats records: {len(data_no_stats["team_stats"])}')
        print(f'  • API calls used: ~1')
except Exception as e:
    print(f'✗ Error: {e}')

# Test 2: Fetch fixtures WITH statistics (limited to first 20 matches)
print('\n' + '=' * 70)
print('[TEST 2] Fetching EPL fixtures WITH statistics (first 20 matches)...')
print('-' * 70)

try:
    data_with_stats = collector.load_api_football_fixtures(
        league='EPL', 
        season='2023', 
        status='FT',
        include_statistics=True,  # Fetch detailed statistics
        max_matches=20  # Limit to 20 matches to save API calls
    )
    
    if data_with_stats:
        print(f'\n✓ Successfully loaded fixtures with statistics!')
        print(f'  • Matches: {len(data_with_stats["matches"])}')
        print(f'  • Team stats records: {len(data_with_stats["team_stats"])}')
        print(f'  • API calls used: ~2 (1 for fixtures + 1 for statistics batch)')
        
        if not data_with_stats['team_stats'].empty:
            print('\n📈 Sample Team Statistics (first 3 records):')
            stats_cols = ['team', 'is_home', 'shots', 'shots_on_target', 'possession', 'passes', 'corners', 'fouls']
            available_cols = [col for col in stats_cols if col in data_with_stats['team_stats'].columns]
            print(data_with_stats['team_stats'][available_cols].head(3).to_string(index=False))
            
            # Show which statistics are available
            print('\n📊 Available Statistics Fields:')
            non_null_cols = data_with_stats['team_stats'].columns[data_with_stats['team_stats'].notna().any()].tolist()
            print(f'  {", ".join(non_null_cols)}')
        else:
            print('\n⚠️ No team statistics found in response')
            
except Exception as e:
    print(f'✗ Error: {e}')

# Test 3: Compare data quality
print('\n' + '=' * 70)
print('[TEST 3] Data Quality Comparison')
print('-' * 70)

if data_no_stats and data_with_stats:
    print('\nWithout Statistics:')
    if not data_no_stats['team_stats'].empty:
        non_null = data_no_stats['team_stats'].notna().sum()
        print(f'  Non-null values per field:\n{non_null[non_null > 0]}')
    else:
        print('  No team statistics data')
    
    print('\nWith Statistics:')
    if not data_with_stats['team_stats'].empty:
        non_null = data_with_stats['team_stats'].notna().sum()
        print(f'  Non-null values per field:\n{non_null[non_null > 0]}')
    else:
        print('  No team statistics data')

# Test 4: Show sample match with full statistics
print('\n' + '=' * 70)
print('[TEST 4] Sample Match with Full Statistics')
print('-' * 70)

if data_with_stats and not data_with_stats['team_stats'].empty:
    # Get first match statistics
    first_match_stats = data_with_stats['team_stats'].head(2)  # Home and away team
    
    if len(first_match_stats) >= 2:
        print('\nMatch Statistics:')
        home_team = first_match_stats.iloc[0]
        away_team = first_match_stats.iloc[1]
        
        print(f"\n  {home_team['team']} (Home) vs {away_team['team']} (Away)")
        print(f"  {'─' * 60}")
        
        stats_to_show = [
            ('Shots', 'shots'),
            ('Shots on Target', 'shots_on_target'),
            ('Possession %', 'possession'),
            ('Passes', 'passes'),
            ('Pass Accuracy %', 'pass_accuracy'),
            ('Corners', 'corners'),
            ('Fouls', 'fouls'),
            ('Yellow Cards', 'yellow_cards'),
            ('Red Cards', 'red_cards'),
            ('Offsides', 'offsides'),
            ('Saves', 'saves')
        ]
        
        for stat_name, stat_key in stats_to_show:
            if stat_key in home_team.index:
                home_val = home_team[stat_key] if pd.notna(home_team[stat_key]) else 'N/A'
                away_val = away_team[stat_key] if pd.notna(away_team[stat_key]) else 'N/A'
                print(f"  {stat_name:20} {str(home_val):>10} - {str(away_val):<10}")

print('\n' + '=' * 70)
print('STATISTICS TESTING COMPLETED')
print('=' * 70)

print('\n💡 RECOMMENDATIONS:')
print('  • Use include_statistics=False for quick data exploration (saves API calls)')
print('  • Use include_statistics=True when you need detailed match statistics')
print('  • Use max_matches parameter to limit API calls (free plan: 100/day)')
print('  • For full season data with stats: ~20 API calls per league (380 matches ÷ 20 per batch)')
