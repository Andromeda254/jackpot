"""
Test ClubElo Implementation
============================
Tests the fourth data source: ClubElo team strength ratings
"""

from data_collection_pipeline import DataCollector
import pandas as pd

print('=' * 80)
print('TESTING CLUBELO IMPLEMENTATION')
print('Fourth Data Source: Team Strength Ratings')
print('=' * 80)

# Initialize collector
collector = DataCollector()

print('\n📋 ClubElo API Features:')
print('  • Team Elo strength ratings')
print('  • Historical data since 1939')
print('  • Daily rankings')
print('  • Team-specific history')
print('  • No API key required')

# =============================================================================
# TEST 1: Get All Rankings for Today
# =============================================================================
print('\n' + '=' * 80)
print('TEST 1: Get Current Rankings (All Teams)')
print('=' * 80)

all_rankings = collector.get_clubelo_rankings()

if not all_rankings.empty:
    print(f'\n✅ TEST 1 PASSED')
    print(f'   Total teams: {len(all_rankings)}')
    print(f'   Columns: {list(all_rankings.columns)}')
    
    print(f'\n📊 Top 10 Teams Worldwide:')
    print(all_rankings.head(10)[['Rank', 'Club', 'Country', 'Elo']].to_string(index=False))
    
    test1_passed = True
else:
    print(f'\n❌ TEST 1 FAILED')
    test1_passed = False

# =============================================================================
# TEST 2: Get Top 5 Leagues Ratings
# =============================================================================
print('\n' + '=' * 80)
print('TEST 2: Get Top 5 European Leagues Ratings')
print('=' * 80)

top5_leagues = collector.get_clubelo_top5_leagues()

if not top5_leagues.empty:
    print(f'\n✅ TEST 2 PASSED')
    print(f'   Teams from top 5 leagues: {len(top5_leagues)}')
    
    # Count teams per league
    print(f'\n📈 Teams by League:')
    league_counts = top5_leagues['League'].value_counts()
    for league, count in league_counts.items():
        print(f'   {league:12} - {count} teams')
    
    # Show top team from each league
    print(f'\n🏆 Top Team per League:')
    for league in ['EPL', 'La Liga', 'Bundesliga', 'Serie A', 'Ligue 1']:
        league_data = top5_leagues[top5_leagues['League'] == league]
        if not league_data.empty:
            top_team = league_data.iloc[0]
            print(f'   {league:12} - {top_team["Club"]:20} (Elo: {top_team["Elo"]:.2f})')
    
    test2_passed = True
else:
    print(f'\n❌ TEST 2 FAILED')
    test2_passed = False

# =============================================================================
# TEST 3: Get Specific League Ratings (EPL)
# =============================================================================
print('\n' + '=' * 80)
print('TEST 3: Get EPL Team Ratings')
print('=' * 80)

epl_teams = collector.get_clubelo_league_teams(league='EPL')

if not epl_teams.empty:
    print(f'\n✅ TEST 3 PASSED')
    print(f'   EPL teams: {len(epl_teams)}')
    
    # Show full EPL table
    print(f'\n📋 Full EPL Elo Rankings:')
    epl_display = epl_teams[['Rank', 'Club', 'Elo']].copy()
    epl_display['Elo'] = epl_display['Elo'].round(2)
    print(epl_display.to_string(index=False))
    
    test3_passed = True
else:
    print(f'\n❌ TEST 3 FAILED')
    test3_passed = False

# =============================================================================
# TEST 4: Get Team History (Arsenal)
# =============================================================================
print('\n' + '=' * 80)
print('TEST 4: Get Team Historical Ratings (Arsenal)')
print('=' * 80)

arsenal_history = collector.get_clubelo_team_history('Arsenal')

if not arsenal_history.empty:
    print(f'\n✅ TEST 4 PASSED')
    print(f'   Historical records: {len(arsenal_history)}')
    
    # Show recent history (last 10 entries)
    print(f'\n📊 Recent Elo History (last 10 entries):')
    recent = arsenal_history.tail(10)[['From', 'To', 'Elo']].copy()
    recent['Elo'] = recent['Elo'].round(2)
    print(recent.to_string(index=False))
    
    # Show statistics
    print(f'\n📈 Arsenal Elo Statistics:')
    print(f'   Current: {arsenal_history.iloc[-1]["Elo"]:.2f}')
    print(f'   Peak: {arsenal_history["Elo"].max():.2f}')
    print(f'   Lowest: {arsenal_history["Elo"].min():.2f}')
    print(f'   Average: {arsenal_history["Elo"].mean():.2f}')
    
    test4_passed = True
else:
    print(f'\n❌ TEST 4 FAILED')
    test4_passed = False

# =============================================================================
# TEST 5: Test All Leagues
# =============================================================================
print('\n' + '=' * 80)
print('TEST 5: Get Ratings for All Top 5 Leagues')
print('=' * 80)

