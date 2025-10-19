"""
FBref Advanced Statistics Scraper
==================================
Scrapes advanced statistics, player statistics, and team statistics
from FBref.com for the 5 major European leagues.

IMPORTANT: This scraper respects FBref's scraping policies by:
1. Adding delays between requests (3 seconds minimum)
2. Using appropriate user-agent headers
3. Limiting the number of requests
4. Following their terms of service

Leagues Covered:
- English Premier League (EPL)
- Spanish La Liga
- German Bundesliga
- Italian Serie A
- French Ligue 1
"""

import pandas as pd
import requests
from bs4 import BeautifulSoup, Comment
import time
import os
from datetime import datetime
from typing import Dict, List, Optional
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class FBrefScraper:
    """
    A scraper for FBref.com that collects advanced statistics,
    player statistics, and team statistics.
    """
    
    # League configurations with FBref IDs and names
    LEAGUES = {
        'EPL': {
            'id': '9',
            'name': 'Premier-League',
            'full_name': 'English Premier League'
        },
        'La_Liga': {
            'id': '12',
            'name': 'La-Liga',
            'full_name': 'Spanish La Liga'
        },
        'Bundesliga': {
            'id': '20',
            'name': 'Bundesliga',
            'full_name': 'German Bundesliga'
        },
        'Serie_A': {
            'id': '11',
            'name': 'Serie-A',
            'full_name': 'Italian Serie A'
        },
        'Ligue_1': {
            'id': '13',
            'name': 'Ligue-1',
            'full_name': 'French Ligue 1'
        }
    }
    
    def __init__(self, season: str = '2024-2025', delay: float = 3.5):
        """
        Initialize the FBref scraper.
        
        Args:
            season: Season in format 'YYYY-YYYY' (e.g., '2024-2025')
            delay: Delay between requests in seconds (minimum 3.0)
        """
        self.season = season
        self.delay = max(delay, 3.0)  # Minimum 3 seconds delay
        self.base_url = "https://fbref.com"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Connection': 'keep-alive',
        }
        self.request_count = 0
        
        logger.info(f"FBref Scraper initialized for season {season}")
        logger.info(f"Request delay set to {self.delay} seconds")
    
    def _make_request(self, url: str) -> Optional[requests.Response]:
        """
        Make a request with rate limiting and error handling.
        
        Args:
            url: URL to request
            
        Returns:
            Response object or None if failed
        """
        try:
            # Rate limiting
            if self.request_count > 0:
                logger.info(f"Waiting {self.delay} seconds before next request...")
                time.sleep(self.delay)
            
            logger.info(f"Requesting: {url}")
            response = requests.get(url, headers=self.headers, timeout=30)
            response.raise_for_status()
            self.request_count += 1
            
            logger.info(f"✓ Request successful (Total requests: {self.request_count})")
            return response
            
        except requests.exceptions.RequestException as e:
            logger.error(f"✗ Request failed: {e}")
            return None
    
    def _get_commented_table(self, soup: BeautifulSoup, table_id: str) -> Optional[pd.DataFrame]:
        """
        Extract tables that are in HTML comments (common on FBref).
        
        Args:
            soup: BeautifulSoup object
            table_id: ID of the table to extract
            
        Returns:
            DataFrame or None if not found
        """
        try:
            # Find the commented section
            comments = soup.find_all(string=lambda text: isinstance(text, Comment))
            
            for comment in comments:
                if table_id in comment:
                    # Parse the comment as HTML
                    comment_soup = BeautifulSoup(comment, 'html.parser')
                    table = comment_soup.find('table', {'id': table_id})
                    
                    if table:
                        # Convert to DataFrame
                        df = pd.read_html(str(table))[0]
                        logger.info(f"✓ Found commented table: {table_id}")
                        return df
            
            logger.warning(f"Table {table_id} not found in comments")
            return None
            
        except Exception as e:
            logger.error(f"Error extracting commented table {table_id}: {e}")
            return None
    
    def get_team_statistics(self, league_key: str) -> Optional[pd.DataFrame]:
        """
        Get team statistics for a specific league.
        
        Args:
            league_key: League key from LEAGUES dict (e.g., 'EPL')
            
        Returns:
            DataFrame with team statistics
        """
        league = self.LEAGUES[league_key]
        url = f"{self.base_url}/en/comps/{league['id']}/{league['name']}-Stats"
        
        logger.info(f"\n{'='*60}")
        logger.info(f"Scraping Team Statistics: {league['full_name']}")
        logger.info(f"{'='*60}")
        
        response = self._make_request(url)
        if not response:
            return None
        
        try:
            # Parse the HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Get the main stats table
            tables = pd.read_html(response.content)
            
            if tables:
                df = tables[0]
                
                # Clean up multi-level columns if present
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = ['_'.join(col).strip() for col in df.columns.values]
                
                # Add metadata
                df['League'] = league['full_name']
                df['Season'] = self.season
                df['Scraped_Date'] = datetime.now().strftime('%Y-%m-%d')
                
                logger.info(f"✓ Team statistics collected: {len(df)} teams")
                return df
            
            logger.warning("No tables found")
            return None
            
        except Exception as e:
            logger.error(f"Error scraping team statistics: {e}")
            return None
    
    def get_player_statistics(self, league_key: str, stat_type: str = 'stats') -> Optional[pd.DataFrame]:
        """
        Get player statistics for a specific league.
        
        Args:
            league_key: League key from LEAGUES dict
            stat_type: Type of stats to retrieve:
                - 'stats': Standard stats (goals, assists, etc.)
                - 'shooting': Shooting statistics
                - 'passing': Passing statistics
                - 'passing_types': Pass types
                - 'gca': Goal and Shot Creation
                - 'defense': Defensive actions
                - 'possession': Possession statistics
                - 'playingtime': Playing time
                - 'misc': Miscellaneous stats
                - 'keeper': Goalkeeper stats
                
        Returns:
            DataFrame with player statistics
        """
        league = self.LEAGUES[league_key]
        url = f"{self.base_url}/en/comps/{league['id']}/{stat_type}/{league['name']}-Stats"
        
        logger.info(f"\n{'='*60}")
        logger.info(f"Scraping Player {stat_type.upper()} Statistics: {league['full_name']}")
        logger.info(f"{'='*60}")
        
        response = self._make_request(url)
        if not response:
            return None
        
        try:
            # Some tables are in HTML comments
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Try standard table first
            tables = pd.read_html(response.content)
            
            if tables and len(tables) > 0:
                # Usually the last table is the one we want
                df = tables[-1]
                
                # Clean up multi-level columns
                if isinstance(df.columns, pd.MultiIndex):
                    # Flatten column names
                    df.columns = ['_'.join(str(col).strip() for col in column if str(col) != 'Unnamed: 0_level_0').strip('_') 
                                  for column in df.columns.values]
                
                # Remove header rows that sometimes appear in data
                df = df[df.iloc[:, 0] != df.columns[0]]
                
                # Add metadata
                df['League'] = league['full_name']
                df['Season'] = self.season
                df['Stat_Type'] = stat_type
                df['Scraped_Date'] = datetime.now().strftime('%Y-%m-%d')
                
                logger.info(f"✓ Player statistics collected: {len(df)} players")
                return df
            
            logger.warning("No tables found")
            return None
            
        except Exception as e:
            logger.error(f"Error scraping player statistics: {e}")
            return None
    
    def get_advanced_team_stats(self, league_key: str, stat_category: str) -> Optional[pd.DataFrame]:
        """
        Get advanced team statistics.
        
        Args:
            league_key: League key from LEAGUES dict
            stat_category: Category of stats:
                - 'shooting': Shooting stats
                - 'passing': Passing stats
                - 'possession': Possession stats
                - 'defense': Defensive stats
                - 'misc': Miscellaneous stats
                
        Returns:
            DataFrame with advanced team statistics
        """
        league = self.LEAGUES[league_key]
        url = f"{self.base_url}/en/comps/{league['id']}/{stat_category}/{league['name']}-Stats"
        
        logger.info(f"\n{'='*60}")
        logger.info(f"Scraping Advanced Team {stat_category.upper()}: {league['full_name']}")
        logger.info(f"{'='*60}")
        
        response = self._make_request(url)
        if not response:
            return None
        
        try:
            # Try to get team stats table
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for squad stats table (usually has 'squad' in the ID)
            table_id = f"stats_{stat_category}_squads"
            
            # Try commented table first
            df = self._get_commented_table(soup, table_id)
            
            if df is None:
                # Try regular tables
                tables = pd.read_html(response.content)
                if tables:
                    df = tables[0]
            
            if df is not None:
                # Clean up multi-level columns
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = ['_'.join(str(col).strip() for col in column if str(col) != 'Unnamed: 0_level_0').strip('_') 
                                  for column in df.columns.values]
                
                # Add metadata
                df['League'] = league['full_name']
                df['Season'] = self.season
                df['Stat_Category'] = stat_category
                df['Scraped_Date'] = datetime.now().strftime('%Y-%m-%d')
                
                logger.info(f"✓ Advanced team stats collected: {len(df)} teams")
                return df
            
            logger.warning(f"No {stat_category} stats found")
            return None
            
        except Exception as e:
            logger.error(f"Error scraping advanced team stats: {e}")
            return None
    
    def scrape_league_comprehensive(self, league_key: str, include_advanced: bool = True) -> Dict[str, pd.DataFrame]:
        """
        Scrape comprehensive data for a league.
        
        Args:
            league_key: League key from LEAGUES dict
            include_advanced: Whether to include advanced statistics
            
        Returns:
            Dictionary of DataFrames with different stat types
        """
        results = {}
        league_name = self.LEAGUES[league_key]['full_name']
        
        logger.info(f"\n{'#'*60}")
        logger.info(f"# STARTING COMPREHENSIVE SCRAPE: {league_name}")
        logger.info(f"{'#'*60}\n")
        
        # 1. Team Statistics
        team_stats = self.get_team_statistics(league_key)
        if team_stats is not None:
            results['team_standard'] = team_stats
        
        # 2. Player Standard Statistics
        player_stats = self.get_player_statistics(league_key, 'stats')
        if player_stats is not None:
            results['player_standard'] = player_stats
        
        if include_advanced:
            # 3. Advanced Player Statistics
            advanced_player_stats = {
                'shooting': 'player_shooting',
                'passing': 'player_passing',
                'gca': 'player_gca',
                'defense': 'player_defense',
                'possession': 'player_possession',
                'misc': 'player_misc'
            }
            
            for stat_type, key in advanced_player_stats.items():
                df = self.get_player_statistics(league_key, stat_type)
                if df is not None:
                    results[key] = df
            
            # 4. Advanced Team Statistics
            advanced_team_stats = {
                'shooting': 'team_shooting',
                'passing': 'team_passing',
                'possession': 'team_possession',
                'defense': 'team_defense',
                'misc': 'team_misc'
            }
            
            for stat_type, key in advanced_team_stats.items():
                df = self.get_advanced_team_stats(league_key, stat_type)
                if df is not None:
                    results[key] = df
        
        logger.info(f"\n{'#'*60}")
        logger.info(f"# COMPLETED: {league_name}")
        logger.info(f"# Total datasets collected: {len(results)}")
        logger.info(f"# Total requests made: {self.request_count}")
        logger.info(f"{'#'*60}\n")
        
        return results
    
    def scrape_all_leagues(self, include_advanced: bool = True) -> Dict[str, Dict[str, pd.DataFrame]]:
        """
        Scrape data for all 5 major European leagues.
        
        Args:
            include_advanced: Whether to include advanced statistics
            
        Returns:
            Nested dictionary: {league_key: {stat_type: DataFrame}}
        """
        all_data = {}
        
        logger.info("\n" + "="*60)
        logger.info("STARTING SCRAPE OF ALL 5 MAJOR EUROPEAN LEAGUES")
        logger.info("="*60 + "\n")
        
        for league_key in self.LEAGUES.keys():
            league_data = self.scrape_league_comprehensive(league_key, include_advanced)
            all_data[league_key] = league_data
            
            # Extra delay between leagues
            if league_key != list(self.LEAGUES.keys())[-1]:
                logger.info(f"\nWaiting {self.delay * 2} seconds before next league...\n")
                time.sleep(self.delay * 2)
        
        logger.info("\n" + "="*60)
        logger.info("SCRAPING COMPLETE FOR ALL LEAGUES")
        logger.info(f"Total requests made: {self.request_count}")
        logger.info("="*60 + "\n")
        
        return all_data
    
    def save_to_csv(self, data: Dict[str, pd.DataFrame], output_dir: str = 'fbref_data'):
        """
        Save scraped data to CSV files.
        
        Args:
            data: Dictionary of DataFrames
            output_dir: Output directory path
        """
        os.makedirs(output_dir, exist_ok=True)
        
        logger.info(f"\nSaving data to {output_dir}/")
        
        for key, df in data.items():
            if df is not None and not df.empty:
                filename = f"{key}_{self.season.replace('-', '_')}.csv"
                filepath = os.path.join(output_dir, filename)
                df.to_csv(filepath, index=False, encoding='utf-8')
                logger.info(f"✓ Saved: {filename} ({len(df)} rows)")
        
        logger.info(f"\n✓ All data saved to {output_dir}/")


