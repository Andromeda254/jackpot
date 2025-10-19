"""
Search for Correct League IDs
=============================
"""

import requests

API_KEY = "7Pfn2hSW5Ch755ENe6Af71555zqVG9MkLRxfgjmb6aAvuQqu3igelPXtkFzf"
BASE_URL = "https://api.sportmonks.com/v3/football"

print('=' * 80)
print('SEARCHING FOR TOP 5 LEAGUE IDs')
print('=' * 80)

# Search for each league by name
searches = [
    'Premier League',
    'La Liga',
    'Bundesliga',
    'Serie A',
    'Ligue 1'
]

for search_term in searches:
    print(f'\nSearching for: {search_term}')
    print('-' * 80)
    
    url = f"{BASE_URL}/leagues/search/{search_term}"
    params = {'api_token': API_KEY}
    
    try:
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            leagues = data.get('data', [])
            
            print(f"Found {len(leagues)} result(s):")
            for league in leagues[:5]:  # Show first 5
                print(f"  - ID: {league.get('id'):4}, Name: {league.get('name'):30}, Country ID: {league.get('country_id')}")
                
        else:
            print(f"  ❌ Error: {response.status_code}")
            print(f"  Response: {response.text[:200]}")
            
    except Exception as e:
        print(f"  ❌ Exception: {str(e)}")

print('\n' + '=' * 80)
