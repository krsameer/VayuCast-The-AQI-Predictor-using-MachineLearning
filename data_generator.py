"""
Generate realistic AQI training data for Indian cities
This simulates the structure of Kaggle AQI datasets
"""
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import json

# City configurations with realistic patterns and region-specific events
CITIES_CONFIG = {
    # NORTH INDIA - HIGH IMPACT: Crop burning + Heavy Diwali + Winter smog
    'Delhi': {
        'base': 180, 'winter_spike': 80, 'monsoon_drop': -40, 'volatility': 35,
        'region': 'north', 'crop_burning_impact': 'extreme', 'diwali_multiplier': 10.0,
        'monsoon_intensity': 'moderate', 'coastal': False
    },
    'Ghaziabad': {
        'base': 170, 'winter_spike': 75, 'monsoon_drop': -35, 'volatility': 32,
        'region': 'north', 'crop_burning_impact': 'extreme', 'diwali_multiplier': 10.0,
        'monsoon_intensity': 'moderate', 'coastal': False
    },
    'Noida': {
        'base': 165, 'winter_spike': 70, 'monsoon_drop': -35, 'volatility': 30,
        'region': 'north', 'crop_burning_impact': 'extreme', 'diwali_multiplier': 9.5,
        'monsoon_intensity': 'moderate', 'coastal': False
    },
    'Faridabad': {
        'base': 160, 'winter_spike': 68, 'monsoon_drop': -33, 'volatility': 28,
        'region': 'north', 'crop_burning_impact': 'extreme', 'diwali_multiplier': 9.0,
        'monsoon_intensity': 'moderate', 'coastal': False
    },
    'Chandigarh': {
        'base': 155, 'winter_spike': 65, 'monsoon_drop': -30, 'volatility': 28,
        'region': 'north', 'crop_burning_impact': 'extreme', 'diwali_multiplier': 8.5,
        'monsoon_intensity': 'moderate', 'coastal': False
    },
    'Amritsar': {
        'base': 150, 'winter_spike': 62, 'monsoon_drop': -28, 'volatility': 30,
        'region': 'north', 'crop_burning_impact': 'extreme', 'diwali_multiplier': 9.0,
        'monsoon_intensity': 'low', 'coastal': False
    },
    'Ludhiana': {
        'base': 148, 'winter_spike': 60, 'monsoon_drop': -28, 'volatility': 29,
        'region': 'north', 'crop_burning_impact': 'extreme', 'diwali_multiplier': 9.0,
        'monsoon_intensity': 'low', 'coastal': False
    },
    'Jaipur': {
        'base': 140, 'winter_spike': 55, 'monsoon_drop': -25, 'volatility': 27,
        'region': 'north', 'crop_burning_impact': 'low', 'diwali_multiplier': 8.0,
        'monsoon_intensity': 'low', 'coastal': False
    },
    
    # CENTRAL/EAST INDIA - MODERATE IMPACT: Some crop burning + Diwali + Industrial
    'Kanpur': {
        'base': 155, 'winter_spike': 65, 'monsoon_drop': -32, 'volatility': 30,
        'region': 'central', 'crop_burning_impact': 'moderate', 'diwali_multiplier': 8.5,
        'monsoon_intensity': 'moderate', 'coastal': False
    },
    'Lucknow': {
        'base': 150, 'winter_spike': 62, 'monsoon_drop': -30, 'volatility': 28,
        'region': 'central', 'crop_burning_impact': 'moderate', 'diwali_multiplier': 8.0,
        'monsoon_intensity': 'moderate', 'coastal': False
    },
    'Patna': {
        'base': 145, 'winter_spike': 60, 'monsoon_drop': -28, 'volatility': 27,
        'region': 'east', 'crop_burning_impact': 'low', 'diwali_multiplier': 7.5,
        'monsoon_intensity': 'high', 'coastal': False
    },
    'Kolkata': {
        'base': 130, 'winter_spike': 45, 'monsoon_drop': -35, 'volatility': 25,
        'region': 'east', 'crop_burning_impact': 'none', 'diwali_multiplier': 6.5,
        'monsoon_intensity': 'high', 'coastal': True
    },
    
    # WEST INDIA - MODERATE IMPACT: Urban pollution + Moderate Diwali + Coastal effects
    'Ahmedabad': {
        'base': 120, 'winter_spike': 40, 'monsoon_drop': -30, 'volatility': 22,
        'region': 'west', 'crop_burning_impact': 'none', 'diwali_multiplier': 6.0,
        'monsoon_intensity': 'moderate', 'coastal': False
    },
    'Mumbai': {
        'base': 110, 'winter_spike': 30, 'monsoon_drop': -45, 'volatility': 20,
        'region': 'west', 'crop_burning_impact': 'none', 'diwali_multiplier': 4.5,
        'monsoon_intensity': 'extreme', 'coastal': True
    },
    'Pune': {
        'base': 105, 'winter_spike': 28, 'monsoon_drop': -35, 'volatility': 19,
        'region': 'west', 'crop_burning_impact': 'none', 'diwali_multiplier': 5.0,
        'monsoon_intensity': 'high', 'coastal': False
    },
    
    # SOUTH INDIA - LOW IMPACT: Minimal Diwali + Heavy monsoon + Generally cleaner
    'Hyderabad': {
        'base': 100, 'winter_spike': 25, 'monsoon_drop': -35, 'volatility': 18,
        'region': 'south', 'crop_burning_impact': 'none', 'diwali_multiplier': 4.0,
        'monsoon_intensity': 'high', 'coastal': False
    },
    'Chennai': {
        'base': 95, 'winter_spike': 20, 'monsoon_drop': -30, 'volatility': 17,
        'region': 'south', 'crop_burning_impact': 'none', 'diwali_multiplier': 3.5,
        'monsoon_intensity': 'extreme', 'coastal': True
    },
    'Bangalore': {
        'base': 85, 'winter_spike': 15, 'monsoon_drop': -25, 'volatility': 15,
        'region': 'south', 'crop_burning_impact': 'none', 'diwali_multiplier': 3.0,
        'monsoon_intensity': 'high', 'coastal': False
    }
}


