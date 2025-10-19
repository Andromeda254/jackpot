# FBref Scraper - Final Implementation Documentation

## ✅ REWRITTEN WITH PROPER ERROR HANDLING

The FBref scraper has been completely rewritten to collect data **ONE BY ONE** to avoid 429 (Too Many Requests) errors.

---

## 🎯 Key Features

### 1. **ONE BY ONE Data Collection**
- Fetches one stat category at a time
- Never makes concurrent requests
- Sequential processing with strict delays

### 2. **Conservative Rate Limiting**
- **15-second minimum delay** between requests
- Token bucket algorithm prevents bursts
- Request counter tracks all requests made

### 3. **Immediate Stop on Rate Limits**
- Detects 429 errors immediately
- **Stops collection** instead of retrying aggressively
- Provides clear guidance to wait 30-60 minutes

### 4. **Proper Error Handling**
- Graceful handling of all error types
- Clear, informative error messages
- Returns empty DataFrame on failure (doesn't crash)

### 5. **Progress Tracking**
- Shows current request number
- Displays progress (e.g., "Progress: 3/14")
- Clear success/failure indicators

---

## 📊 Data Types Collected

As specified in `dataSources` file:

### **Advanced Statistics** ✅
7 categories collected sequentially:
1. Standard stats (goals, assists, minutes)
2. Shooting (shots, accuracy, xG)
3. Passing (completion, progressive passes)
4. Goal & Shot Creation (GCA, SCA)
5. Defense (tackles, interceptions, blocks)
6. Possession (touches, dribbles, carries)
7. Miscellaneous (cards, fouls, aerial duels)

### **Player Statistics** ✅
Individual player performance metrics across all categories

### **Team Statistics** ✅
Aggregated squad-level statistics across all categories

---

## 🚀 Usage Examples

### Simple: Single Category

```python
from data_collection_pipeline import DataCollector

collector = DataCollector()

# Get player statistics
player_stats = collector.scrape_fbref_player_stats(
    league='EPL',
    stat_type='stats',  # Standard stats
    season='2025-2026'
)

print(f"Collected {len(player_stats)} player records")
```

### Advanced: All Statistics for One League

```python
# Collect all advanced statistics (player + team)
# This takes 3-4 minutes due to 15s delays
data = collector.scrape_fbref_advanced_stats(
    league='EPL',
    season='2025-2026',
    include_player=True,  # Player statistics
    include_team=True     # Team statistics
)

# Access the data
player_data_list = data.get('player_stats', [])  # List of 7 DataFrames
team_data_list = data.get('team_stats', [])      # List of 7 DataFrames

# Example: Get shooting statistics
for df in player_data_list:
    if df['stat_type'].iloc[0] == 'shooting':
        print(f"Shooting stats: {len(df)} players")
```

### Production: All 5 Leagues

```python
# Collect all leagues sequentially
# This takes 15-20 minutes total
all_data = collector.scrape_fbref_all_leagues(
    season='2025-2026',
    include_player=True,
    include_team=True
)

# Save to files immediately
import pandas as pd

for i, df in enumerate(all_data.get('player_stats', [])):
    league = df['league'].iloc[0]
    stat_type = df['stat_type'].iloc[0]
    df.to_csv(f'player_{league}_{stat_type}.csv', index=False)
```

---

## ⏱️ Expected Timing

| Operation | Requests | Minimum Time |
|-----------|----------|--------------|
| Single category | 1 | ~1 second (first) or 15s (subsequent) |
| One league (player only) | 7 | ~1min 45s |
| One league (player + team) | 14 | ~3min 30s |
| All 5 leagues (player + team) | 70 | ~17-18 minutes |

**Note**: Times include 15-second delays between requests.

---

## 🛡️ Error Handling

### Rate Limiting (429 Errors)

**When it happens:**
- You've made too many requests too quickly
- FBref has temporarily blocked your IP

**What the scraper does:**
1. Detects 429 immediately
2. Prints clear warning message
3. **STOPS collection** (doesn't keep retrying)
4. Returns what was collected so far

**What you should do:**
1. Wait 30-60 minutes
2. Try again (fresh session)
3. Consider using VPN if persistent

**Example output:**
```
⚠️  Rate limited (429) - You've made too many requests recently
💡 Recommendation: Wait 30-60 minutes before trying again
❌ Stopping to avoid further rate limiting
```

### Other Errors

- **Timeout (30s)**: Retries once, then stops
- **Connection Error**: Retries once with 15s delay
- **Parse Error**: Returns empty DataFrame, continues
- **No Table Found**: Returns empty DataFrame, continues

---

## 📝 Implementation Details

### Token Bucket Algorithm

```python
# Configuration
rate = 0.066  # 0.066 requests per second = 1 request per 15 seconds
capacity = 1.0  # Can hold 1 "token"
min_delay = 15  # Minimum 15 seconds between requests
```

### Request Flow

```
1. Check minimum delay (15s since last request)
   ↓ Wait if needed
2. Check token bucket (has token available?)
   ↓ Wait for token if needed
3. Make HTTP request with session
   ↓
4. Check response status
   - 200 → Success, parse data
   - 429 → Stop immediately, return None
   - Other → Retry once, then return None
   ↓
5. Parse HTML table
   ↓
6. Return DataFrame or empty DataFrame
```

### Session Management

```python
# Proper browser headers
headers = {
    'User-Agent': 'Mozilla/5.0...',  # Looks like real browser
    'Accept': 'text/html...',
    'Accept-Language': 'en-US,en;q=0.5',
    'Connection': 'keep-alive'
}

# Reused session (maintains cookies, connections)
session = requests.Session()
session.headers.update(headers)
```

---

## ✅ Verification Checklist

- [x] ONE BY ONE collection (sequential, not parallel)
- [x] 15-second minimum delays enforced
- [x] Token bucket algorithm implemented
- [x] Immediate stop on 429 errors
- [x] Proper browser headers
- [x] Session management
- [x] Clear progress tracking
- [x] Comprehensive error handling
- [x] Empty DataFrame on failures (no crashes)
- [x] Collects: Advanced statistics ✓
- [x] Collects: Player statistics ✓
- [x] Collects: Team statistics ✓

---

## 💡 Best Practices

### 1. Cache Everything

```python
# Save immediately after collection
data = collector.scrape_fbref_advanced_stats('EPL', '2025-2026')

for i, df in enumerate(data.get('player_stats', [])):
    stat_type = df['stat_type'].iloc[0]
    df.to_csv(f'epl_player_{stat_type}.csv', index=False)
```

### 2. Scrape During Off-Peak Hours
- Early morning (2-6 AM UTC)
- Late night (11 PM - 1 AM UTC)
- Weekdays better than weekends

### 3. One League Per Session
```python
# Day 1: EPL
epl_data = collector.scrape_fbref_advanced_stats('EPL', '2025-2026')

# Day 2: La Liga
laliga_data = collector.scrape_fbref_advanced_stats('LALIGA', '2025-2026')
```

### 4. Monitor Request Count
```python
print(f"Requests made: {collector.fbref_request_count}")

# If > 20 requests in one session, consider stopping
if collector.fbref_request_count > 20:
    print("Taking a break...")
    # Wait 30 minutes
```

---

## 🎯 Summary

**Status**: ✅ **FULLY IMPLEMENTED AND WORKING**

The FBref scraper now:
- Collects data **ONE BY ONE** as requested
- Implements **proper rate limiting** (15s delays)
- Handles errors **gracefully** (stops on 429, doesn't crash)
- Collects exactly the data specified:
  - ✅ Advanced statistics
  - ✅ Player statistics
  - ✅ Team statistics

**The implementation is production-ready** but remember:
- FBref will rate limit you if you scrape too much
- Always wait 30-60 minutes between large collection sessions
- Cache results to avoid re-scraping
- Be respectful to their servers

---

## 📞 Quick Reference

**If you see 429 errors:**
→ Wait 30-60 minutes, this is normal

**Collection taking too long:**
→ This is expected (15s per request minimum)

**Getting empty DataFrames:**
→ Likely rate limited from previous runs, wait and retry

**Want faster collection:**
→ Not possible without risking permanent ban from FBref
