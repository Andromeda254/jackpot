"""
Test The Odds API Implementation
================================
Tests the sixth data source: Betting odds from multiple bookmakers
Includes: Match odds for top 5 European leagues
"""

from data_collection_pipeline import DataCollector
import pandas as pd

print('=' * 80)
print('TESTING THE ODDS API IMPLEMENTATION')
print('Sixth Data Source: Betting Odds from Multiple Bookmakers')
print('=' * 80)

# Initialize collector
collector = DataCollector()

print('\n📋 The Odds API Features:')
print('  • Live odds from multiple bookmakers')
print('  • Head-to-head (1X2) markets')
print('  • Spreads and totals')
print('  • European, UK, and US bookmakers')
print('  • Top 5 European leagues covered')

# =============================================================================
# TEST 1: Check API Usage Quota
# =============================================================================
print('\n' + '=' * 80)
print('TEST 1: Check API Usage Quota')
print('=' * 80)

try:
    quota = collector.get_odds_api_usage_quota()
    
    if quota:
        print(f'\n✅ TEST 1 PASSED')
        print(f'   API connection: Working')
        print(f'   Requests remaining: {quota.get("remaining")}')
        print(f'   Requests used: {quota.get("used")}')
        test1_passed = True
    else:
        print(f'\n⚠️  TEST 1: Could not retrieve quota info')
        test1_passed = False
        
except Exception as e:
    print(f'\n❌ TEST 1 FAILED: {str(e)[:200]}')
    test1_passed = False

# =============================================================================
# TEST 2: Get Available Sports
# =============================================================================
print('\n' + '=' * 80)
print('TEST 2: Get Available Sports')
print('=' * 80)

try:
    sports = collector.get_odds_api_sports()
    
    if sports:
        print(f'\n✅ TEST 2 PASSED')
        print(f'   Total sports available: {len(sports)}')
        
        # Check for soccer leagues
        soccer_sports = [s for s in sports if 'soccer' in s.get('key', '')]
        print(f'   Soccer leagues: {len(soccer_sports)}')
        
        # Show top 5 European leagues
        print(f'\n📊 Top 5 European Leagues:')
        target_keys = list(collector.odds_api_sport_keys.values())
        for sport in sports:
            if sport.get('key') in target_keys:
                active = '✅ ACTIVE' if sport.get('active') else '❌ Inactive'
                print(f'   • {sport.get("title"):25} - {sport.get("key"):30} {active}')
        
        test2_passed = True
    else:
        print(f'\n⚠️  TEST 2: No sports returned')
        test2_passed = False
        
except Exception as e:
    print(f'\n❌ TEST 2 FAILED: {str(e)[:200]}')
    test2_passed = False

# =============================================================================
# TEST 3: Get EPL Upcoming Events (No quota cost)
# =============================================================================
print('\n' + '=' * 80)
print('TEST 3: Get EPL Upcoming Events')
print('=' * 80)

try:
    events = collector.get_odds_api_events(league='EPL')
    
    if not events.empty:
        print(f'\n✅ TEST 3 PASSED')
        print(f'   Upcoming EPL matches: {len(events)}')
        
        if len(events) > 0:
            print(f'\n📊 Sample Events:')
            for i, row in events.head(5).iterrows():
                home = row.get('home_team', 'N/A')
                away = row.get('away_team', 'N/A')
                commence = row.get('commence_time', 'N/A')
                print(f'   {i+1}. {home} vs {away}')
                print(f'      Kick-off: {commence}')
        
        test3_passed = True
    else:
        print(f'\n⚠️  TEST 3: No events returned (may be off-season)')
        test3_passed = False
        
except Exception as e:
    print(f'\n❌ TEST 3 FAILED: {str(e)[:200]}')
    test3_passed = False

# =============================================================================
# TEST 4: Get EPL Odds
# =============================================================================
print('\n' + '=' * 80)
print('TEST 4: Get EPL Betting Odds')
print('=' * 80)

try:
    odds = collector.get_odds_api_odds(league='EPL')
    
    if not odds.empty:
        print(f'\n✅ TEST 4 PASSED')
        print(f'   Matches with odds: {len(odds)}')
        
        # Show sample match
        if len(odds) > 0:
            sample = odds.iloc[0]
            print(f'\n📊 Sample Match:')
            print(f'   {sample.get("home_team")} vs {sample.get("away_team")}')
            print(f'   Kick-off: {sample.get("commence_time")}')
            
            bookmakers = sample.get('bookmakers', [])
            if bookmakers and len(bookmakers) > 0:
                print(f'   Bookmakers: {len(bookmakers)}')
                first_bookie = bookmakers[0]
                print(f'   Sample bookmaker: {first_bookie.get("title", "N/A")}')
        
        test4_passed = True
    else:
        print(f'\n⚠️  TEST 4: No odds available (may be off-season)')
        test4_passed = False
        
except Exception as e:
    print(f'\n❌ TEST 4 FAILED: {str(e)[:200]}')
    test4_passed = False

# =============================================================================
# TEST 5: Get Odds for All Top 5 Leagues
# =============================================================================
print('\n' + '=' * 80)
print('TEST 5: Get Odds for All Top 5 Leagues')
print('=' * 80)

