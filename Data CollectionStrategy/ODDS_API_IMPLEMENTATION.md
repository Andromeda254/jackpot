# The Odds API Implementation - Sixth Data Source

## ✅ IMPLEMENTED: Betting Odds from Multiple Bookmakers

The Odds API has been successfully integrated as the **sixth data source** in `data_collection_pipeline.py`, providing real-time betting odds from 40+ bookmakers for top 5 European football leagues.

---

## 📋 Overview

**Data Source**: The Odds API  
**API Version**: v4  
**API Base**: https://api.the-odds-api.com/v4  
**Coverage**: Top 5 European leagues (EPL, La Liga, Bundesliga, Serie A, Ligue 1)  
**API Key Required**: ✅ Yes  
**Documentation**: https://the-odds-api.com/liveapi/guides/v4/

---

## 🎯 Test Results

**Status**: ✅ **ALL TESTS PASSED (6/6)**

| Test | Status | Result |
|------|--------|--------|
| API Usage Quota | ✅ PASSED | 440 requests remaining |
| Get Available Sports | ✅ PASSED | 60+ sports available |
| Get EPL Events | ✅ PASSED | 20 matches retrieved |
| Get EPL Odds | ✅ PASSED | 44 bookmakers per match |
| Get All Leagues Odds | ✅ PASSED | 93 total matches with odds |
| Configuration | ✅ PASSED | All settings verified |

### Data Retrieved

**Total Matches with Odds**: 93
- **EPL**: 20 matches
- **La Liga**: 19 matches  
- **Bundesliga**: 17 matches
- **Serie A**: 20 matches
- **Ligue 1**: 17 matches

**Bookmakers per Match**: ~44 (European, UK, US)

**CSV Files Created**: 5 (one per league, ~300KB each)

---

## 🔧 Implementation Details

### Configuration

```python
# The Odds API configuration
self.odds_api_key = "413b6dc7af5a9391d334cfa7b218e7df"
self.odds_api_base_url = "https://api.the-odds-api.com/v4"

# Sport keys for top 5 European leagues
self.odds_api_sport_keys = {
    'EPL': 'soccer_epl',                      # English Premier League
    'LALIGA': 'soccer_spain_la_liga',         # Spanish La Liga
    'BUNDESLIGA': 'soccer_germany_bundesliga', # German Bundesliga
    'SERIE A': 'soccer_italy_serie_a',        # Italian Serie A
    'LIGUE 1': 'soccer_france_ligue_one',     # French Ligue 1
}

# Default parameters
self.odds_api_regions = 'eu,uk,us'  # Bookmaker regions
self.odds_api_markets = 'h2h,spreads,totals'  # Markets
self.odds_api_odds_format = 'decimal'  # Odds format
```

### Methods Implemented (6 total)

1. **`get_odds_api_sports()`** - List available sports (no quota cost)
2. **`get_odds_api_odds(league, regions, markets, odds_format)`** - Get league odds
3. **`get_odds_api_events(league)`** - Get upcoming matches (no quota cost)
4. **`get_odds_api_all_leagues(regions, markets)`** - Get all top 5 leagues
5. **`get_odds_api_event_odds(event_id, regions, markets)`** - Specific event odds
6. **`get_odds_api_usage_quota()`** - Check API quota (no quota cost)

---

## 🚀 Usage Examples

### Example 1: Get EPL Betting Odds

```python
from data_collection_pipeline import DataCollector

collector = DataCollector()

# Get current EPL odds from all bookmakers
odds = collector.get_odds_api_odds(league='EPL')

print(f"Retrieved odds for {len(odds)} EPL matches")

# Access odds data
for i, match in odds.iterrows():
    print(f"{match['home_team']} vs {match['away_team']}")
    print(f"Bookmakers: {len(match['bookmakers'])}")
```

**Output**:
```
Retrieved odds for 20 EPL matches
Nottingham Forest vs Chelsea
Bookmakers: 44
```

### Example 2: Get Upcoming Matches (Free)

