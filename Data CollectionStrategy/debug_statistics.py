"""
Debug script to check what's happening with statistics fetching
"""
import requests
import json

# API Configuration
api_key = "c5f0ae1a80bb3a48c0ee5f544ddd4d70"
base_url = "https://v3.football.api-sports.io"

headers = {
    'x-rapidapi-key': api_key,
    'x-rapidapi-host': 'v3.football.api-sports.io'
}

print('=' * 70)
print('DEBUG: API-FOOTBALL STATISTICS STRUCTURE')
print('=' * 70)

# First, get a few fixtures
print('\n[Step 1] Getting first few fixtures...')
url = f"{base_url}/fixtures"
params = {
    'league': 39,  # EPL
    'season': 2023,
    'status': 'FT'
}

response = requests.get(url, headers=headers, params=params)
data = response.json()

if data.get('response'):
    fixtures = data['response']
    print(f"Found {len(fixtures)} fixtures")
    
    # Get first fixture ID
    first_fixture = fixtures[0]
    fixture_id = first_fixture.get('fixture', {}).get('id')
    print(f"\nFirst fixture ID: {fixture_id}")
    print(f"Has 'statistics' key: {'statistics' in first_fixture}")
    
    # Now fetch this specific fixture to see if it has statistics
    print(f"\n[Step 2] Fetching fixture {fixture_id} by ID to check for statistics...")
    url2 = f"{base_url}/fixtures"
    params2 = {'ids': str(fixture_id)}
    
    response2 = requests.get(url2, headers=headers, params=params2)
    data2 = response2.json()
    
    print(f"Status Code: {response2.status_code}")
    print(f"Response keys: {data2.keys()}")
    print(f"Results: {data2.get('results', 0)}")
    print(f"Errors: {data2.get('errors', 'None')}")
    
    if data2.get('response') and len(data2['response']) > 0:
        detailed_fixture = data2['response'][0]
        print(f"Has 'statistics' key: {'statistics' in detailed_fixture}")
        print(f"Available keys: {list(detailed_fixture.keys())}")
        
        if 'statistics' in detailed_fixture:
            stats = detailed_fixture.get('statistics', [])
            print(f"Number of teams in statistics: {len(stats)}")
            
            if len(stats) > 0:
                print(f"\nFirst team statistics structure:")
                print(json.dumps(stats[0], indent=2)[:500])
        else:
            print("\n⚠️ No statistics found in detailed fixture response")
    else:
        print("\n⚠️ No data in response or empty response")
    
    # Check what data is actually available
    print("\n[Step 3] Checking original fixture structure...")
    print("Keys in first fixture:")
    print(list(first_fixture.keys()))
    
else:
    print("No fixtures returned")

print('\n' + '=' * 70)
