"""
Collect real-time AQI data during extreme weather events:
1. Diwali season (Oct 20 - Nov 15) - Firecracker pollution
2. Monsoon season (June-Sept) - Rain-induced pollution drop
3. Stubble burning season (Oct-Nov) - Agricultural fires in Punjab/Haryana
"""
import requests
import pandas as pd
import numpy as np
import json
import time
from datetime import datetime, timedelta
import os

# Load API key
with open('config.json', 'r') as f:
    config = json.load(f)
    API_KEY = config['openweathermap_api_key']

# Cities configuration
CITIES = {
    'Delhi': {'lat': 28.6139, 'lon': 77.2090, 'region': 'North'},
    'Ghaziabad': {'lat': 28.6692, 'lon': 77.4538, 'region': 'North'},
    'Noida': {'lat': 28.5355, 'lon': 77.3910, 'region': 'North'},
    'Faridabad': {'lat': 28.4089, 'lon': 77.3178, 'region': 'North'},
    'Mumbai': {'lat': 19.0760, 'lon': 72.8777, 'region': 'West'},
    'Bangalore': {'lat': 12.9716, 'lon': 77.5946, 'region': 'South'},
    'Kolkata': {'lat': 22.5726, 'lon': 88.3639, 'region': 'East'},
    'Chennai': {'lat': 13.0827, 'lon': 80.2707, 'region': 'South'},
    'Hyderabad': {'lat': 17.3850, 'lon': 78.4867, 'region': 'South'},
    'Pune': {'lat': 18.5204, 'lon': 73.8567, 'region': 'West'},
    'Ahmedabad': {'lat': 23.0225, 'lon': 72.5714, 'region': 'West'},
    'Jaipur': {'lat': 26.9124, 'lon': 75.7873, 'region': 'North'},
    'Lucknow': {'lat': 26.8467, 'lon': 80.9462, 'region': 'North'},
    'Kanpur': {'lat': 26.4499, 'lon': 80.3319, 'region': 'North'},
    'Patna': {'lat': 25.5941, 'lon': 85.1376, 'region': 'North'},
    # Additional cities near stubble burning zones
    'Chandigarh': {'lat': 30.7333, 'lon': 76.7794, 'region': 'North'},
    'Amritsar': {'lat': 31.6340, 'lon': 74.8723, 'region': 'North'},
    'Ludhiana': {'lat': 30.9010, 'lon': 75.8573, 'region': 'North'}
}

def calculate_aqi_from_pm25(pm25):
    """Calculate AQI from PM2.5 using US EPA standard"""
    if pm25 <= 12.0:
        return ((50 - 0) / (12.0 - 0.0)) * (pm25 - 0.0) + 0
    elif pm25 <= 35.4:
        return ((100 - 51) / (35.4 - 12.1)) * (pm25 - 12.1) + 51
    elif pm25 <= 55.4:
        return ((150 - 101) / (55.4 - 35.5)) * (pm25 - 35.5) + 101
    elif pm25 <= 150.4:
        return ((200 - 151) / (150.4 - 55.5)) * (pm25 - 55.5) + 151
    elif pm25 <= 250.4:
        return ((300 - 201) / (250.4 - 150.5)) * (pm25 - 150.5) + 201
    elif pm25 <= 350.4:
        return ((400 - 301) / (350.4 - 250.5)) * (pm25 - 250.5) + 301
    else:
        return ((500 - 401) / (500.4 - 350.5)) * (pm25 - 350.5) + 401

def get_current_aqi_data(city, lat, lon):
    """Fetch current AQI and weather data for a city"""
    try:
        # Air Pollution API
        air_url = f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={API_KEY}"
        air_response = requests.get(air_url, timeout=10)
        
        # Weather API
        weather_url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
        weather_response = requests.get(weather_url, timeout=10)
        
        if air_response.status_code == 200 and weather_response.status_code == 200:
            air_data = air_response.json()
            weather_data = weather_response.json()
            
            # Extract pollutants
            components = air_data['list'][0]['components']
            pm25 = components.get('pm2_5', 0)
            pm10 = components.get('pm10', 0)
            no2 = components.get('no2', 0)
            so2 = components.get('so2', 0)
            co = components.get('co', 0)
            o3 = components.get('o3', 0)
            
            # Calculate AQI
            aqi = calculate_aqi_from_pm25(pm25)
            
            # Extract weather
            temp = weather_data['main']['temp']
            humidity = weather_data['main']['humidity']
            pressure = weather_data['main']['pressure']
            wind_speed = weather_data['wind']['speed'] * 3.6  # m/s to km/h
            wind_direction = weather_data['wind'].get('deg', 0)
            
            # Rainfall (if available)
            rainfall = 0
            if 'rain' in weather_data:
                rainfall = weather_data['rain'].get('1h', 0)
            
            return {
                'city': city,
                'timestamp': datetime.now(),
                'aqi': aqi,
                'pm2_5': pm25,
                'pm10': pm10,
                'no2': no2,
                'so2': so2,
                'co': co,
                'o3': o3,
                'temperature': temp,
                'humidity': humidity,
                'pressure': pressure,
                'wind_speed': wind_speed,
                'wind_direction': wind_direction,
                'rainfall': rainfall,
                'hour': datetime.now().hour,
                'day_of_week': datetime.now().weekday(),
                'month': datetime.now().month,
                'is_weekend': 1 if datetime.now().weekday() >= 5 else 0
            }
        else:
            print(f"   ❌ API Error for {city}: {air_response.status_code}, {weather_response.status_code}")
            return None
            
    except Exception as e:
        print(f"   ❌ Error fetching data for {city}: {str(e)}")
        return None

