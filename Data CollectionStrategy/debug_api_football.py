"""
Debug script to check API-Football responses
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
print('API-FOOTBALL DEBUG TEST')
print('=' * 70)

# Test 1: Check API Status
print('\n[TEST 1] Checking API status...')
print('-' * 70)

try:
    url = f"{base_url}/status"
    response = requests.get(url, headers=headers)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
except Exception as e:
    print(f"Error: {e}")

# Test 2: Try to get fixtures with different parameters
print('\n[TEST 2] Testing fixtures endpoint (EPL, league_id=39, season=2025)...')
print('-' * 70)

try:
    url = f"{base_url}/fixtures"
    params = {
        'league': 39,
        'season': 2025,
        'status': 'FT'
    }
    response = requests.get(url, headers=headers, params=params)
    print(f"URL: {response.url}")
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Response keys: {data.keys()}")
    print(f"Results: {data.get('results', 0)}")
    print(f"Errors: {data.get('errors', 'None')}")
    
    if data.get('response'):
        print(f"Number of fixtures: {len(data['response'])}")
        if len(data['response']) > 0:
            print(f"\nFirst fixture sample:")
            print(json.dumps(data['response'][0], indent=2)[:500])
    else:
        print(f"Full response: {json.dumps(data, indent=2)}")
except Exception as e:
    print(f"Error: {e}")

# Test 3: Try season 2024
print('\n[TEST 3] Testing fixtures endpoint (EPL, league_id=39, season=2024)...')
print('-' * 70)

try:
    url = f"{base_url}/fixtures"
    params = {
        'league': 39,
        'season': 2024,
        'status': 'FT'
    }
    response = requests.get(url, headers=headers, params=params)
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Results: {data.get('results', 0)}")
    print(f"Errors: {data.get('errors', 'None')}")
    
    if data.get('response') and len(data['response']) > 0:
        print(f"✓ Found {len(data['response'])} fixtures for 2024 season")
except Exception as e:
    print(f"Error: {e}")

# Test 4: Try to get standings
print('\n[TEST 4] Testing standings endpoint (EPL, season=2024)...')
print('-' * 70)

try:
    url = f"{base_url}/standings"
    params = {
        'league': 39,
        'season': 2024
    }
    response = requests.get(url, headers=headers, params=params)
    print(f"Status Code: {response.status_code}")
    data = response.json()
    print(f"Results: {data.get('results', 0)}")
    print(f"Errors: {data.get('errors', 'None')}")
    
    if data.get('response') and len(data['response']) > 0:
        print(f"✓ Found standings data")
        standings = data['response'][0].get('league', {}).get('standings', [[]])[0]
        print(f"Number of teams: {len(standings)}")
except Exception as e:
    print(f"Error: {e}")

print('\n' + '=' * 70)
print('DEBUG TEST COMPLETED')
print('=' * 70)
