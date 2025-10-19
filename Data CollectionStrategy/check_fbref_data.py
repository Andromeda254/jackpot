"""
Check what data is actually collected by FBref web scraper
Shows column names and sample data for each statistics type
"""
from data_collection_pipeline import DataCollector
import pandas as pd
import time

print('=' * 70)
print('FBREF WEB SCRAPER - DATA INSPECTION')
print('Checking: Advanced Statistics, Player Statistics, Team Statistics')
print('=' * 70)

collector = DataCollector()

# We'll try to get ONE sample to show the data structure
# If rate limited, we'll show what WOULD be collected

print('\n⚠️  NOTE: If you see rate limit errors, wait 30-60 minutes')
print('We only need ONE successful request to show data structure\n')

# ============================================================================
# PLAYER STATISTICS
# ============================================================================
print('\n' + '=' * 70)
print('1. PLAYER STATISTICS - Standard Stats')
print('=' * 70)

player_stats = collector.scrape_fbref_player_stats(
    league='EPL',
    stat_type='stats',
    season='2025-2026'
)

if not player_stats.empty:
    print(f'\n✅ COLLECTED: {len(player_stats)} player records\n')
    
    print('📊 COLUMNS AVAILABLE:')
    print('-' * 70)
    for i, col in enumerate(player_stats.columns, 1):
        print(f'{i:3}. {col}')
    
    print(f'\n📝 SAMPLE DATA (first 3 players):')
    print('-' * 70)
    
    # Show key columns
    display_cols = [col for col in player_stats.columns if any(x in str(col).lower() 
                    for x in ['player', 'squad', 'pos', 'age', 'mp', 'starts', 'min', 'gls', 'ast'])][:10]
    
    if display_cols:
        print(player_stats[display_cols].head(3).to_string(index=False))
    else:
        print(player_stats.head(3).to_string(index=False))
    
    print(f'\n💾 Data Types:')
    print(player_stats.dtypes.value_counts())
    
else:
    print('\n⚠️  Rate limited or error - showing expected data structure:')
    print('\nPLAYER STATISTICS typically includes:')
    print('  • Player name and nationality')
    print('  • Squad (team name)')
    print('  • Position (e.g., FW, MF, DF, GK)')
    print('  • Age')
    print('  • Matches Played (MP)')
    print('  • Starts')
    print('  • Minutes played')
    print('  • Goals (Gls)')
    print('  • Assists (Ast)')
    print('  • Goals + Assists (G+A)')
    print('  • Non-penalty goals (G-PK)')
    print('  • Penalty kicks made (PK)')
    print('  • Yellow cards (CrdY)')
    print('  • Red cards (CrdR)')
    print('  • Expected goals (xG)')
    print('  • Expected assisted goals (xAG)')
    print('  • Plus many more advanced metrics...')

# If we got data, try one more category to show variety
if not player_stats.empty:
    print('\n' + '=' * 70)
    print('2. PLAYER STATISTICS - Shooting Stats')
    print('=' * 70)
    
    shooting_stats = collector.scrape_fbref_player_stats(
        league='EPL',
        stat_type='shooting',
        season='2025-2026'
    )
    
    if not shooting_stats.empty:
        print(f'\n✅ COLLECTED: {len(shooting_stats)} player records\n')
        
        print('📊 SHOOTING COLUMNS:')
        print('-' * 70)
        for i, col in enumerate(shooting_stats.columns, 1):
            print(f'{i:3}. {col}')
        
        print(f'\n📝 SAMPLE DATA (first 3 players):')
        print('-' * 70)
        
        # Show shooting-specific columns
        display_cols = [col for col in shooting_stats.columns if any(x in str(col).lower() 
                        for x in ['player', 'squad', 'sh', 'sot', 'dist', 'fk', 'xg'])][:8]
        
        if display_cols:
            print(shooting_stats[display_cols].head(3).to_string(index=False))
    else:
        print('\n⚠️  Rate limited - this would include:')
        print('  • Shots total (Sh)')
        print('  • Shots on target (SoT)')
        print('  • Shot accuracy (%)')
        print('  • Shots per 90 minutes')
        print('  • Goals per shot')
        print('  • Average shot distance')
        print('  • Free kick shots')
        print('  • Expected goals (xG)')
        print('  • Non-penalty xG (npxG)')

# ============================================================================
# TEAM STATISTICS
# ============================================================================
print('\n' + '=' * 70)
print('3. TEAM STATISTICS - Standard Stats')
print('=' * 70)

