import pandas as pd
import requests
from bs4 import BeautifulSoup, Comment
import time
from datetime import datetime, timedelta
import threading
import os
import logging

# Set up logging for FBref scraper
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class TokenBucket:
    def __init__(self, rate, capacity):
        self.rate = rate
        self.capacity = capacity
        self.current_amount = capacity
        self.last_update_time = time.time()

    def consume(self, amount):
        increment = (time.time() - self.last_update_time) * self.rate
        self.current_amount = min(self.capacity, self.current_amount + increment)
        self.last_update_time = time.time()

        if amount > self.current_amount:
            return False
        else:
            self.current_amount -= amount
            return True

class DataCollector:
    def __init__(self):
        # API-Football configuration
        self.api_football_key = "c5f0ae1a80bb3a48c0ee5f544ddd4d70"
        self.api_football_base_url = "https://v3.football.api-sports.io"
        
        # Football-Data.co.uk configuration
        self.football_data_base_url = "https://www.football-data.co.uk/mmz4281"
        
        # League codes mapping for football-data.co.uk CSV
        self.league_codes = {
            'EPL': 'E0',  # English Premier League
            'BUNDESLIGA': 'D1',  # German Bundesliga
            'SERIE A': 'I1',  # Italian Serie A
            'LALIGA': 'SP1',  # Spanish La Liga
            'LIGUE 1': 'F1',  # French Ligue 1
        }
        
        # API-Football league IDs
        self.api_league_ids = {
            'EPL': 39,  # Premier League
            'BUNDESLIGA': 78,  # Bundesliga
            'SERIE A': 135,  # Serie A
            'LALIGA': 140,  # La Liga
            'LIGUE 1': 61,  # Ligue 1
        }
        
        # FBref.com configuration
        self.fbref_base_url = "https://fbref.com/en/comps"
        self.fbref_league_codes = {
            'EPL': ('9', 'Premier-League'),
            'BUNDESLIGA': ('20', 'Bundesliga'),
            'SERIE A': ('11', 'Serie-A'),
            'LALIGA': ('12', 'La-Liga'),
            'LIGUE 1': ('13', 'Ligue-1'),
        }
        
        # FBref rate limiting - VERY conservative to avoid 429 errors
        # Allow 1 request every 15 seconds (4 requests per minute)
        self.fbref_rate_limiter = TokenBucket(rate=0.066, capacity=1.0)  # 0.066 requests per second
        self.fbref_last_request_time = 0
        self.fbref_min_delay = 15  # Minimum 15 seconds between requests
        self.fbref_request_count = 0  # Track total requests made
        
        # CSV save configuration
        self.save_to_csv = True  # Automatically save scraped data to CSV
        self.csv_output_dir = 'fbref_data'  # Directory for saved CSV files
        
        # Create a session for FBref with proper headers
        self.fbref_session = requests.Session()
        self.fbref_session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        
        # ============================================================================
        # CLUBELO.COM DATA SOURCE (Team Strength Ratings)
        # ============================================================================
        
        # ClubElo API configuration
        self.clubelo_base_url = "http://api.clubelo.com"
        
        # Country codes for top 5 European leagues
        self.clubelo_countries = {
            'EPL': 'ENG',  # England
            'LALIGA': 'ESP',  # Spain
            'BUNDESLIGA': 'GER',  # Germany
            'SERIE A': 'ITA',  # Italy
            'LIGUE 1': 'FRA',  # France
        }
        
        # ============================================================================
        # SPORTMONKS DATA SOURCE (Comprehensive Football Data)
        # ============================================================================
        
        # SportMonks API configuration
        self.sportmonks_api_key = "7Pfn2hSW5Ch755ENe6Af71555zqVG9MkLRxfgjmb6aAvuQqu3igelPXtkFzf"
        self.sportmonks_base_url = "https://api.sportmonks.com/v3/football"
        
        # SportMonks league IDs for top 5 European leagues
        self.sportmonks_league_ids = {
            'EPL': 8,          # Premier League
            'LALIGA': 564,     # La Liga
            'BUNDESLIGA': 82,  # Bundesliga
            'SERIE A': 384,    # Serie A
            'LIGUE 1': 301,    # Ligue 1
        }
        
        # SportMonks season IDs (2024-2025 season)
        self.sportmonks_season_ids = {
            'EPL': 23700,       # Premier League 2024-2025
            'LALIGA': 23657,    # La Liga 2024-2025
            'BUNDESLIGA': 23694, # Bundesliga 2024-2025
            'SERIE A': 23677,   # Serie A 2024-2025
            'LIGUE 1': 23678,   # Ligue 1 2024-2025
        }
        
        # Create session for SportMonks with headers
        self.sportmonks_session = requests.Session()
        self.sportmonks_session.headers.update({
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
        
        # ============================================================================
        # THE ODDS API DATA SOURCE (Betting Odds from Multiple Bookmakers)
        # ============================================================================
        
        # The Odds API configuration
        self.odds_api_key = "413b6dc7af5a9391d334cfa7b218e7df"
        self.odds_api_base_url = "https://api.the-odds-api.com/v4"
        
        # The Odds API sport keys for top 5 European leagues
        self.odds_api_sport_keys = {
            'EPL': 'soccer_epl',                    # English Premier League
            'LALIGA': 'soccer_spain_la_liga',       # Spanish La Liga
            'BUNDESLIGA': 'soccer_germany_bundesliga',  # German Bundesliga
            'SERIE A': 'soccer_italy_serie_a',      # Italian Serie A
            'LIGUE 1': 'soccer_france_ligue_one',   # French Ligue 1
        }
        
        # Default odds parameters
        self.odds_api_regions = 'eu,uk,us'  # European, UK, and US bookmakers
        self.odds_api_markets = 'h2h,spreads,totals'  # Head-to-head, spreads, and totals
        self.odds_api_odds_format = 'decimal'  # Decimal format
        
        # Create session for The Odds API
        self.odds_api_session = requests.Session()
        
    def load_football_data_csv(self, league='EPL', season='2324'):
        """
        Load historical match data from football-data.co.uk CSV files
        
        Args:
            league: League name (EPL, BUNDESLIGA, SERIE A, LALIGA, LIGUE 1)
            season: Season in format 'YXYY' (e.g., '2526' for 2025-26 season)
            
        Returns:
            Dictionary containing processed match data and statistics
        """
        league_code = self.league_codes.get(league, 'E0')
        url = f"{self.football_data_base_url}/{season}/{league_code}.csv"
        
        try:
            # Load CSV data
            df = pd.read_csv(url)
            
            # Process match-level data
            matches_data = self._process_match_data(df, league, season)
            
            # Process team statistics
            team_stats_data = self._process_team_statistics(df)
            
            # Process betting odds if available
            odds_data = self._process_betting_odds(df)
            
            return {
                'matches': matches_data,
                'team_stats': team_stats_data,
                'odds': odds_data,
                'raw_data': df
            }
            
        except Exception as e:
            print(f"Error loading data from {url}: {e}")
            return None
    
    def _process_match_data(self, df, league, season):
        """
        Extract match-level data from football-data.co.uk CSV
        Maps to the matches structure in data_to_collect.py
        """
        matches = []
        
        for idx, row in df.iterrows():
            match = {
                'match_id': f"{league}_{season}_{idx}",
                'date': pd.to_datetime(row['Date'], format='%d/%m/%Y', errors='coerce'),
                'home_team': row['HomeTeam'],
                'away_team': row['AwayTeam'],
                'league': league,
                'season': season,
                'home_score': int(row['FTHG']) if pd.notna(row['FTHG']) else None,  # Full Time Home Goals
                'away_score': int(row['FTAG']) if pd.notna(row['FTAG']) else None,  # Full Time Away Goals
                'result': row['FTR'] if 'FTR' in row else None,  # H, D, A
                'referee': row['Referee'] if 'Referee' in row and pd.notna(row['Referee']) else None,
                'halftime_home_score': int(row['HTHG']) if 'HTHG' in row and pd.notna(row['HTHG']) else None,
                'halftime_away_score': int(row['HTAG']) if 'HTAG' in row and pd.notna(row['HTAG']) else None,
                'halftime_result': row['HTR'] if 'HTR' in row else None,
            }
            matches.append(match)
        
        return pd.DataFrame(matches)
    
    def _process_team_statistics(self, df):
        """
        Extract team statistics from football-data.co.uk CSV
        Maps to the team_stats structure in data_to_collect.py
        """
        team_stats = []
        
        for idx, row in df.iterrows():
            match_id = f"match_{idx}"
            
            # Home team statistics
            home_stats = {
                'match_id': match_id,
                'team': row['HomeTeam'],
                'is_home': True,
                'shots': int(row['HS']) if 'HS' in row and pd.notna(row['HS']) else None,
                'shots_on_target': int(row['HST']) if 'HST' in row and pd.notna(row['HST']) else None,
                'corners': int(row['HC']) if 'HC' in row and pd.notna(row['HC']) else None,
                'fouls': int(row['HF']) if 'HF' in row and pd.notna(row['HF']) else None,
                'yellow_cards': int(row['HY']) if 'HY' in row and pd.notna(row['HY']) else None,
                'red_cards': int(row['HR']) if 'HR' in row and pd.notna(row['HR']) else None,
            }
            
            # Away team statistics
            away_stats = {
                'match_id': match_id,
                'team': row['AwayTeam'],
                'is_home': False,
                'shots': int(row['AS']) if 'AS' in row and pd.notna(row['AS']) else None,
                'shots_on_target': int(row['AST']) if 'AST' in row and pd.notna(row['AST']) else None,
                'corners': int(row['AC']) if 'AC' in row and pd.notna(row['AC']) else None,
                'fouls': int(row['AF']) if 'AF' in row and pd.notna(row['AF']) else None,
                'yellow_cards': int(row['AY']) if 'AY' in row and pd.notna(row['AY']) else None,
                'red_cards': int(row['AR']) if 'AR' in row and pd.notna(row['AR']) else None,
            }
            
            team_stats.append(home_stats)
            team_stats.append(away_stats)
        
        return pd.DataFrame(team_stats)
    
    def _process_betting_odds(self, df):
        """
        Extract betting odds from football-data.co.uk CSV
        Maps to the odds structure in data_to_collect.py
        """
        odds_data = []
        
        # Common bookmaker columns in football-data.co.uk
        bookmaker_columns = {
            'B365': 'Bet365',
            'BW': 'Bet&Win',
            'IW': 'Interwetten',
            'PS': 'Pinnacle',
            'WH': 'William Hill',
            'VC': 'VC Bet',
        }
        
        for idx, row in df.iterrows():
            match_id = f"match_{idx}"
            
            # Extract odds for each available bookmaker
            for prefix, bookmaker in bookmaker_columns.items():
                home_col = f"{prefix}H"
                draw_col = f"{prefix}D"
                away_col = f"{prefix}A"
                
                if home_col in df.columns and pd.notna(row.get(home_col)):
                    odds_entry = {
                        'match_id': match_id,
                        'bookmaker': bookmaker,
                        'home_odds': float(row[home_col]) if pd.notna(row[home_col]) else None,
                        'draw_odds': float(row[draw_col]) if draw_col in df.columns and pd.notna(row[draw_col]) else None,
                        'away_odds': float(row[away_col]) if away_col in df.columns and pd.notna(row[away_col]) else None,
                        'date': pd.to_datetime(row['Date'], format='%d/%m/%Y', errors='coerce'),
                    }
                    odds_data.append(odds_entry)
        
        return pd.DataFrame(odds_data) if odds_data else pd.DataFrame()
    
    def load_multiple_seasons(self, league='EPL', seasons=None):
        """
        Load data for multiple seasons
        
        Args:
            league: League name
            seasons: List of seasons (e.g., ['2122', '2223', '2324'])
        """
        if seasons is None:
            # Default to last 3 seasons
            seasons = ['2122', '2223', '2324']
        
        all_data = {
            'matches': [],
            'team_stats': [],
            'odds': []
        }
        
        for season in seasons:
            print(f"Loading {league} data for season {season}...")
            data = self.load_football_data_csv(league, season)
            
            if data:
                all_data['matches'].append(data['matches'])
                all_data['team_stats'].append(data['team_stats'])
                all_data['odds'].append(data['odds'])
        
        # Concatenate all dataframes
        return {
            'matches': pd.concat(all_data['matches'], ignore_index=True) if all_data['matches'] else pd.DataFrame(),
            'team_stats': pd.concat(all_data['team_stats'], ignore_index=True) if all_data['team_stats'] else pd.DataFrame(),
            'odds': pd.concat(all_data['odds'], ignore_index=True) if all_data['odds'] else pd.DataFrame()
        }
    
    # ============================================================================
    # API-FOOTBALL DATA SOURCE (api-football.com)
    # ============================================================================
    
    def _get_api_football_headers(self):
        """Get headers for API-Football requests"""
        return {
            'x-rapidapi-key': self.api_football_key,
            'x-rapidapi-host': 'v3.football.api-sports.io'
        }
    
    def load_api_football_fixtures(self, league='EPL', season='2023', status='FT', include_statistics=True, max_matches=None):
        """
        Load match fixtures from API-Football
        
        Args:
            league: League name (EPL, BUNDESLIGA, SERIE A, LALIGA, LIGUE 1)
            season: Season year (e.g., '2023' for 2023-24 season)
                    NOTE: Free plan only has access to seasons 2021-2023
            status: Match status filter (FT=finished, all statuses: FT-AET-PEN for completed)
            include_statistics: If True, fetch detailed statistics for each match (uses more API calls)
            max_matches: Limit number of matches to fetch statistics for (to save API calls)
            
        Returns:
            Dictionary containing processed match data and statistics
        """
        league_id = self.api_league_ids.get(league)
        if not league_id:
            print(f"League {league} not found in API mappings")
            return None
        
        url = f"{self.api_football_base_url}/fixtures"
        params = {
            'league': league_id,
            'season': season,
            'status': status,
            'timezone': 'UTC'
        }
        headers = self._get_api_football_headers()
        
        try:
            print(f"Fetching {league} fixtures for season {season}...")
            response = requests.get(url, headers=headers, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('response'):
                fixtures = data['response']
                print(f"Found {len(fixtures)} fixtures")
                
                # If statistics are requested, fetch detailed data for each fixture
                if include_statistics:
                    fixtures_to_fetch = fixtures[:max_matches] if max_matches else fixtures
                    print(f"Fetching detailed statistics for {len(fixtures_to_fetch)} matches...")
                    detailed_fixtures = self._fetch_fixtures_with_statistics(fixtures_to_fetch)
                    fixtures = detailed_fixtures
                
                # Process match-level data
                matches_data = self._process_api_football_matches(fixtures, league, season)
                
                # Process team statistics from fixtures
                team_stats_data = self._process_api_football_team_stats(fixtures)
                
                return {
                    'matches': matches_data,
                    'team_stats': team_stats_data,
                    'raw_data': fixtures
                }
            else:
                print(f"No data returned from API-Football for {league}")
                return None
                
        except Exception as e:
            print(f"Error fetching API-Football data: {e}")
            return None
    
    def _fetch_fixtures_with_statistics(self, fixtures):
        """
        Fetch detailed statistics for fixtures using /fixtures/statistics endpoint
        Note: Free plan doesn't support batch 'ids' parameter, so we fetch individually
        """
        import time
        
        detailed_fixtures = []
        
        for idx, fixture in enumerate(fixtures):
            fixture_id = fixture.get('fixture', {}).get('id')
            if not fixture_id:
                detailed_fixtures.append(fixture)
                continue
            
            if (idx + 1) % 10 == 0:
                print(f"  Fetched statistics for {idx + 1}/{len(fixtures)} matches...")
            
            url = f"{self.api_football_base_url}/fixtures/statistics"
            params = {'fixture': fixture_id}
            headers = self._get_api_football_headers()
            
            try:
                response = requests.get(url, headers=headers, params=params)
                response.raise_for_status()
                
                data = response.json()
                if data.get('response'):
                    # Add statistics to the fixture
                    fixture_with_stats = fixture.copy()
                    fixture_with_stats['statistics'] = data['response']
                    detailed_fixtures.append(fixture_with_stats)
                else:
                    # No statistics available, use original
                    detailed_fixtures.append(fixture)
                
                # Rate limiting: wait between requests
                time.sleep(0.3)  # 300ms delay (allows ~3 requests/second)
                    
            except Exception as e:
                # If fetch fails, use original fixture data
                detailed_fixtures.append(fixture)
        
        print(f"  Completed: {len(detailed_fixtures)} matches with statistics")
        return detailed_fixtures
    
    def _process_api_football_matches(self, fixtures, league, season):
        """
        Process API-Football fixtures into match data structure
        Maps to the matches structure in data_to_collect.py
        """
        matches = []
        
        for fixture in fixtures:
            # Extract fixture info
            fixture_info = fixture.get('fixture', {})
            teams_info = fixture.get('teams', {})
            goals_info = fixture.get('goals', {})
            score_info = fixture.get('score', {})
            
            # Determine result (H, D, A)
            home_goals = goals_info.get('home', 0) or 0
            away_goals = goals_info.get('away', 0) or 0
            
            if home_goals > away_goals:
                result = 'H'
            elif home_goals < away_goals:
                result = 'A'
            else:
                result = 'D'
            
            match = {
                'match_id': f"api_{league}_{season}_{fixture_info.get('id')}",
                'api_fixture_id': fixture_info.get('id'),
                'date': pd.to_datetime(fixture_info.get('date')),
                'home_team': teams_info.get('home', {}).get('name'),
                'away_team': teams_info.get('away', {}).get('name'),
                'league': league,
                'season': season,
                'home_score': home_goals,
                'away_score': away_goals,
                'result': result,
                'referee': fixture_info.get('referee'),
                'venue': fixture_info.get('venue', {}).get('name'),
                'venue_city': fixture_info.get('venue', {}).get('city'),
                'status': fixture_info.get('status', {}).get('long'),
                'halftime_home_score': score_info.get('halftime', {}).get('home'),
                'halftime_away_score': score_info.get('halftime', {}).get('away'),
            }
            matches.append(match)
        
        return pd.DataFrame(matches)
    
    def _process_api_football_team_stats(self, fixtures):
        """
        Process team statistics from API-Football fixtures
        Maps to the team_stats structure in data_to_collect.py
        """
        team_stats = []
        
        for fixture in fixtures:
            fixture_id = fixture.get('fixture', {}).get('id')
            teams_info = fixture.get('teams', {})
            statistics = fixture.get('statistics', [])
            
            # Process statistics for both teams
            if len(statistics) >= 2:
                home_stats_raw = statistics[0].get('statistics', []) if len(statistics) > 0 else []
                away_stats_raw = statistics[1].get('statistics', []) if len(statistics) > 1 else []
                
                # Helper function to extract stat value
                def get_stat_value(stats_list, stat_type):
                    for stat in stats_list:
                        if stat.get('type') == stat_type:
                            value = stat.get('value')
                            # Handle percentage strings
                            if isinstance(value, str) and '%' in value:
                                return float(value.replace('%', ''))
                            return value
                    return None
                
                # Home team statistics
                home_stats = {
                    'match_id': f"api_match_{fixture_id}",
                    'api_fixture_id': fixture_id,
                    'team': teams_info.get('home', {}).get('name'),
                    'is_home': True,
                    'shots': get_stat_value(home_stats_raw, 'Total Shots'),
                    'shots_on_target': get_stat_value(home_stats_raw, 'Shots on Goal'),
                    'possession': get_stat_value(home_stats_raw, 'Ball Possession'),
                    'passes': get_stat_value(home_stats_raw, 'Total passes'),
                    'pass_accuracy': get_stat_value(home_stats_raw, 'Passes accurate'),
                    'corners': get_stat_value(home_stats_raw, 'Corner Kicks'),
                    'fouls': get_stat_value(home_stats_raw, 'Fouls'),
                    'yellow_cards': get_stat_value(home_stats_raw, 'Yellow Cards'),
                    'red_cards': get_stat_value(home_stats_raw, 'Red Cards'),
                    'offsides': get_stat_value(home_stats_raw, 'Offsides'),
                    'saves': get_stat_value(home_stats_raw, 'Goalkeeper Saves'),
                }
                
                # Away team statistics
                away_stats = {
                    'match_id': f"api_match_{fixture_id}",
                    'api_fixture_id': fixture_id,
                    'team': teams_info.get('away', {}).get('name'),
                    'is_home': False,
                    'shots': get_stat_value(away_stats_raw, 'Total Shots'),
                    'shots_on_target': get_stat_value(away_stats_raw, 'Shots on Goal'),
                    'possession': get_stat_value(away_stats_raw, 'Ball Possession'),
                    'passes': get_stat_value(away_stats_raw, 'Total passes'),
                    'pass_accuracy': get_stat_value(away_stats_raw, 'Passes accurate'),
                    'corners': get_stat_value(away_stats_raw, 'Corner Kicks'),
                    'fouls': get_stat_value(away_stats_raw, 'Fouls'),
                    'yellow_cards': get_stat_value(away_stats_raw, 'Yellow Cards'),
                    'red_cards': get_stat_value(away_stats_raw, 'Red Cards'),
                    'offsides': get_stat_value(away_stats_raw, 'Offsides'),
                    'saves': get_stat_value(away_stats_raw, 'Goalkeeper Saves'),
                }
                
                team_stats.append(home_stats)
                team_stats.append(away_stats)
        
        return pd.DataFrame(team_stats)
    
    def load_api_football_standings(self, league='EPL', season='2023'):
        """
        Load league standings from API-Football
        
        Args:
            league: League name (EPL, BUNDESLIGA, SERIE A, LALIGA, LIGUE 1)
            season: Season year (e.g., '2023' for 2023-24 season)
                    NOTE: Free plan only has access to seasons 2021-2023
            
        Returns:
            DataFrame with standings data
        """
        league_id = self.api_league_ids.get(league)
        if not league_id:
            print(f"League {league} not found in API mappings")
            return None
        
        url = f"{self.api_football_base_url}/standings"
        params = {
            'league': league_id,
            'season': season
        }
        headers = self._get_api_football_headers()
        
        try:
            print(f"Fetching {league} standings for season {season}...")
            response = requests.get(url, headers=headers, params=params)
            response.raise_for_status()
            
            data = response.json()
            
            if data.get('response') and len(data['response']) > 0:
                standings_raw = data['response'][0].get('league', {}).get('standings', [[]])[0]
                
                standings = []
                for team_data in standings_raw:
                    standing = {
                        'team': team_data.get('team', {}).get('name'),
                        'league': league,
                        'season': season,
                        'position': team_data.get('rank'),
                        'points': team_data.get('points'),
                        'played': team_data.get('all', {}).get('played'),
                        'won': team_data.get('all', {}).get('win'),
                        'draw': team_data.get('all', {}).get('draw'),
                        'lost': team_data.get('all', {}).get('lose'),
                        'goals_for': team_data.get('all', {}).get('goals', {}).get('for'),
                        'goals_against': team_data.get('all', {}).get('goals', {}).get('against'),
                        'goal_difference': team_data.get('goalsDiff'),
                        'form': team_data.get('form'),
                    }
                    standings.append(standing)
                
                return pd.DataFrame(standings)
            else:
                print(f"No standings data returned from API-Football for {league}")
                return pd.DataFrame()
                
        except Exception as e:
            print(f"Error fetching API-Football standings: {e}")
            return pd.DataFrame()
    
    def load_api_football_all_leagues(self, season='2023', status='FT', include_statistics=False, max_matches_per_league=None):
        """
        Load fixtures for all 5 leagues from API-Football
        
        Args:
            season: Season year (e.g., '2023' for 2023-24 season)
                    NOTE: Free plan only has access to seasons 2021-2023
            status: Match status filter (FT=finished)
            include_statistics: If True, fetch detailed statistics (WARNING: uses many API calls)
            max_matches_per_league: Limit matches per league to save API calls
            
        Returns:
            Dictionary with combined data from all leagues
        """
        all_data = {
            'matches': [],
            'team_stats': [],
        }
        
        for league in ['EPL', 'LALIGA', 'SERIE A', 'BUNDESLIGA', 'LIGUE 1']:
            print(f"\nFetching {league} data...")
            data = self.load_api_football_fixtures(
                league=league, 
                season=season, 
                status=status,
                include_statistics=include_statistics,
                max_matches=max_matches_per_league
            )
            
            if data:
                all_data['matches'].append(data['matches'])
                all_data['team_stats'].append(data['team_stats'])
        
        # Concatenate all dataframes
        return {
            'matches': pd.concat(all_data['matches'], ignore_index=True) if all_data['matches'] else pd.DataFrame(),
            'team_stats': pd.concat(all_data['team_stats'], ignore_index=True) if all_data['team_stats'] else pd.DataFrame(),
        }
    
    # ============================================================================
    # FBREF.COM DATA SOURCE (web scraping)
    # ============================================================================
    
    def _ensure_csv_directory(self):
        """Create CSV output directory if it doesn't exist"""
        if not os.path.exists(self.csv_output_dir):
            os.makedirs(self.csv_output_dir)
            print(f"  📁 Created directory: {self.csv_output_dir}")
    
    def _save_to_csv(self, df, league, stat_type, data_type='player', season='2025-2026'):
        """
        Save DataFrame to CSV file with organized naming
        
        Args:
            df: DataFrame to save
            league: League name (EPL, LALIGA, etc.)
            stat_type: Type of stats (stats, shooting, passing, etc.)
            data_type: 'player' or 'team'
            season: Season string
            
        Returns:
            File path where data was saved
        """
        if df.empty:
            return None
        
        # Ensure directory exists
        self._ensure_csv_directory()
        
        # Create filename: league_datatype_stattype_season.csv
        # Example: EPL_player_shooting_2025-2026.csv
        filename = f"{league}_{data_type}_{stat_type}_{season}.csv"
        filepath = os.path.join(self.csv_output_dir, filename)
        
        # Save to CSV
        df.to_csv(filepath, index=False)
        
        return filepath
    
    def _get_commented_table(self, soup, table_id):
        """
        Extract tables that are in HTML comments (common on FBref).
        Many FBref tables are hidden in HTML comments to reduce page load time.
        
        Args:
            soup: BeautifulSoup object
            table_id: ID of the table to extract
            
        Returns:
            DataFrame or None if not found
        """
        try:
            # Find all HTML comments in the page
            comments = soup.find_all(string=lambda text: isinstance(text, Comment))
            
            for comment in comments:
                if table_id in comment:
                    # Parse the comment as HTML
                    comment_soup = BeautifulSoup(comment, 'html.parser')
                    table = comment_soup.find('table', {'id': table_id})
                    
                    if table:
                        # Convert to DataFrame
                        df = pd.read_html(str(table))[0]
                        logger.info(f"  ✓ Found commented table: {table_id}")
                        return df
            
            logger.debug(f"  Table {table_id} not found in comments")
            return None
            
        except Exception as e:
            logger.error(f"  Error extracting commented table {table_id}: {e}")
            return None
    
    def _make_fbref_request(self, url, max_retries=2):
        """
        Make a request to FBref with VERY conservative rate limiting
        
        Strategy: ONE request at a time with 15+ second delays to avoid 429 errors
        If we get 429, we stop immediately and return None (don't keep retrying)
        
        Args:
            url: URL to fetch
            max_retries: Maximum number of retries (default 2 to fail fast on 429)
            
        Returns:
            Response object or None if rate limited
        """
        # Enforce STRICT minimum delay between requests
        if self.fbref_last_request_time > 0:
            time_since_last = time.time() - self.fbref_last_request_time
            if time_since_last < self.fbref_min_delay:
                wait_time = self.fbref_min_delay - time_since_last
                print(f"  ⏱️  Rate limiting: waiting {wait_time:.1f}s (minimum {self.fbref_min_delay}s between requests)...")
                time.sleep(wait_time)
        
        for attempt in range(max_retries):
            try:
                # Increment request counter
                self.fbref_request_count += 1
                
                # Make the request
                print(f"  📡 Request #{self.fbref_request_count}: {url[:70]}...")
                response = self.fbref_session.get(url, timeout=30)
                
                # Update last request time IMMEDIATELY
                self.fbref_last_request_time = time.time()
                
                # Check for rate limiting - if we get 429, STOP IMMEDIATELY
                if response.status_code == 429:
                    print(f"  ⚠️  Rate limited (429) - You've made too many requests recently")
                    print(f"  💡 Recommendation: Wait 30-60 minutes before trying again")
                    print(f"  ❌ Stopping to avoid further rate limiting")
                    return None  # Don't retry, just return None
                
                # Check for other errors
                if response.status_code != 200:
                    print(f"  ⚠️  HTTP {response.status_code} error")
                    if attempt < max_retries - 1:
                        wait_time = 20
                        print(f"  Waiting {wait_time}s before retry...")
                        time.sleep(wait_time)
                        continue
                    else:
                        return None
                
                # Success!
                print(f"  ✅ Success (status 200)")
                return response
                
            except requests.exceptions.Timeout:
                print(f"  ⏳ Timeout after 30s")
                if attempt < max_retries - 1:
                    print(f"  Retrying in 10s...")
                    time.sleep(10)
                else:
                    print(f"  ❌ Failed after {max_retries} timeouts")
                    return None
                    
            except requests.exceptions.ConnectionError as e:
                print(f"  🔌 Connection error: {str(e)[:100]}")
                if attempt < max_retries - 1:
                    print(f"  Retrying in 15s...")
                    time.sleep(15)
                else:
                    print(f"  ❌ Failed after {max_retries} connection errors")
                    return None
                    
            except Exception as e:
                print(f"  ❌ Unexpected error: {str(e)[:100]}")
                if attempt < max_retries - 1:
                    print(f"  Retrying in 10s...")
                    time.sleep(10)
                else:
                    print(f"  ❌ Failed after {max_retries} attempts")
                    return None
        
        return None
    
    def scrape_fbref_player_stats(self, league='EPL', stat_type='stats', season='2025-2026'):
        """
        Scrape player statistics from FBref.com
        
        Args:
            league: League name (EPL, BUNDESLIGA, SERIE A, LALIGA, LIGUE 1)
            stat_type: Type of stats to scrape:
                - 'stats': Standard stats
                - 'shooting': Shooting stats
                - 'passing': Passing stats
                - 'gca': Goal and shot creation
                - 'defense': Defensive actions
                - 'possession': Possession stats
                - 'misc': Miscellaneous stats
            season: Season in format 'YYYY-YYYY' (e.g., '2025-2026')
            
        Returns:
            DataFrame with player statistics
        """
        league_code, league_name = self.fbref_league_codes.get(league, ('9', 'Premier-League'))
        
        # Build URL
        url = f"{self.fbref_base_url}/{league_code}/{stat_type}/players/{league_name}-Stats"
        
        try:
            print(f"\n{'='*70}")
            print(f"📊 PLAYER STATISTICS: {league} - {stat_type}")
            print(f"{'='*70}")
            print(f"URL: {url}")
            
            # Use rate-limited request
            response = self._make_fbref_request(url)
            
            if not response:
                print(f"  ❌ Failed to fetch data (rate limited or error)")
                print(f"  💡 Tip: If rate limited, wait 30-60 minutes before next attempt")
                return pd.DataFrame()
            
            # Parse HTML with BeautifulSoup
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Try to find table in multiple ways (some are in comments)
            df = None
            
            # Method 1: Try commented tables first (common on FBref)
            table_id = f"stats_{stat_type}"
            df = self._get_commented_table(soup, table_id)
            
            # Method 2: Try standard table finding
            if df is None:
                table = soup.find('table', {'id': lambda x: x and 'stats' in x})
                if table:
                    df = pd.read_html(str(table))[0]
            
            # Method 3: Try all tables and get the last one (usually the main stats table)
            if df is None:
                tables = pd.read_html(response.content)
                if tables:
                    df = tables[-1]
            
            if df is None or df.empty:
                print(f"  ⚠️  No stats table found in HTML")
                return pd.DataFrame()
            
            # Clean up multi-level column headers if present
            if isinstance(df.columns, pd.MultiIndex):
                # Flatten column names, removing unnamed levels
                df.columns = ['_'.join(str(col).strip() for col in column 
                              if str(col) != 'Unnamed: 0_level_0').strip('_') 
                              for column in df.columns.values]
            
            # Remove header rows that sometimes appear in data
            if len(df) > 0 and str(df.iloc[0, 0]) == str(df.columns[0]):
                df = df[1:]  # Remove first row if it's a duplicate header
            
            # Add league and season metadata
            df['league'] = league
            df['season'] = season
            df['stat_type'] = stat_type
            
            print(f"  ✅ Successfully scraped {len(df)} player records with {len(df.columns)} columns")
            
            # Auto-save to CSV if enabled
            if self.save_to_csv:
                filepath = self._save_to_csv(df, league, stat_type, 'player', season)
                if filepath:
                    print(f"  💾 Saved to: {filepath}")
            
            return df
            
        except Exception as e:
            print(f"  ❌ Error scraping FBref player stats: {str(e)[:100]}")
            return pd.DataFrame()
    
    def scrape_fbref_team_stats(self, league='EPL', stat_type='stats', season='2025-2026'):
        """
        Scrape team/squad statistics from FBref.com
        
        Args:
            league: League name (EPL, BUNDESLIGA, SERIE A, LALIGA, LIGUE 1)
            stat_type: Type of stats (same options as player stats)
            season: Season in format 'YYYY-YYYY'
            
        Returns:
            DataFrame with team statistics
        """
        league_code, league_name = self.fbref_league_codes.get(league, ('9', 'Premier-League'))
        
        # Build URL for squad stats
        url = f"{self.fbref_base_url}/{league_code}/{stat_type}/squads/{league_name}-Stats"
        
        try:
            print(f"\n{'='*70}")
            print(f"🏆 TEAM STATISTICS: {league} - {stat_type}")
            print(f"{'='*70}")
            print(f"URL: {url}")
            
            # Use rate-limited request
            response = self._make_fbref_request(url)
            
            if not response:
                print(f"  ❌ Failed to fetch data (rate limited or error)")
                print(f"  💡 Tip: If rate limited, wait 30-60 minutes before next attempt")
                return pd.DataFrame()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Try to find table in multiple ways
            df = None
            
            # Method 1: Try commented tables (squad stats often commented)
            table_id = f"stats_{stat_type}_squads"
            df = self._get_commented_table(soup, table_id)
            
            # Method 2: Try standard table finding
            if df is None:
                table = soup.find('table', {'id': lambda x: x and 'stats' in x})
                if table:
                    df = pd.read_html(str(table))[0]
            
            # Method 3: Try all tables
            if df is None:
                tables = pd.read_html(response.content)
                if tables:
                    df = tables[0]  # Team stats usually first table
            
            if df is None or df.empty:
                print(f"  ⚠️  No stats table found in HTML")
                return pd.DataFrame()
            
            # Clean up multi-level columns
            if isinstance(df.columns, pd.MultiIndex):
                # Flatten column names, removing unnamed levels
                df.columns = ['_'.join(str(col).strip() for col in column 
                              if str(col) != 'Unnamed: 0_level_0').strip('_') 
                              for column in df.columns.values]
            
            # Remove duplicate header rows
            if len(df) > 0 and str(df.iloc[0, 0]) == str(df.columns[0]):
                df = df[1:]
            
            df['league'] = league
            df['season'] = season
            df['stat_type'] = stat_type
            
            print(f"  ✅ Successfully scraped {len(df)} team records with {len(df.columns)} columns")
            
            # Auto-save to CSV if enabled
            if self.save_to_csv:
                filepath = self._save_to_csv(df, league, stat_type, 'team', season)
                if filepath:
                    print(f"  💾 Saved to: {filepath}")
            
            return df
            
        except Exception as e:
            print(f"  ❌ Error scraping FBref team stats: {str(e)[:100]}")
            return pd.DataFrame()
    
    def scrape_fbref_advanced_stats(self, league='EPL', season='2025-2026', include_player=True, include_team=True):
        """
        Scrape comprehensive advanced statistics from FBref.com ONE BY ONE
        
        Collects data sequentially with 15+ second delays between requests.
        Stops immediately if rate limited (429 error).
        
        Args:
            league: League name
            season: Season in format 'YYYY-YYYY'
            include_player: Include player statistics
            include_team: Include team statistics
            
        Returns:
            Dictionary with player_stats and team_stats DataFrames
        """
        print(f"\n{'#'*70}")
        print(f"# ADVANCED STATISTICS COLLECTION")
        print(f"# League: {league} | Season: {season}")
        print(f"# Strategy: ONE BY ONE with 15s minimum delays")
        print(f"{'#'*70}\n")
        
        stat_types = ['stats', 'shooting', 'passing', 'gca', 'defense', 'possession', 'misc']
        
        player_data = []
        team_data = []
        total_to_fetch = (len(stat_types) if include_player else 0) + (len(stat_types) if include_team else 0)
        fetched_count = 0
        rate_limited = False
        
        for idx, stat_type in enumerate(stat_types, 1):
            # Player stats
            if include_player and not rate_limited:
                fetched_count += 1
                print(f"\n📈 Progress: {fetched_count}/{total_to_fetch} | Category: {stat_type} (player)")
                
                player_df = self.scrape_fbref_player_stats(league, stat_type, season)
                
                if not player_df.empty:
                    player_data.append(player_df)
                    print(f"  ✅ Added to collection")
                else:
                    # Check if we were rate limited
                    if self.fbref_request_count > 0:
                        # If we made a request but got empty data, might be rate limited
                        print(f"  ⚠️  Empty data - may be rate limited")
                        rate_limited = True
                        print(f"\n  ❌ STOPPING COLLECTION due to rate limiting")
                        print(f"  💡 Wait 30-60 minutes before trying again")
                        break
            
            # Team stats
            if include_team and not rate_limited:
                fetched_count += 1
                print(f"\n📈 Progress: {fetched_count}/{total_to_fetch} | Category: {stat_type} (team)")
                
                team_df = self.scrape_fbref_team_stats(league, stat_type, season)
                
                if not team_df.empty:
                    team_data.append(team_df)
                    print(f"  ✅ Added to collection")
                else:
                    # Check if we were rate limited
                    if self.fbref_request_count > 0:
                        print(f"  ⚠️  Empty data - may be rate limited")
                        rate_limited = True
                        print(f"\n  ❌ STOPPING COLLECTION due to rate limiting")
                        print(f"  💡 Wait 30-60 minutes before trying again")
                        break
        
        # Summary
        print(f"\n{'#'*70}")
        print(f"# COLLECTION SUMMARY")
        print(f"{'#'*70}")
        
        result = {}
        
        if player_data:
            print(f"  ✅ Player statistics: {len(player_data)}/{len(stat_types)} categories collected")
            result['player_stats'] = player_data
        else:
            print(f"  ❌ Player statistics: 0 categories collected")
        
        if team_data:
            print(f"  ✅ Team statistics: {len(team_data)}/{len(stat_types)} categories collected")
            result['team_stats'] = team_data
        else:
            print(f"  ❌ Team statistics: 0 categories collected")
        
        # Show CSV files saved
        if self.save_to_csv and (player_data or team_data):
            print(f"\n  💾 CSV FILES SAVED:")
            print(f"  Directory: {self.csv_output_dir}/")
            
            total_files = len(player_data) + len(team_data)
            print(f"  Total files: {total_files}")
            
            if player_data:
                print(f"\n  Player files ({len(player_data)}):")
                for df in player_data:
                    stat_type = df['stat_type'].iloc[0] if 'stat_type' in df.columns else 'unknown'
                    filename = f"{league}_player_{stat_type}_{season}.csv"
                    print(f"    • {filename} ({len(df)} records)")
            
            if team_data:
                print(f"\n  Team files ({len(team_data)}):")
                for df in team_data:
                    stat_type = df['stat_type'].iloc[0] if 'stat_type' in df.columns else 'unknown'
                    filename = f"{league}_team_{stat_type}_{season}.csv"
                    print(f"    • {filename} ({len(df)} records)")
        
        if rate_limited:
            print(f"\n  ⚠️  Collection incomplete due to rate limiting")
            print(f"  💡  Recommendation: Wait 30-60 minutes, then try again")
        else:
            print(f"\n  🎉 Collection completed successfully!")
        
        print(f"\n{'#'*70}\n")
        
        return result
    
    def scrape_fbref_all_leagues(self, season='2025-2026', include_player=True, include_team=True):
        """
        Scrape advanced statistics for all 5 leagues from FBref.com
        
        Args:
            season: Season in format 'YYYY-YYYY'
            include_player: Include player statistics
            include_team: Include team statistics
            
        Returns:
            Dictionary with data from all leagues
        """
        all_data = {
            'player_stats': [],
            'team_stats': []
        }
        
        for league in ['EPL', 'LALIGA', 'SERIE A', 'BUNDESLIGA', 'LIGUE 1']:
            print(f"\n{'='*70}")
            print(f"Scraping {league} data from FBref...")
            print(f"{'='*70}")
            
            data = self.scrape_fbref_advanced_stats(
                league=league,
                season=season,
                include_player=include_player,
                include_team=include_team
            )
            
            if 'player_stats' in data:
                all_data['player_stats'].extend(data['player_stats'])
            
            if 'team_stats' in data:
                all_data['team_stats'].extend(data['team_stats'])
        
        return all_data
    
    # ============================================================================
    # CLUBELO.COM DATA SOURCE - Team Strength Ratings
    # ============================================================================
    
    def get_clubelo_rankings(self, date=None):
        """
        Get team Elo ratings from ClubElo.com for a specific date
        
        Args:
            date: Date in format 'YYYY-MM-DD' (default: today)
            
        Returns:
            DataFrame with all team Elo rankings
        """
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        url = f"{self.clubelo_base_url}/{date}"
        
        try:
            print(f"\n{'='*70}")
            print(f"📊 CLUBELO RANKINGS: {date}")
            print(f"{'='*70}")
            print(f"URL: {url}")
            
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # ClubElo API returns CSV data
            from io import StringIO
            df = pd.read_csv(StringIO(response.text))
            
            print(f"  ✅ Successfully retrieved {len(df)} team rankings")
            
            return df
            
        except Exception as e:
            print(f"  ❌ Error fetching ClubElo rankings: {str(e)[:100]}")
            return pd.DataFrame()
    
    def get_clubelo_top5_leagues(self, date=None, level=1):
        """
        Get Elo ratings for teams in the top 5 European leagues
        
        Args:
            date: Date in format 'YYYY-MM-DD' (default: today)
            level: Division level (1 = top division)
            
        Returns:
            DataFrame with Elo ratings for EPL, La Liga, Bundesliga, Serie A, Ligue 1 teams
        """
        # Get all rankings
        df = self.get_clubelo_rankings(date)
        
        if df.empty:
            return pd.DataFrame()
        
        try:
            # Filter for top 5 leagues (top division only)
            top5_countries = ['ENG', 'ESP', 'GER', 'ITA', 'FRA']
            
            # Filter by country and level
            filtered = df[
                (df['Country'].isin(top5_countries)) & 
                (df['Level'] == level)
            ].copy()
            
            # Add league name for clarity
            league_mapping = {
                'ENG': 'EPL',
                'ESP': 'La Liga',
                'GER': 'Bundesliga',
                'ITA': 'Serie A',
                'FRA': 'Ligue 1'
            }
            filtered['League'] = filtered['Country'].map(league_mapping)
            
            # Sort by Elo rating (highest first)
            filtered = filtered.sort_values('Elo', ascending=False)
            
            print(f"\n{'='*70}")
            print(f"📈 TOP 5 LEAGUES ELO RATINGS")
            print(f"{'='*70}")
            
            for league in ['EPL', 'La Liga', 'Bundesliga', 'Serie A', 'Ligue 1']:
                league_teams = filtered[filtered['League'] == league]
                if not league_teams.empty:
                    print(f"\n  {league}: {len(league_teams)} teams")
                    print(f"    Top rated: {league_teams.iloc[0]['Club']} (Elo: {league_teams.iloc[0]['Elo']:.2f})")
            
            # Save to CSV if enabled
            if self.save_to_csv and not filtered.empty:
                self._ensure_csv_directory()
                filename = f"clubelo_top5_leagues_{date}.csv"
                filepath = os.path.join(self.csv_output_dir, filename)
                filtered.to_csv(filepath, index=False)
                print(f"\n  💾 Saved to: {filepath}")
            
            return filtered
            
        except Exception as e:
            print(f"  ❌ Error filtering data: {str(e)[:100]}")
            return pd.DataFrame()
    
    def get_clubelo_league_teams(self, league='EPL', date=None):
        """
        Get Elo ratings for all teams in a specific league
        
        Args:
            league: League name (EPL, LALIGA, BUNDESLIGA, SERIE A, LIGUE 1)
            date: Date in format 'YYYY-MM-DD' (default: today)
            
        Returns:
            DataFrame with Elo ratings for teams in the specified league
        """
        # Get top 5 leagues data
        df = self.get_clubelo_top5_leagues(date)
        
        if df.empty:
            return pd.DataFrame()
        
        # Map league name to our naming convention
        league_name_mapping = {
            'EPL': 'EPL',
            'LALIGA': 'La Liga',
            'BUNDESLIGA': 'Bundesliga',
            'SERIE A': 'Serie A',
            'LIGUE 1': 'Ligue 1'
        }
        
        league_name = league_name_mapping.get(league.upper(), league)
        
        # Filter for specific league
        league_teams = df[df['League'] == league_name].copy()
        
        if not league_teams.empty:
            print(f"\n{'='*70}")
            print(f"🏆 {league} ELO RATINGS")
            print(f"{'='*70}")
            print(f"  Teams: {len(league_teams)}")
            print(f"  Date: {date if date else datetime.now().strftime('%Y-%m-%d')}")
            
            # Show top 5 teams
            print(f"\n  Top 5 Teams:")
            for idx, row in league_teams.head(5).iterrows():
                print(f"    {row['Rank']:3}. {row['Club']:20} - Elo: {row['Elo']:.2f}")
        
        return league_teams
    
    def get_clubelo_team_history(self, team_name):
        """
        Get historical Elo ratings for a specific team
        
        Args:
            team_name: Exact team name as it appears in ClubElo
                      (e.g., 'Arsenal', 'Bayern', 'Real Madrid')
        
        Returns:
            DataFrame with historical Elo ratings for the team
        """
        url = f"{self.clubelo_base_url}/{team_name}"
        
        try:
            print(f"\n{'='*70}")
            print(f"📜 TEAM HISTORY: {team_name}")
            print(f"{'='*70}")
            print(f"URL: {url}")
            
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Parse CSV response
            from io import StringIO
            df = pd.read_csv(StringIO(response.text))
            
            print(f"  ✅ Retrieved {len(df)} historical records")
            
            if not df.empty:
                print(f"  Date range: {df['From'].min()} to {df['To'].max()}")
                print(f"  Current Elo: {df.iloc[-1]['Elo']:.2f}")
                print(f"  Peak Elo: {df['Elo'].max():.2f}")
            
            return df
            
        except Exception as e:
            print(f"  ❌ Error fetching team history: {str(e)[:100]}")
            print(f"  💡 Tip: Check exact spelling of team name at clubelo.com")
            return pd.DataFrame()
    
    def get_clubelo_all_leagues_current(self):
        """
        Get current Elo ratings for all teams in top 5 leagues
        Convenience method that fetches today's ratings
        
        Returns:
            DataFrame with current Elo ratings for all top 5 league teams
        """
        return self.get_clubelo_top5_leagues()
    
    # ============================================================================
    # SPORTMONKS DATA SOURCE - Comprehensive Football Data
    # ============================================================================
    
    def _make_sportmonks_request(self, endpoint, params=None):
        """
        Make a request to SportMonks API with authentication
        
        Args:
            endpoint: API endpoint (e.g., 'fixtures', 'teams/123')
            params: Optional query parameters
            
        Returns:
            JSON response data or None if error
        """
        import os
        if os.getenv("DISABLE_SPORTMONKS", "0") == "1":
            # Hard-disabled: return empty immediately
            return []
        url = f"{self.sportmonks_base_url}/{endpoint}"
        
        # Add API token to params
        if params is None:
            params = {}
        params['api_token'] = self.sportmonks_api_key
        
        try:
            response = self.sportmonks_session.get(url, params=params, timeout=30)
            response.raise_for_status()

            data = response.json()
            return data.get('data', [])

        except requests.exceptions.HTTPError as e:
            status = getattr(e.response, 'status_code', None)
            if status == 429:
                logger.error("SportMonks rate limit exceeded")
            elif status == 403:
                logger.error("SportMonks: Access forbidden - check subscription plan")
            elif status in (400, 404):
                logger.error(f"SportMonks endpoint unsupported for plan or bad filters (HTTP {status}) at {endpoint}")
            else:
                logger.error(f"SportMonks HTTP error (HTTP {status}) at {endpoint}")
            # Return empty to signal caller to skip further fallbacks noisily
            return []
        except Exception as e:
            logger.error(f"SportMonks request error at {endpoint}: {str(e)[:100]}")
            return []
    
    def get_sportmonks_fixtures(self, league='EPL', date_from=None, date_to=None, include_stats=True):
        """
        Get fixtures from SportMonks with optional date range
        
        Args:
            league: League name (EPL, LALIGA, BUNDESLIGA, SERIE A, LIGUE 1)
            date_from: Start date in 'YYYY-MM-DD' format
            date_to: End date in 'YYYY-MM-DD' format
            include_stats: Include match statistics (xG, shots, etc.)
            
        Returns:
            DataFrame with fixture data
        """
        print(f"\n{'='*70}")
        print(f"📊 SPORTMONKS FIXTURES: {league}")
        print(f"{'='*70}")
        
        season_id = self.sportmonks_season_ids.get(league.upper())
        if not season_id:
            print(f"  ❌ Invalid league: {league}")
            return pd.DataFrame()
        
        # Build includes (keep to commonly allowed includes to avoid 400)
        includes = ['participants', 'scores', 'state']
        if include_stats:
            # Some plans may not allow 'statistics'/'xG'; we will only add if requested and tolerate failure
            includes.extend(['statistics', 'xG'])

        # First attempt: seasons endpoint (more stable on some plans)
        season_endpoint = f"fixtures/seasons/{season_id}"
        params_season = { 'include': ';'.join(includes) }
        if date_from or date_to:
            # SportMonks v3 filtering via 'filters' key on seasons endpoint is limited; attempt if provided
            fil = []
            if date_from:
                fil.append(f'startingAtAfter:{date_from}')
            if date_to:
                fil.append(f'startingAtBefore:{date_to}')
            if fil:
                params_season['filters'] = ';'.join(fil)
        data = self._make_sportmonks_request(season_endpoint, params_season)

        # Fallback 1: fixtures with filters using season_id
        if not data:
            params1 = { 'include': ';'.join(includes), 'filters': f'season_id:{season_id}' }
            if date_from:
                params1['filters'] += f';startingAtAfter:{date_from}'
            if date_to:
                params1['filters'] += f';startingAtBefore:{date_to}'
            data = self._make_sportmonks_request('fixtures', params1)

        # Fallback 2: fixtures with legacy seasonId filter
        if not data:
            params2 = { 'include': ';'.join(includes), 'filters': f'seasonId:{season_id}' }
            if date_from:
                params2['filters'] += f';startingAtAfter:{date_from}'
            if date_to:
                params2['filters'] += f';startingAtBefore:{date_to}'
            data = self._make_sportmonks_request('fixtures', params2)

        # Fallback 3: bracket filter syntax
        if not data:
            params3 = { 'include': ';'.join(includes), 'filter[season_id]': season_id }
            if date_from:
                params3['filter[startingAtAfter]'] = date_from
            if date_to:
                params3['filter[startingAtBefore]'] = date_to
            data = self._make_sportmonks_request('fixtures', params3)

        # Fallback 4: pluralized filters key
        if not data:
            params4 = { 'include': ';'.join(includes), 'filters[season_id]': season_id }
            if date_from:
                params4['filters[startingAtAfter]'] = date_from
            if date_to:
                params4['filters[startingAtBefore]'] = date_to
            data = self._make_sportmonks_request('fixtures', params4)

        # Fallback 5: alternate endpoint seasons/{id}/fixtures
        if not data:
            alt_endpoint = f"seasons/{season_id}/fixtures"
            params_alt = { 'include': ';'.join(includes) }
            if date_from:
                params_alt['filter[startingAtAfter]'] = date_from
            if date_to:
                params_alt['filter[startingAtBefore]'] = date_to
            data = self._make_sportmonks_request(alt_endpoint, params_alt)
        
        if data:
            df = pd.DataFrame(data)
            print(f"  ✅ Retrieved {len(df)} fixtures")
            
            # Save to CSV if enabled
            if self.save_to_csv and not df.empty:
                self._ensure_csv_directory()
                date_str = date_from or 'all'
                filename = f"sportmonks_{league}_fixtures_{date_str}.csv"
                filepath = os.path.join(self.csv_output_dir, filename)
                df.to_csv(filepath, index=False)
                print(f"  💾 Saved to: {filepath}")
            
            return df
        else:
            print(f"  ❌ Failed to retrieve fixtures")
            return pd.DataFrame()
    
    def get_sportmonks_xg_by_team(self, team_id, season=None):
        """
        Get xG (Expected Goals) statistics for a team
        
        Args:
            team_id: SportMonks team ID
            season: Optional season filter
            
        Returns:
            DataFrame with team xG statistics
        """
        print(f"\n{'='*70}")
        print(f"⚽ SPORTMONKS TEAM XG: Team ID {team_id}")
        print(f"{'='*70}")
        
        params = {
            'include': 'type;fixture;team',
            'filters': f'teamId:{team_id}'
        }
        
        if season:
            params['filters'] += f';seasonId:{season}'
        
        data = self._make_sportmonks_request('expected/team', params)
        
        if data:
            df = pd.DataFrame(data)
            print(f"  ✅ Retrieved {len(df)} xG records")
            return df
        else:
            print(f"  ❌ Failed to retrieve team xG")
            return pd.DataFrame()
    
    def get_sportmonks_xg_by_player(self, player_id):
        """
        Get xG (Expected Goals) statistics for a player
        
        Args:
            player_id: SportMonks player ID
            
        Returns:
            DataFrame with player xG statistics
        """
        print(f"\n{'='*70}")
        print(f"👤 SPORTMONKS PLAYER XG: Player ID {player_id}")
        print(f"{'='*70}")
        
        params = {
            'include': 'type;fixture;player',
            'filters': f'playerId:{player_id}'
        }
        
        data = self._make_sportmonks_request('expected/player', params)
        
        if data:
            df = pd.DataFrame(data)
            print(f"  ✅ Retrieved {len(df)} xG records")
            return df
        else:
            print(f"  ❌ Failed to retrieve player xG")
            return pd.DataFrame()
    
    def get_sportmonks_head_to_head(self, team1_id, team2_id):
        """
        Get head-to-head match history between two teams
        
        Args:
            team1_id: First team's SportMonks ID
            team2_id: Second team's SportMonks ID
            
        Returns:
            DataFrame with head-to-head fixtures
        """
        print(f"\n{'='*70}")
        print(f"⚔️  SPORTMONKS HEAD-TO-HEAD")
        print(f"{'='*70}")
        
        params = {
            'include': 'participants;scores;statistics'
        }
        
        # Use head-to-head endpoint
        endpoint = f'fixtures/head-to-head/{team1_id}/{team2_id}'
        data = self._make_sportmonks_request(endpoint, params)
        
        if data:
            df = pd.DataFrame(data)
            print(f"  ✅ Retrieved {len(df)} head-to-head matches")
            return df
        else:
            print(f"  ❌ Failed to retrieve head-to-head")
            return pd.DataFrame()
    
    def get_sportmonks_team_statistics(self, season_id, team_id):
        """
        Get comprehensive team statistics for a season
        
        Args:
            season_id: SportMonks season ID
            team_id: SportMonks team ID
            
        Returns:
            Dictionary with team statistics
        """
        print(f"\n{'='*70}")
        print(f"📈 SPORTMONKS TEAM STATISTICS")
        print(f"{'='*70}")
        
        params = {
            'filters': f'teamId:{team_id}'
        }
        
        endpoint = f'statistics/seasons/{season_id}'
        data = self._make_sportmonks_request(endpoint, params)
        
        if data:
            print(f"  ✅ Retrieved team statistics")
            return data
        else:
            print(f"  ❌ Failed to retrieve team statistics")
            return {}
    
    def get_sportmonks_predictions(self, fixture_id):
        """
        Get AI-powered match predictions
        
        Args:
            fixture_id: SportMonks fixture ID
            
        Returns:
            Dictionary with prediction probabilities
        """
        print(f"\n{'='*70}")
        print(f"🔮 SPORTMONKS PREDICTIONS")
        print(f"{'='*70}")
        
        params = {
            'include': 'type;fixture'
        }
        
        endpoint = f'predictions/probabilities/fixtures/{fixture_id}'
        data = self._make_sportmonks_request(endpoint, params)
        
        if data:
            print(f"  ✅ Retrieved predictions")
            return data
        else:
            print(f"  ❌ Failed to retrieve predictions")
            return {}
    
    def get_sportmonks_odds(self, fixture_id):
        """
        Get betting odds for a fixture
        
        Args:
            fixture_id: SportMonks fixture ID
            
        Returns:
            DataFrame with odds from multiple bookmakers
        """
        print(f"\n{'='*70}")
        print(f"💰 SPORTMONKS ODDS")
        print(f"{'='*70}")
        
        params = {
            'include': 'bookmaker;market'
        }
        
        endpoint = f'odds/pre-match/fixtures/{fixture_id}'
        data = self._make_sportmonks_request(endpoint, params)
        
        if data:
            df = pd.DataFrame(data)
            print(f"  ✅ Retrieved odds from {len(df)} bookmakers")
            return df
        else:
            print(f"  ❌ Failed to retrieve odds")
            return pd.DataFrame()
    
    def get_sportmonks_players_by_team(self, team_id, include_injuries=True):
        """
        Get players for a team with injury/suspension status
        
        Args:
            team_id: SportMonks team ID
            include_injuries: Include injury and suspension data
            
        Returns:
            DataFrame with player data
        """
        print(f"\n{'='*70}")
        print(f"👥 SPORTMONKS TEAM PLAYERS")
        print(f"{'='*70}")
        
        includes = ['position', 'nationality']
        if include_injuries:
            includes.append('sidelined')
        
        params = {
            'include': ';'.join(includes)
        }
        
        endpoint = f'teams/{team_id}'
        data = self._make_sportmonks_request(endpoint, params)
        
        if data and 'players' in data[0]:
            players = data[0]['players']
            df = pd.DataFrame(players)
            print(f"  ✅ Retrieved {len(df)} players")
            return df
        else:
            print(f"  ❌ Failed to retrieve players")
            return pd.DataFrame()
    
    def get_sportmonks_referee_statistics(self, referee_id, season_id=None):
        """
        Get referee statistics
        
        Args:
            referee_id: SportMonks referee ID
            season_id: Optional season filter
            
        Returns:
            Dictionary with referee statistics
        """
        print(f"\n{'='*70}")
        print(f"👨‍⚖️ SPORTMONKS REFEREE STATISTICS")
        print(f"{'='*70}")
        
        params = {
            'include': 'fixtures'
        }
        
        if season_id:
            params['filters'] = f'seasonId:{season_id}'
        
        endpoint = f'referees/{referee_id}'
        data = self._make_sportmonks_request(endpoint, params)
        
        if data:
            print(f"  ✅ Retrieved referee statistics")
            return data
        else:
            print(f"  ❌ Failed to retrieve referee statistics")
            return {}
    
    def get_sportmonks_league_data(self, league='EPL', include_standings=True, include_topscorers=True):
        """
        Get comprehensive league data including standings and top scorers
        
        Args:
            league: League name (EPL, LALIGA, BUNDESLIGA, SERIE A, LIGUE 1)
            include_standings: Include league standings
            include_topscorers: Include top scorers
            
        Returns:
            Dictionary with league data
        """
        print(f"\n{'='*70}")
        print(f"🏆 SPORTMONKS LEAGUE DATA: {league}")
        print(f"{'='*70}")
        
        season_id = self.sportmonks_season_ids.get(league.upper())
        if not season_id:
            print(f"  ❌ Invalid league: {league}")
            return {}
        
        result = {}
        
        # Get standings
        if include_standings:
            params = {'include': 'participant;standing'}
            data = self._make_sportmonks_request(f'standings/seasons/{season_id}', params)
            if data:
                result['standings'] = pd.DataFrame(data)
                print(f"  ✅ Retrieved standings")
        
        # Get top scorers
        if include_topscorers:
            params = {'include': 'player;team'}
            data = self._make_sportmonks_request(f'topscorers/seasons/{season_id}', params)
            if data:
                result['topscorers'] = pd.DataFrame(data)
                print(f"  ✅ Retrieved top scorers")
        
        return result
    
    def get_sportmonks_comprehensive_match_data(self, fixture_id):
        """
        Get ALL available data for a single match
        Includes: stats, xG, predictions, odds, lineups, events, commentary
        
        Args:
            fixture_id: SportMonks fixture ID
            
        Returns:
            Dictionary with comprehensive match data
        """
        print(f"\n{'='*70}")
        print(f"📊 SPORTMONKS COMPREHENSIVE MATCH DATA")
        print(f"{'='*70}")
        
        # Get fixture with all possible includes
        includes = [
            'participants', 'scores', 'statistics', 'xG', 
            'events', 'lineups', 'formations', 'sidelined',
            'referee', 'venue', 'round', 'state', 'periods'
        ]
        
        params = {
            'include': ';'.join(includes)
        }
        
        data = self._make_sportmonks_request(f'fixtures/{fixture_id}', params)
        
        if data:
            result = {
                'fixture': data[0] if isinstance(data, list) else data,
                'predictions': self.get_sportmonks_predictions(fixture_id),
                'odds': self.get_sportmonks_odds(fixture_id)
            }
            
            print(f"  ✅ Retrieved comprehensive match data")
            return result
        else:
            print(f"  ❌ Failed to retrieve match data")
            return {}
    
    # ============================================================================
    # THE ODDS API - Betting Odds from Multiple Bookmakers
    # ============================================================================
    
    def get_odds_api_sports(self):
        """
        Get list of available sports from The Odds API
        This endpoint does not count against usage quota
        
        Returns:
            List of available sports with their keys
        """
        url = f"{self.odds_api_base_url}/sports"
        params = {'apiKey': self.odds_api_key}
        
        try:
            response = self.odds_api_session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            sports = response.json()
            
            # Log remaining requests
            remaining = response.headers.get('x-requests-remaining', 'N/A')
            used = response.headers.get('x-requests-used', 'N/A')
            
            logger.info(f"Odds API - Requests remaining: {remaining}, used: {used}")
            
            return sports
            
        except Exception as e:
            logger.error(f"Odds API sports error: {str(e)[:100]}")
            return []
    
    def get_odds_api_odds(self, league='EPL', regions=None, markets=None, odds_format=None):
        """
        Get betting odds for a specific league from multiple bookmakers
        
        Args:
            league: League name (EPL, LALIGA, BUNDESLIGA, SERIE A, LIGUE 1)
            regions: Bookmaker regions (default: 'eu,uk,us')
            markets: Betting markets (default: 'h2h,spreads,totals')
            odds_format: Odds format - 'decimal' or 'american' (default: 'decimal')
            
        Returns:
            DataFrame with odds from multiple bookmakers
        """
        print(f"\n{'='*70}")
        print(f"💰 THE ODDS API: {league}")
        print(f"{'='*70}")
        
        sport_key = self.odds_api_sport_keys.get(league.upper())
        if not sport_key:
            print(f"  ❌ Invalid league: {league}")
            return pd.DataFrame()
        
        # Use defaults if not specified
        if regions is None:
            regions = self.odds_api_regions
        if markets is None:
            markets = self.odds_api_markets
        if odds_format is None:
            odds_format = self.odds_api_odds_format
        
        url = f"{self.odds_api_base_url}/sports/{sport_key}/odds"
        params = {
            'apiKey': self.odds_api_key,
            'regions': regions,
            'markets': markets,
            'oddsFormat': odds_format
        }
        
        try:
            response = self.odds_api_session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            odds_data = response.json()
            
            # Get quota info from headers
            remaining = response.headers.get('x-requests-remaining', 'N/A')
            used = response.headers.get('x-requests-used', 'N/A')
            last_cost = response.headers.get('x-requests-last', 'N/A')
            
            print(f"  ✅ Retrieved odds for {len(odds_data)} matches")
            print(f"  📊 API Usage - Remaining: {remaining}, Used: {used}, Last cost: {last_cost}")
            
            if odds_data:
                df = pd.DataFrame(odds_data)
                
                # Save to CSV if enabled
                if self.save_to_csv and not df.empty:
                    self._ensure_csv_directory()
                    from datetime import datetime
                    timestamp = datetime.now().strftime('%Y%m%d')
                    filename = f"odds_api_{league}_{timestamp}.csv"
                    filepath = os.path.join(self.csv_output_dir, filename)
                    df.to_csv(filepath, index=False)
                    print(f"  💾 Saved to: {filepath}")
                
                return df
            else:
                print(f"  ⚠️  No odds data available")
                return pd.DataFrame()
                
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 429:
                print(f"  ❌ Rate limit exceeded - wait before next request")
            elif e.response.status_code == 401:
                print(f"  ❌ Unauthorized - check API key")
            else:
                print(f"  ❌ HTTP error: {e}")
            return pd.DataFrame()
        except Exception as e:
            print(f"  ❌ Error: {str(e)[:100]}")
            return pd.DataFrame()
    
    def get_odds_api_events(self, league='EPL'):
        """
        Get upcoming events (matches) for a league
        This endpoint does not count against usage quota
        
        Args:
            league: League name (EPL, LALIGA, BUNDESLIGA, SERIE A, LIGUE 1)
            
        Returns:
            DataFrame with upcoming matches
        """
        print(f"\n{'='*70}")
        print(f"📅 THE ODDS API EVENTS: {league}")
        print(f"{'='*70}")
        
        sport_key = self.odds_api_sport_keys.get(league.upper())
        if not sport_key:
            print(f"  ❌ Invalid league: {league}")
            return pd.DataFrame()
        
        url = f"{self.odds_api_base_url}/sports/{sport_key}/events"
        params = {'apiKey': self.odds_api_key}
        
        try:
            response = self.odds_api_session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            events = response.json()
            
            print(f"  ✅ Retrieved {len(events)} upcoming matches")
            
            if events:
                df = pd.DataFrame(events)
                return df
            else:
                return pd.DataFrame()
                
        except Exception as e:
            print(f"  ❌ Error: {str(e)[:100]}")
            return pd.DataFrame()
    
    def get_odds_api_all_leagues(self, regions=None, markets=None):
        """
        Get odds for all top 5 European leagues
        
        Args:
            regions: Bookmaker regions (default: 'eu,uk,us')
            markets: Betting markets (default: 'h2h,spreads,totals')
            
        Returns:
            Dictionary with odds for each league
        """
        print(f"\n{'='*70}")
        print(f"💰 THE ODDS API: ALL TOP 5 LEAGUES")
        print(f"{'='*70}")
        
        results = {}
        
        for league in ['EPL', 'LALIGA', 'BUNDESLIGA', 'SERIE A', 'LIGUE 1']:
            odds = self.get_odds_api_odds(league, regions, markets)
            if not odds.empty:
                results[league] = odds
                print(f"  ✅ {league}: {len(odds)} matches")
            else:
                print(f"  ⚠️  {league}: No odds available")
        
        return results
    
    def get_odds_api_event_odds(self, event_id, regions=None, markets=None, odds_format=None):
        """
        Get detailed odds for a specific event/match
        
        Args:
            event_id: The unique event ID from The Odds API
            regions: Bookmaker regions
            markets: Betting markets
            odds_format: Odds format - 'decimal' or 'american'
            
        Returns:
            Dictionary with detailed odds for the event
        """
        print(f"\n{'='*70}")
        print(f"💰 THE ODDS API: Event {event_id}")
        print(f"{'='*70}")
        
        # Use defaults if not specified
        if regions is None:
            regions = self.odds_api_regions
        if markets is None:
            markets = self.odds_api_markets
        if odds_format is None:
            odds_format = self.odds_api_odds_format
        
        url = f"{self.odds_api_base_url}/sports/soccer/events/{event_id}/odds"
        params = {
            'apiKey': self.odds_api_key,
            'regions': regions,
            'markets': markets,
            'oddsFormat': odds_format
        }
        
        try:
            response = self.odds_api_session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            odds_data = response.json()
            
            # Get quota info
            remaining = response.headers.get('x-requests-remaining', 'N/A')
            last_cost = response.headers.get('x-requests-last', 'N/A')
            
            print(f"  ✅ Retrieved odds for event")
            print(f"  📊 Remaining requests: {remaining}, Cost: {last_cost}")
            
            return odds_data
            
        except Exception as e:
            print(f"  ❌ Error: {str(e)[:100]}")
            return {}
    
    def get_odds_api_usage_quota(self):
        """
        Check current API usage quota
        Makes a low-cost call to /sports endpoint to check quota
        
        Returns:
            Dictionary with quota information
        """
        url = f"{self.odds_api_base_url}/sports"
        params = {'apiKey': self.odds_api_key}
        
        try:
            response = self.odds_api_session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            quota_info = {
                'remaining': response.headers.get('x-requests-remaining', 'N/A'),
                'used': response.headers.get('x-requests-used', 'N/A'),
                'last_cost': response.headers.get('x-requests-last', 'N/A')
            }
            
            print(f"\n{'='*70}")
            print(f"📊 THE ODDS API USAGE QUOTA")
            print(f"{'='*70}")
            print(f"  Remaining: {quota_info['remaining']}")
            print(f"  Used: {quota_info['used']}")
            print(f"  Last request cost: {quota_info['last_cost']}")
            
            return quota_info
            
        except Exception as e:
            logger.error(f"Odds API quota check error: {str(e)[:100]}")
            return {}
    
    # ============================================================================
    # OLD METHODS (kept for backward compatibility)
    # ============================================================================
    
    def collect_historical_matches(self, league_id, seasons):
        """Collect historical match data"""
        all_matches = []
        
        for season in seasons:
            url = f"{self.base_url}/fixtures"
            params = {
                'league': league_id,
                'season': season
            }
            headers = {
                'x-rapidapi-key': self.api_key,
                'x-rapidapi-host': 'api-football-v1.p.rapidapi.com'
            }
            
            response = requests.get(url, headers=headers, params=params)
            matches = response.json()['response']
            all_matches.extend(matches)
            
        return pd.DataFrame(all_matches)
    
    def collect_team_statistics(self, team_id, season):
        """Collect detailed team statistics"""
        url = f"{self.base_url}/teams/statistics"
        params = {
            'team': team_id,
            'season': season,
            'league': 'league_id'
        }
        # Similar API call
        pass
    
    def scrape_odds(self, match_url):
        """Scrape betting odds from odds portal"""
        # Web scraping implementation
        pass
    
    def collect_injury_news(self):
        """Collect injury and suspension data"""
        # From Transfermarkt or similar
        pass


# --------------------------- CLI entry point ---------------------------
def _prefetch_main():
    """Prefetch key data sources to warm caches before feature engineering."""
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--league", default="EPL")
    ap.add_argument("--season", default=None, help="Optional season for API-Football (e.g., 2023)")
    ap.add_argument("--include_stats", action="store_true", help="Fetch detailed fixture statistics where applicable")
    args = ap.parse_args()

    dc = DataCollector()

    # Fixtures (SportMonks first if available in your implementation)
    try:
        _ = dc.load_multiple_seasons(league=args.league)  # football-data.co.uk historical convenience
    except Exception:
        pass

    # API-Football fixtures (finished), optional stats
    if hasattr(dc, "load_api_football_fixtures") and args.season:
        try:
            _ = dc.load_api_football_fixtures(
                league=args.league,
                season=args.season,
                status="FT",
                include_statistics=bool(args.include_stats),
                max_matches=None,
            )
        except Exception:
            pass

    # API-Football standings if season provided
    if hasattr(dc, "load_api_football_standings") and args.season:
        try:
            _ = dc.load_api_football_standings(league=args.league, season=args.season)
        except Exception:
            pass

    # ClubElo league snapshot (used as fallback in builders)
    try:
        _ = dc.clubelo_base_url  # touch to ensure configured
        # Actual fetch happens inside builders; no direct call here
    except Exception:
        pass

    # Odds API low-cost endpoints (optional)
    try:
        _ = dc.get_odds_api_usage_quota()
    except Exception:
        pass

    print("Data collection prefetch complete.")


if __name__ == "__main__":
    _prefetch_main()