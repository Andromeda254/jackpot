"""
Test script for FBref.com web scraping
"""
from data_collection_pipeline import DataCollector
import pandas as pd

# Initialize collector
collector = DataCollector()

print('=' * 70)
print('TESTING FBREF.COM WEB SCRAPING')
print('=' * 70)

# Test 1: Scrape player standard stats for one league
print('\n[TEST 1] Scraping EPL player standard stats...')
print('-' * 70)

try:
    player_stats = collector.scrape_fbref_player_stats(
        league='EPL',
        stat_type='stats',
        season='2025-2026'
    )
    
    if not player_stats.empty:
        print(f'\n✓ Successfully scraped player stats!')
        print(f'  • Players: {len(player_stats)}')
        print(f'  • Columns: {len(player_stats.columns)}')
        
        print(f'\n📊 Sample columns:')
        print(f'  {list(player_stats.columns[:10])}')
        
        print(f'\n👤 Sample players (first 3):')
        # Try to display player names and basic stats
        cols_to_show = [col for col in player_stats.columns if any(x in col.lower() for x in ['player', 'squad', 'pos', 'age'])][:5]
        if cols_to_show:
            print(player_stats[cols_to_show].head(3).to_string(index=False))
    else:
        print('✗ No player stats data returned')
        
except Exception as e:
    print(f'✗ Error: {e}')

# Test 2: Scrape team stats for one league
print('\n' + '=' * 70)
print('[TEST 2] Scraping EPL team standard stats...')
print('-' * 70)

try:
    team_stats = collector.scrape_fbref_team_stats(
        league='EPL',
        stat_type='stats',
        season='2025-2026'
    )
    
    if not team_stats.empty:
        print(f'\n✓ Successfully scraped team stats!')
        print(f'  • Teams: {len(team_stats)}')
        print(f'  • Columns: {len(team_stats.columns)}')
        
        print(f'\n📊 Sample columns:')
        print(f'  {list(team_stats.columns[:10])}')
        
        print(f'\n⚽ Sample teams (first 5):')
        cols_to_show = [col for col in team_stats.columns if any(x in col.lower() for x in ['squad', 'mp', 'pts'])][:5]
        if cols_to_show:
            print(team_stats[cols_to_show].head(5).to_string(index=False))
    else:
        print('✗ No team stats data returned')
        
except Exception as e:
    print(f'✗ Error: {e}')

# Test 3: Scrape different stat types
print('\n' + '=' * 70)
print('[TEST 3] Testing different stat types for EPL...')
print('-' * 70)

stat_types = ['shooting', 'passing', 'defense']

for stat_type in stat_types:
    try:
        print(f'\n• Testing {stat_type}...')
        player_df = collector.scrape_fbref_player_stats(
            league='EPL',
            stat_type=stat_type,
            season='2025-2026'
        )
        
        if not player_df.empty:
            print(f'  ✓ {len(player_df)} players, {len(player_df.columns)} columns')
        else:
            print(f'  ✗ No data')
    except Exception as e:
        print(f'  ✗ Error: {e}')

# Test 4: Test advanced stats collection (single league, limited categories)
print('\n' + '=' * 70)
print('[TEST 4] Collecting advanced stats for EPL (player + team)...')
print('-' * 70)

try:
    # Note: This will take some time due to rate limiting
    advanced_data = collector.scrape_fbref_advanced_stats(
        league='EPL',
        season='2025-2026',
        include_player=True,
        include_team=True
    )
    
    if advanced_data:
        print(f'\n✓ Successfully collected advanced stats!')
        
        if 'player_stats' in advanced_data:
            print(f'\n  Player Stats:')
            for i, df in enumerate(advanced_data['player_stats']):
                stat_type = df['stat_type'].iloc[0] if 'stat_type' in df.columns else f'category_{i}'
                print(f'    • {stat_type}: {len(df)} records, {len(df.columns)} columns')
        
        if 'team_stats' in advanced_data:
            print(f'\n  Team Stats:')
            for i, df in enumerate(advanced_data['team_stats']):
                stat_type = df['stat_type'].iloc[0] if 'stat_type' in df.columns else f'category_{i}'
                print(f'    • {stat_type}: {len(df)} records, {len(df.columns)} columns')
    else:
        print('✗ No advanced data returned')
        
except Exception as e:
    print(f'✗ Error: {e}')

print('\n' + '=' * 70)
print('FBREF SCRAPING TEST COMPLETED')
print('=' * 70)

print('\n💡 KEY FINDINGS:')
print('  • FBref provides comprehensive statistics')
print('  • Player stats: individual performance metrics')
print('  • Team stats: aggregated squad performance')
print('  • Multiple stat categories available (shooting, passing, defense, etc.)')
print('  • Rate limiting: 3-second delay between requests')
print('\n⚠️ NOTE:')
print('  • Scraping takes time due to rate limiting')
print('  • For all 5 leagues + all stat types: ~5-10 minutes')
print('  • Be respectful to FBref servers')
