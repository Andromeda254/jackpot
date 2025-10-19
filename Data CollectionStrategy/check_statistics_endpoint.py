"""
Check if there's a separate statistics endpoint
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
print('CHECKING STATISTICS ENDPOINTS')
print('=' * 70)

# Get a fixture ID first
url = f"{base_url}/fixtures"
params = {
    'league': 39,
    'season': 2023,
    'status': 'FT'
}

response = requests.get(url, headers=headers, params=params)
data = response.json()

if data.get('response') and len(data['response']) > 0:
    fixture_id = data['response'][0].get('fixture', {}).get('id')
    print(f"Using fixture ID: {fixture_id}")
    
    # Try /fixtures/statistics endpoint
    print('\n[Test 1] Trying /fixtures/statistics endpoint...')
    url_stats = f"{base_url}/fixtures/statistics"
    params_stats = {'fixture': fixture_id}
    
    response_stats = requests.get(url_stats, headers=headers, params=params_stats)
    data_stats = response_stats.json()
    
    print(f"Status Code: {response_stats.status_code}")
    print(f"Response keys: {data_stats.keys()}")
    print(f"Results: {data_stats.get('results', 0)}")
    print(f"Errors: {data_stats.get('errors', 'None')}")
    
    if data_stats.get('response') and len(data_stats['response']) > 0:
        print(f"\n✓ Statistics endpoint works!")
        print(f"Number of teams: {len(data_stats['response'])}")
        print(f"\nSample statistics structure:")
        print(json.dumps(data_stats['response'][0], indent=2)[:800])
    else:
        print("\n✗ Statistics endpoint didn't return data")
    
    # Also check what free plan has access to
    print('\n[Test 2] Checking /status for plan details...')
    url_status = f"{base_url}/status"
    response_status = requests.get(url_status, headers=headers)
    data_status = response_status.json()
    
    if data_status.get('response'):
        print(json.dumps(data_status['response'], indent=2))

else:
    print("Could not get fixtures")

print('\n' + '=' * 70)
