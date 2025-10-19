"""
Example Usage: Updated FBref Scraper Implementation
====================================================
Demonstrates the improved scraper with:
- HTML comment table extraction
- Multi-method table finding
- Better data cleaning
- Professional logging
"""

from data_collection_pipeline import DataCollector
import logging

# Enable detailed logging to see the improvements
logging.getLogger().setLevel(logging.INFO)

print('=' * 70)
print('UPDATED FBREF SCRAPER - DEMONSTRATION')
print('Improved with fbref_scraper.py patterns')
print('=' * 70)

# Initialize collector
collector = DataCollector()

print('\n✨ New Features:')
print('  1. HTML comment table extraction')
print('  2. Multi-method table finding (3 fallbacks)')
print('  3. Cleaner column names (no "Unnamed" artifacts)')
print('  4. Duplicate header removal')
print('  5. Professional logging with timestamps')

# =============================================================================
# EXAMPLE 1: Player Statistics with Advanced Stats
# =============================================================================
print('\n' + '=' * 70)
print('EXAMPLE 1: Player Shooting Statistics')
print('(Often hidden in HTML comments - now properly extracted)')
print('=' * 70)

# Shooting stats are often in commented tables
player_shooting = collector.scrape_fbref_player_stats(
    league='EPL',
    stat_type='shooting',
    season='2025-2026'
)

if not player_shooting.empty:
    print(f'\n✅ SUCCESS!')
    print(f'   Records: {len(player_shooting)}')
    print(f'   Columns: {len(player_shooting.columns)}')
    
    # Show improved column names (no "Unnamed" artifacts)
    print(f'\n📊 Sample Column Names (cleaned):')
    for i, col in enumerate(player_shooting.columns[:10], 1):
        print(f'   {i:2}. {col}')
    
    # Show data has no duplicate headers
    print(f'\n📝 First row check (should be data, not headers):')
    print(f'   First value: {player_shooting.iloc[0, 0]}')
    print(f'   Column name: {player_shooting.columns[0]}')
    print(f'   ✓ No duplicate headers!' if str(player_shooting.iloc[0, 0]) != str(player_shooting.columns[0]) else '   ⚠️ Duplicate header detected')

else:
    print('\n⚠️  Rate limited - expected if running many tests')

# =============================================================================
# EXAMPLE 2: Team Statistics
# =============================================================================
print('\n' + '=' * 70)
print('EXAMPLE 2: Team Passing Statistics')
print('(Squad tables also often commented)')
print('=' * 70)

team_passing = collector.scrape_fbref_team_stats(
    league='EPL',
    stat_type='passing',
    season='2025-2026'
)

if not team_passing.empty:
    print(f'\n✅ SUCCESS!')
    print(f'   Teams: {len(team_passing)}')
    print(f'   Columns: {len(team_passing.columns)}')
    
    print(f'\n📊 Column Names (cleaned and organized):')
    for i, col in enumerate(team_passing.columns[:8], 1):
        print(f'   {i}. {col}')

# =============================================================================
# EXAMPLE 3: Advanced Statistics Collection
# =============================================================================
print('\n' + '=' * 70)
print('EXAMPLE 3: Comprehensive Advanced Statistics')
print('Multi-method finding ensures all tables are captured')
print('=' * 70)

print('\nCollecting multiple stat categories...')
print('Each uses 3 methods to find tables for maximum reliability\n')

# These stat types often have tables in comments
stat_categories = ['stats', 'gca', 'possession']

results = {}
for stat_type in stat_categories:
    print(f'\n[{stat_categories.index(stat_type)+1}/{len(stat_categories)}] {stat_type}...')
    
    df = collector.scrape_fbref_player_stats(
        league='EPL',
        stat_type=stat_type,
        season='2025-2026'
    )
    
    if not df.empty:
        results[stat_type] = df
        print(f'  ✓ Collected: {len(df)} records')

