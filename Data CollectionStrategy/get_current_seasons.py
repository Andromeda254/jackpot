"""
Get Current Seasons for Top 5 Leagues
=====================================
"""

import requests

API_KEY = "7Pfn2hSW5Ch755ENe6Af71555zqVG9MkLRxfgjmb6aAvuQqu3igelPXtkFzf"
BASE_URL = "https://api.sportmonks.com/v3/football"

print('=' * 80)
print('GET CURRENT SEASONS FOR TOP 5 LEAGUES')
print('=' * 80)

leagues = {
    'EPL': 8,
    'LALIGA': 564,
    'BUNDESLIGA': 82,
    'SERIE A': 384,
    'LIGUE 1': 301
}

print('\nMethod: Get seasons and filter for each league\n')

season_ids = {}

for league_name, league_id in leagues.items():
    print(f'{league_name} (League ID: {league_id})')
    print('-' * 80)
    
    url = f"{BASE_URL}/seasons"
    params = {
        'api_token': API_KEY,
        'filters': f'leagueId:{league_id}',
        'per_page': 10
    }
    
    try:
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            seasons = data.get('data', [])
            
            print(f"Found {len(seasons)} season(s):")
            
            # Sort by ID (newer seasons have higher IDs)
            seasons_sorted = sorted(seasons, key=lambda x: x.get('id', 0), reverse=True)
            
            for i, season in enumerate(seasons_sorted[:5]):  # Show top 5
                season_id = season.get('id')
                season_name = season.get('name')
                is_current = season.get('is_current', False)
                
                marker = ' ⭐ CURRENT' if is_current else ''
                print(f"  {i+1}. ID: {season_id:6}, Name: {season_name:20}{marker}")
                
                # Save the current or most recent season
                if i == 0 or is_current:
                    season_ids[league_name] = season_id
                
        else:
            print(f"  ❌ Error: {response.status_code}")
            
    except Exception as e:
        print(f"  ❌ Exception: {str(e)}")
    
    print()

print('=' * 80)
print('RECOMMENDED SEASON IDs FOR CONFIGURATION')
print('=' * 80)
print('\nself.sportmonks_season_ids = {')
for league, season_id in season_ids.items():
    print(f"    '{league}': {season_id},")
print('}')
print('\n' + '=' * 80)
