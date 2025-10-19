"""
Find Correct Season IDs for SportMonks
======================================
Find the current season IDs for top 5 leagues
"""

import requests

API_KEY = "7Pfn2hSW5Ch755ENe6Af71555zqVG9MkLRxfgjmb6aAvuQqu3igelPXtkFzf"
BASE_URL = "https://api.sportmonks.com/v3/football"

print('=' * 80)
print('FINDING CURRENT SEASON IDs FOR TOP 5 LEAGUES')
print('=' * 80)

leagues = {
    'EPL': 8,
    'LALIGA': 564,
    'BUNDESLIGA': 82,
    'SERIE A': 384,
    'LIGUE 1': 301
}

for league_name, league_id in leagues.items():
    print(f'\n{league_name} (League ID: {league_id})')
    print('-' * 80)
    
    url = f"{BASE_URL}/leagues/{league_id}"
    params = {
        'api_token': API_KEY,
        'include': 'currentseason;latestseason'
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            league_data = data.get('data', {})
            
            print(f"League: {league_data.get('name')}")
            
            # Get current season
            if 'currentseason' in league_data:
                current = league_data['currentseason']
                print(f"  Current Season: {current.get('name')} (ID: {current.get('id')})")
            
            # Get latest season
            if 'latestseason' in league_data:
                latest = league_data['latestseason']
                print(f"  Latest Season:  {latest.get('name')} (ID: {latest.get('id')})")
                
        else:
            print(f"  ❌ Error: {response.status_code}")
            
    except Exception as e:
        print(f"  ❌ Exception: {str(e)}")

print('\n' + '=' * 80)
print('SEARCH COMPLETE')
print('=' * 80)