def determine_season():
    """Determine current season and weather event type"""
    now = datetime.now()
    month = now.month
    day = now.day
    
    # Diwali season (Oct 20 - Nov 15)
    if (month == 10 and day >= 20) or (month == 11 and day <= 15):
        return 'diwali_peak'
    
    # Stubble burning season (Oct - Nov)
    elif month in [10, 11]:
        return 'stubble_burning'
    
    # Monsoon season (June - September)
    elif month in [6, 7, 8, 9]:
        return 'monsoon'
    
    # Winter pollution (Dec - Feb)
    elif month in [12, 1, 2]:
        return 'winter_high'
    
    # Summer (March - May)
    elif month in [3, 4, 5]:
        return 'summer'
    
    else:
        return 'normal'

def collect_realtime_data(output_file='data/realtime_extreme_weather.csv'):
    """Collect real-time AQI data for all cities"""
    print("=" * 70)
    print("🌍 COLLECTING REAL-TIME AQI DATA FOR EXTREME WEATHER EVENTS")
    print("=" * 70)
    
    season = determine_season()
    print(f"📅 Current date: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print(f"🌤️  Current season: {season}")
    print(f"🏙️  Cities: {len(CITIES)}")
    print()
    
    data = []
    success_count = 0
    
    for i, (city, coords) in enumerate(CITIES.items(), 1):
        print(f"[{i}/{len(CITIES)}] Fetching {city}...", end=' ')
        
        result = get_current_aqi_data(city, coords['lat'], coords['lon'])
        
        if result:
            result['season'] = season
            result['region'] = coords['region']
            data.append(result)
            success_count += 1
            print(f"✓ AQI={result['aqi']:.0f}, PM2.5={result['pm2_5']:.1f}")
        else:
            print("✗")
        
        # Rate limiting - OpenWeatherMap free tier: 60 calls/min
        if i < len(CITIES):
            time.sleep(1.2)
    
    print()
    print("=" * 70)
    print(f"✅ Data collection complete!")
    print(f"   Successful: {success_count}/{len(CITIES)} cities")
    print()
    
    if data:
        df = pd.DataFrame(data)
        
        # Create data directory if it doesn't exist
        os.makedirs('data', exist_ok=True)
        
        # Append to existing file or create new
        if os.path.exists(output_file):
            existing_df = pd.read_csv(output_file)
            df = pd.concat([existing_df, df], ignore_index=True)
            print(f"📊 Appended {len(data)} new records to existing file")
            print(f"   Total records now: {len(df)}")
        else:
            print(f"📊 Created new file with {len(data)} records")
        
        df.to_csv(output_file, index=False)
        print(f"💾 Saved to: {output_file}")
        print()
        
        # Statistics
        print("📈 Current Session Statistics:")
        print(f"   Season: {season}")
        print(f"   AQI Range: {df['aqi'].min():.0f} - {df['aqi'].max():.0f}")
        print(f"   Mean AQI: {df['aqi'].mean():.1f}")
        print(f"   Mean PM2.5: {df['pm2_5'].mean():.1f} µg/m³")
        print()
        
        # City-wise summary
        print("🏙️  City-wise AQI:")
        for city in sorted(df['city'].unique()):
            city_aqi = df[df['city'] == city]['aqi'].iloc[-1]
            emoji = "🔴" if city_aqi > 200 else "🟡" if city_aqi > 100 else "🟢"
            print(f"   {emoji} {city:15s}: {city_aqi:.0f}")
        
        print()
        print("=" * 70)
        print("💡 Collection Tips:")
        print("   • Run this script multiple times during extreme events")
        print("   • Diwali night (6 PM - 2 AM): Run every 1-2 hours")
        print("   • Heavy rain: Run before, during, and after rainfall")
        print("   • Stubble burning: Run daily in Oct-Nov for North India")
        print("   • Data appends to same file for time-series analysis")
        print("=" * 70)
        
        return df
    else:
        print("❌ No data collected!")
        return None

if __name__ == "__main__":
    # Collect current data
    df = collect_realtime_data()
    
    # Display recommendations based on season
    season = determine_season()
    print()
    print("📋 RECOMMENDATIONS FOR CURRENT SEASON:")
    
    if season == 'diwali_peak':
        print("   🎇 Diwali Season Detected!")
        print("   → Run this script every 2 hours during evening (6 PM - 2 AM)")
        print("   → Focus on North Indian cities (Delhi, Ghaziabad, Noida)")
        print("   → Expect AQI spikes 5-10x normal during firework hours")
    
    elif season == 'stubble_burning':
        print("   🔥 Stubble Burning Season!")
        print("   → Run daily for Punjab/Haryana/Delhi region")
        print("   → Monitor: Chandigarh, Amritsar, Ludhiana, Delhi")
        print("   → Peak pollution typically morning hours (6-10 AM)")
    
    elif season == 'monsoon':
        print("   🌧️  Monsoon Season!")
        print("   → Run before and after heavy rainfall")
        print("   → AQI typically drops 30-50% during/after rain")
        print("   → Best data: during continuous rain events")
    
    elif season == 'winter_high':
        print("   ❄️  Winter High Pollution Season!")
        print("   → Run daily, especially morning hours (6-10 AM)")
        print("   → Temperature inversion causes pollution trapping")
        print("   → North India cities most affected")
    
    print()
    print(f"Next run: Schedule this script again in 2-4 hours for better coverage")
