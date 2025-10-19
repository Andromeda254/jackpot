"""
ClubElo Usage Examples
======================
Demonstrates the fourth data source: Team Strength Ratings from ClubElo.com
"""

from data_collection_pipeline import DataCollector
import pandas as pd

print('=' * 80)
print('CLUBELO.COM - TEAM STRENGTH RATINGS')
print('Fourth Data Source Implementation')
print('=' * 80)

# Initialize collector
collector = DataCollector()

print('\n📊 ClubElo provides:')
print('   • Team Elo strength ratings')
print('   • Historical data since 1939')
print('   • Coverage of top 5 European leagues')
print('   • No API key required (free API)')

# =============================================================================
# EXAMPLE 1: Get Current Ratings for All Top 5 Leagues
# =============================================================================
print('\n' + '=' * 80)
print('EXAMPLE 1: Current Ratings - Top 5 European Leagues')
print('=' * 80)

top5_ratings = collector.get_clubelo_top5_leagues()

if not top5_ratings.empty:
    print(f'\n📊 Data Retrieved:')
    print(f'   Total teams: {len(top5_ratings)}')
    print(f'   Leagues: EPL, La Liga, Bundesliga, Serie A, Ligue 1')
    
    # Show top 10 teams worldwide
    print(f'\n🏆 Top 10 Teams Worldwide (from top 5 leagues):')
    print(top5_ratings.head(10)[['Rank', 'Club', 'League', 'Elo']].to_string(index=False))
    
    # Show strongest team per league
    print(f'\n🥇 Strongest Team per League:')
    for league in ['EPL', 'La Liga', 'Bundesliga', 'Serie A', 'Ligue 1']:
        league_data = top5_ratings[top5_ratings['League'] == league]
        if not league_data.empty:
            top_team = league_data.iloc[0]
            print(f'   {league:12} - {top_team["Club"]:20} (Elo: {top_team["Elo"]:.2f})')

# =============================================================================
# EXAMPLE 2: Detailed League Analysis - EPL
# =============================================================================
print('\n' + '=' * 80)
print('EXAMPLE 2: Detailed Analysis - English Premier League')
print('=' * 80)

epl_teams = collector.get_clubelo_league_teams(league='EPL')

if not epl_teams.empty:
    print(f'\n📋 EPL Elo Rankings (All 20 Teams):')
    epl_display = epl_teams[['Rank', 'Club', 'Elo']].copy()
    epl_display['Elo'] = epl_display['Elo'].round(2)
    print(epl_display.to_string(index=False))
    
    # Statistics
    print(f'\n📈 EPL Elo Statistics:')
    print(f'   Highest: {epl_teams["Elo"].max():.2f} ({epl_teams.iloc[0]["Club"]})')
    print(f'   Lowest:  {epl_teams["Elo"].min():.2f}')
    print(f'   Average: {epl_teams["Elo"].mean():.2f}')
    print(f'   Median:  {epl_teams["Elo"].median():.2f}')
    print(f'   Range:   {epl_teams["Elo"].max() - epl_teams["Elo"].min():.2f}')

# =============================================================================
# EXAMPLE 3: Team Historical Analysis - Arsenal
# =============================================================================
print('\n' + '=' * 80)
print('EXAMPLE 3: Historical Analysis - Arsenal FC')
print('=' * 80)

arsenal_history = collector.get_clubelo_team_history('Arsenal')

if not arsenal_history.empty:
    print(f'\n📊 Arsenal Historical Data:')
    print(f'   Total records: {len(arsenal_history)}')
    print(f'   Date range: {arsenal_history["From"].min()} to {arsenal_history["To"].max()}')
    
    # Current vs Historical
    current_elo = arsenal_history.iloc[-1]['Elo']
    peak_elo = arsenal_history['Elo'].max()
    lowest_elo = arsenal_history['Elo'].min()
    avg_elo = arsenal_history['Elo'].mean()
    
    print(f'\n📈 Arsenal Elo Statistics:')
    print(f'   Current:  {current_elo:.2f}')
    print(f'   Peak:     {peak_elo:.2f} (all-time high)')
    print(f'   Lowest:   {lowest_elo:.2f} (all-time low)')
    print(f'   Average:  {avg_elo:.2f} (historical average)')
    print(f'   vs Avg:   {current_elo - avg_elo:+.2f} (current vs historical average)')
    
    # Recent trend (last 10 entries)
    print(f'\n📅 Recent Elo History (last 10 entries):')
    recent = arsenal_history.tail(10)[['From', 'To', 'Elo']].copy()
    recent['Elo'] = recent['Elo'].round(2)
    print(recent.to_string(index=False))