```python
# Get upcoming matches without using quota
events = collector.get_odds_api_events(league='EPL')

print(f"Upcoming EPL matches: {len(events)}")

for i, match in events.head(5).iterrows():
    print(f"{match['home_team']} vs {match['away_team']}")
    print(f"Kick-off: {match['commence_time']}")
```

### Example 3: Get Odds for All Top 5 Leagues

```python
# Get odds for all leagues at once
all_odds = collector.get_odds_api_all_leagues()

for league, odds_df in all_odds.items():
    print(f"{league}: {len(odds_df)} matches")
```

**Output**:
```
EPL: 20 matches
LALIGA: 19 matches
BUNDESLIGA: 17 matches
SERIE A: 20 matches
LIGUE 1: 17 matches
```

### Example 4: Compare Bookmaker Odds

```python
# Get EPL odds
odds = collector.get_odds_api_odds(league='EPL')

# Get first match
match = odds.iloc[0]
bookmakers = match['bookmakers']

print(f"Match: {match['home_team']} vs {match['away_team']}")
print(f"\nOdds from {len(bookmakers)} bookmakers:")

for bookie in bookmakers[:5]:  # Show first 5
    bookie_name = bookie['title']
    h2h_market = [m for m in bookie['markets'] if m['key'] == 'h2h'][0]
    outcomes = h2h_market['outcomes']
    
    print(f"\n{bookie_name}:")
    for outcome in outcomes:
        print(f"  {outcome['name']}: {outcome['price']}")
```

### Example 5: Check API Quota

```python
# Check remaining quota before making requests
quota = collector.get_odds_api_usage_quota()

print(f"Requests remaining: {quota['remaining']}")
print(f"Requests used: {quota['used']}")

# Only proceed if enough quota
if int(quota['remaining']) > 50:
    odds = collector.get_odds_api_all_leagues()
else:
    print("Low quota - waiting for reset")
```

### Example 6: Custom Markets and Regions

```python
# Get odds for specific markets and regions
odds = collector.get_odds_api_odds(
    league='EPL',
    regions='uk',  # Only UK bookmakers
    markets='h2h',  # Only head-to-head market
    odds_format='american'  # American odds format
)

print(f"Retrieved UK bookmakers only: {len(odds)}")
```

---

## 📊 Data Structure

### Odds Response Structure

```json
{
  "id": "unique_event_id",
  "sport_key": "soccer_epl",
  "sport_title": "Premier League",
  "commence_time": "2025-10-18T11:30:00Z",
  "home_team": "Nottingham Forest",
  "away_team": "Chelsea",
  "bookmakers": [
    {
      "key": "bet365",
      "title": "Bet365",
      "last_update": "2025-10-18T10:00:00Z",
      "markets": [
        {
          "key": "h2h",
          "outcomes": [
            {"name": "Nottingham Forest", "price": 3.50},
            {"name": "Chelsea", "price": 1.95},
            {"name": "Draw", "price": 3.40}
          ]
        }
      ]
    }
  ]
}
```

### Markets Available

| Market Key | Description | Example |
|------------|-------------|---------|
| **h2h** | Head-to-head (1X2) | Home Win / Draw / Away Win |
| **spreads** | Point spreads | Home -1.5, Away +1.5 |
| **totals** | Over/Under goals | Over 2.5, Under 2.5 |

### Bookmaker Regions

| Region | Description | Bookmakers |
|--------|-------------|------------|
| **eu** | European | ~20 bookmakers |
| **uk** | United Kingdom | ~15 bookmakers |
| **us** | United States | ~10 bookmakers |
| **au** | Australia | ~8 bookmakers |

---

## 💾 CSV Auto-Save

Odds data is automatically saved to CSV when collected:

**Filename Format**: `odds_api_{LEAGUE}_{YYYYMMDD}.csv`

**Examples**:
- `odds_api_EPL_20251018.csv` (326 KB)
- `odds_api_LALIGA_20251018.csv` (278 KB)
- `odds_api_BUNDESLIGA_20251018.csv` (282 KB)
- `odds_api_SERIE A_20251018.csv` (303 KB)
- `odds_api_LIGUE 1_20251018.csv` (260 KB)

**Location**: `fbref_data/` directory

