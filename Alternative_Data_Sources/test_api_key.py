"""
Quick Test: OpenWeatherMap API Key
===================================
Test if API key is working and get sample weather data
"""

import requests
import json
from datetime import datetime

# API Configuration
API_KEY = "8a979bbdafca76a408bfa97803f6acfd"
BASE_URL = "https://api.openweathermap.org/data/2.5"

print('=' * 80)
print('TESTING OPENWEATHERMAP API KEY')
print('=' * 80)

# Test locations (famous stadiums)
test_locations = [
    {'name': 'Emirates Stadium (Arsenal)', 'lat': 51.5549, 'lon': -0.1084},
    {'name': 'Camp Nou (Barcelona)', 'lat': 41.3809, 'lon': 2.1228},
    {'name': 'Allianz Arena (Bayern Munich)', 'lat': 48.2188, 'lon': 11.6248},
]

print(f'\nAPI Key: {API_KEY[:20]}...')
print(f'Testing with {len(test_locations)} stadium locations\n')

# =============================================================================
# TEST 1: Current Weather
# =============================================================================
print('=' * 80)
print('TEST 1: Current Weather API')
print('=' * 80)

location = test_locations[0]
url = f"{BASE_URL}/weather"
params = {
    'lat': location['lat'],
    'lon': location['lon'],
    'appid': API_KEY,
    'units': 'metric'
}

try:
    response = requests.get(url, params=params, timeout=10)
    print(f'\nRequest URL: {response.url}')
    print(f'Status Code: {response.status_code}')
    
    if response.status_code == 200:
        data = response.json()
        print(f'\n✅ SUCCESS! Current weather at {location["name"]}:')
        print(f'   Location: {data["name"]}, {data["sys"]["country"]}')
        print(f'   Temperature: {data["main"]["temp"]:.1f}°C')
        print(f'   Feels like: {data["main"]["feels_like"]:.1f}°C')
        print(f'   Humidity: {data["main"]["humidity"]}%')
        print(f'   Pressure: {data["main"]["pressure"]} hPa')
        print(f'   Wind Speed: {data["wind"]["speed"]} m/s')
        print(f'   Weather: {data["weather"][0]["main"]} - {data["weather"][0]["description"]}')
        print(f'   Clouds: {data["clouds"]["all"]}%')
        
        test1_passed = True
    elif response.status_code == 401:
        print(f'\n❌ UNAUTHORIZED (401)')
        print(f'   API key not activated yet')
        print(f'   Wait 10 minutes to 2 hours for activation')
        test1_passed = False
    else:
        print(f'\n❌ ERROR: {response.status_code}')
        print(f'   {response.text}')
        test1_passed = False
        
except Exception as e:
    print(f'\n❌ EXCEPTION: {str(e)}')
    test1_passed = False

# =============================================================================
# TEST 2: 5-Day Forecast
# =============================================================================
print('\n' + '=' * 80)
print('TEST 2: 5-Day Weather Forecast')
print('=' * 80)

if test1_passed:
    location = test_locations[1]
    url = f"{BASE_URL}/forecast"
    params = {
        'lat': location['lat'],
        'lon': location['lon'],
        'appid': API_KEY,
        'units': 'metric'
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            forecasts = data.get('list', [])
            
            print(f'\n✅ SUCCESS! 5-day forecast at {location["name"]}:')
            print(f'   Total forecast points: {len(forecasts)}')
            print(f'   Forecast interval: 3 hours')
            
            print(f'\n   Next 5 forecasts:')
            for i, forecast in enumerate(forecasts[:5], 1):
                dt = datetime.fromtimestamp(forecast['dt'])
                temp = forecast['main']['temp']
                desc = forecast['weather'][0]['description']
                wind = forecast['wind']['speed']
                rain = forecast.get('rain', {}).get('3h', 0)
                
                print(f'   {i}. {dt.strftime("%Y-%m-%d %H:%M")}')
                print(f'      Temp: {temp:.1f}°C, {desc}, Wind: {wind:.1f} m/s, Rain: {rain:.1f}mm')
            
            test2_passed = True
        else:
            print(f'\n❌ ERROR: {response.status_code}')
            test2_passed = False
            
    except Exception as e:
        print(f'\n❌ EXCEPTION: {str(e)}')
        test2_passed = False
else:
    print(f'\n⏭️  SKIPPED (Test 1 failed)')
    test2_passed = False

# =============================================================================
# TEST 3: Multiple Locations
# =============================================================================
print('\n' + '=' * 80)
print('TEST 3: Weather for Multiple Stadiums')
print('=' * 80)

if test1_passed:
    print(f'\nTesting {len(test_locations)} stadium locations:\n')
    
    success_count = 0
    for location in test_locations:
        url = f"{BASE_URL}/weather"
        params = {
            'lat': location['lat'],
            'lon': location['lon'],
            'appid': API_KEY,
            'units': 'metric'
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                temp = data['main']['temp']
                desc = data['weather'][0]['description']
                wind = data['wind']['speed']
                
                print(f'✅ {location["name"]}')
                print(f'   {temp:.1f}°C, {desc}, wind {wind:.1f} m/s')
                success_count += 1
            else:
                print(f'❌ {location["name"]} - Error {response.status_code}')
                
        except Exception as e:
            print(f'❌ {location["name"]} - {str(e)[:50]}')
    
    test3_passed = success_count == len(test_locations)
    print(f'\n   Success rate: {success_count}/{len(test_locations)}')
else:
    print(f'\n⏭️  SKIPPED (Test 1 failed)')
    test3_passed = False

# =============================================================================
# SUMMARY
# =============================================================================
print('\n' + '=' * 80)
print('TEST SUMMARY')
print('=' * 80)

tests = [
    ('Current Weather API', test1_passed),
    ('5-Day Forecast API', test2_passed),
    ('Multiple Locations', test3_passed)
]

passed = sum(1 for _, p in tests if p)
total = len(tests)

print(f'\n📊 Results: {passed}/{total} tests passed\n')

for test_name, result in tests:
    status = '✅ PASSED' if result else '❌ FAILED'
    print(f'   {test_name:25} {status}')

print('\n' + '=' * 80)

if passed == total:
    print('✅ API KEY IS WORKING!')
    print('=' * 80)
    print('\n🎉 All tests passed!')
    print('   Your OpenWeatherMap API key is active and working')
    print('   You can now collect weather data for upcoming matches')
    
    print('\n📋 Next Steps:')
    print('   1. Run: python weather_data.py')
    print('   2. Or use WeatherDataCollector in your code')
    print('   3. Weather data will be saved to weather_data/ directory')
    
elif passed > 0:
    print('⚠️  API KEY PARTIALLY WORKING')
    print('=' * 80)
    print(f'\n   {passed}/{total} tests passed')
    print('   Some functionality is working')
    
else:
    print('❌ API KEY NOT WORKING')
    print('=' * 80)
    print('\n   Possible reasons:')
    print('   1. API key not activated yet (wait 10 min - 2 hours)')
    print('   2. Invalid API key')
    print('   3. Network connection issues')
    
    print('\n   To check activation:')
    print('   • Visit: https://home.openweathermap.org/api_keys')
    print('   • Check your email for activation confirmation')
    print('   • Test manually:')
    print(f'     curl "https://api.openweathermap.org/data/2.5/weather?lat=51.5074&lon=-0.1278&appid={API_KEY}&units=metric"')

print('\n' + '=' * 80)
