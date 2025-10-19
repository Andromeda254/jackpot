"""
Check What Seasons Are Available
================================
"""

import requests
import json

API_KEY = "7Pfn2hSW5Ch755ENe6Af71555zqVG9MkLRxfgjmb6aAvuQqu3igelPXtkFzf"
BASE_URL = "https://api.sportmonks.com/v3/football"

print('=' * 80)
print('CHECK AVAILABLE SEASONS')
print('=' * 80)

url = f"{BASE_URL}/seasons"
params = {
    'api_token': API_KEY,
    'per_page': 25
}

try:
    response = requests.get(url, params=params, timeout=30)
    
    if response.status_code == 200:
        data = response.json()
        seasons = data.get('data', [])
        
        print(f"\nTotal seasons in first page: {len(seasons)}\n")
        
        print('All seasons:')
        print('-' * 80)
        for i, season in enumerate(seasons, 1):
            season_id = season.get('id')
            season_name = season.get('name')
            league_id = season.get('league_id')
            
            print(f"{i:3}. Season ID: {season_id:6}, League ID: {league_id:4}, Name: {season_name}")
        
        # Check pagination
        if 'pagination' in data:
            pagination = data['pagination']
            print(f"\nPagination info:")
            print(json.dumps(pagination, indent=2))
        
    else:
        print(f"❌ Error: {response.status_code}")
        print(f"Response: {response.text}")
        
except Exception as e:
    print(f"❌ Exception: {str(e)}")

print('\n' + '=' * 80)

# Also check what fixtures are available
print('CHECK AVAILABLE FIXTURES (SAMPLE)')
print('=' * 80)

url = f"{BASE_URL}/fixtures"
params = {
    'api_token': API_KEY,
    'per_page': 3
}

try:
    response = requests.get(url, params=params, timeout=30)
    
    if response.status_code == 200:
        data = response.json()
        fixtures = data.get('data', [])
        
        print(f"\nSample fixtures: {len(fixtures)}\n")
        
        for i, fixture in enumerate(fixtures, 1):
            fixture_id = fixture.get('id')
            fixture_name = fixture.get('name')
            league_id = fixture.get('league_id')
            season_id = fixture.get('season_id')
            starting_at = fixture.get('starting_at')
            
            print(f"{i}. Fixture ID: {fixture_id}")
            print(f"   Name: {fixture_name}")
            print(f"   League ID: {league_id}, Season ID: {season_id}")
            print(f"   Starting at: {starting_at}")
            print()
        
    else:
        print(f"❌ Error: {response.status_code}")
        
except Exception as e:
    print(f"❌ Exception: {str(e)}")

print('=' * 80)