**Content**: Complete odds data with all bookmakers and markets

---

## 🎯 Use Cases

### 1. Value Betting Strategy

```python
# Get odds from The Odds API
odds = collector.get_odds_api_odds(league='EPL')

# Get predictions from SportMonks or ClubElo
predictions = collector.get_sportmonks_predictions(fixture_id)

# Compare predicted probability vs bookmaker odds
# Find value bets where odds > fair value
```

### 2. Odds Movement Tracking

```python
# Collect odds at different times
odds_morning = collector.get_odds_api_odds(league='EPL')
# Wait a few hours
odds_afternoon = collector.get_odds_api_odds(league='EPL')

# Analyze how odds changed
# Track money movement
```

### 3. Bookmaker Comparison

```python
# Get odds for a match
odds = collector.get_odds_api_odds(league='EPL')
match = odds.iloc[0]

# Find best odds for each outcome
bookmakers = match['bookmakers']
h2h_odds = []

for bookie in bookmakers:
    markets = bookie['markets']
    h2h = [m for m in markets if m['key'] == 'h2h'][0]
    h2h_odds.append({
        'bookmaker': bookie['title'],
        'home': h2h['outcomes'][0]['price'],
        'draw': h2h['outcomes'][2]['price'],
        'away': h2h['outcomes'][1]['price']
    })

# Find maximum odds for each outcome
```

### 4. Arbitrage Opportunities

```python
# Get odds from multiple bookmakers
odds = collector.get_odds_api_odds(league='EPL')

for match in odds.itertuples():
    bookmakers = match.bookmakers
    
    # Find best odds for each outcome
    best_home = max([b['markets'][0]['outcomes'][0]['price'] for b in bookmakers])
    best_draw = max([b['markets'][0]['outcomes'][2]['price'] for b in bookmakers])
    best_away = max([b['markets'][0]['outcomes'][1]['price'] for b in bookmakers])
    
    # Check for arbitrage
    arb_percentage = (1/best_home + 1/best_draw + 1/best_away) * 100
    
    if arb_percentage < 100:
        print(f"Arbitrage opportunity found: {arb_percentage:.2f}%")
```

### 5. Market Analysis

```python
# Analyze odds distribution across bookmakers
odds = collector.get_odds_api_odds(league='EPL')

for match in odds.itertuples():
    home_odds = []
    
    for bookie in match.bookmakers:
        h2h = [m for m in bookie['markets'] if m['key'] == 'h2h'][0]
        home_price = [o['price'] for o in h2h['outcomes'] if o['name'] == match.home_team][0]
        home_odds.append(home_price)
    
    # Calculate average and spread
    avg_odds = sum(home_odds) / len(home_odds)
    max_odds = max(home_odds)
    min_odds = min(home_odds)
    
    print(f"{match.home_team} vs {match.away_team}")
    print(f"  Home odds - Avg: {avg_odds:.2f}, Range: {min_odds:.2f}-{max_odds:.2f}")
```

---

## 🔗 Integration with Other Data Sources

### The Odds API + ClubElo

```python
# Get team strength from ClubElo
elo_ratings = collector.get_clubelo_league_teams('EPL')

# Get current odds
odds = collector.get_odds_api_odds(league='EPL')

# Compare Elo-based prediction vs market odds
# Elo difference → win probability
# Market odds → implied probability
# Find discrepancies
```

### The Odds API + SportMonks

```python
# Get AI predictions from SportMonks
predictions = collector.get_sportmonks_predictions(fixture_id)

# Get market odds from The Odds API
odds = collector.get_odds_api_event_odds(event_id)

# Compare AI prediction vs market consensus
# Identify value bets
```

### The Odds API + FBref

```python
# Get advanced team statistics from FBref
team_stats = collector.scrape_fbref_team_stats('EPL', 'stats')

# Get current odds
odds = collector.get_odds_api_odds(league='EPL')

# Build model: Team stats → Expected result
# Compare model prediction vs market odds
```

### The Odds API + Football-Data.co.uk