def generate_weather_features(date, city_config):
    """Generate correlated weather features"""
    month = date.month
    hour = date.hour
    
    # Temperature (Celsius)
    base_temp = 25
    if month in [12, 1, 2]:  # Winter
        base_temp = 18
    elif month in [3, 4, 5]:  # Summer
        base_temp = 35
    elif month in [6, 7, 8, 9]:  # Monsoon
        base_temp = 28
    
    # Diurnal variation
    temp = base_temp + 8 * np.sin((hour - 6) * np.pi / 12) + np.random.normal(0, 2)
    
    # Humidity (%)
    if month in [6, 7, 8, 9]:  # Monsoon
        humidity = np.random.normal(75, 10)
    elif month in [12, 1, 2]:  # Winter
        humidity = np.random.normal(65, 12)
    else:
        humidity = np.random.normal(45, 15)
    humidity = np.clip(humidity, 20, 95)
    
    # Wind Speed (km/h)
    wind_speed = np.random.gamma(3, 2) + 2
    if month in [6, 7, 8, 9]:  # Higher during monsoon
        wind_speed += 5
    
    # Pressure (hPa)
    pressure = np.random.normal(1013, 5)
    
    # Rainfall (mm)
    if month in [6, 7, 8, 9]:
        rainfall = max(0, np.random.exponential(5))
    else:
        rainfall = max(0, np.random.exponential(0.2))
    
    return temp, humidity, wind_speed, pressure, rainfall


def is_diwali_season(date):
    """Check if date is in Diwali season (Oct 20 - Nov 15)"""
    return (date.month == 10 and date.day >= 20) or (date.month == 11 and date.day <= 15)

def is_crop_burning_season(date):
    """Check if date is in crop burning season (Oct 15 - Nov 30)"""
    return (date.month == 10 and date.day >= 15) or (date.month == 11)

def is_heavy_monsoon(date, monsoon_intensity):
    """Check monsoon period with intensity"""
    if monsoon_intensity == 'extreme':
        # Mumbai, Chennai - Jun to Sep with heavy July-Aug
        return date.month in [6, 7, 8, 9]
    elif monsoon_intensity == 'high':
        # Kolkata, Pune, Hyderabad, Bangalore - Jun to Sep
        return date.month in [6, 7, 8, 9]
    elif monsoon_intensity == 'moderate':
        # Delhi, North India - Jul to Sep
        return date.month in [7, 8, 9]
    else:  # low
        return date.month in [7, 8]

def get_crop_burning_impact(date, hour, city_config):
    """Calculate AQI increase from crop burning (Punjab/Haryana specific)"""
    if not is_crop_burning_season(date):
        return 0
    
    impact_level = city_config.get('crop_burning_impact', 'none')
    
    if impact_level == 'extreme':
        # Delhi NCR, Punjab cities - heavily affected by stubble burning
        # Peak impact in morning (6-11 AM) when smoke travels from farms
        if 6 <= hour <= 11:
            return np.random.uniform(80, 150)  # Major AQI increase
        elif 12 <= hour <= 17:
            return np.random.uniform(40, 80)   # Moderate throughout day
        else:
            return np.random.uniform(20, 50)   # Some impact at night
    
    elif impact_level == 'moderate':
        # UP cities - moderate impact from nearby burning
        if 6 <= hour <= 11:
            return np.random.uniform(40, 80)
        else:
            return np.random.uniform(10, 30)
    
    elif impact_level == 'low':
        # Patna, Jaipur - minimal impact
        return np.random.uniform(5, 20)
    
    return 0  # No impact for other cities

