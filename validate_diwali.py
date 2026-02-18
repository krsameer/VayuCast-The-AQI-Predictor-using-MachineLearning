"""
Validate model predictions specifically for Diwali season (Oct 20 - Nov 15)
"""
import pandas as pd
import numpy as np
from datetime import datetime
import joblib
import json

# Load the trained model
model = joblib.load('models/gradient_boosting_model.pkl')
scaler = joblib.load('models/scaler.pkl')

with open('models/feature_columns.json', 'r') as f:
    feature_columns = json.load(f)

# Load the full dataset
df = pd.read_csv('data/aqi_training_data.csv')
df['timestamp'] = pd.to_datetime(df['timestamp'])

# Filter for Diwali season (Oct 20 - Nov 15) across both years
diwali_mask = ((df['timestamp'].dt.month == 10) & (df['timestamp'].dt.day >= 20)) | \
              ((df['timestamp'].dt.month == 11) & (df['timestamp'].dt.day <= 15))
diwali_df = df[diwali_mask].copy()

print("=" * 70)
print("🎇 DIWALI SEASON MODEL VALIDATION")
print("=" * 70)
print(f"📅 Period: October 20 - November 15")
print(f"📊 Total Diwali records: {len(diwali_df):,}")
print(f"🏙️  Cities: {diwali_df['city'].nunique()}")
print()

# Prepare features
def prepare_features(group):
    """Engineer features for a city's data"""
    # Lag features
    for lag in [1, 3, 6, 12, 24]:
        group[f'aqi_lag_{lag}h'] = group['aqi'].shift(lag)
    
    # Rolling statistics
    for window in [6, 12, 24]:
        group[f'aqi_rolling_mean_{window}h'] = group['aqi'].rolling(window=window, min_periods=1).mean()
        group[f'aqi_rolling_std_{window}h'] = group['aqi'].rolling(window=window, min_periods=1).std()
    
    # Time features
    group['hour_sin'] = np.sin(2 * np.pi * group['hour'] / 24)
    group['hour_cos'] = np.cos(2 * np.pi * group['hour'] / 24)
    group['month_sin'] = np.sin(2 * np.pi * group['month'] / 12)
    group['month_cos'] = np.cos(2 * np.pi * group['month'] / 12)
    group['day_of_week_sin'] = np.sin(2 * np.pi * group['day_of_week'] / 7)
    group['day_of_week_cos'] = np.cos(2 * np.pi * group['day_of_week'] / 7)
    
    return group

# Prepare features for each city
diwali_df = diwali_df.groupby('city', group_keys=False).apply(prepare_features)
diwali_df = diwali_df.dropna()

# Make predictions
X = diwali_df[feature_columns]
X_scaled = scaler.transform(X)
predictions = model.predict(X_scaled)

# Calculate errors
errors = predictions - diwali_df['aqi'].values
mae = np.mean(np.abs(errors))
rmse = np.sqrt(np.mean(errors ** 2))
mape = np.mean(np.abs(errors / diwali_df['aqi'].values)) * 100
r2 = 1 - (np.sum(errors ** 2) / np.sum((diwali_df['aqi'].values - np.mean(diwali_df['aqi'].values)) ** 2))

print("📈 OVERALL DIWALI SEASON PERFORMANCE:")
print(f"   MAE:   {mae:.2f}")
print(f"   RMSE:  {rmse:.2f}")
print(f"   MAPE:  {mape:.2f}%")
print(f"   R²:    {r2:.4f}")
print()

# City-wise performance during Diwali
print("🏙️  CITY-WISE DIWALI PERFORMANCE:")
cities = diwali_df['city'].unique()
city_stats = []

