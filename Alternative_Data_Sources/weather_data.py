"""
OpenWeatherMap Weather Data Collection
======================================
Collects weather data for upcoming football matches in top 5 European leagues
API: OpenWeatherMap
Coverage: EPL, La Liga, Bundesliga, Serie A, Ligue 1
"""

import requests
import pandas as pd
import logging
from datetime import datetime, timedelta
import os
import sys

# Add parent directory to path to import data collection pipeline
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WeatherDataCollector:
    """
    Collect weather data for football matches using OpenWeatherMap API
    """
    
    def __init__(self, api_key='8a979bbdafca76a408bfa97803f6acfd'):
        """
        Initialize weather data collector
        
        Args:
            api_key: OpenWeatherMap API key
        """
        self.api_key = api_key
        self.base_url = "https://api.openweathermap.org/data/2.5"
        
        # Stadium locations for top 5 European leagues
        self.stadium_locations = self._initialize_stadium_locations()
        
        # Output directory
        self.output_dir = 'weather_data'
        self._ensure_output_directory()
        
    def _ensure_output_directory(self):
        """Create output directory if it doesn't exist"""
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            logger.info(f"Created output directory: {self.output_dir}")
    
    def _initialize_stadium_locations(self):
        """
        Initialize stadium locations for top 5 European leagues
        """
        return {
            # ENGLISH PREMIER LEAGUE
            'Arsenal': {'lat': 51.5549, 'lon': -0.1084, 'stadium': 'Emirates Stadium'},
            'Chelsea': {'lat': 51.4817, 'lon': -0.1910, 'stadium': 'Stamford Bridge'},
            'Liverpool': {'lat': 53.4308, 'lon': -2.9608, 'stadium': 'Anfield'},
            'Manchester City': {'lat': 53.4831, 'lon': -2.2004, 'stadium': 'Etihad Stadium'},
            'Manchester United': {'lat': 53.4631, 'lon': -2.2913, 'stadium': 'Old Trafford'},
            'Tottenham': {'lat': 51.6043, 'lon': -0.0664, 'stadium': 'Tottenham Hotspur Stadium'},
            'Tottenham Hotspur': {'lat': 51.6043, 'lon': -0.0664, 'stadium': 'Tottenham Hotspur Stadium'},
            'Newcastle United': {'lat': 54.9756, 'lon': -1.6217, 'stadium': 'St James\' Park'},
            'Brighton': {'lat': 50.8609, 'lon': -0.0833, 'stadium': 'Amex Stadium'},
            'Brighton and Hove Albion': {'lat': 50.8609, 'lon': -0.0833, 'stadium': 'Amex Stadium'},
            'West Ham': {'lat': 51.5384, 'lon': -0.0164, 'stadium': 'London Stadium'},
            'West Ham United': {'lat': 51.5384, 'lon': -0.0164, 'stadium': 'London Stadium'},
            'Aston Villa': {'lat': 52.5090, 'lon': -1.8850, 'stadium': 'Villa Park'},
            'Everton': {'lat': 53.4388, 'lon': -2.9660, 'stadium': 'Goodison Park'},
            'Crystal Palace': {'lat': 51.3983, 'lon': -0.0854, 'stadium': 'Selhurst Park'},
            'Nottingham Forest': {'lat': 52.9400, 'lon': -1.1330, 'stadium': 'City Ground'},
            'Brentford': {'lat': 51.4908, 'lon': -0.2889, 'stadium': 'Gtech Community Stadium'},
            'Fulham': {'lat': 51.4749, 'lon': -0.2216, 'stadium': 'Craven Cottage'},
            'Bournemouth': {'lat': 50.7352, 'lon': -1.8384, 'stadium': 'Vitality Stadium'},
            'Wolves': {'lat': 52.5902, 'lon': -2.1304, 'stadium': 'Molineux Stadium'},
            'Wolverhampton': {'lat': 52.5902, 'lon': -2.1304, 'stadium': 'Molineux Stadium'},
            'Burnley': {'lat': 53.7889, 'lon': -2.2300, 'stadium': 'Turf Moor'},
            'Leeds United': {'lat': 53.7779, 'lon': -1.5720, 'stadium': 'Elland Road'},
            'Southampton': {'lat': 50.9059, 'lon': -1.3909, 'stadium': 'St Mary\'s Stadium'},
            'Leicester City': {'lat': 52.6203, 'lon': -1.1420, 'stadium': 'King Power Stadium'},
            
            # SPANISH LA LIGA
            'Barcelona': {'lat': 41.3809, 'lon': 2.1228, 'stadium': 'Camp Nou'},
            'Real Madrid': {'lat': 40.4530, 'lon': -3.6884, 'stadium': 'Santiago Bernabéu'},
            'Atletico Madrid': {'lat': 40.4360, 'lon': -3.5995, 'stadium': 'Metropolitano Stadium'},
            'Sevilla': {'lat': 37.3841, 'lon': -5.9706, 'stadium': 'Ramón Sánchez Pizjuán'},
            'Real Betis': {'lat': 37.3564, 'lon': -5.9817, 'stadium': 'Benito Villamarín'},
            'Real Sociedad': {'lat': 43.3014, 'lon': -1.9736, 'stadium': 'Anoeta'},
            'Athletic Bilbao': {'lat': 43.2641, 'lon': -2.9493, 'stadium': 'San Mamés'},
            'Valencia': {'lat': 39.4754, 'lon': -0.3584, 'stadium': 'Mestalla'},
            'Villarreal': {'lat': 39.9442, 'lon': -0.1036, 'stadium': 'Estadio de la Cerámica'},
            'Celta Vigo': {'lat': 42.2127, 'lon': -8.7408, 'stadium': 'Balaídos'},
            'Getafe': {'lat': 40.3256, 'lon': -3.7149, 'stadium': 'Coliseum Alfonso Pérez'},
            'Osasuna': {'lat': 42.7967, 'lon': -1.6368, 'stadium': 'El Sadar'},
            'Rayo Vallecano': {'lat': 40.3920, 'lon': -3.6594, 'stadium': 'Campo de Vallecas'},
            'Mallorca': {'lat': 39.5903, 'lon': 2.6304, 'stadium': 'Son Moix'},
            'Girona': {'lat': 41.9625, 'lon': 2.8268, 'stadium': 'Montilivi'},
            'Las Palmas': {'lat': 28.0995, 'lon': -15.4542, 'stadium': 'Gran Canaria'},
            'Granada': {'lat': 37.1542, 'lon': -3.5956, 'stadium': 'Nuevo Los Cármenes'},
            
            # GERMAN BUNDESLIGA
            'Bayern Munich': {'lat': 48.2188, 'lon': 11.6248, 'stadium': 'Allianz Arena'},
            'Borussia Dortmund': {'lat': 51.4926, 'lon': 7.4517, 'stadium': 'Signal Iduna Park'},
            'RB Leipzig': {'lat': 51.3458, 'lon': 12.3481, 'stadium': 'Red Bull Arena'},
            'Bayer Leverkusen': {'lat': 51.0382, 'lon': 7.0023, 'stadium': 'BayArena'},
            'Union Berlin': {'lat': 52.4572, 'lon': 13.5684, 'stadium': 'Stadion An der Alten Försterei'},
            'SC Freiburg': {'lat': 47.9889, 'lon': 7.8932, 'stadium': 'Europa-Park Stadion'},
            'Eintracht Frankfurt': {'lat': 50.0686, 'lon': 8.6453, 'stadium': 'Deutsche Bank Park'},
            'VfL Wolfsburg': {'lat': 52.4319, 'lon': 10.8039, 'stadium': 'Volkswagen Arena'},
            'Borussia Monchengladbach': {'lat': 51.1745, 'lon': 6.3857, 'stadium': 'Borussia-Park'},
            'FSV Mainz 05': {'lat': 50.0095, 'lon': 8.2247, 'stadium': 'Mewa Arena'},
            'FC Koln': {'lat': 50.9336, 'lon': 6.8751, 'stadium': 'RheinEnergieStadion'},
            'Hoffenheim': {'lat': 49.2390, 'lon': 8.8874, 'stadium': 'PreZero Arena'},
            'VfB Stuttgart': {'lat': 48.7923, 'lon': 9.2320, 'stadium': 'Mercedes-Benz Arena'},
            'Werder Bremen': {'lat': 53.0666, 'lon': 8.8376, 'stadium': 'Weserstadion'},
            'FC Augsburg': {'lat': 48.3231, 'lon': 10.8860, 'stadium': 'WWK Arena'},
            'VfL Bochum': {'lat': 51.4906, 'lon': 7.2371, 'stadium': 'Vonovia Ruhrstadion'},
            'Heidenheim': {'lat': 48.6774, 'lon': 10.1300, 'stadium': 'Voith-Arena'},
            'Darmstadt': {'lat': 49.8571, 'lon': 8.6773, 'stadium': 'Merck-Stadion'},
            
            # ITALIAN SERIE A
            'AC Milan': {'lat': 45.4781, 'lon': 9.1241, 'stadium': 'San Siro'},
            'Inter Milan': {'lat': 45.4781, 'lon': 9.1241, 'stadium': 'San Siro'},
            'Juventus': {'lat': 45.1097, 'lon': 7.6410, 'stadium': 'Allianz Stadium'},
            'Napoli': {'lat': 40.8279, 'lon': 14.1931, 'stadium': 'Stadio Diego Armando Maradona'},
            'AS Roma': {'lat': 41.9340, 'lon': 12.4547, 'stadium': 'Stadio Olimpico'},
            'Lazio': {'lat': 41.9340, 'lon': 12.4547, 'stadium': 'Stadio Olimpico'},
            'Atalanta': {'lat': 45.7094, 'lon': 9.6806, 'stadium': 'Gewiss Stadium'},
            'Fiorentina': {'lat': 43.7810, 'lon': 11.2822, 'stadium': 'Artemio Franchi'},
            'Torino': {'lat': 45.0372, 'lon': 7.6504, 'stadium': 'Stadio Olimpico Grande Torino'},
            'Bologna': {'lat': 44.4924, 'lon': 11.3097, 'stadium': 'Stadio Renato Dall\'Ara'},
            'Monza': {'lat': 45.5868, 'lon': 9.3105, 'stadium': 'U-Power Stadium'},
            'Udinese': {'lat': 46.0821, 'lon': 13.2035, 'stadium': 'Dacia Arena'},
            'Sassuolo': {'lat': 44.5547, 'lon': 10.8653, 'stadium': 'Mapei Stadium'},
            'Empoli': {'lat': 43.7262, 'lon': 10.9552, 'stadium': 'Stadio Carlo Castellani'},
            'Salernitana': {'lat': 40.6421, 'lon': 14.7938, 'stadium': 'Stadio Arechi'},
            'Lecce': {'lat': 40.3533, 'lon': 18.1425, 'stadium': 'Stadio Via del Mare'},
            'Hellas Verona': {'lat': 45.4352, 'lon': 10.9686, 'stadium': 'Stadio Marcantonio Bentegodi'},
            'Cagliari': {'lat': 39.1991, 'lon': 9.1242, 'stadium': 'Unipol Domus'},
            'Frosinone': {'lat': 41.6438, 'lon': 13.3380, 'stadium': 'Stadio Benito Stirpe'},
            'Genoa': {'lat': 44.4165, 'lon': 8.9536, 'stadium': 'Stadio Luigi Ferraris'},
            
            # FRENCH LIGUE 1
            'Paris Saint Germain': {'lat': 48.8414, 'lon': 2.2530, 'stadium': 'Parc des Princes'},
            'Marseille': {'lat': 43.2698, 'lon': 5.3958, 'stadium': 'Stade Vélodrome'},
            'Lyon': {'lat': 45.7652, 'lon': 4.9821, 'stadium': 'Groupama Stadium'},
            'Monaco': {'lat': 43.7275, 'lon': 7.4158, 'stadium': 'Stade Louis II'},
            'Lille': {'lat': 50.6119, 'lon': 3.1304, 'stadium': 'Stade Pierre-Mauroy'},
            'Rennes': {'lat': 48.1075, 'lon': -1.7128, 'stadium': 'Roazhon Park'},
            'Nice': {'lat': 43.7050, 'lon': 7.1926, 'stadium': 'Allianz Riviera'},
            'Lens': {'lat': 50.4329, 'lon': 2.8151, 'stadium': 'Stade Bollaert-Delelis'},
            'Strasbourg': {'lat': 48.5602, 'lon': 7.7550, 'stadium': 'Stade de la Meinau'},
            'Nantes': {'lat': 47.2561, 'lon': -1.5247, 'stadium': 'Stade de la Beaujoire'},
            'Montpellier': {'lat': 43.6225, 'lon': 3.8116, 'stadium': 'Stade de la Mosson'},
            'Brest': {'lat': 48.4011, 'lon': -4.4613, 'stadium': 'Stade Francis-Le Blé'},
            'Reims': {'lat': 49.2469, 'lon': 4.0247, 'stadium': 'Stade Auguste-Delaune'},
            'Toulouse': {'lat': 43.5833, 'lon': 1.4344, 'stadium': 'Stadium de Toulouse'},
            'Le Havre': {'lat': 49.4978, 'lon': 0.1602, 'stadium': 'Stade Océane'},
            'Lorient': {'lat': 47.7483, 'lon': -3.3684, 'stadium': 'Stade du Moustoir'},
            'Clermont': {'lat': 45.7970, 'lon': 3.1123, 'stadium': 'Stade Gabriel-Montpied'},
            'Metz': {'lat': 49.1099, 'lon': 6.1603, 'stadium': 'Stade Saint-Symphorien'},
        }
    
    def get_stadium_location(self, team_name):
        """
        Get stadium location for a team
        
        Args:
            team_name: Team name
            
        Returns:
            Dictionary with lat, lon, stadium name or None
        """
        # Try exact match first
        if team_name in self.stadium_locations:
            return self.stadium_locations[team_name]
        
        # Try case-insensitive partial match
        team_lower = team_name.lower()
        for stadium_team, location in self.stadium_locations.items():
            if team_lower in stadium_team.lower() or stadium_team.lower() in team_lower:
                return location
        
        logger.warning(f"Stadium location not found for: {team_name}")
        return None
    
    def get_weather_forecast(self, lat, lon):
        """
        Get 5-day weather forecast for a location
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            Dictionary with forecast data (3-hour intervals)
        """
        url = f"{self.base_url}/forecast"
        params = {
            'lat': lat,
            'lon': lon,
            'appid': self.api_key,
            'units': 'metric'  # Celsius
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error fetching weather forecast: {str(e)[:100]}")
            return None
    
    def get_weather_for_match(self, team_name, match_datetime):
        """
        Get weather forecast for a specific match
        
        Args:
            team_name: Home team name
            match_datetime: Match datetime (string or datetime object)
            
        Returns:
            Dictionary with weather features
        """
        # Get stadium location
        location = self.get_stadium_location(team_name)
        if not location:
            return None
        
        # Convert match_datetime to datetime if string
        if isinstance(match_datetime, str):
            try:
                match_datetime = pd.to_datetime(match_datetime)
            except:
                logger.error(f"Invalid datetime format: {match_datetime}")
                return None
        
        # Get forecast
        forecast_data = self.get_weather_forecast(location['lat'], location['lon'])
        if not forecast_data:
            return None
        
        # Find closest forecast to match time
        forecasts = forecast_data.get('list', [])
        if not forecasts:
            return None
        
        # Find forecast closest to match time
        closest_forecast = None
        min_time_diff = float('inf')
        
        # Make match_datetime timezone-aware if needed
        if match_datetime.tzinfo is None:
            match_datetime = match_datetime.tz_localize('UTC')
        
        for forecast in forecasts:
            forecast_time = pd.to_datetime(forecast['dt'], unit='s', utc=True)
            time_diff = abs((forecast_time - match_datetime).total_seconds())
            
            if time_diff < min_time_diff:
                min_time_diff = time_diff
                closest_forecast = forecast
        
        if not closest_forecast:
            return None
        
        # Extract weather features
        features = {
            'team': team_name,
            'stadium': location['stadium'],
            'match_datetime': match_datetime,
            'forecast_datetime': pd.to_datetime(closest_forecast['dt'], unit='s'),
            'temperature_celsius': closest_forecast['main']['temp'],
            'feels_like_celsius': closest_forecast['main']['feels_like'],
            'humidity_percent': closest_forecast['main']['humidity'],
            'pressure_hpa': closest_forecast['main']['pressure'],
            'wind_speed_ms': closest_forecast['wind']['speed'],
            'wind_deg': closest_forecast['wind'].get('deg', 0),
            'clouds_percent': closest_forecast['clouds']['all'],
            'weather_main': closest_forecast['weather'][0]['main'],
            'weather_description': closest_forecast['weather'][0]['description'],
            'rain_3h_mm': closest_forecast.get('rain', {}).get('3h', 0),
            'snow_3h_mm': closest_forecast.get('snow', {}).get('3h', 0),
            'probability_precipitation': closest_forecast.get('pop', 0) * 100,
            'visibility_meters': closest_forecast.get('visibility', 10000),
        }
        
        # Derived features
        features['is_raining'] = int(features['rain_3h_mm'] > 0)
        features['is_snowing'] = int(features['snow_3h_mm'] > 0)
        features['is_cloudy'] = int(features['clouds_percent'] > 70)
        features['high_wind'] = int(features['wind_speed_ms'] > 10)
        features['extreme_weather'] = int(
            features['wind_speed_ms'] > 10 or 
            features['rain_3h_mm'] > 5 or 
            features['snow_3h_mm'] > 0
        )
        
        # Categories
        if features['temperature_celsius'] < 5:
            features['temperature_category'] = 'very_cold'
        elif features['temperature_celsius'] < 15:
            features['temperature_category'] = 'cold'
        elif features['temperature_celsius'] < 25:
            features['temperature_category'] = 'moderate'
        else:
            features['temperature_category'] = 'hot'
        
        return features
    
    def get_weather_for_upcoming_matches(self, matches_df):
        """
        Get weather data for upcoming matches from a DataFrame
        
        Args:
            matches_df: DataFrame with columns 'home_team' and 'commence_time'
            
        Returns:
            DataFrame with weather data for each match
        """
        print(f"\n{'='*70}")
        print(f"🌤️  OPENWEATHERMAP: Upcoming Matches Weather")
        print(f"{'='*70}")
        
        weather_data_list = []
        
        for idx, match in matches_df.iterrows():
            home_team = match.get('home_team')
            match_time = match.get('commence_time')
            away_team = match.get('away_team', 'Unknown')
            
            if not home_team or not match_time:
                continue
            
            print(f"\n  {home_team} vs {away_team}")
            print(f"  Kick-off: {match_time}")
            
            weather = self.get_weather_for_match(home_team, match_time)
            
            if weather:
                weather['away_team'] = away_team
                weather['home_team'] = home_team
                weather_data_list.append(weather)
                
                print(f"  ✅ Temp: {weather['temperature_celsius']:.1f}°C, "
                      f"Humidity: {weather['humidity_percent']}%, "
                      f"Wind: {weather['wind_speed_ms']:.1f} m/s")
                print(f"     {weather['weather_description']}")
            else:
                print(f"  ❌ Could not fetch weather")
        
        if weather_data_list:
            weather_df = pd.DataFrame(weather_data_list)
            print(f"\n  ✅ Retrieved weather for {len(weather_df)} matches")
            
            # Save to CSV
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"weather_upcoming_matches_{timestamp}.csv"
            filepath = os.path.join(self.output_dir, filename)
            weather_df.to_csv(filepath, index=False)
            print(f"  💾 Saved to: {filepath}")
            
            return weather_df
        else:
            print(f"\n  ⚠️  No weather data retrieved")
            return pd.DataFrame()
    
    def get_weather_for_all_leagues(self):
        """
        Get weather for upcoming matches in all top 5 leagues
        
        Returns:
            Dictionary with weather data for each league
        """
        try:
            # Import data collection pipeline
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Data CollectionStrategy'))
            from data_collection_pipeline import DataCollector
            
            collector = DataCollector()
            
            print(f"\n{'='*70}")
            print(f"🌤️  WEATHER DATA: ALL TOP 5 LEAGUES")
            print(f"{'='*70}")
            
            all_weather = {}
            
            for league in ['EPL', 'LALIGA', 'BUNDESLIGA', 'SERIE A', 'LIGUE 1']:
                print(f"\n\n{'='*70}")
                print(f"📍 {league}")
                print(f"{'='*70}")
                
                # Get upcoming matches (free)
                matches = collector.get_odds_api_events(league=league)
                
                if not matches.empty:
                    weather_df = self.get_weather_for_upcoming_matches(matches)
                    if not weather_df.empty:
                        all_weather[league] = weather_df
                        print(f"\n  ✅ {league}: {len(weather_df)} matches with weather data")
                else:
                    print(f"\n  ⚠️  {league}: No upcoming matches")
            
            return all_weather
            
        except ImportError as e:
            logger.error(f"Could not import data_collection_pipeline: {e}")
            print("\n❌ Error: Make sure data_collection_pipeline.py is accessible")
            return {}


# Legacy function for backward compatibility
def get_weather_features(stadium_location, match_datetime):
    """
    Weather significantly affects playing style
    Legacy function - Use WeatherDataCollector class for new code
    """
    collector = WeatherDataCollector()
    
    # Create a mock DataFrame for the match
    match_df = pd.DataFrame([{
        'home_team': 'Unknown',
        'commence_time': match_datetime
    }])
    
    # Manually set location
    if stadium_location:
        # This is a simplified version
        import requests
        weather_data = requests.get(
            f"https://api.openweathermap.org/data/2.5/forecast",
            params={
                'lat': stadium_location['lat'],
                'lon': stadium_location['lon'],
                'appid': collector.api_key,
                'units': 'metric'
            }
        ).json()
        
        if 'list' in weather_data and weather_data['list']:
            forecast = weather_data['list'][0]
            features = {
                'temperature': forecast['main']['temp'],
                'humidity': forecast['main']['humidity'],
                'wind_speed': forecast['wind']['speed'],
                'precipitation': forecast.get('rain', {}).get('3h', 0),
                'is_raining': int(forecast.get('rain', {}).get('3h', 0) > 0),
                'extreme_weather': int(
                    forecast['wind']['speed'] > 10 or 
                    forecast.get('rain', {}).get('3h', 0) > 5
                )
            }
            return features
    
    return None


# Main execution - moved to end after test functions


# =============================================================================
# API KEY TEST FUNCTION
# =============================================================================

def test_api_key():
    """
    Test if OpenWeatherMap API key is working
    
    Returns:
        bool: True if API key is working, False otherwise
    """
    print("\n" + "="*70)
    print("🔑 TESTING OPENWEATHERMAP API KEY")
    print("="*70)
    
    collector = WeatherDataCollector()
    
    # Test with London coordinates
    test_lat = 51.5074
    test_lon = -0.1278
    
    url = f"{collector.base_url}/weather"
    params = {
        'lat': test_lat,
        'lon': test_lon,
        'appid': collector.api_key,
        'units': 'metric'
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        
        print(f"\nAPI Key: {collector.api_key[:20]}...")
        print(f"Request URL: {url}")
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print(f"\n✅ API KEY IS WORKING!")
            print(f"\nSample weather data (London):")
            print(f"  Temperature: {data['main']['temp']:.1f}°C")
            print(f"  Humidity: {data['main']['humidity']}%")
            print(f"  Wind: {data['wind']['speed']:.1f} m/s")
            print(f"  Weather: {data['weather'][0]['description']}")
            return True
            
        elif response.status_code == 401:
            print(f"\n❌ API KEY NOT ACTIVATED YET (401 Unauthorized)")
            print(f"\n📋 Activation Instructions:")
            print(f"  1. Visit: https://home.openweathermap.org/api_keys")
            print(f"  2. Check your email for activation confirmation")
            print(f"  3. Wait 10 minutes to 2 hours for automatic activation")
            print(f"\n  Your API key: {collector.api_key}")
            print(f"\n  Once activated, rerun this script to collect weather data")
            return False
            
        else:
            print(f"\n❌ API ERROR: {response.status_code}")
            print(f"  Response: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"\n❌ CONNECTION ERROR: {str(e)}")
        return False


# =============================================================================
# USAGE EXAMPLES
# =============================================================================

def example_usage():
    """
    Demonstrate how to use WeatherDataCollector
    """
    print("\n" + "="*70)
    print("📚 USAGE EXAMPLES")
    print("="*70)
    
    # Example 1: Get weather for all leagues
    print("\n1️⃣ Get weather for all top 5 leagues:")
    print("   weather_collector = WeatherDataCollector()")
    print("   all_weather = weather_collector.get_weather_for_all_leagues()")
    
    # Example 2: Get weather for specific match
    print("\n2️⃣ Get weather for specific match:")
    print("   from datetime import datetime, timedelta")
    print("   match_time = datetime.now() + timedelta(days=3)")
    print("   weather = weather_collector.get_weather_for_match('Arsenal', match_time)")
    
    # Example 3: Check for extreme weather
    print("\n3️⃣ Check for extreme weather:")
    print("   if weather['extreme_weather'] == 1:")
    print("       print(f'Extreme weather: {weather[\"weather_description\"]}')")
    
    # Example 4: Integration with prediction model
    print("\n4️⃣ Use in prediction model:")
    print("   # Weather affects player performance and match outcomes")
    print("   # Temperature < 5°C: Reduces ball control")
    print("   # Wind > 10 m/s: Affects passing accuracy")
    print("   # Rain > 2mm: Impacts ball movement")
    
    print("\n" + "="*70)


# =============================================================================
# QUICK START GUIDE
# =============================================================================

def quick_start():
    """
    Print quick start guide
    """
    print("\n" + "="*70)
    print("🚀 QUICK START GUIDE")
    print("="*70)
    
    print("\n✅ IMPLEMENTATION STATUS: COMPLETE")
    print("   • 98 stadium locations configured")
    print("   • OpenWeatherMap API integrated")
    print("   • 14+ weather features extracted")
    print("   • CSV auto-export enabled")
    
    print("\n📊 WEATHER FEATURES:")
    features = [
        "temperature_celsius", "feels_like_celsius", "humidity_percent",
        "wind_speed_ms", "rain_3h_mm", "snow_3h_mm", 
        "is_raining", "is_snowing", "high_wind", "extreme_weather"
    ]
    for i, feature in enumerate(features, 1):
        print(f"   {i:2}. {feature}")
    
    print("\n🏟️  STADIUM COVERAGE:")
    print("   • English Premier League: 25 stadiums")
    print("   • Spanish La Liga: 17 stadiums")
    print("   • German Bundesliga: 18 stadiums")
    print("   • Italian Serie A: 20 stadiums")
    print("   • French Ligue 1: 18 stadiums")
    print("   • Total: 98 stadiums")
    
    print("\n💡 WEATHER IMPACT ON FOOTBALL:")
    print("   • Temperature < 5°C: Reduced ball control")
    print("   • Temperature > 25°C: Increased fatigue")
    print("   • Wind > 10 m/s: Affects long passes")
    print("   • Rain > 2mm: Faster ball movement")
    print("   • Heavy rain > 5mm: Significant gameplay impact")
    
    print("\n🔑 API KEY STATUS:")
    print(f"   Key: 8a979bbdafca76a408bfa97803f6acfd")
    print(f"   Status: Testing required")
    
    print("\n" + "="*70)


# Run tests when script is executed
if __name__ == "__main__":
    # Show quick start info
    quick_start()
    
    # Test API key first
    print("\n")
    api_working = test_api_key()
    
    if api_working:
        # Show usage examples
        example_usage()
        
        # Ask user if they want to collect data
        print("\n" + "="*70)
        print("Ready to collect weather data!")
        print("="*70)
        print("\nUncomment the following code to run data collection:")
        print("# weather_collector = WeatherDataCollector()")
        print("# all_weather = weather_collector.get_weather_for_all_leagues()")
        
    else:
        print("\n" + "="*70)
        print("⏳ WAITING FOR API KEY ACTIVATION")
        print("="*70)
        print("\nOnce your API key is activated:")
        print("1. Rerun this script: python weather_data.py")
        print("2. Or use in your code: from weather_data import WeatherDataCollector")
        print("\n✅ Implementation is complete and ready to use!")
        print("   Just waiting for API key activation...")
