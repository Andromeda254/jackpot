# FBref.com Scraping - Usage Guide & Best Practices

## ✅ Rate Limit Handling - IMPLEMENTED

The FBref scraper now includes robust rate limit handling:

### Features Implemented

1. **Exponential Backoff Retry Logic**
   - Automatically retries failed requests
   - Wait times: 10s → 20s → 40s (up to 3 retries)
   - Handles 429 (Too Many Requests) errors gracefully

2. **User-Agent Header**
   - Requests appear as legitimate browser traffic
   - Reduces likelihood of being blocked

3. **Conservative Delays**
   - 8-second delay between each request
   - Prevents overwhelming the server

4. **Error Recovery**
   - Continues scraping even if some requests fail
   - Returns empty DataFrame instead of crashing

## 🚀 Usage Examples

### Basic Usage - Single League, Single Stat Type

```python
from data_collection_pipeline import DataCollector

collector = DataCollector()

# Scrape player statistics
player_stats = collector.scrape_fbref_player_stats(
    league='EPL',
    stat_type='shooting',  # stats, shooting, passing, defense, etc.
    season='2025-2026'
)

print(f"Collected {len(player_stats)} player records")
```

### Advanced Usage - Multiple Stat Types

```python
# Get all advanced statistics for one league
# Takes ~2-3 minutes per league
data = collector.scrape_fbref_advanced_stats(
    league='EPL',
    season='2025-2026',
    include_player=True,
    include_team=True
)

# Access the data
player_data_list = data['player_stats']  # List of DataFrames
team_data_list = data['team_stats']      # List of DataFrames

# Each category is a separate DataFrame
for df in player_data_list:
    stat_type = df['stat_type'].iloc[0]
    print(f"{stat_type}: {len(df)} records")
```

### Full Collection - All 5 Leagues

```python
# Scrape all 5 leagues (takes 10-15 minutes)
all_data = collector.scrape_fbref_all_leagues(
    season='2025-2026',
    include_player=True,
    include_team=True
)

print(f"Total player stat categories: {len(all_data['player_stats'])}")
print(f"Total team stat categories: {len(all_data['team_stats'])}")
```

## ⚠️ Important Notes

### Rate Limiting

FBref.com has rate limits to protect their servers:

- **Initial requests**: Usually work fine
- **After 5-10 requests**: May start getting 429 errors
- **Cool-down period**: Wait 30-60 minutes before retrying

### Current Behavior

If you see "Rate limited (429)" messages:
- ✅ This is EXPECTED and NORMAL
- ✅ The retry logic is WORKING CORRECTLY
- ✅ It will automatically retry with exponential backoff
- ⚠️ If all retries fail, it means you need to wait longer

### Best Practices

1. **Cache Your Data**
   ```python
   # Save to CSV after scraping
   player_stats.to_csv('epl_player_stats.csv', index=False)
   
   # Load from cache next time
   import pandas as pd
   cached_data = pd.read_csv('epl_player_stats.csv')
   ```

2. **Scrape During Off-Peak Hours**
   - Late night or early morning (UTC)
   - Less likely to hit rate limits

3. **Scrape One League at a Time**
   ```python
   # Day 1: EPL
   epl_data = collector.scrape_fbref_advanced_stats('EPL', '2025-2026')
   
   # Day 2: LALIGA
   laliga_data = collector.scrape_fbref_advanced_stats('LALIGA', '2025-2026')
   ```

4. **Use Longer Delays for Large Scrapes**
   - Modify the code to use 10-15 second delays if needed
   - Better to be conservative than get blocked

## 📊 Available Stat Types

### Player Statistics
- `stats`: Standard stats (goals, assists, minutes, etc.)
- `shooting`: Shot metrics, accuracy, xG
- `passing`: Pass completion, progressive passes
- `gca`: Goal and shot creation actions
- `defense`: Tackles, interceptions, blocks
- `possession`: Touches, dribbles, carries
- `misc`: Cards, fouls, aerial duels

### Team Statistics
Same categories as player stats, but aggregated at team level.

## 🐛 Troubleshooting

### Getting 429 Errors Immediately

**Problem**: FBref has temporarily rate-limited your IP

**Solution**:
1. Wait 30-60 minutes
2. Use a VPN to change IP (if necessary)
3. Scrape less frequently

### Empty DataFrames Returned

**Problem**: Table structure changed or not found

**Solution**:
1. Check the URL manually in a browser
2. Verify the league code and season format
3. Check FBref hasn't changed their HTML structure

### Slow Scraping

**Problem**: Taking longer than expected

**Solution**:
- This is NORMAL and EXPECTED
- 8 seconds between requests = ~450 requests/hour
- Full dataset (5 leagues × 7 stat types × 2 (player+team)) = 70 requests
- Expected time: ~10 minutes minimum

## 💻 Production Code Example

```python
import time
from data_collection_pipeline import DataCollector
import pandas as pd

def scrape_with_error_handling(collector, league, season):
    """
    Scrape with proper error handling and retry logic
    """
    max_attempts = 3
    
    for attempt in range(max_attempts):
        try:
            print(f"Attempt {attempt + 1}/{max_attempts} for {league}")
            
            data = collector.scrape_fbref_advanced_stats(
                league=league,
                season=season,
                include_player=True,
                include_team=True
            )
            
            if data:
                # Save immediately
                for i, df in enumerate(data.get('player_stats', [])):
                    df.to_csv(f'cache/{league}_player_{i}.csv', index=False)
                
                for i, df in enumerate(data.get('team_stats', [])):
                    df.to_csv(f'cache/{league}_team_{i}.csv', index=False)
                
                print(f"✓ {league} complete and cached")
                return data
            
        except Exception as e:
            print(f"✗ Attempt {attempt + 1} failed: {e}")
            if attempt < max_attempts - 1:
                wait = 60 * (attempt + 1)  # 60s, 120s, 180s
                print(f"Waiting {wait}s before retry...")
                time.sleep(wait)
    
    return None

# Usage
collector = DataCollector()
leagues = ['EPL', 'LALIGA', 'SERIE A', 'BUNDESLIGA', 'LIGUE 1']

for league in leagues:
    print(f"\n{'='*70}")
    print(f"Scraping {league}...")
    print(f"{'='*70}")
    
    result = scrape_with_error_handling(collector, league, '2025-2026')
    
    if result:
        print(f"✓ {league} successful")
    else:
        print(f"✗ {league} failed - will retry later")
    
    # Wait between leagues
    print("Waiting 5 minutes before next league...")
    time.sleep(300)
```

## ✅ Summary

- ✅ Rate limit handling is **WORKING CORRECTLY**
- ✅ Retry logic with exponential backoff **IMPLEMENTED**
- ✅ User-Agent headers **ADDED**
- ✅ Conservative delays (8s) **IN PLACE**
- ⚠️ If you hit rate limits, **WAIT 30-60 minutes**
- 💡 Always **CACHE YOUR DATA** after scraping
