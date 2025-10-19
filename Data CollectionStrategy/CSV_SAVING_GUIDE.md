# Automatic CSV Saving - FBref Web Scraper

## ✅ IMPLEMENTED: Data Automatically Saved to CSV Files

All data collected by the FBref web scraper is now **automatically saved to CSV files** immediately after successful scraping.

---

## 🎯 Key Features

### 1. **Automatic Saving**
- No manual save required
- Data saved immediately after collection
- Confirmation message shows file location
- Creates directory automatically

### 2. **Organized File Structure**
```
fbref_data/
├── EPL_player_stats_2025-2026.csv
├── EPL_player_shooting_2025-2026.csv
├── EPL_player_passing_2025-2026.csv
├── EPL_player_gca_2025-2026.csv
├── EPL_player_defense_2025-2026.csv
├── EPL_player_possession_2025-2026.csv
├── EPL_player_misc_2025-2026.csv
├── EPL_team_stats_2025-2026.csv
├── EPL_team_shooting_2025-2026.csv
├── EPL_team_passing_2025-2026.csv
... (and more)
```

### 3. **Clear File Naming Convention**
```
{LEAGUE}_{TYPE}_{CATEGORY}_{SEASON}.csv

Examples:
- EPL_player_stats_2025-2026.csv
- LALIGA_team_shooting_2025-2026.csv
- BUNDESLIGA_player_defense_2025-2026.csv
```

**Format breakdown:**
- `LEAGUE`: EPL, LALIGA, SERIE A, BUNDESLIGA, LIGUE 1
- `TYPE`: player or team
- `CATEGORY`: stats, shooting, passing, gca, defense, possession, misc
- `SEASON`: 2025-2026 (or any season you specify)

### 4. **Default Configuration**
```python
# Enabled by default
collector.save_to_csv = True

# Default directory
collector.csv_output_dir = 'fbref_data'
```

---

## 🚀 Usage Examples

### Basic Usage (Auto-save Enabled)

```python
from data_collection_pipeline import DataCollector

# Initialize collector
collector = DataCollector()

# Collect player statistics
# Automatically saves to: fbref_data/EPL_player_stats_2025-2026.csv
player_stats = collector.scrape_fbref_player_stats(
    league='EPL',
    stat_type='stats',
    season='2025-2026'
)

# Console output will show:
# ✅ Successfully scraped 500 player records with 35 columns
# 💾 Saved to: fbref_data/EPL_player_stats_2025-2026.csv
```

### Collect All Advanced Statistics

```python
# Collect all categories (player + team)
# Automatically saves 14 CSV files
data = collector.scrape_fbref_advanced_stats(
    league='EPL',
    season='2025-2026',
    include_player=True,
    include_team=True
)

# Console output shows summary:
# 💾 CSV FILES SAVED:
#   Directory: fbref_data/
#   Total files: 14
#   
#   Player files (7):
#     • EPL_player_stats_2025-2026.csv (500 records)
#     • EPL_player_shooting_2025-2026.csv (500 records)
#     ... (and more)
```

### Custom Output Directory

```python
# Change output directory before collecting
collector.csv_output_dir = "my_football_data"

# Now all files save to my_football_data/ instead
player_stats = collector.scrape_fbref_player_stats(
    league='EPL',
    stat_type='stats',
    season='2025-2026'
)

# Saved to: my_football_data/EPL_player_stats_2025-2026.csv
```

### Disable Auto-Save (Manual Control)

```python
# Disable automatic saving
collector.save_to_csv = False

# Collect data (not saved automatically)
player_stats = collector.scrape_fbref_player_stats(
    league='EPL',
    stat_type='stats',
    season='2025-2026'
)

# Manually save when you want
player_stats.to_csv('custom_filename.csv', index=False)
```

---

## 📂 File Organization

### Single League Collection

```bash
fbref_data/
├── EPL_player_stats_2025-2026.csv          # Standard player stats
├── EPL_player_shooting_2025-2026.csv       # Shooting stats
├── EPL_player_passing_2025-2026.csv        # Passing stats
├── EPL_player_gca_2025-2026.csv            # Goal/shot creation
├── EPL_player_defense_2025-2026.csv        # Defensive actions
├── EPL_player_possession_2025-2026.csv     # Possession stats
├── EPL_player_misc_2025-2026.csv           # Miscellaneous
├── EPL_team_stats_2025-2026.csv            # Team standard stats
├── EPL_team_shooting_2025-2026.csv         # Team shooting
├── EPL_team_passing_2025-2026.csv          # Team passing
├── EPL_team_gca_2025-2026.csv              # Team GCA
├── EPL_team_defense_2025-2026.csv          # Team defense
├── EPL_team_possession_2025-2026.csv       # Team possession
└── EPL_team_misc_2025-2026.csv             # Team misc
```

### Multiple Leagues Collection

```bash
fbref_data/
├── EPL_player_stats_2025-2026.csv
├── EPL_team_stats_2025-2026.csv
├── LALIGA_player_stats_2025-2026.csv
├── LALIGA_team_stats_2025-2026.csv
├── SERIEA_player_stats_2025-2026.csv
├── SERIEA_team_stats_2025-2026.csv
├── BUNDESLIGA_player_stats_2025-2026.csv
├── BUNDESLIGA_team_stats_2025-2026.csv
├── LIGUE1_player_stats_2025-2026.csv
└── LIGUE1_team_stats_2025-2026.csv
... (and more for each category)
```