for city in sorted(cities):
    city_mask = diwali_df['city'] == city
    city_errors = errors[city_mask]
    city_aqi = diwali_df[city_mask]['aqi'].values
    city_pred = predictions[city_mask]
    
    city_mae = np.mean(np.abs(city_errors))
    city_r2 = 1 - (np.sum(city_errors ** 2) / np.sum((city_aqi - np.mean(city_aqi)) ** 2))
    city_mean_actual = np.mean(city_aqi)
    city_mean_pred = np.mean(city_pred)
    
    city_stats.append({
        'city': city,
        'mae': city_mae,
        'r2': city_r2,
        'mean_actual': city_mean_actual,
        'mean_predicted': city_mean_pred,
        'samples': len(city_aqi)
    })
    
    print(f"   {city:15s}: MAE={city_mae:5.2f}, R²={city_r2:.4f}, " +
          f"Actual={city_mean_actual:6.1f}, Predicted={city_mean_pred:6.1f}")

print()

# Hour-wise analysis (critical for Diwali night spikes)
print("🕐 HOUR-WISE DIWALI PERFORMANCE:")
diwali_df['prediction'] = predictions
hourly_stats = diwali_df.groupby('hour').agg({
    'aqi': 'mean',
    'prediction': 'mean'
}).round(1)

print("   Hour | Actual AQI | Predicted AQI | Difference")
print("   " + "-" * 50)
for hour in range(24):
    if hour in hourly_stats.index:
        actual = hourly_stats.loc[hour, 'aqi']
        pred = hourly_stats.loc[hour, 'prediction']
        diff = pred - actual
        emoji = "🔥" if 18 <= hour <= 23 or 0 <= hour <= 2 else "  "
        print(f"   {hour:2d}:00 {emoji} | {actual:8.1f}   | {pred:11.1f}   | {diff:+7.1f}")

print()

# Peak pollution hours analysis (6 PM - 2 AM during Diwali)
peak_hours = [18, 19, 20, 21, 22, 23, 0, 1, 2]
peak_mask = diwali_df['hour'].isin(peak_hours)
peak_df = diwali_df[peak_mask]
peak_pred = predictions[peak_mask]
peak_actual = peak_df['aqi'].values

peak_mae = np.mean(np.abs(peak_pred - peak_actual))
peak_mean_actual = np.mean(peak_actual)
peak_mean_pred = np.mean(peak_pred)

print("🎆 PEAK FIREWORK HOURS (6 PM - 2 AM):")
print(f"   Samples: {len(peak_df):,}")
print(f"   Mean Actual AQI: {peak_mean_actual:.1f}")
print(f"   Mean Predicted AQI: {peak_mean_pred:.1f}")
print(f"   MAE during peaks: {peak_mae:.2f}")
print(f"   Peak prediction accuracy: {100 - (peak_mae/peak_mean_actual*100):.1f}%")
print()

# Extreme value analysis (AQI > 400)
extreme_mask = diwali_df['aqi'] > 400
if extreme_mask.any():
    extreme_df = diwali_df[extreme_mask]
    extreme_pred = predictions[extreme_mask]
    extreme_actual = extreme_df['aqi'].values
    
    extreme_mae = np.mean(np.abs(extreme_pred - extreme_actual))
    
    print(f"⚠️  EXTREME POLLUTION (AQI > 400):")
    print(f"   Occurrences: {len(extreme_df):,}")
    print(f"   Mean Actual: {np.mean(extreme_actual):.1f}")
    print(f"   Mean Predicted: {np.mean(extreme_pred):.1f}")
    print(f"   MAE: {extreme_mae:.2f}")
    print()

print("=" * 70)
print("✅ DIWALI VALIDATION COMPLETE!")
print("=" * 70)
print()
print("📊 Key Findings:")
print(f"   • Model trained on {len(df):,} total records")
print(f"   • Diwali data: {len(diwali_df):,} records ({len(diwali_df)/len(df)*100:.1f}%)")
print(f"   • Overall Diwali MAE: {mae:.2f} (Target: <5.0)")
print(f"   • Peak hours MAE: {peak_mae:.2f}")
print(f"   • Model successfully captures Diwali spikes ✓" if mae < 5.0 else "   • Model needs further tuning for Diwali spikes")
print()
