"""
Example usage of the DataCollector with football-data.co.uk CSV data
"""
from data_collection_pipeline import DataCollector

# Initialize the collector
collector = DataCollector()

# Example 1: Load single season data for EPL
print("=" * 50)
print("Example 1: Load EPL 2023-24 season")
print("=" * 50)
data = collector.load_football_data_csv(league='EPL', season='2324')

if data:
    print(f"\nMatches loaded: {len(data['matches'])}")
    print(f"Team stats records: {len(data['team_stats'])}")
    print(f"Odds records: {len(data['odds'])}")
    
    # Display sample match data
    print("\nSample match data:")
    print(data['matches'].head())
    
    # Display sample team statistics
    print("\nSample team statistics:")
    print(data['team_stats'].head())
    
    # Display sample odds data
    if not data['odds'].empty:
        print("\nSample odds data:")
        print(data['odds'].head())

# Example 2: Load multiple seasons
print("\n" + "=" * 50)
print("Example 2: Load multiple seasons")
print("=" * 50)
multi_season_data = collector.load_multiple_seasons(
    league='EPL', 
    seasons=['2122', '2223', '2324']
)

print(f"\nTotal matches across all seasons: {len(multi_season_data['matches'])}")
print(f"Total team stats records: {len(multi_season_data['team_stats'])}")
print(f"Total odds records: {len(multi_season_data['odds'])}")

# Example 3: Load data for different leagues
print("\n" + "=" * 50)
print("Example 3: Load different leagues")
print("=" * 50)

leagues = ['EPL', 'LALIGA', 'SERIE A', 'BUNDESLIGA', 'LIGUE 1']
for league in leagues:
    try:
        data = collector.load_football_data_csv(league=league, season='2324')
        if data:
            print(f"{league}: {len(data['matches'])} matches loaded")
    except Exception as e:
        print(f"{league}: Error - {e}")

# Example 4: Analyze specific match data
print("\n" + "=" * 50)
print("Example 4: Analyze match statistics")
print("=" * 50)

data = collector.load_football_data_csv(league='EPL', season='2324')
if data and not data['matches'].empty:
    matches_df = data['matches']
    
    # Home vs Away win statistics
    print("\nResult distribution:")
    print(matches_df['result'].value_counts())
    
    # Average goals per match
    matches_df['total_goals'] = matches_df['home_score'] + matches_df['away_score']
    print(f"\nAverage goals per match: {matches_df['total_goals'].mean():.2f}")
    
    # Top scoring teams
    home_goals = matches_df.groupby('home_team')['home_score'].sum()
    away_goals = matches_df.groupby('away_team')['away_score'].sum()
    total_goals = home_goals.add(away_goals, fill_value=0).sort_values(ascending=False)
    
    print("\nTop 5 scoring teams:")
    print(total_goals.head())