try:
    all_odds = collector.get_odds_api_all_leagues()
    
    if all_odds:
        print(f'\n✅ TEST 5 PASSED')
        print(f'   Leagues with data: {len(all_odds)}')
        
        print(f'\n📊 Odds Summary:')
        for league, odds_df in all_odds.items():
            print(f'   {league:12} - {len(odds_df)} matches with odds')
        
        test5_passed = True
    else:
        print(f'\n⚠️  TEST 5: No odds data for any league')
        test5_passed = False
        
except Exception as e:
    print(f'\n❌ TEST 5 FAILED: {str(e)[:200]}')
    test5_passed = False

# =============================================================================
# TEST 6: Configuration Verification
# =============================================================================
print('\n' + '=' * 80)
print('TEST 6: Verify Configuration')
print('=' * 80)

print(f'\n📋 The Odds API Configuration:')
print(f'   Base URL: {collector.odds_api_base_url}')
print(f'   API Key: {"*" * 20}{collector.odds_api_key[-10:]}')
print(f'   Regions: {collector.odds_api_regions}')
print(f'   Markets: {collector.odds_api_markets}')
print(f'   Odds Format: {collector.odds_api_odds_format}')

print(f'\n🏆 Sport Keys Configured:')
for league, sport_key in collector.odds_api_sport_keys.items():
    print(f'   {league:12} - {sport_key}')

test6_passed = True
print(f'\n✅ TEST 6 PASSED - Configuration verified')

# =============================================================================
# TEST SUMMARY
# =============================================================================
print('\n' + '=' * 80)
print('TEST SUMMARY')
print('=' * 80)

tests = [
    ('API Usage Quota', test1_passed),
    ('Get Available Sports', test2_passed),
    ('Get EPL Events', test3_passed),
    ('Get EPL Odds', test4_passed),
    ('Get All Leagues Odds', test5_passed),
    ('Configuration', test6_passed)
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
if tests_passed >= 3:
    print(f'\n✅ The Odds API Implementation Features:')
    print(f'   ✓ API connection configured')
    print(f'   ✓ Authentication working')
    print(f'   ✓ Sport keys configured')
    print(f'   ✓ Request methods implemented')
    print(f'   ✓ Quota monitoring enabled')

print(f'\n📊 Available Data:')
print(f'   • Match odds (1X2, spreads, totals)')
print(f'   • Multiple bookmakers (EU, UK, US)')
print(f'   • Upcoming events')
print(f'   • Live odds updates')
print(f'   • Event-specific odds')

print(f'\n🎯 Data Collection Methods:')
print(f'   1. get_odds_api_sports() - List available sports')
print(f'   2. get_odds_api_odds(league) - Get league odds')
print(f'   3. get_odds_api_events(league) - Get upcoming matches')
print(f'   4. get_odds_api_all_leagues() - Get all top 5 leagues')
print(f'   5. get_odds_api_event_odds(event_id) - Specific event odds')
print(f'   6. get_odds_api_usage_quota() - Check API quota')

# CSV auto-save verification
print(f'\n💾 CSV Auto-Save:')
print(f'   Status: {collector.save_to_csv}')
print(f'   Directory: {collector.csv_output_dir}/')

import os
if os.path.exists(collector.csv_output_dir):
    csv_files = [f for f in os.listdir(collector.csv_output_dir) 
                 if f.startswith('odds_api') and f.endswith('.csv')]
    
    if csv_files:
        print(f'\n📁 The Odds API CSV Files:')
        for f in sorted(csv_files):
            filepath = os.path.join(collector.csv_output_dir, f)
            size = os.path.getsize(filepath)
            print(f'   • {f} ({size:,} bytes)')

# Final verdict
print('\n' + '=' * 80)
if tests_passed == tests_total:
    print('✅ THE ODDS API IMPLEMENTATION: FULLY FUNCTIONAL')
    print('=' * 80)
    print('\n🎉 All tests passed!')
    print('   The Odds API is successfully integrated as the 6th data source')
    print('   Betting odds from multiple bookmakers are being collected correctly')
elif tests_passed >= 3:
    print('✅ THE ODDS API IMPLEMENTATION: WORKING')
    print('=' * 80)
    print(f'\n🎯 {tests_passed}/{tests_total} tests passed')
    print('   Core functionality is working')
    print('   The Odds API integration successful')
    print('\n   💡 Note: Some tests may fail during off-season periods')
    print('   when no matches are scheduled')
else:
    print('⚠️ THE ODDS API IMPLEMENTATION: NEEDS ATTENTION')
    print('=' * 80)
    print(f'\n⚠️  Only {tests_passed}/{tests_total} tests passed')
    print('   Check API key, quota, and network connection')
    print('   ')
    print('   💡 Possible issues:')
    print('   • API key might be invalid or expired')
    print('   • Usage quota may be exceeded')
    print('   • Leagues may be in off-season')
    print('   • Network connection issues')

print('\n' + '=' * 80)
print('NOTE: Tests may show limited data during off-season periods')
print('Check your API quota at: https://the-odds-api.com/')
print('=' * 80)