def get_diwali_multiplier(date, hour, city_config):
    """Calculate AQI multiplier for Diwali season - CITY SPECIFIC"""
    if not is_diwali_season(date):
        return 1.0
    
    # Get city-specific Diwali multiplier
    base_multiplier = city_config.get('diwali_multiplier', 5.0)
    
    # Peak during Diwali night (6 PM - 2 AM) - extreme pollution from fireworks
    if 18 <= hour <= 23:
        # Peak firework hours (6 PM - midnight)
        return base_multiplier + np.random.uniform(0, 2.0)
    elif 0 <= hour <= 2:
        # Continuing spikes past midnight
        return base_multiplier * 0.9 + np.random.uniform(0, 1.5)
    elif 3 <= hour <= 10:
        # Heavy residual pollution morning after (smoke settles overnight)
        return 1 + (base_multiplier - 1) * 0.6
    else:
        # Moderate elevation during day (lingering pollution)
        return 1 + (base_multiplier - 1) * 0.3

def get_monsoon_effect(date, rainfall, city_config):
    """Calculate AQI reduction from monsoon - CITY SPECIFIC"""
    monsoon_intensity = city_config.get('monsoon_intensity', 'moderate')
    
    if not is_heavy_monsoon(date, monsoon_intensity):
        # Normal rain effect
        if rainfall > 0:
            return min(rainfall * 3, 30)
        return 0
    
    # During monsoon season - enhanced rain cleaning effect
    if rainfall > 0:
        if monsoon_intensity == 'extreme':
            # Mumbai, Chennai - heavy rain washes out pollution very effectively
            return min(rainfall * 5, 80)
        elif monsoon_intensity == 'high':
            return min(rainfall * 4, 60)
        else:  # moderate
            return min(rainfall * 3, 40)
    
    # Even without rain, monsoon season has better air circulation
    if monsoon_intensity == 'extreme':
        return 15  # Coastal winds help
    elif monsoon_intensity == 'high':
        return 10
    else:
        return 5


def calculate_aqi_from_features(base_aqi, temp, humidity, wind_speed, rainfall, hour, day_of_week, month, date, city_config):
    """Calculate AQI based on meteorological features with CITY-SPECIFIC extreme event modeling"""
    aqi = base_aqi
    
    # Temperature effect (higher temp in winter = worse AQI due to inversion)
    if month in [12, 1, 2] and temp > 20:
        aqi += (temp - 20) * 2
    
    # Humidity effect (low humidity = more dust)
    if humidity < 40:
        aqi += (40 - humidity) * 0.5
    
    # Wind speed effect (higher wind = better dispersion)
    # Coastal cities get better dispersion
    wind_factor = 2.5 if city_config.get('coastal', False) else 2.0
    aqi -= wind_speed * wind_factor
    
    # Rush hour traffic (7-9 AM, 6-9 PM)
    if hour in [7, 8, 9] or hour in [18, 19, 20]:
        aqi += 15
    
    # Weekend effect (less traffic)
    if day_of_week >= 5:  # Saturday, Sunday
        aqi -= 12
    
    # Early morning clean air
    if hour in [3, 4, 5]:
        aqi -= 10
    
    # === CITY-SPECIFIC EXTREME EVENTS ===
    
    # 1. CROP BURNING (Punjab/Haryana/Delhi NCR) - Additive increase
    crop_burning_increase = get_crop_burning_impact(date, hour, city_config)
    aqi += crop_burning_increase
    
    # 2. MONSOON EFFECT - Reduction (city-specific intensity)
    monsoon_reduction = get_monsoon_effect(date, rainfall, city_config)
    aqi -= monsoon_reduction
    
    # 3. DIWALI SEASON - Multiplicative spike (city-specific multiplier)
    diwali_mult = get_diwali_multiplier(date, hour, city_config)
    aqi *= diwali_mult
    
    return max(20, aqi)


