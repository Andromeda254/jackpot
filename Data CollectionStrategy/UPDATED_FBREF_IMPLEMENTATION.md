# Updated FBref Scraper Implementation

## ✅ UPDATED: Based on fbref_scraper.py Patterns

The FBref scraper in `data_collection_pipeline.py` has been updated to incorporate best practices from your `fbref_scraper.py` implementation.

---

## 🔧 Key Improvements Implemented

### 1. **Logging Support** ✅
```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
```

**Benefits:**
- Professional logging instead of print statements
- Timestamped messages
- Configurable log levels
- Better for production debugging

### 2. **HTML Comment Table Extraction** ✅
```python
def _get_commented_table(self, soup, table_id):
    """
    Extract tables that are in HTML comments (common on FBref).
    Many FBref tables are hidden in HTML comments to reduce page load time.
    """
    comments = soup.find_all(string=lambda text: isinstance(text, Comment))
    for comment in comments:
        if table_id in comment:
            comment_soup = BeautifulSoup(comment, 'html.parser')
            table = comment_soup.find('table', {'id': table_id})
            if table:
                return pd.read_html(str(table))[0]
    return None
```

**Why Important:**
- FBref hides many tables in HTML comments for performance
- Advanced statistics tables are often commented out
- This method extracts them properly

### 3. **Multi-Method Table Finding** ✅

The scraper now tries **3 methods** to find tables:

#### For Player Stats:
```python
# Method 1: Commented tables (most reliable)
table_id = f"stats_{stat_type}"
df = self._get_commented_table(soup, table_id)

# Method 2: Standard table finding
if df is None:
    table = soup.find('table', {'id': lambda x: x and 'stats' in x})
    if table:
        df = pd.read_html(str(table))[0]

# Method 3: All tables (fallback)
if df is None:
    tables = pd.read_html(response.content)
    if tables:
        df = tables[-1]  # Last table usually main stats
```

#### For Team Stats:
```python
# Method 1: Commented tables with squad suffix
table_id = f"stats_{stat_type}_squads"
df = self._get_commented_table(soup, table_id)

# Method 2: Standard finding
# Method 3: First table (team stats usually first)
```

### 4. **Better Column Header Cleaning** ✅
```python
# Flatten multi-level columns, removing unnamed levels
if isinstance(df.columns, pd.MultiIndex):
    df.columns = ['_'.join(str(col).strip() for col in column 
                  if str(col) != 'Unnamed: 0_level_0').strip('_') 
                  for column in df.columns.values]

# Remove duplicate header rows
if len(df) > 0 and str(df.iloc[0, 0]) == str(df.columns[0]):
    df = df[1:]  # Remove first row if it's a duplicate header
```

**Improvements:**
- Removes "Unnamed" artifacts from column names
- Handles duplicate header rows
- Cleaner column names in final CSV

### 5. **Import of BeautifulSoup Comment** ✅
```python
from bs4 import BeautifulSoup, Comment
```

Essential for parsing commented HTML sections.

---

## 📊 What This Means for Data Collection

### Before Updates:
```
❌ Some tables not found (hidden in comments)
❌ Column names with "Unnamed" artifacts
❌ Duplicate header rows in data
❌ Only one method to find tables
```

### After Updates:
```
✅ Finds tables in comments (advanced stats)
✅ Clean column names without artifacts
✅ Duplicate headers removed
✅ Three fallback methods for reliability
✅ Professional logging
```

---

## 🚀 Usage (No Changes Required)

The external API remains the same - all improvements are internal:

```python
from data_collection_pipeline import DataCollector

collector = DataCollector()

# Same usage as before - now more robust
player_stats = collector.scrape_fbref_player_stats(
    league='EPL',
    stat_type='shooting',
    season='2025-2026'
)

# Data is cleaner with:
# - Better column names
# - No duplicate headers
# - Tables from comments extracted
# - Professional logging
```