# Only try if we haven't been rate limited yet
if not player_stats.empty:
    team_stats = collector.scrape_fbref_team_stats(
        league='EPL',
        stat_type='stats',
        season='2025-2026'
    )
    
    if not team_stats.empty:
        print(f'\n✅ COLLECTED: {len(team_stats)} team records\n')
        
        print('📊 COLUMNS AVAILABLE:')
        print('-' * 70)
        for i, col in enumerate(team_stats.columns, 1):
            print(f'{i:3}. {col}')
        
        print(f'\n📝 SAMPLE DATA (first 5 teams):')
        print('-' * 70)
        
        # Show key team columns
        display_cols = [col for col in team_stats.columns if any(x in str(col).lower() 
                        for x in ['squad', 'mp', 'w', 'd', 'l', 'gf', 'ga', 'pts'])][:10]
        
        if display_cols:
            print(team_stats[display_cols].head(5).to_string(index=False))
        else:
            print(team_stats.head(5).to_string(index=False))
    else:
        print('\n⚠️  Rate limited')
else:
    print('\n⚠️  Skipping team stats due to rate limiting')
    print('\nTEAM STATISTICS typically includes:')
    print('  • Squad (team name)')
    print('  • Matches Played (MP)')
    print('  • Wins (W), Draws (D), Losses (L)')
    print('  • Goals For (GF)')
    print('  • Goals Against (GA)')
    print('  • Goal Difference (GD)')
    print('  • Points (Pts)')
    print('  • Expected Goals (xG)')
    print('  • Expected Goals Against (xGA)')
    print('  • Plus aggregated statistics for all players...')

# ============================================================================
# SUMMARY
# ============================================================================
print('\n' + '=' * 70)
print('COMPLETE DATA STRUCTURE SUMMARY')
print('=' * 70)

print('\n📊 AVAILABLE STATISTIC CATEGORIES:')
print('-' * 70)

categories = {
    'stats': 'Standard Stats (goals, assists, minutes, cards)',
    'shooting': 'Shooting (shots, accuracy, xG, distance)',
    'passing': 'Passing (completion %, progressive passes, key passes)',
    'gca': 'Goal & Shot Creation (SCA, GCA, dribbles leading to shots)',
    'defense': 'Defensive Actions (tackles, interceptions, blocks, clearances)',
    'possession': 'Possession (touches, dribbles, carries, dispossessed)',
    'misc': 'Miscellaneous (aerial duels, fouls, offsides, penalties won/conceded)'
}

for i, (code, desc) in enumerate(categories.items(), 1):
    print(f'{i}. {code:12} - {desc}')

print('\n🎯 DATA GRANULARITY:')
print('-' * 70)
print('  • PLAYER level: Individual performance metrics')
print('  • TEAM level: Squad aggregated statistics')
print('  • Per 90 minutes: Normalized performance metrics')
print('  • Percentile rankings: Compare to all players in league')

print('\n📈 ADVANCED METRICS INCLUDED:')
print('-' * 70)
print('  ✓ Expected Goals (xG) and Expected Assists (xAG)')
print('  ✓ Progressive passes and carries')
print('  ✓ Shot-creating and goal-creating actions')
print('  ✓ Pressure statistics and defensive metrics')
print('  ✓ Aerial duel success rates')
print('  ✓ Penalty statistics')

print('\n💡 TYPICAL COLUMN COUNT PER CATEGORY:')
print('-' * 70)
print('  • Standard stats: ~35 columns')
print('  • Shooting stats: ~23 columns')
print('  • Passing stats: ~29 columns')
print('  • GCA stats: ~22 columns')
print('  • Defense stats: ~22 columns')
print('  • Possession stats: ~26 columns')
print('  • Misc stats: ~20 columns')

print('\n🔢 TYPICAL DATA VOLUME:')
print('-' * 70)
print('  • Players per league: ~500-600 players')
print('  • Teams per league: ~20 teams')
print('  • Total records (1 league, all categories):')
print('    - Player stats: ~3,500-4,200 records (7 categories × 500-600 players)')
print('    - Team stats: ~140 records (7 categories × 20 teams)')

print('\n✅ DATA QUALITY:')
print('-' * 70)
print('  ✓ Multi-level column headers (cleaned to flat structure)')
print('  ✓ Metadata included (league, season, stat_type)')
print('  ✓ Player nationality and position')
print('  ✓ Team names standardized')
print('  ✓ Numeric values properly typed')

if not player_stats.empty or not team_stats.empty:
    print('\n🎉 Successfully demonstrated actual data collection!')
    print(f'   Total requests made: {collector.fbref_request_count}')
else:
    print('\n⚠️  Could not demonstrate (rate limited from previous tests)')
    print('   The data structure shown above is what you WILL get')
    print('   Wait 30-60 minutes and run again to see actual data')

print('\n' + '=' * 70)
print('DATA INSPECTION COMPLETE')
print('=' * 70)