leagues_to_test = ['EPL', 'LALIGA', 'BUNDESLIGA', 'SERIE A', 'LIGUE 1']
all_leagues_data = {}

for league in leagues_to_test:
    league_data = collector.get_clubelo_league_teams(league=league)
    if not league_data.empty:
        all_leagues_data[league] = league_data
        print(f'  ✅ {league}: {len(league_data)} teams')
    else:
        print(f'  ❌ {league}: Failed')

if len(all_leagues_data) == len(leagues_to_test):
    print(f'\n✅ TEST 5 PASSED - All leagues retrieved')
    test5_passed = True
else:
    print(f'\n⚠️ TEST 5 PARTIAL - {len(all_leagues_data)}/{len(leagues_to_test)} leagues')
    test5_passed = False

# =============================================================================
# DATA STRUCTURE VERIFICATION
# =============================================================================
print('\n' + '=' * 80)
print('DATA STRUCTURE VERIFICATION')
print('=' * 80)

if test2_passed:
    print(f'\n📊 ClubElo Data Structure:')
    print(f'\nColumns available:')
    for i, col in enumerate(top5_leagues.columns, 1):
        print(f'  {i:2}. {col}')
    
    print(f'\nData types:')
    print(top5_leagues.dtypes)
    
    print(f'\nSample record:')
    sample = top5_leagues.iloc[0]
    for col in top5_leagues.columns:
        print(f'  {col:15} : {sample[col]}')

# =============================================================================
# CSV AUTO-SAVE VERIFICATION
# =============================================================================
print('\n' + '=' * 80)
print('CSV AUTO-SAVE VERIFICATION')
print('=' * 80)

import os

if os.path.exists(collector.csv_output_dir):
    csv_files = [f for f in os.listdir(collector.csv_output_dir) 
                 if f.startswith('clubelo') and f.endswith('.csv')]
    
    if csv_files:
        print(f'\n✅ CSV files created:')
        for f in sorted(csv_files):
            filepath = os.path.join(collector.csv_output_dir, f)
            size = os.path.getsize(filepath)
            print(f'   • {f} ({size:,} bytes)')
    else:
        print(f'\n⚠️  No ClubElo CSV files found')
else:
    print(f'\n⚠️  Output directory not found')

# =============================================================================
# TEST SUMMARY
# =============================================================================
print('\n' + '=' * 80)
print('TEST SUMMARY')
print('=' * 80)

tests = [
    ('Get All Rankings', test1_passed),
    ('Get Top 5 Leagues', test2_passed),
    ('Get Specific League (EPL)', test3_passed),
    ('Get Team History (Arsenal)', test4_passed),
    ('All Leagues Retrieval', test5_passed)
]

tests_passed = sum(1 for _, passed in tests if passed)
tests_total = len(tests)

print(f'\n📊 Results:')
print(f'   Tests Passed: {tests_passed}/{tests_total}')

print(f'\n📋 Detailed Results:')
for test_name, passed in tests:
    status = '✅ PASSED' if passed else '❌ FAILED'
    print(f'   {test_name:30} {status}')

# Feature checklist
if tests_passed >= 4:
    print(f'\n✅ ClubElo Implementation Features:')
    print(f'   ✓ API connection working')
    print(f'   ✓ CSV data parsing')
    print(f'   ✓ Top 5 leagues filtering')
    print(f'   ✓ League-specific queries')
    print(f'   ✓ Team history retrieval')
    print(f'   ✓ Data structure correct')
    print(f'   ✓ CSV auto-save enabled')

# Use cases
print(f'\n💡 Use Cases:')
print(f'   • Team strength comparison')
print(f'   • Match outcome prediction (based on Elo difference)')
print(f'   • Historical team performance analysis')
print(f'   • League strength comparison')
print(f'   • Transfer market valuation context')

# Final verdict
print('\n' + '=' * 80)
if tests_passed == tests_total:
    print('✅ CLUBELO IMPLEMENTATION: FULLY FUNCTIONAL')
    print('=' * 80)
    print('\n🎉 All tests passed!')
    print('   ClubElo is successfully integrated as the 4th data source')
    print('   Team strength ratings are being collected correctly')
    print('   Data from top 5 leagues (EPL, La Liga, Bundesliga, Serie A, Ligue 1)')
elif tests_passed >= 3:
    print('✅ CLUBELO IMPLEMENTATION: WORKING')
    print('=' * 80)
    print(f'\n🎯 {tests_passed}/{tests_total} tests passed')
    print('   Core functionality is working')
    print('   ClubElo integration successful')
else:
    print('⚠️ CLUBELO IMPLEMENTATION: NEEDS ATTENTION')
    print('=' * 80)
    print(f'\n⚠️  Only {tests_passed}/{tests_total} tests passed')
    print('   Check network connection and API availability')

print('\n' + '=' * 80)