# =============================================================================
# EXAMPLE 4: Match Prediction - Using Elo Difference
# =============================================================================
print('\n' + '=' * 80)
print('EXAMPLE 4: Match Prediction Based on Elo Ratings')
print('=' * 80)

if not top5_ratings.empty:
    # Example match: Arsenal vs Liverpool
    arsenal_data = top5_ratings[top5_ratings['Club'] == 'Arsenal']
    liverpool_data = top5_ratings[top5_ratings['Club'] == 'Liverpool']
    
    if not arsenal_data.empty and not liverpool_data.empty:
        arsenal_elo = arsenal_data['Elo'].values[0]
        liverpool_elo = liverpool_data['Elo'].values[0]
        
        print(f'\n⚽ Match: Arsenal vs Liverpool')
        print(f'   Arsenal Elo:   {arsenal_elo:.2f}')
        print(f'   Liverpool Elo: {liverpool_elo:.2f}')
        print(f'   Difference:    {arsenal_elo - liverpool_elo:+.2f}')
        
        # Calculate win probabilities (simplified Elo formula)
        elo_diff = arsenal_elo - liverpool_elo
        arsenal_win_prob = 1 / (1 + 10**(-elo_diff/400))
        liverpool_win_prob = 1 - arsenal_win_prob
        
        print(f'\n📊 Win Probabilities (based on Elo):')
        print(f'   Arsenal win:   {arsenal_win_prob:.1%}')
        print(f'   Liverpool win: {liverpool_win_prob:.1%}')
        print(f'\n💡 Higher Elo team has {max(arsenal_win_prob, liverpool_win_prob):.1%} chance to win')

# =============================================================================
# EXAMPLE 5: League Strength Comparison
# =============================================================================
print('\n' + '=' * 80)
print('EXAMPLE 5: League Strength Comparison')
print('=' * 80)

if not top5_ratings.empty:
    # Calculate average Elo per league
    league_stats = top5_ratings.groupby('League')['Elo'].agg(['mean', 'max', 'min', 'std']).round(2)
    league_stats = league_stats.sort_values('mean', ascending=False)
    
    print(f'\n📊 League Strength Analysis:')
    print(f'\nRanked by Average Elo:')
    print(league_stats)
    
    print(f'\n🏆 League Rankings:')
    for rank, (league, row) in enumerate(league_stats.iterrows(), 1):
        print(f'   {rank}. {league:12} - Avg Elo: {row["mean"]:.2f} (Range: {row["min"]:.0f}-{row["max"]:.0f})')
    
    strongest_league = league_stats.index[0]
    print(f'\n🥇 Strongest League: {strongest_league} (Avg Elo: {league_stats.iloc[0]["mean"]:.2f})')

# =============================================================================
# EXAMPLE 6: Cross-League Team Comparison
# =============================================================================
print('\n' + '=' * 80)
print('EXAMPLE 6: Cross-League Team Comparison')
print('=' * 80)

if not top5_ratings.empty:
    # Compare top teams from each league
    print(f'\n⚔️  Champions Comparison (Top team from each league):')
    
    champions = []
    for league in ['EPL', 'La Liga', 'Bundesliga', 'Serie A', 'Ligue 1']:
        league_data = top5_ratings[top5_ratings['League'] == league]
        if not league_data.empty:
            top_team = league_data.iloc[0]
            champions.append({
                'League': league,
                'Club': top_team['Club'],
                'Elo': top_team['Elo']
            })
    
    champions_df = pd.DataFrame(champions).sort_values('Elo', ascending=False)
    print(champions_df.to_string(index=False))
    
    print(f'\n🌟 Strongest Champion: {champions_df.iloc[0]["Club"]} ({champions_df.iloc[0]["League"]})')

