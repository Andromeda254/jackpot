"""
Test script to verify improved rate limit handling for FBref scraping
"""
from data_collection_pipeline import DataCollector
import time

collector = DataCollector()

print('=' * 70)
print('TESTING FBREF RATE LIMIT HANDLING')
print('=' * 70)

print('\n⚙️ Improvements:')
print('  • Retry logic with exponential backoff (10s, 20s, 40s)')
print('  • User-Agent header added')
print('  • Increased delay between requests (8 seconds)')
print('  • Maximum 3 retries per request')

# Test 1: Single request with retry logic
print('\n' + '=' * 70)
print('[TEST 1] Single request - Player stats')
print('-' * 70)

try:
    start_time = time.time()
    
    player_stats = collector.scrape_fbref_player_stats(
        league='EPL',
        stat_type='stats',
        season='2025-2026'
    )
    
    elapsed = time.time() - start_time
    
    if not player_stats.empty:
        print(f'\n✅ Success!')
        print(f'   • Players: {len(player_stats)}')
        print(f'   • Columns: {len(player_stats.columns)}')
        print(f'   • Time taken: {elapsed:.1f}s')
    else:
        print('\n❌ Failed to fetch data')
        
except Exception as e:
    print(f'\n❌ Error: {e}')

# Test 2: Sequential requests with delay
print('\n' + '=' * 70)
print('[TEST 2] Sequential requests (3 different stat types)')
print('Note: 8-second delay between requests to respect rate limits')
print('-' * 70)

stat_types = ['stats', 'shooting', 'passing']
results = []

for i, stat_type in enumerate(stat_types, 1):
    try:
        print(f'\n[{i}/{len(stat_types)}] Fetching {stat_type}...')
        start_time = time.time()
        
        df = collector.scrape_fbref_player_stats(
            league='EPL',
            stat_type=stat_type,
            season='2025-2026'
        )
        
        elapsed = time.time() - start_time
        
        if not df.empty:
            results.append({
                'stat_type': stat_type,
                'status': '✅',
                'records': len(df),
                'time': elapsed
            })
            print(f'   ✓ Success: {len(df)} records in {elapsed:.1f}s')
        else:
            results.append({
                'stat_type': stat_type,
                'status': '❌',
                'records': 0,
                'time': elapsed
            })
            print(f'   ✗ Failed')
        
        # Wait before next request
        if i < len(stat_types):
            print(f'   Waiting 8 seconds before next request...')
            time.sleep(8)
            
    except Exception as e:
        results.append({
            'stat_type': stat_type,
            'status': '❌',
            'error': str(e)
        })
        print(f'   ✗ Error: {e}')

# Summary
print('\n' + '=' * 70)
print('SUMMARY')
print('=' * 70)

success_count = sum(1 for r in results if r['status'] == '✅')
total_count = len(results)

print(f'\n📊 Results: {success_count}/{total_count} successful')

for result in results:
    if result['status'] == '✅':
        print(f"  {result['status']} {result['stat_type']:15} - {result['records']} records, {result['time']:.1f}s")
    else:
        error_msg = result.get('error', 'Failed')[:50]
        print(f"  {result['status']} {result['stat_type']:15} - {error_msg}")

print('\n✨ Rate Limit Handling Features:')
print('  ✓ Exponential backoff on 429 errors')
print('  ✓ User-Agent header for legitimate requests')
print('  ✓ 8-second delay between requests')
print('  ✓ Automatic retry up to 3 times')

print('\n💡 Recommendations:')
print('  • Use scrape_fbref_advanced_stats() for comprehensive data collection')
print('  • Allow sufficient time (5-10 minutes for full dataset)')
print('  • Monitor for 429 errors and increase delays if needed')
print('  • Cache data locally to avoid repeated requests')

print('\n' + '=' * 70)
print('RATE LIMIT HANDLING TEST COMPLETED')
print('=' * 70)
