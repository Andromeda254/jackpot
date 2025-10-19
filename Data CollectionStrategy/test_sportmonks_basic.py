"""
Basic SportMonks API Test
=========================
Simple test to verify API key and check available data
"""

import requests
import json

API_KEY = "7Pfn2hSW5Ch755ENe6Af71555zqVG9MkLRxfgjmb6aAvuQqu3igelPXtkFzf"
BASE_URL = "https://api.sportmonks.com/v3/football"

print('=' * 80)
print('SPORTMONKS BASIC API TEST')
print('=' * 80)

# Test 1: Simple leagues request
print('\nTest 1: Get all leagues')
print('-' * 80)

url = f"{BASE_URL}/leagues"
params = {'api_token': API_KEY}

try:
    response = requests.get(url, params=params, timeout=30)
    print(f"Status Code: {response.status_code}")
    print(f"URL: {response.url}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Success!")
        print(f"Leagues returned: {len(data.get('data', []))}")
        
        # Show first league
        if data.get('data'):
            first_league = data['data'][0]
            print(f"\nSample league:")
            print(json.dumps(first_league, indent=2)[:500])
    else:
        print(f"❌ Error: {response.status_code}")
        print(f"Response: {response.text[:500]}")
        
except Exception as e:
    print(f"❌ Exception: {str(e)}")

# Test 2: Try to get fixtures without filters
print('\n\nTest 2: Get fixtures (no filters)')
print('-' * 80)

url = f"{BASE_URL}/fixtures"
params = {'api_token': API_KEY, 'per_page': 5}

try:
    response = requests.get(url, params=params, timeout=30)
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Success!")
        print(f"Fixtures returned: {len(data.get('data', []))}")
        
        # Show subscription info from meta
        if 'subscription' in data:
            print(f"\nSubscription info:")
            print(json.dumps(data['subscription'], indent=2))
            
        if 'rate_limit' in data:
            print(f"\nRate limit info:")
            print(json.dumps(data['rate_limit'], indent=2))
    else:
        print(f"❌ Error: {response.status_code}")
        print(f"Response: {response.text[:500]}")
        
except Exception as e:
    print(f"❌ Exception: {str(e)}")

# Test 3: Get specific league info
print('\n\nTest 3: Get Premier League info')
print('-' * 80)

url = f"{BASE_URL}/leagues/8"  # Premier League ID
params = {'api_token': API_KEY}

try:
    response = requests.get(url, params=params, timeout=30)
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Success!")
        print(f"\nLeague data:")
        print(json.dumps(data.get('data', {}), indent=2)[:800])
    else:
        print(f"❌ Error: {response.status_code}")
        print(f"Response: {response.text[:500]}")
        
except Exception as e:
    print(f"❌ Exception: {str(e)}")

# Test 4: Get seasons
print('\n\nTest 4: Get seasons')
print('-' * 80)

url = f"{BASE_URL}/seasons"
params = {'api_token': API_KEY, 'per_page': 10}

try:
    response = requests.get(url, params=params, timeout=30)
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        data = response.json()
        print(f"✅ Success!")
        print(f"Seasons returned: {len(data.get('data', []))}")
        
        # Show recent seasons
        if data.get('data'):
            print(f"\nRecent seasons:")
            for season in data['data'][:5]:
                print(f"  - ID: {season.get('id')}, Name: {season.get('name')}")
    else:
        print(f"❌ Error: {response.status_code}")
        print(f"Response: {response.text[:500]}")
        
except Exception as e:
    print(f"❌ Exception: {str(e)}")

print('\n' + '=' * 80)
print('TEST COMPLETE')
print('=' * 80)
