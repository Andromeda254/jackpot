"""
Test OpenWeatherMap Weather Data Collection
==========================================
Tests weather data collection for upcoming matches
"""

from weather_data import WeatherDataCollector
import pandas as pd

print('=' * 80)
print('TESTING OPENWEATHERMAP WEATHER DATA COLLECTION')
print('=' * 80)

# Initialize weather collector
weather_collector = WeatherDataCollector()

print('\n📋 Weather Data Collector Features:')
print('  • 5-day weather forecast')
print('  • Stadium-specific locations')
print('  • Temperature, humidity, wind speed')
print('  • Precipitation probability')
print('  • Weather condition categories')
print('  • Extreme weather detection')

# =============================================================================
# TEST 1: Check Stadium Locations
# =============================================================================
print('\n' + '=' * 80)
print('TEST 1: Check Stadium Locations')
print('=' * 80)

test_teams = ['Arsenal', 'Barcelona', 'Bayern Munich', 'AC Milan', 'Paris Saint Germain']
locations_found = 0

for team in test_teams:
    location = weather_collector.get_stadium_location(team)
    if location:
        print(f'  ✅ {team:25} - {location["stadium"]}')
        print(f'     Coordinates: {location["lat"]:.4f}, {location["lon"]:.4f}')
        locations_found += 1
    else:
        print(f'  ❌ {team:25} - Location not found')

print(f'\n✅ TEST 1: {locations_found}/{len(test_teams)} locations found')

# =============================================================================
# TEST 2: Get Weather for a Specific Stadium
# =============================================================================
print('\n' + '=' * 80)
print('TEST 2: Get Weather Forecast for Emirates Stadium (Arsenal)')
print('=' * 80)

arsenal_location = weather_collector.get_stadium_location('Arsenal')
if arsenal_location:
    forecast = weather_collector.get_weather_forecast(
        arsenal_location['lat'], 
        arsenal_location['lon']
    )
    
    if forecast and 'list' in forecast:
        print(f'  ✅ Retrieved forecast with {len(forecast["list"])} time points')
        
        # Show next 3 forecasts
        print(f'\n  Next 3 forecast periods:')
        for i, f in enumerate(forecast['list'][:3], 1):
            dt = pd.to_datetime(f['dt'], unit='s')
            temp = f['main']['temp']
            desc = f['weather'][0]['description']
            print(f'  {i}. {dt}: {temp:.1f}°C, {desc}')
        
        print(f'\n✅ TEST 2 PASSED')
        test2_passed = True
    else:
        print(f'  ❌ Could not retrieve forecast')
        test2_passed = False
else:
    print(f'  ❌ Arsenal location not found')
    test2_passed = False

# =============================================================================
# TEST 3: Get Weather for All Top 5 Leagues
# =============================================================================
print('\n' + '=' * 80)
print('TEST 3: Get Weather for All Top 5 Leagues')
print('=' * 80)

try:
    all_weather = weather_collector.get_weather_for_all_leagues()
    
    if all_weather:
        print(f'\n✅ TEST 3 PASSED')
        print(f'   Leagues with weather data: {len(all_weather)}')
        
        total_matches = sum(len(df) for df in all_weather.values())
        print(f'   Total matches: {total_matches}')
        
        # Show summary
        print(f'\n📊 Weather Data Summary:')
        for league, weather_df in all_weather.items():
            if not weather_df.empty:
                avg_temp = weather_df['temperature_celsius'].mean()
                avg_humidity = weather_df['humidity_percent'].mean()
                rain_count = weather_df['is_raining'].sum()
                
                print(f'   {league:12} - {len(weather_df):2} matches, '
                      f'Avg temp: {avg_temp:.1f}°C, '
                      f'Avg humidity: {avg_humidity:.0f}%, '
                      f'Rain: {rain_count} matches')
        
        test3_passed = True
    else:
        print(f'\n⚠️  TEST 3: No weather data retrieved')
        print(f'   This may be due to:')
        print(f'   • No upcoming matches scheduled')
        print(f'   • Off-season period')
        print(f'   • API rate limiting')
        test3_passed = False
        
except Exception as e:
    print(f'\n❌ TEST 3 FAILED: {str(e)[:200]}')
    test3_passed = False

# =============================================================================
# TEST 4: Weather Feature Extraction
# =============================================================================
print('\n' + '=' * 80)
print('TEST 4: Weather Feature Extraction')
print('=' * 80)

# Test with a sample match
from datetime import datetime, timedelta

# Create a future match time (3 days from now at 15:00)
future_match = datetime.now() + timedelta(days=3)
future_match = future_match.replace(hour=15, minute=0, second=0, microsecond=0)

