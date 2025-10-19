# Quick Start Guide - Six Data Sources

## 🚀 Get Started in 5 Minutes

```python
from data_collection_pipeline import DataCollector

# Initialize the collector (all 6 sources ready!)
collector = DataCollector()
```

---

## 📊 Six Data Sources Quick Reference

### 1️⃣ Football-Data.co.uk - Historical CSV

```python
# Get historical matches with odds
data = collector.load_football_data_csv('EPL', '2324')
```

**Use for**: Backtesting strategies, historical odds

---

### 2️⃣ API-Football - Real-time Fixtures

```python
# Get current season fixtures
fixtures = collector.get_fixtures_by_league_and_season(39, 2024)

# Get live standings
standings = collector.get_standings(39, 2024)
```

**Use for**: Live matches, current season data

---

### 3️⃣ FBref - Advanced Statistics

```python
# Get player xG statistics
xg_stats = collector.scrape_fbref_player_stats('EPL', 'shooting', '2024-2025')

# Get all advanced stats
all_stats = collector.scrape_fbref_advanced_stats('EPL', '2024-2025')
```

**Use for**: Player analysis, advanced metrics

---

### 4️⃣ ClubElo - Team Strength

```python
# Get team Elo ratings
elo = collector.get_clubelo_league_teams('EPL')

# Get team history
history = collector.get_clubelo_team_history('Arsenal')
```

**Use for**: Team strength comparison, predictions

---

### 5️⃣ SportMonks - xG & Predictions

```python
# Get team xG
xg = collector.get_sportmonks_xg_by_team(team_id=18)

# Get AI predictions
predictions = collector.get_sportmonks_predictions(fixture_id)

# Get injuries
players = collector.get_sportmonks_players_by_team(18, include_injuries=True)
```

**Use for**: xG analysis, predictions, injuries

---

### 6️⃣ The Odds API - Betting Odds ✅ NEW

```python
# Get current odds (uses quota)
odds = collector.get_odds_api_odds('EPL')

# Get upcoming matches (FREE - no quota)
events = collector.get_odds_api_events('EPL')

# Get all leagues
all_odds = collector.get_odds_api_all_leagues()

# Check quota (FREE)
quota = collector.get_odds_api_usage_quota()
```

**Use for**: Value betting, odds comparison, arbitrage

---

## 🎯 Common Use Cases

### Value Betting Strategy

```python
# 1. Get team strength
elo = collector.get_clubelo_league_teams('EPL')

# 2. Get odds
odds = collector.get_odds_api_odds('EPL')

# 3. Compare
# Find where Elo-based probability > market probability
```

### Match Prediction

```python
# 1. Get historical data
historical = collector.load_football_data_csv('EPL', '2324')

# 2. Get team stats
stats = collector.scrape_fbref_team_stats('EPL', 'stats', '2024-2025')

# 3. Get Elo ratings
elo = collector.get_clubelo_league_teams('EPL')

# 4. Build your model
```

### Player Scouting

```python
# 1. Get player xG
xg = collector.scrape_fbref_player_stats('EPL', 'shooting', '2024-2025')

# 2. Get passing stats
passing = collector.scrape_fbref_player_stats('EPL', 'passing', '2024-2025')

# 3. Get team strength context
elo = collector.get_clubelo_league_teams('EPL')

# 4. Analyze undervalued players
```

### Odds Comparison

```python
# Get odds from 44 bookmakers
odds = collector.get_odds_api_odds('EPL')

# Find best odds for each outcome
for match in odds.itertuples():
    bookmakers = match.bookmakers
    # Compare 44 bookmakers to find best value
```

---

## 💾 CSV Auto-Save

All data automatically saved to `fbref_data/` directory:

```python
collector.save_to_csv = True  # Default: enabled
collector.csv_output_dir = 'fbref_data'  # Default location
```

---

## 📊 API Quota Management

```python
# The Odds API - Check before making requests
quota = collector.get_odds_api_usage_quota()
print(f"Remaining: {quota['remaining']}")

# SportMonks - Monitor in response headers
# API-Football - 100 requests/day
# Others - No limits
```

---

## 🎉 Quick Test

```python
from data_collection_pipeline import DataCollector

collector = DataCollector()

print("Testing all 6 data sources...")

# 1. Football-Data
print("1. Historical data:", len(collector.load_football_data_csv('EPL', '2324')))

# 2. API-Football  
print("2. Current fixtures:", len(collector.get_fixtures_by_league_and_season(39, 2024)))

# 3. FBref
print("3. Player stats:", len(collector.scrape_fbref_player_stats('EPL', 'stats', '2024-2025')))

# 4. ClubElo
print("4. Team Elo:", len(collector.get_clubelo_league_teams('EPL')))

# 5. SportMonks
print("5. Fixtures:", len(collector.get_sportmonks_fixtures('EPL')))

# 6. The Odds API
print("6. Betting odds:", len(collector.get_odds_api_odds('EPL')))

print("\n✅ All 6 data sources working!")
```

---

## 📚 Documentation Files

- `SIX_DATA_SOURCES_COMPLETE.md` - Complete overview
- `ODDS_API_IMPLEMENTATION.md` - The Odds API details
- `CLUBELO_IMPLEMENTATION.md` - ClubElo details
- `SPORTMONKS_COMPLETE_SUMMARY.md` - SportMonks details
- `FINAL_SCRAPER_DOCUMENTATION.md` - FBref details

---

**Status**: ✅ **ALL 6 SOURCES READY TO USE**

Start collecting data now! 🚀