---

## 🎯 Stat Types Supported

### Player Statistics
```python
stat_types = [
    'stats',        # Standard stats (goals, assists, minutes)
    'shooting',     # Shooting statistics
    'passing',      # Passing statistics
    'gca',          # Goal and shot creation actions
    'defense',      # Defensive actions
    'possession',   # Possession statistics
    'misc',         # Miscellaneous stats
    'playingtime',  # Playing time analysis
    'keeper'        # Goalkeeper-specific stats (if applicable)
]
```

### Team Statistics
```python
# Same stat types as player stats
# Automatically looks for squad tables
```

---

## 🔍 How Table Extraction Works Now

### Example: Shooting Statistics

#### Step 1: Try Commented Table
```python
# Look for: <table id="stats_shooting">
# Often hidden in: <!-- ... <table id="stats_shooting"> ... -->
df = self._get_commented_table(soup, "stats_shooting")
```

#### Step 2: Try Standard Table
```python
# Look for visible table with 'stats' in id
table = soup.find('table', {'id': lambda x: x and 'stats' in x})
```

#### Step 3: Fallback to All Tables
```python
# Get all tables on page, use last one
tables = pd.read_html(response.content)
df = tables[-1]
```

### Result:
**More reliable data extraction** - if one method fails, try the next.

---

## 📈 Technical Comparison

### Column Cleaning

**Before:**
```python
# Simple join
df.columns = ['_'.join(col).strip() for col in df.columns.values]

# Result: "Unnamed: 0_level_0_Player_Name"
```

**After:**
```python
# Smart filtering
df.columns = ['_'.join(str(col).strip() for col in column 
              if str(col) != 'Unnamed: 0_level_0').strip('_') 
              for column in df.columns.values]

# Result: "Player_Name"
```

### Table Finding

**Before:**
```python
# One method only
table = soup.find('table', {'id': lambda x: x and 'stats' in x})
```

**After:**
```python
# Three methods with fallbacks
1. Commented tables (most reliable)
2. Standard finding
3. All tables fallback
```

---

## ✅ Updated Files

### Modified
- `data_collection_pipeline.py` - Updated FBref scraper section

### Added Imports
```python
from bs4 import BeautifulSoup, Comment  # Added Comment
import logging                           # Added logging
```

### New Methods
```python
_get_commented_table(soup, table_id)  # Extract tables from HTML comments
```

### Updated Methods
```python
scrape_fbref_player_stats()  # Multi-method table finding + better cleaning
scrape_fbref_team_stats()    # Multi-method table finding + better cleaning
```

---

## 💡 Best Practices from fbref_scraper.py Incorporated

### ✅ Rate Limiting
- Conservative delays (15 seconds minimum)
- Token bucket algorithm
- Request counting

### ✅ Error Handling
- Multiple retry attempts
- Graceful fallbacks
- Clear error messages

### ✅ Data Quality
- Multi-method table extraction
- Clean column names
- Remove duplicate headers
- Metadata addition

### ✅ Professional Features
- Logging instead of prints
- Organized code structure
- Type hints (where applicable)
- Clear documentation

---

## 🎉 Summary

**Status**: ✅ **UPDATED WITH FBREF_SCRAPER.PY PATTERNS**

The FBref scraper now includes:
- ✅ HTML comment table extraction
- ✅ Multi-method table finding (3 fallbacks)
- ✅ Better column name cleaning
- ✅ Duplicate header removal
- ✅ Professional logging
- ✅ All improvements from fbref_scraper.py

**Result:** More robust and reliable data collection with cleaner output data!

---

## 📚 Related Documentation

- `data_collection_pipeline.py` - Main implementation
- `fbref_scraper.py` - Reference implementation (your file)
- `CSV_SAVING_GUIDE.md` - CSV auto-save documentation
- `FINAL_SCRAPER_DOCUMENTATION.md` - Complete usage guide