# =============================================================================
# EXAMPLE 7: Identify Elite Teams
# =============================================================================
print('\n' + '=' * 80)
print('EXAMPLE 7: Elite Teams Identification')
print('=' * 80)

if not top5_ratings.empty:
    # Define elite threshold
    elite_threshold = 1900
    
    elite_teams = top5_ratings[top5_ratings['Elo'] >= elite_threshold]
    
    print(f'\n⭐ Elite Teams (Elo ≥ {elite_threshold}):')
    print(f'   Total: {len(elite_teams)} teams')
    
    if not elite_teams.empty:
        print(f'\n📋 Elite Teams List:')
        elite_display = elite_teams[['Rank', 'Club', 'League', 'Elo']].copy()
        elite_display['Elo'] = elite_display['Elo'].round(2)
        print(elite_display.to_string(index=False))
        
        # Count by league
        print(f'\n🏆 Elite Teams by League:')
        elite_by_league = elite_teams['League'].value_counts()
        for league, count in elite_by_league.items():
            print(f'   {league:12} - {count} team(s)')

# =============================================================================
# EXAMPLE 8: Data Export
# =============================================================================
print('\n' + '=' * 80)
print('EXAMPLE 8: Data Export & CSV Files')
print('=' * 80)

print(f'\n💾 CSV Auto-Save Status:')
print(f'   Enabled: {collector.save_to_csv}')
print(f'   Directory: {collector.csv_output_dir}/')

import os
if os.path.exists(collector.csv_output_dir):
    csv_files = [f for f in os.listdir(collector.csv_output_dir) 
                 if f.startswith('clubelo') and f.endswith('.csv')]
    
    if csv_files:
        print(f'\n📁 ClubElo CSV Files Created:')
        for f in sorted(csv_files):
            filepath = os.path.join(collector.csv_output_dir, f)
            size = os.path.getsize(filepath)
            print(f'   • {f} ({size:,} bytes)')
        
        print(f'\n💡 Use these CSV files for:')
        print(f'   • Excel analysis')
        print(f'   • Tableau/PowerBI dashboards')
        print(f'   • Machine learning models')
        print(f'   • Historical trend analysis')

# =============================================================================
# EXAMPLE 9: Integration with Other Data Sources
# =============================================================================
print('\n' + '=' * 80)
print('EXAMPLE 9: Integration Possibilities')
print('=' * 80)

print(f'\n🔗 ClubElo + FBref (Player Stats):')
print(f'   • Compare player performance at high-Elo vs low-Elo teams')
print(f'   • Analyze: Do elite teams (high Elo) have better xG?')
print(f'   • Identify: Which players perform best at elite clubs?')

print(f'\n🔗 ClubElo + API-Football (Live Data):')
print(f'   • Real-time match prediction using current Elo')
print(f'   • Compare live odds with Elo-based probabilities')
print(f'   • Find value bets (odds disagree with Elo)')

print(f'\n🔗 ClubElo + Football-Data.co.uk (Historical):')
print(f'   • Backtest: How accurate is Elo for predicting results?')
print(f'   • Analyze: Elo difference vs actual match outcomes')
print(f'   • Optimize: Best Elo threshold for betting strategies')

# =============================================================================
# SUMMARY
# =============================================================================
print('\n' + '=' * 80)
print('SUMMARY')
print('=' * 80)

print(f'\n✅ ClubElo Integration Complete:')
print(f'   ✓ Team strength ratings from top 5 leagues')
print(f'   ✓ Historical data access')
print(f'   ✓ Match prediction capabilities')
print(f'   ✓ League comparison analysis')
print(f'   ✓ CSV auto-save enabled')
print(f'   ✓ No API key required')
print(f'   ✓ Fast and reliable')

print(f'\n📊 Data Sources Summary (4 total):')
print(f'   1. Football-Data.co.uk - Historical matches & odds')
print(f'   2. API-Football - Real-time fixtures & stats')
print(f'   3. FBref.com - Advanced player/team statistics')
print(f'   4. ClubElo.com - Team strength ratings ✅')

print(f'\n🎯 Use ClubElo for:')
print(f'   • Match outcome prediction')
print(f'   • Team strength comparison')
print(f'   • Historical performance analysis')
print(f'   • League strength assessment')
print(f'   • Combined analysis with other sources')

print('\n' + '=' * 80)