if results:
    print(f'\n✅ Collected {len(results)}/{len(stat_categories)} categories')
    
    print(f'\n📈 Data Quality Improvements:')
    for stat_type, df in results.items():
        # Check for clean columns
        has_unnamed = any('Unnamed' in str(col) for col in df.columns)
        clean_status = '✓ Clean' if not has_unnamed else '⚠️ Has unnamed'
        
        print(f'   {stat_type:12} - {len(df):3} records, {len(df.columns):2} cols - {clean_status}')

# =============================================================================
# EXAMPLE 4: Logging Benefits
# =============================================================================
print('\n' + '=' * 70)
print('LOGGING BENEFITS')
print('=' * 70)

print('\n📝 The scraper now uses professional logging:')
print('   • Timestamped messages')
print('   • Structured log levels (INFO, WARNING, ERROR)')
print('   • Easy to filter and analyze')
print('   • Better for production monitoring')

print('\n💡 Example log messages you saw above:')
print('   INFO - ✓ Found commented table: stats_shooting')
print('   INFO - ✓ Request successful (Total requests: 3)')
print('   INFO - ✓ Saved to: fbref_data/EPL_player_shooting_2025-2026.csv')

# =============================================================================
# EXAMPLE 5: CSV Auto-Save with Clean Data
# =============================================================================
print('\n' + '=' * 70)
print('CSV AUTO-SAVE WITH CLEAN DATA')
print('=' * 70)

print('\n💾 All collected data is automatically saved with:')
print('   ✓ Clean column names (no "Unnamed" artifacts)')
print('   ✓ No duplicate header rows')
print('   ✓ Proper data types')
print('   ✓ Metadata included (league, season, stat_type)')

if collector.csv_output_dir:
    print(f'\n📁 Output directory: {collector.csv_output_dir}/')
    print(f'   Auto-save enabled: {collector.save_to_csv}')

# =============================================================================
# TECHNICAL COMPARISON
# =============================================================================
print('\n' + '=' * 70)
print('TECHNICAL IMPROVEMENTS')
print('=' * 70)

print('\n🔧 Multi-Method Table Finding:')
print('   Method 1: HTML comment extraction (most reliable)')
print('   Method 2: Standard table finding')
print('   Method 3: All tables fallback')
print('   → Ensures maximum data capture!')

print('\n🧹 Column Name Cleaning:')
print('   Before: "Unnamed: 0_level_0_Player_Name"')
print('   After:  "Player_Name"')
print('   → Cleaner, more usable column names!')

print('\n🗑️ Duplicate Header Removal:')
print('   Automatically removes rows that duplicate column headers')
print('   → Cleaner data, ready for analysis!')

print('\n📊 Data Quality:')
print('   • Multi-level columns flattened intelligently')
print('   • Unnamed columns filtered out')
print('   • Metadata added for traceability')
print('   • CSV files ready for immediate use')

# =============================================================================
# SUMMARY
# =============================================================================
print('\n' + '=' * 70)
print('SUMMARY')
print('=' * 70)

print('\n✅ Updated Implementation Features:')
print('   ✓ HTML comment table extraction')
print('   ✓ 3 fallback methods for table finding')
print('   ✓ Clean column names (no artifacts)')
print('   ✓ Duplicate header removal')
print('   ✓ Professional logging')
print('   ✓ Better error handling')
print('   ✓ CSV auto-save with clean data')

print('\n🎯 Result:')
print('   More robust data collection with higher quality output!')

print('\n💡 Usage remains simple:')
print('   collector.scrape_fbref_player_stats(league, stat_type, season)')
print('   collector.scrape_fbref_team_stats(league, stat_type, season)')
print('   collector.scrape_fbref_advanced_stats(league, season)')

print('\n📚 Documentation:')
print('   • UPDATED_FBREF_IMPLEMENTATION.md - Technical details')
print('   • fbref_scraper.py - Reference implementation')
print('   • CSV_SAVING_GUIDE.md - Auto-save documentation')

print('\n' + '=' * 70)
print('DEMONSTRATION COMPLETE')
print('=' * 70)
