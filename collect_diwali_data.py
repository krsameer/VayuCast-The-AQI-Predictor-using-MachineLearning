"""
Collect real-time AQI data for Diwali season (Oct-Nov) from OpenWeatherMap API
This data will help train the model to handle extreme pollution spikes during festivals
"""

import requests
import pandas as pd
import json
from datetime import datetime, timedelta
import time

# Cities to monitor
CITIES = [
    "Delhi", "Mumbai", "Bangalore", "Kolkata", "Chennai",
    "Hyderabad", "Pune", "Ahmedabad", "Jaipur", "Lucknow",
    "Kanpur", "Nagpur", "Indore", "Patna"
]

# OpenWeatherMap API configuration
with open('config.json', 'r') as f:
    config = json.load(f)
    API_KEY = config['openweathermap_api_key']

def get_current_aqi_data(city):
    """Fetch current AQI and pollutant data for a city"""
    try:
       
        geo_url = f"http://api.openweathermap.org/geo/1.0/direct?q={city},IN&limit=1&appid={API_KEY}"
        geo_response = requests.get(geo_url, timeout=10)
        
        if geo_response.status_code != 200:
            print(f"Error getting coordinates for {city}: {geo_response.status_code}")
            return None
            
        geo_data = geo_response.json()
        if not geo_data:
            print(f"No coordinates found for {city}")
            return None
            
        lat = geo_data[0]['lat']
        lon = geo_data[0]['lon']
        
        
        aqi_url = f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={API_KEY}"
        aqi_response = requests.get(aqi_url, timeout=10)
        
        if aqi_response.status_code != 200:
            print(f"Error getting AQI for {city}: {aqi_response.status_code}")
            return None
            
        aqi_data = aqi_response.json()
        
        
        weather_url = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}"
        weather_response = requests.get(weather_url, timeout=10)
        
        if weather_response.status_code != 200:
            print(f"Error getting weather for {city}: {weather_response.status_code}")
            return None
            
        weather_data = weather_response.json()
        
        # Extract pollutant data
        components = aqi_data['list'][0]['components']
        main = aqi_data['list'][0]['main']
        
        # Calculate AQI from pollutants (US EPA standard)
        pm25 = components.get('pm2_5', 0)
        pm10 = components.get('pm10', 0)
        
        # Simple AQI calculation based on PM2.5 (dominant pollutant in India)
        if pm25 <= 12.0:
            aqi = (50 / 12.0) * pm25
        elif pm25 <= 35.4:
            aqi = 50 + ((100 - 50) / (35.4 - 12.1)) * (pm25 - 12.1)
        elif pm25 <= 55.4:
            aqi = 100 + ((150 - 100) / (55.4 - 35.5)) * (pm25 - 35.5)
        elif pm25 <= 150.4:
            aqi = 150 + ((200 - 150) / (150.4 - 55.5)) * (pm25 - 55.5)
        elif pm25 <= 250.4:
            aqi = 200 + ((300 - 200) / (250.4 - 150.5)) * (pm25 - 150.5)
        else:
            aqi = 300 + ((500 - 300) / (500.4 - 250.5)) * (pm25 - 250.5)
        
        aqi = min(500, max(0, aqi))  # Cap at 500
        
        return {
            'city': city,
            'timestamp': datetime.now().isoformat(),
            'aqi': round(aqi, 2),
            'pm2_5': components.get('pm2_5', 0),
            'pm10': components.get('pm10', 0),
            'no2': components.get('no2', 0),
            'so2': components.get('so2', 0),
            'co': components.get('co', 0),
            'o3': components.get('o3', 0),
            'temperature': weather_data['main']['temp'] - 273.15,  # Convert to Celsius
            'humidity': weather_data['main']['humidity'],
            'pressure': weather_data['main']['pressure'],
            'wind_speed': weather_data['wind']['speed'],
            'wind_direction': weather_data['wind'].get('deg', 0),
            'season': 'diwali_peak'  # Mark as Diwali season data
        }
        
    except Exception as e:
        print(f"Error fetching data for {city}: {str(e)}")
        return None

def collect_all_cities():
    """Collect current AQI data for all cities"""
    print("=" * 70)
    print(f"🪔 Collecting Diwali Season AQI Data - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)
    
    all_data = []
    
    for city in CITIES:
        print(f"\n📍 Fetching data for {city}...", end=" ")
        data = get_current_aqi_data(city)
        
        if data:
            all_data.append(data)
            print(f"✅ AQI: {data['aqi']:.0f} | PM2.5: {data['pm2_5']:.1f} μg/m³")
        else:
            print("❌ Failed")
        
        time.sleep(1)  # Respect API rate limits
    
    return all_data

def save_to_csv(data, filename='data/diwali_realtime_data.csv'):
    """Save collected data to CSV"""
    df = pd.DataFrame(data)
    
    # Load existing data if file exists
    try:
        existing_df = pd.read_csv(filename)
        df = pd.concat([existing_df, df], ignore_index=True)
        print(f"\n✅ Appended {len(data)} new records to existing file")
    except FileNotFoundError:
        print(f"\n✅ Created new file with {len(data)} records")
    
    df.to_csv(filename, index=False)
    print(f"💾 Saved to: {filename}")
    
    # Show summary
    print("\n📊 Data Summary:")
    print(f"   Total records: {len(df)}")
    print(f"   Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    print(f"   Average AQI: {df['aqi'].mean():.1f}")
    print(f"   Max AQI: {df['aqi'].max():.1f} ({df[df['aqi'] == df['aqi'].max()]['city'].values[0]})")
    print(f"   Min AQI: {df['aqi'].min():.1f} ({df[df['aqi'] == df['aqi'].min()]['city'].values[0]})")

def main():
    """Main execution"""
    data = collect_all_cities()
    
    if data:
        save_to_csv(data)
        print("\n" + "=" * 70)
        print("✅ Data collection complete!")
        print("=" * 70)
    else:
        print("\n❌ No data collected")

if __name__ == "__main__":
    main()
