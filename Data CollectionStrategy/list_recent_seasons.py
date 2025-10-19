"""
List Recent Seasons
==================
Get all recent seasons and identify top 5 leagues
"""

import requests

API_KEY = "7Pfn2hSW5Ch755ENe6Af71555zqVG9MkLRxfgjmb6aAvuQqu3igelPXtkFzf"
BASE_URL = "https://api.sportmonks.com/v3/football"

print('=' * 80)
print('LIST RECENT SEASONS')
print('=' * 80)

url = f"{BASE_URL}/seasons"
params = {
    'api_token': API_KEY,
    'per_page': 100  # Get more seasons
}

try:
    response = requests.get(url, params=params, timeout=30)
    
    if response.status_code == 200:
        data = response.json()
        seasons = data.get('data', [])
        
        print(f"\nTotal seasons retrieved: {len(seasons)}\n")
        
        # Target league IDs
        target_leagues = {
            8: 'EPL',
            564: 'LALIGA',
            82: 'BUNDESLIGA',
            384: 'SERIE A',
            301: 'LIGUE 1'
        }
        
        # Filter for our leagues and recent seasons (2024+)
        relevant_seasons = []
        for season in seasons:
            league_id = season.get('league_id')
            season_name = season.get('name', '')
            
            if league_id in target_leagues:
                # Check if it's a recent season (contains 2024 or 2025)
                if '2024' in season_name or '2025' in season_name:
                    relevant_seasons.append({
                        'league': target_leagues[league_id],
                        'league_id': league_id,
                        'season_id': season.get('id'),
                        'season_name': season_name,
                        'is_current': season.get('is_current', False)
                    })
        
        # Sort by league
        relevant_seasons.sort(key=lambda x: (x['league'], -x['season_id']))
        
        print('Top 5 Leagues - Recent Seasons (2024/2025):')
        print('-' * 80)
        
        current_league = None
        season_ids = {}
        
        for season in relevant_seasons:
            if season['league'] != current_league:
                current_league = season['league']
                print(f"\n{current_league}:")
            
            marker = ' ⭐ CURRENT' if season['is_current'] else ''
            print(f"  ID: {season['season_id']:6}, Name: {season['season_name']:25}{marker}")
            
            # Save the first (most recent) season for each league
            if season['league'] not in season_ids:
                season_ids[season['league']] = season['season_id']
        
        print('\n' + '=' * 80)
        print('RECOMMENDED CONFIGURATION')
        print('=' * 80)
        print('\nself.sportmonks_season_ids = {')
        for league in ['EPL', 'LALIGA', 'BUNDESLIGA', 'SERIE A', 'LIGUE 1']:
            if league in season_ids:
                print(f"    \'{league}\': {season_ids[league]},")
        print('}')
        
    else:
        print(f"❌ Error: {response.status_code}")
        print(f"Response: {response.text[:500]}")
        
except Exception as e:
    print(f"❌ Exception: {str(e)}")

print('\n' + '=' * 80)