def main():
    """
    Example usage of the FBref scraper.
    """
    # Initialize scraper for 2024-2025 season
    scraper = FBrefScraper(season='2024-2025', delay=3.5)
    
    # Example 1: Scrape a single league with basic stats only
    print("\n" + "="*60)
    print("EXAMPLE 1: Scraping EPL basic statistics")
    print("="*60)
    
    epl_data = scraper.scrape_league_comprehensive('EPL', include_advanced=False)
    scraper.save_to_csv(epl_data, 'fbref_data/EPL')
    
    # Example 2: Scrape a single league with all advanced stats
    # Uncomment to run (will make many requests)
    # print("\n" + "="*60)
    # print("EXAMPLE 2: Scraping La Liga with advanced statistics")
    # print("="*60)
    # 
    # laliga_data = scraper.scrape_league_comprehensive('La_Liga', include_advanced=True)
    # scraper.save_to_csv(laliga_data, 'fbref_data/La_Liga')
    
    # Example 3: Scrape all 5 leagues (WARNING: This will make 50+ requests)
    # Only uncomment if you're sure you want to do this
    # print("\n" + "="*60)
    # print("EXAMPLE 3: Scraping all 5 major leagues")
    # print("="*60)
    # 
    # all_data = scraper.scrape_all_leagues(include_advanced=True)
    # 
    # # Save each league's data separately
    # for league_key, league_data in all_data.items():
    #     scraper.save_to_csv(league_data, f'fbref_data/{league_key}')
    
    print("\n✓ Scraping complete!")
    print(f"Total requests made: {scraper.request_count}")


if __name__ == "__main__":
    main()