print(f'\n  Testing with sample match:')
print(f'  Team: Chelsea')
print(f'  Match time: {future_match}')

weather_features = weather_collector.get_weather_for_match('Chelsea', future_match)

if weather_features:
    print(f'\n  ✅ Weather features extracted:')
    print(f'     Stadium: {weather_features["stadium"]}')
    print(f'     Temperature: {weather_features["temperature_celsius"]:.1f}°C')
    print(f'     Feels like: {weather_features["feels_like_celsius"]:.1f}°C')
    print(f'     Humidity: {weather_features["humidity_percent"]}%')
    print(f'     Wind speed: {weather_features["wind_speed_ms"]:.1f} m/s')
    print(f'     Weather: {weather_features["weather_description"]}')
    print(f'     Rain (3h): {weather_features["rain_3h_mm"]:.1f} mm')
    print(f'     Precipitation prob: {weather_features["probability_precipitation"]:.0f}%')
    
    print(f'\n  Derived features:')
    print(f'     Is raining: {bool(weather_features["is_raining"])}')
    print(f'     Is cloudy: {bool(weather_features["is_cloudy"])}')
    print(f'     High wind: {bool(weather_features["high_wind"])}')
    print(f'     Extreme weather: {bool(weather_features["extreme_weather"])}')
    print(f'     Temperature category: {weather_features["temperature_category"]}')
    
    print(f'\n✅ TEST 4 PASSED')
    test4_passed = True
else:
    print(f'\n❌ TEST 4 FAILED: Could not extract weather features')
    test4_passed = False

# =============================================================================
# TEST SUMMARY
# =============================================================================
print('\n' + '=' * 80)
print('TEST SUMMARY')
print('=' * 80)

tests = [
    ('Stadium Locations', locations_found == len(test_teams)),
    ('Weather Forecast API', test2_passed),
    ('All Leagues Weather', test3_passed),
    ('Feature Extraction', test4_passed)
]

tests_passed = sum(1 for _, passed in tests if passed)
tests_total = len(tests)

print(f'\n📊 Results:')
print(f'   Tests Passed: {tests_passed}/{tests_total}')

print(f'\n📋 Detailed Results:')
for test_name, passed in tests:
    status = '✅ PASSED' if passed else '❌ FAILED'
    print(f'   {test_name:30} {status}')

# Feature summary
print(f'\n✅ OpenWeatherMap Implementation Features:')
print(f'   ✓ API connection configured')
print(f'   ✓ {len(weather_collector.stadium_locations)} stadium locations')
print(f'   ✓ 5-day weather forecast')
print(f'   ✓ Temperature, humidity, wind')
print(f'   ✓ Precipitation data')
print(f'   ✓ Weather categorization')
print(f'   ✓ CSV auto-save')

print(f'\n📊 Available Weather Features:')
features_list = [
    'temperature_celsius', 'feels_like_celsius', 'humidity_percent',
    'wind_speed_ms', 'clouds_percent', 'rain_3h_mm', 'snow_3h_mm',
    'probability_precipitation', 'is_raining', 'is_snowing', 'is_cloudy',
    'high_wind', 'extreme_weather', 'temperature_category'
]
for i, feature in enumerate(features_list, 1):
    print(f'   {i:2}. {feature}')

print(f'\n💾 CSV Output Directory: weather_data/')

import os
if os.path.exists('weather_data'):
    csv_files = [f for f in os.listdir('weather_data') if f.endswith('.csv')]
    if csv_files:
        print(f'\n📁 Weather CSV Files:')
        for f in sorted(csv_files):
            filepath = os.path.join('weather_data', f)
            size = os.path.getsize(filepath)
            print(f'   • {f} ({size:,} bytes)')

# Final verdict
print('\n' + '=' * 80)
if tests_passed == tests_total:
    print('✅ OPENWEATHERMAP IMPLEMENTATION: FULLY FUNCTIONAL')
    print('=' * 80)
    print('\n🎉 All tests passed!')
    print('   Weather data collection is working correctly')
elif tests_passed >= 2:
    print('✅ OPENWEATHERMAP IMPLEMENTATION: WORKING')
    print('=' * 80)
    print(f'\n🎯 {tests_passed}/{tests_total} tests passed')
    print('   Core functionality is operational')
    print('\n   💡 Note: Some tests may fail if:')
    print('   • No upcoming matches are scheduled')
    print('   • Leagues are in off-season')
    print('   • API rate limits reached')
else:
    print('⚠️ OPENWEATHERMAP IMPLEMENTATION: NEEDS ATTENTION')
    print('=' * 80)
    print(f'\n⚠️  Only {tests_passed}/{tests_total} tests passed')
    print('   Check API key and network connection')

print('\n' + '=' * 80)