---

## 💾 CSV File Contents

### Columns Included

Each CSV file contains:
1. **All scraped statistics** (varies by category)
2. **Metadata columns** added automatically:
   - `league`: League name
   - `season`: Season string
   - `stat_type`: Category name

### Example: Player Standard Stats CSV

```csv
Player,Nation,Pos,Squad,Age,MP,Starts,Min,Gls,Ast,G+A,league,season,stat_type
Erling Haaland,NOR,FW,Manchester City,24,15,15,1350,18,5,23,EPL,2025-2026,stats
Mohamed Salah,EGY,FW,Liverpool,32,15,15,1320,14,9,23,EPL,2025-2026,stats
...
```

### Data Types Preserved

- **Numeric columns**: Properly typed (int, float)
- **Text columns**: String type
- **Missing values**: Handled appropriately

---

## 🔄 Loading Saved Data

### Load Single File

```python
import pandas as pd

# Load EPL player statistics
epl_players = pd.read_csv('fbref_data/EPL_player_stats_2025-2026.csv')

print(f"Loaded {len(epl_players)} player records")
print(f"Columns: {list(epl_players.columns)}")
```

### Load Multiple Files

```python
import pandas as pd
import glob

# Load all EPL player files
player_files = glob.glob('fbref_data/EPL_player_*.csv')

all_player_data = {}
for file in player_files:
    stat_type = file.split('_')[2]  # Extract stat type
    df = pd.read_csv(file)
    all_player_data[stat_type] = df

print(f"Loaded {len(all_player_data)} categories")
```

### Combine Multiple Leagues

```python
import pandas as pd

# Load same category from multiple leagues
leagues = ['EPL', 'LALIGA', 'SERIEA', 'BUNDESLIGA', 'LIGUE1']

all_leagues_data = []
for league in leagues:
    file = f'fbref_data/{league}_player_stats_2025-2026.csv'
    df = pd.read_csv(file)
    all_leagues_data.append(df)

# Combine into single DataFrame
combined = pd.concat(all_leagues_data, ignore_index=True)

print(f"Combined data: {len(combined)} total players from {len(leagues)} leagues")
```

---

## ⚙️ Configuration Options

### Change Save Directory

```python
# Before collecting data
collector.csv_output_dir = "season_2025_2026"

# Create subdirectories
collector.csv_output_dir = "data/football/fbref"

# All files now save to the new location
```

### Enable/Disable Auto-Save

```python
# Disable
collector.save_to_csv = False

# Re-enable
collector.save_to_csv = True
```

### Check Configuration

```python
print(f"Auto-save: {collector.save_to_csv}")
print(f"Directory: {collector.csv_output_dir}")
```

---

## 📊 File Management

### Check Saved Files

```python
import os

# List all saved files
files = os.listdir(collector.csv_output_dir)
print(f"Saved files: {len(files)}")
for file in sorted(files):
    print(f"  • {file}")
```

### Check File Sizes

```python
import os

total_size = 0
for file in os.listdir(collector.csv_output_dir):
    filepath = os.path.join(collector.csv_output_dir, file)
    size = os.path.getsize(filepath)
    total_size += size
    print(f"{file}: {size:,} bytes")

print(f"\nTotal: {total_size:,} bytes ({total_size/1024/1024:.2f} MB)")
```

### Clean Up Old Files

```python
import os
import glob

# Remove all EPL files from old season
old_files = glob.glob('fbref_data/EPL_*_2024-2025.csv')
for file in old_files:
    os.remove(file)
    print(f"Removed: {file}")
```

---

## ✅ Benefits

### 1. **Data Persistence**
- Data survives across sessions
- No need to re-scrape (wait 30-60 minutes between scrapes)
- Can share files easily

### 2. **Easy Analysis**
- Standard CSV format
- Works with Excel, pandas, R, etc.
- Human-readable

### 3. **Backup & Recovery**
- Easy to backup (just copy folder)
- Can recover from failures
- Version control friendly

### 4. **No Memory Issues**
- Don't need to keep large DataFrames in memory
- Load only what you need
- Process files individually

---

## 🎯 Production Workflow

### Complete Collection Pipeline

```python
from data_collection_pipeline import DataCollector
import time

# Initialize
collector = DataCollector()
collector.csv_output_dir = "football_data_2025_26"

# Collect all 5 leagues
leagues = ['EPL', 'LALIGA', 'SERIEA', 'BUNDESLIGA', 'LIGUE1']

for league in leagues:
    print(f"\n{'='*70}")
    print(f"Collecting {league}...")
    print(f"{'='*70}")
    
    # Collect all advanced statistics
    # Automatically saves to CSV
    data = collector.scrape_fbref_advanced_stats(
        league=league,
        season='2025-2026',
        include_player=True,
        include_team=True
    )
    
    # Wait between leagues to avoid rate limiting
    if league != leagues[-1]:  # Not last league
        print("\nWaiting 5 minutes before next league...")
        time.sleep(300)

print("\n✅ All data collected and saved to CSV files!")
print(f"Check directory: {collector.csv_output_dir}/")
```

---

## 📝 Summary

**Feature**: ✅ **AUTOMATIC CSV SAVING ENABLED**

All FBref web scraper data is automatically saved to CSV files with:
- Clear file naming convention
- Organized folder structure
- Immediate save after scraping
- Confirmation messages
- Easy to customize
- Production-ready

**No manual intervention required** - just collect data and it's automatically saved!