def generate_dataset(start_date, end_date, cities_config):
    """Generate comprehensive AQI dataset"""
    data = []
    
    current_date = start_date
    while current_date <= end_date:
        for city, config in cities_config.items():
            hour = 0
            while hour < 24:
                timestamp = current_date + timedelta(hours=hour)
                
                # Generate weather features
                temp, humidity, wind_speed, pressure, rainfall = generate_weather_features(
                    timestamp, config
                )
                
                # Calculate base AQI with seasonal adjustments
                base_aqi = config['base']
                month = timestamp.month
                
                # Seasonal adjustments
                if month in [11, 12, 1, 2]:  # Winter - worst pollution
                    base_aqi += config['winter_spike']
                elif month in [6, 7, 8]:  # Monsoon - best air quality
                    base_aqi += config['monsoon_drop']
                
                # Calculate AQI with all features including CITY-SPECIFIC extreme events
                aqi = calculate_aqi_from_features(
                    base_aqi, temp, humidity, wind_speed, rainfall,
                    hour, timestamp.weekday(), month, timestamp, config
                )
                
                # Add random noise
                aqi += np.random.normal(0, config['volatility'])
                aqi = max(15, min(500, aqi))  # Clip to valid range
                
                # Calculate pollutant concentrations from AQI
                pm25 = aqi * 0.5 + np.random.normal(0, 5)
                pm10 = aqi * 0.8 + np.random.normal(0, 8)
                no2 = aqi * 0.3 + np.random.normal(0, 3)
                so2 = aqi * 0.2 + np.random.normal(0, 2)
                co = aqi * 0.05 + np.random.normal(0, 0.5)
                o3 = aqi * 0.4 + np.random.normal(0, 4)
                
                data.append({
                    'timestamp': timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    'city': city,
                    'aqi': round(aqi, 2),
                    'pm25': max(0, round(pm25, 2)),
                    'pm10': max(0, round(pm10, 2)),
                    'no2': max(0, round(no2, 2)),
                    'so2': max(0, round(so2, 2)),
                    'co': max(0, round(co, 3)),
                    'o3': max(0, round(o3, 2)),
                    'temperature': round(temp, 1),
                    'humidity': round(humidity, 1),
                    'wind_speed': round(wind_speed, 1),
                    'pressure': round(pressure, 1),
                    'rainfall': round(rainfall, 2),
                    'hour': hour,
                    'day_of_week': timestamp.weekday(),
                    'month': month,
                    'is_weekend': 1 if timestamp.weekday() >= 5 else 0,
                    'is_rush_hour': 1 if hour in [7, 8, 9, 18, 19, 20] else 0
                })
                
                hour += 1
        
        current_date += timedelta(days=1)
        if len(data) % 10000 == 0:
            print(f"Generated {len(data)} records...")
    
    return pd.DataFrame(data)


def main():
    """Generate and save training dataset"""
    print("🔄 Generating realistic AQI training dataset...")
    print("=" * 70)
    
    # Generate 2 years of data (2023-2024)
    start_date = datetime(2023, 1, 1)
    end_date = datetime(2024, 12, 31)
    
    print(f"Period: {start_date.date()} to {end_date.date()}")
    print(f"Cities: {len(CITIES_CONFIG)}")
    print(f"Expected records: ~{len(CITIES_CONFIG) * 730 * 24:,}")
    print()
    
    df = generate_dataset(start_date, end_date, CITIES_CONFIG)
    
    print()
    print("=" * 70)
    print("✅ Dataset Generation Complete!")
    print(f"Total records: {len(df):,}")
    print(f"Date range: {df['timestamp'].min()} to {df['timestamp'].max()}")
    print(f"Cities: {df['city'].nunique()}")
    print()
    
    # Save to CSV
    output_file = 'data/aqi_training_data.csv'
    print(f"💾 Saving to {output_file}...")
    df.to_csv(output_file, index=False)
    
    # Display statistics
    print("\n📊 Dataset Statistics:")
    print(f"   AQI Range: {df['aqi'].min():.1f} - {df['aqi'].max():.1f}")
    print(f"   Mean AQI: {df['aqi'].mean():.1f}")
    print(f"   Median AQI: {df['aqi'].median():.1f}")
    print()
    print("   City-wise Mean AQI:")
    for city in sorted(df['city'].unique()):
        city_mean = df[df['city'] == city]['aqi'].mean()
        print(f"      {city:15s}: {city_mean:.1f}")
    
    print("\n✅ Dataset saved successfully!")
    print(f"   File size: {df.memory_usage(deep=True).sum() / 1024 / 1024:.1f} MB")
    print(f"   Features: {len(df.columns)} columns")
    
    return df


if __name__ == "__main__":
    import os
    os.makedirs('data', exist_ok=True)
    df = main()