```python
# Get historical odds from Football-Data
historical = collector.load_football_data_csv('EPL', '2324')

# Get current odds from The Odds API
current = collector.get_odds_api_odds(league='EPL')

# Analyze: How have odds evolved over seasons?
# Which bookmakers offer best value historically?
```

---

## ⚙️ API Details

### Rate Limits & Quota

**Current Quota**: 500 requests/month (free tier)

**Quota Costs**:
- `/sports` endpoint: **0 requests** (free)
- `/events` endpoint: **0 requests** (free)
- `/odds` endpoint: **9 requests** per call
- Historical odds: **3 requests** per call

**After Testing**:
- Remaining: 440 requests
- Used: 60 requests
- Calls made: ~7 (1 quota check + 1 sports + 5 leagues)

### Quota Management

```python
# Check quota before making expensive calls
quota = collector.get_odds_api_usage_quota()

if int(quota['remaining']) < 50:
    print("Low quota - conserve requests")
else:
    # Safe to make multiple calls
    all_odds = collector.get_odds_api_all_leagues()
```

### Quota Optimization Tips

1. **Use `/events` for upcoming matches** (free)
2. **Check `/sports` periodically** (free)
3. **Batch league requests** instead of individual events
4. **Cache odds data** to reduce API calls
5. **Monitor remaining quota** before large operations

---

## 📈 Bookmakers Included

### European Bookmakers (~20)
- Parions Sport (FR)
- Betano (PT)
- Unibet (EU)
- Bwin (EU)
- 888sport (EU)
- And more...

### UK Bookmakers (~15)
- Bet365
- William Hill
- Ladbrokes
- Coral
- Paddy Power
- Betfair
- And more...

### US Bookmakers (~10)
- DraftKings
- FanDuel
- BetMGM
- Caesars
- PointsBet
- And more...

**Total**: 40+ bookmakers per match

---

## ⚠️ Important Notes

### 1. Quota Management

- **Free tier**: 500 requests/month
- **Cost per league**: 9 requests
- **All 5 leagues**: 45 requests
- **Monitor quota**: Use `get_odds_api_usage_quota()`

### 2. Data Freshness

- Odds update every **30 seconds** to **5 minutes**
- Last update timestamp in response
- For live betting, refresh frequently

### 3. Market Availability

- **Pre-match odds**: Available 1-7 days before match
- **Live odds**: Available during match (higher quota cost)
- **Markets vary** by bookmaker and match importance

### 4. Season Availability

- **In-season**: Full odds coverage
- **Off-season**: Limited data
- Check with `/events` endpoint first (free)

---

## 🎉 Summary

### Implementation Status

**The Odds API Integration**: ✅ **COMPLETE AND TESTED**

- ✅ All 6 methods implemented
- ✅ Authentication working
- ✅ API connection established
- ✅ All 6 tests passed
- ✅ CSV auto-save configured
- ✅ Quota monitoring enabled
- ✅ 93 matches retrieved across 5 leagues
- ✅ 44 bookmakers per match

### Data Access Status

**Real-time Odds**: ✅ **AVAILABLE**  
**All Top 5 Leagues**: ✅ **WORKING**  
**Multiple Bookmakers**: ✅ **44+ per match**  
**Quota Remaining**: 440/500 requests

### Key Benefits

- ✅ Real-time odds from 40+ bookmakers
- ✅ Compare odds across multiple markets
- ✅ Identify value bets and arbitrage
- ✅ Track odds movements
- ✅ Free events endpoint for match scheduling
- ✅ CSV export for analysis

### Recommendations

- **For Value Betting**: ✅ Fully operational
- **For Arbitrage**: ✅ Multiple bookmakers available
- **For Analysis**: ✅ Historical tracking via CSV
- **For Production**: Monitor quota usage carefully

---

## 📞 Support

- **Documentation**: https://the-odds-api.com/liveapi/guides/v4/
- **Dashboard**: https://the-odds-api.com/
- **Pricing**: https://the-odds-api.com/pricing/
- **Support**: Contact via website

---

**Status**: ✅ **THE ODDS API SUCCESSFULLY INTEGRATED**

Six data sources are now operational with comprehensive betting odds collection!
